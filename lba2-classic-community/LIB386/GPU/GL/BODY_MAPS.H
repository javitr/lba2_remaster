/* Private to RENDER_GL.CPP. One pair of maps for the current posed body.
   The room, body and maps all use GEQUAL, with depth cleared to zero. */
#define BODY_MAP_SIZE 512

static GLuint s_mapProgram, s_castProgram, s_litProgram;
static GLuint s_mapFbo, s_mapDepth, s_maps[2];
static S32 s_lightFailed;
static GLsizeiptr s_bodyCapacity[2];

static void GL_StreamBody(GLenum target, GLsizeiptr bytes, const void *data, int slot) {
    if (bytes > s_bodyCapacity[slot]) {
        glBufferData(target, bytes, data, GL_STREAM_DRAW);
        s_bodyCapacity[slot] = bytes;
    } else {
        glBufferSubData(target, 0, bytes, data);
    }
}

static void GL_DestroyBodyLight(void) {
    if (s_mapProgram)
        glDeleteProgram(s_mapProgram);
    if (s_castProgram)
        glDeleteProgram(s_castProgram);
    if (s_litProgram)
        glDeleteProgram(s_litProgram);
    glDeleteTextures(2, s_maps);
    glDeleteFramebuffers(1, &s_mapFbo);
    glDeleteRenderbuffers(1, &s_mapDepth);
    s_mapProgram = s_castProgram = s_litProgram = 0;
    s_mapDepth = s_mapFbo = s_maps[0] = s_maps[1] = 0;
    s_bodyCapacity[0] = s_bodyCapacity[1] = 0;
    s_lightFailed = FALSE;
}

static GLuint GL_LightProgram(const char *vs, const char *fs) {
    const GLuint v = CompileShader(GL_VERTEX_SHADER, vs);
    const GLuint f = CompileShader(GL_FRAGMENT_SHADER, fs);
    const GLuint program = v && f ? LinkProgram(v, f) : 0;
    if (v)
        glDeleteShader(v);
    if (f)
        glDeleteShader(f);
    return program;
}

static S32 GL_CreateBodyLight(void) {
    s_mapProgram = GL_LightProgram(s_lightMapVert, s_lightMapFrag);
    s_castProgram = GL_LightProgram(s_pictureVertSrc, s_castFrag);
    s_litProgram = GL_LightProgram(s_litVert, s_litFrag);
    if (!s_mapProgram || !s_castProgram || !s_litProgram)
        return FALSE;
    glGenFramebuffers(1, &s_mapFbo);
    glGenRenderbuffers(1, &s_mapDepth);
    glGenTextures(2, s_maps);
    if (!s_mapFbo || !s_mapDepth || !s_maps[0] || !s_maps[1])
        return FALSE;
    glBindFramebuffer(GL_FRAMEBUFFER, s_mapFbo);
    glBindRenderbuffer(GL_RENDERBUFFER, s_mapDepth);
    glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT16, BODY_MAP_SIZE, BODY_MAP_SIZE);
    glBindRenderbuffer(GL_RENDERBUFFER, 0);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, s_mapDepth);
    for (int i = 0; i < 2; i++) {
        GL_PictureTexture(s_maps[i], GL_LINEAR, GL_LINEAR);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, BODY_MAP_SIZE, BODY_MAP_SIZE, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, s_maps[i], 0);
        if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
            return FALSE;
    }
    return TRUE;
}

static S32 GL_PrepareBodyLight(const GpuPicture *texture) {
    if (s_lightFailed || !s_fbo || !s_pictureProgram || !Window_GLMakeCurrent() || !GL_BodyProgram())
        return FALSE;
    glActiveTexture(GL_TEXTURE0);
    const S32 ready = GL_FindPicture(texture) && GL_BodyTarget();
    if (ready && !s_mapFbo && !GL_CreateBodyLight()) {
        GL_DestroyBodyLight();
        s_lightFailed = TRUE;
    }
    glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
    glBindTexture(GL_TEXTURE_2D, 0);
    return ready && !s_lightFailed;
}

struct GlBodyFit {
    float centre[3], span, nearest;
    GpuDrawParams body, shadow;
};

static void GL_IntersectBody(GpuDrawParams *p, float x0, float y0, float x1, float y1) {
    if (p->clipX0 < x0)
        p->clipX0 = (S32)floorf(x0);
    if (p->clipY0 < y0)
        p->clipY0 = (S32)floorf(y0);
    if (p->clipX1 > x1)
        p->clipX1 = (S32)ceilf(x1);
    if (p->clipY1 > y1)
        p->clipY1 = (S32)ceilf(y1);
}

/* A sphere about the world box fits both views, with a clear border for
   CLAMP_TO_EDGE. Sweep the screen box along the key down to the grid base.
   The margin includes the filter footprint and the downward contact rays. */
static void GL_FitBody(const GpuBodyLight *room, const GpuBodyVertex *v, U32 count, const GpuDrawParams *params,
                       GlBodyFit *fit) {
    float lo[3], hi[3], diagonal = 0;
    float x0 = v->x, x1 = x0, y0 = v->y, y1 = y0;
    fit->nearest = v->world[0] + v->world[2];
    for (int c = 0; c < 3; c++)
        lo[c] = hi[c] = v->world[c];
    for (U32 i = 1; i < count; i++) {
        const float *p = v[i].world;
        for (int c = 0; c < 3; c++) {
            if (lo[c] > p[c])
                lo[c] = p[c];
            if (hi[c] < p[c])
                hi[c] = p[c];
        }
        if (fit->nearest < p[0] + p[2])
            fit->nearest = p[0] + p[2];
        if (x0 > v[i].x)
            x0 = v[i].x;
        if (x1 < v[i].x)
            x1 = v[i].x;
        if (y0 > v[i].y)
            y0 = v[i].y;
        if (y1 < v[i].y)
            y1 = v[i].y;
    }
    for (int c = 0; c < 3; c++) {
        fit->centre[c] = (lo[c] + hi[c]) * 0.5f;
        diagonal += (hi[c] - lo[c]) * (hi[c] - lo[c]);
    }
    fit->span = sqrtf(diagonal) * 1.02f + 8.0f;
    fit->body = fit->shadow = *params;
    GL_IntersectBody(&fit->body, x0 - 1, y0 - 1, x1 + 1, y1 + 1);
    const float *l = room->direction;
    const float travel = fminf(65536.0f, (fmaxf(0, hi[1]) + 256) / fmaxf(l[1], 0.00001f));
    const float dx = (l[2] - l[0]) * (3.0f / 64.0f) * travel;
    const float dy = (l[1] * 15 - (l[0] + l[2]) * 6) * (1.0f / 256.0f) * travel;
    GL_IntersectBody(&fit->shadow, x0 + fminf(0, dx) - 12, y0 + fminf(0, dy) - 12,
                     x1 + fmaxf(0, dx) + 12, y1 + fmaxf(0, dy) + 26);
}

static void GL_LightSpace(GLuint program, const GpuBodyLight *room, const GlBodyFit *fit) {
    const float *c = fit->centre, *l = room->direction;
    glUseProgram(program);
    glUniform4f(glGetUniformLocation(program, "uFit"), c[0], c[1], c[2], fit->span);
    glUniform4f(glGetUniformLocation(program, "uLight"), l[0], l[1], l[2], 1.0f / BODY_MAP_SIZE);
}

static void GL_CastOnRoom(const GpuBodyLight *room, const GlBodyFit *fit) {
    const GpuDrawParams *clip = &fit->shadow;
    const GLuint program = s_castProgram;
    const GLint corner = glGetAttribLocation(program, "aCorner");
    GL_LightSpace(program, room, fit);
    glUniform2f(glGetUniformLocation(program, "uScreenScale"), clip->screenScale[0], clip->screenScale[1]);
    glUniform4f(glGetUniformLocation(program, "uRay"), room->ray[0], room->ray[1], room->ray[2], fit->nearest);
    glUniform1i(glGetUniformLocation(program, "uColour"), 0);
    glUniform1i(glGetUniformLocation(program, "uDepth"), 1);
    glUniform1i(glGetUniformLocation(program, "uMap"), 2);
    glUniform1i(glGetUniformLocation(program, "uFeetMap"), 3);
    glActiveTexture(GL_TEXTURE2);
    glBindTexture(GL_TEXTURE_2D, s_maps[0]);
    glActiveTexture(GL_TEXTURE3);
    glBindTexture(GL_TEXTURE_2D, s_maps[1]);
    glBindBuffer(GL_ARRAY_BUFFER, s_pictureCorners);
    glEnableVertexAttribArray(corner);
    glVertexAttribPointer(corner, 2, GL_FLOAT, GL_FALSE, 0, (const void *)0);
    glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
    glViewport(0, 0, (GLsizei)s_fboWidth, (GLsizei)s_fboHeight);
    GL_ScissorTo(clip);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFuncSeparate(GL_ZERO, GL_SRC_COLOR, GL_ZERO, GL_ONE);
    for (U32 i = 0; i < room->count; i++) {
        const GpuLightTile *t = &room->tiles[i];
        if (t->x + t->w <= clip->clipX0 || t->y + t->h <= clip->clipY0 ||
            t->x > clip->clipX1 || t->y > clip->clipY1)
            continue;
        glActiveTexture(GL_TEXTURE0);
        const GlPicture *p = GL_FindPicture(t->picture);
        if (!p)
            continue;
        glUniform4f(glGetUniformLocation(program, "uRect"), t->x, t->y, t->w, t->h);
        glUniform4f(glGetUniformLocation(program, "uTile"), t->x - room->originX, t->y - room->originY, t->w, t->h);
        glUniform4f(glGetUniformLocation(program, "uPixel"), room->dx, room->dy,
                    1.0f / t->picture->texW, 1.0f / t->picture->texH);
        glBindTexture(GL_TEXTURE_2D, p->colour);
        glActiveTexture(GL_TEXTURE1);
        glBindTexture(GL_TEXTURE_2D, p->depth);
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
    }
    glActiveTexture(GL_TEXTURE0);
    glDisableVertexAttribArray(corner);
    glBindBuffer(GL_ARRAY_BUFFER, s_bodyBuffers[0]);
    glDisable(GL_BLEND);
}

static void GL_DrawBodyMaps(const GpuBodyLight *room, const GpuBodyVertex *vertices, U32 count, U32 indices,
                            const GpuDrawParams *params, GlBodyFit *fit) {
    GL_FitBody(room, vertices, count, params, fit);
    GL_LightSpace(s_mapProgram, room, fit);
    const GLint world = glGetAttribLocation(s_mapProgram, "aWorld");
    glEnableVertexAttribArray(world);
    glVertexAttribPointer(world, 3, GL_FLOAT, GL_FALSE, sizeof(GpuBodyVertex), (const void *)offsetof(GpuBodyVertex, world));
    glBindFramebuffer(GL_FRAMEBUFFER, s_mapFbo);
    glViewport(0, 0, BODY_MAP_SIZE, BODY_MAP_SIZE);
    glDisable(GL_SCISSOR_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_CULL_FACE);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_GEQUAL);
    glDepthMask(GL_TRUE);
    glClearColor(0, 0, 0, 0);
    for (int i = 0; i < (room->count ? 2 : 1); i++) {
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, s_maps[i], 0);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        glUniform1f(glGetUniformLocation(s_mapProgram, "uFeet"), (float)i);
        glDrawElements(GL_TRIANGLES, (GLsizei)indices, GL_UNSIGNED_SHORT, (const void *)0);
    }
    glDisableVertexAttribArray(world);
    if (room->count)
        GL_CastOnRoom(room, fit);
}

static void GL_LitAttributes(S32 enable) {
    static const struct {
        const char *name;
        GLint size;
        size_t offset;
    } attrs[] = {
        {"aPos", 2, offsetof(GpuBodyVertex, x)}, {"aDepth", 2, offsetof(GpuBodyVertex, room)},
        {"aTexLight", 2, offsetof(GpuBodyVertex, u)}, {"aWorld", 3, offsetof(GpuBodyVertex, world)},
        {"aNormal", 3, offsetof(GpuBodyVertex, normal)}, {"aAmbient", 4, offsetof(GpuBodyVertex, ambient)}
    };
    for (size_t i = 0; i < sizeof attrs / sizeof attrs[0]; i++) {
        const GLint a = glGetAttribLocation(s_litProgram, attrs[i].name);
        if (enable) {
            glEnableVertexAttribArray(a);
            glVertexAttribPointer(a, attrs[i].size, GL_FLOAT, GL_FALSE, sizeof(GpuBodyVertex), (const void *)attrs[i].offset);
        } else {
            glDisableVertexAttribArray(a);
        }
    }
}

static void GL_LitBody(const GpuBodyLight *room, const GlBodyFit *fit, const float tint[3], const GpuDrawParams *params) {
    const GLuint program = s_litProgram;
    GL_LightSpace(program, room, fit);
    glUniform2f(glGetUniformLocation(program, "uScreenScale"), params->screenScale[0], params->screenScale[1]);
    glUniform2f(glGetUniformLocation(program, "uTexel"), 1.0f / s_fboWidth, 1.0f / s_fboHeight);
    glUniform4f(glGetUniformLocation(program, "uKey"), room->key[0], room->key[1], room->key[2], 1.0f);
    glUniform4f(glGetUniformLocation(program, "uTint"), tint[0], tint[1], tint[2], 1.0f);
    glUniform1i(glGetUniformLocation(program, "uColour"), 0);
    glUniform1i(glGetUniformLocation(program, "uIndex"), 1);
    glUniform1i(glGetUniformLocation(program, "uNearest"), 2);
    glUniform1i(glGetUniformLocation(program, "uMap"), 3);
    glActiveTexture(GL_TEXTURE3);
    glBindTexture(GL_TEXTURE_2D, s_maps[0]);
    glActiveTexture(GL_TEXTURE0);
    GL_LitAttributes(TRUE);
}

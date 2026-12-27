#include "C_EXTERN.H"
#include "HDBODY.H"
#include "HDISLE.H"
#include "HDLIGHT.H"
#include "HDSCENE.H"
#include "HDSKIN.H"

#include <3D/CAMERA.H>
#include <3D/ISODEPTH.H>
#include <3D/LIGHT.H>
#include <GPU/GPURENDERER.H>
#include <SVGA/SCREENXY.H>
#include <SYSTEM/LOG.H>

#include <math.h>
#include <stdio.h>
#include <stdlib.h>

/* See HDBODY.H. */

/* As many bodies as a room shows, with room to spare. */
#define MAX_HD_BODY 64 /* the busiest scene has about forty */

/* The light a face turned away from the lamp keeps, and what one turned to it
   adds. */
#define HDBODY_AMBIENT 0.45f
#define HDBODY_LAMP 0.70f

/* Twinsen without the tunic (BODY.HQR) and his blow gun clip (ANIM.HQR). */
#define HDBODY_TWINSEN 0
#define HDBODY_BLOW_CLIP 28
/* A pack that stands in for a body during one clip has this added to its number. */
#define HDBODY_VARIANT 1000

/* A vertex's depth among its own body: x + z from the body's origin, this many
   units over the whole range. No body reaches further. */
#define HDBODY_REACH 16384.0f

/* Pixels from where a point projects to where the model draws it, so that it lies
   over the 1997 body. That one's points are rounded down, across and down the
   screen, and its polygons, but not its spheres, are drawn half a row lower: the
   model is a quarter of a row from each. */
#define HDBODY_SHIFT_X (-0.5f)
#define HDBODY_SHIFT_Y (-0.25f)

typedef struct HdBody {
    S32 num;  /* its number in BODY.HQR, found or not */
    U8 *data; /* NULL: the 1997 one stays */
    U8 *index;
    GpuBodyVertex *posed;
    U16 *triangles;
    HdSkin skin;
    GpuPicture texture;
    U8 indexPalette[768];
    float light[3];
    U32 lastUse;
} HdBody;

static HdBody ListBody[MAX_HD_BODY];
static S32 NbBody = 0;
static U32 BodyUse = 0;
static U32 TextureVersion = 0;

static void FreeBody(HdBody *b) {
    if (b->data != NULL)
        GpuRenderer_ForgetPicture(&b->texture);
    free(b->data);
    free(b->index);
    free(b->posed);
    free(b->triangles);
    b->data = b->index = NULL;
    b->posed = NULL;
    b->triangles = NULL;
}

/* Do its groups and points make the skeleton the pack was modelled on? */
static S32 SameSkeleton(const HdSkin *skin, const T_BODY_HEADER *body) {
    return (U32)body->NbGroupes == skin->groups &&
           HdSkin_Skeleton((const S16 *)((const U8 *)body + body->OffGroupes), (U32)body->NbGroupes,
                           (const S16 *)((const U8 *)body + body->OffPoints), (U32)body->NbPoints) == skin->skeleton;
}

static void LoadBody(HdBody *b, S32 num, const T_BODY_HEADER *body) {
    char name[32];
    const char *why = NULL;
    U32 size = 0, i;

    memset(b, 0, sizeof *b);
    b->num = num;
    snprintf(name, sizeof name, "body_%03d.hdp", (int)num);
    b->data = HdScene_ReadPack(name, &size, &why);
    if (b->data == NULL && why == NULL)
        return; /* no such file: most bodies */
    if (why == NULL && HdSkin_Parse(b->data, size, &b->skin, &why)) {
        /* Preflight precedes ObjectDisplay. Resolve the original only once
           for a valid model, never for a missing pack or a cache hit. */
        if (!body && TransFctBody)
            body = (const T_BODY_HEADER *)TransFctBody(num % HDBODY_VARIANT);
        if (!body || !SameSkeleton(&b->skin, body))
            why = "made for another body";
    }
    if (why == NULL) {
        b->index = (U8 *)calloc(b->skin.texW * b->skin.texH, 1);
        b->posed = (GpuBodyVertex *)calloc(b->skin.vertices, sizeof *b->posed);
        b->triangles = (U16 *)malloc(b->skin.indices * sizeof *b->triangles);
        if (b->index == NULL || b->posed == NULL || b->triangles == NULL)
            why = "does not fit in memory";
    }
    if (why != NULL) {
        Log_Warn("[hd] %s is unusable (%s): the 1997 body stays", name, why);
        FreeBody(b);
        return;
    }
    for (i = 0; i < b->skin.indices; i++)
        b->triangles[i] = (U16)(b->skin.index[i * 2] | b->skin.index[i * 2 + 1] << 8);
    for (i = 0; i < b->skin.vertices; i++) {
        const U8 *v = b->skin.vertex + i * HDSKIN_VERTEX;
        b->posed[i].u = HdPack_Float(v + 24);
        b->posed[i].v = HdPack_Float(v + 28);
    }
    for (i = 0; i < 3; i++)
        b->light[i] = HdPack_Float(b->data + 16 + 4 * i);
    b->texture.rgba = b->skin.rgba;
    b->texture.depth = NULL;
    b->texture.index = b->index;
    b->texture.texW = b->skin.texW;
    b->texture.texH = b->skin.texH;
    b->texture.version = b->texture.indexVersion = ++TextureVersion;
    Log_Info("[hd] body %d in %u triangles", (int)num, (unsigned)(b->skin.indices / 3));
}

/* The body's pack, read the first time it is asked for. */
static HdBody *FindBody(S32 num, const T_BODY_HEADER *body) {
    HdBody *b = NULL;
    S32 n;
    BodyUse++;
    for (n = 0; n < NbBody; n++) {
        if (ListBody[n].num == num) {
            ListBody[n].lastUse = BodyUse;
            return &ListBody[n];
        }
        if (b == NULL || ListBody[n].lastUse < b->lastUse)
            b = &ListBody[n];
    }
    if (NbBody < MAX_HD_BODY)
        b = &ListBody[NbBody++];
    else
        FreeBody(b);
    LoadBody(b, num, body);
    b->lastUse = BodyUse;
    return b;
}

/* The pack an object shows. Before he has the tunic, 1997's Twinsen blows into his bare
   hands, as only the bodies with the tunic hold the blow gun: a pack may add it. */
static HdBody *FindObjectBody(const T_OBJ_3D *obj, const T_BODY_HEADER *body) {
    const S32 num = (S32)obj->Body.Num;
    if (num == HDBODY_TWINSEN && (S32)obj->Anim.Num == HDBODY_BLOW_CLIP) {
        HdBody *b = FindBody(num + HDBODY_VARIANT, body);
        if (b->data)
            return b;
    }
    return FindBody(num, body);
}

static void IndexBody(HdBody *b) {
    if (HdScene_IndexColours(b->indexPalette, b->skin.rgba, b->index, b->skin.texW * b->skin.texH))
        b->texture.indexVersion = ++TextureVersion;
}

/* A flying actor's shadow can precede its body in the sort. Check the
   skeleton and all GL resources before giving up either kind of blob. */
S32 HdBody_PrepareLight(const T_OBJ_3D *obj) {
    const S32 outside = TypeProj == TYPE_3D && HdIsle_Active();
    if (!outside && (TypeProj != TYPE_ISO || !HdScene_Light(NULL)))
        return FALSE;
    HdBody *b = FindObjectBody(obj, TransFctBody ? NULL : (const T_BODY_HEADER *)obj->Body.Ptr);
    if (!b->data)
        return FALSE;
    if (outside)
        return TRUE;
    IndexBody(b);
    return GpuRenderer_PrepareBodyLight(&b->texture);
}

static S32 BodyLit, BodyCast;

void HdBody_SetLight(S32 lit, S32 cast) {
    BodyLit = lit;
    BodyCast = cast;
}

/* The groups as the engine has just posed them. */
static void PoseBones(const T_BODY_HEADER *body, const TYPE_MAT *groups, HdBone *bones) {
    const T_OBJ_GROUPE *g = (const T_OBJ_GROUPE *)((const U8 *)body + body->OffGroupes);
    const TYPE_VT16 *p = (const TYPE_VT16 *)((const U8 *)body + body->OffPoints);
    S32 n, i, o, first;

    for (n = 0; n < body->NbGroupes; n++) {
        HdBone *b = &bones[n];
        const float *m = &groups[n].F.M11;
        for (i = 0; i < 9; i++)
            b->m[i] = m[i];
        b->t[0] = groups[n].F.TX;
        b->t[1] = groups[n].F.TY;
        b->t[2] = groups[n].F.TZ;
        b->rest[0] = b->rest[1] = b->rest[2] = 0.0f;
        if (n == 0)
            continue;
        /* The pivot is a point of an earlier group, at rest that group's own
           place plus the point. */
        for (o = 0, first = 0; o < n - 1 && g[n].OrgPoint >= first + g[o].NbPts; o++)
            first += g[o].NbPts;
        b->rest[0] = bones[o].rest[0] + (float)p[g[n].OrgPoint].X;
        b->rest[1] = bones[o].rest[1] + (float)p[g[n].OrgPoint].Y;
        b->rest[2] = bones[o].rest[2] + (float)p[g[n].OrgPoint].Z;
    }
}

/* The perspective skeleton already includes the camera rotation. Undo it
   before projecting into the sun's view or lighting in island coordinates. */
static S32 IsleBody(HdBody *b, const T_OBJ_3D *obj, const T_BODY_HEADER *body, const TYPE_MAT *groups, S32 cast) {
    HdBone bones[HDSKIN_MAX_GROUPS];
    PoseBones(body, groups, bones);
    const float *m = &MatriceWorld.F.M11;
    for (U32 i = 0; i < b->skin.vertices; i++) {
        float p[3], n[3];
        GpuBodyVertex *v = b->posed + i;
        HdSkin_Pose(b->skin.vertex + i * HDSKIN_VERTEX, bones, p, n);
        for (S32 j = 0; j < 3; j++) {
            v->world[j] = m[j] * p[0] + m[j + 3] * p[1] + m[j + 6] * p[2];
            v->normal[j] = m[j] * n[0] + m[j + 3] * n[1] + m[j + 6] * n[2];
        }
        v->world[0] += obj->X;
        v->world[1] += obj->Y;
        v->world[2] += obj->Z;
    }
    return GpuRenderer_IsleBody(&b->texture, b->posed, b->skin.vertices, b->triangles, b->skin.indices, cast);
}

void HdBody_CastIsle(const T_OBJ_3D *obj) {
    if (!HdIsle_Active())
        return;
    T_BODY_HEADER *body = (T_BODY_HEADER *)(TransFctBody ? TransFctBody(obj->Body.Num) : obj->Body.Ptr);
    HdBody *b = FindObjectBody(obj, body);
    if (body && b->data && b->skin.groups == (U32)body->NbGroupes) {
        S32 x = X0, y = Y0, z = Z0;
        IsleBody(b, obj, body, Obj_Pose(obj, body), TRUE);
        X0 = x;
        Y0 = y;
        Z0 = z;
    }
}

/* IsoDepth_Point, unrounded: x + z from the body's origin, moved in front of the
   back of the cell it stands in. */
static float PointDepth(const float p[3]) {
    float push = 0.0f, d;
    d = (float)Obj_IsoDepth.BackX - p[0];
    if (d > push)
        push = d;
    d = (float)Obj_IsoDepth.BackZ - p[2];
    if (d > push)
        push = d;
    d = ((float)Obj_IsoDepth.BackY - p[1]) * 1.25f;
    if (d > push)
        push = d;
    return p[0] + p[2] + 2.0f * push;
}

S32 HdBody_Draw(const T_OBJ_3D *obj, const T_BODY_HEADER *body, const TYPE_MAT *groups) {
    HdBone bones[HDSKIN_MAX_GROUPS];
    HdBody *b;
    float xMin = 32767.0f, yMin = 32767.0f, xMax = -32767.0f, yMax = -32767.0f;
    const float scale = (float)IsoScale / (float)ISO_SCALE_ONE;
    const float ox = (float)(obj->X - CameraXr), oy = (float)(obj->Y - CameraYr), oz = (float)(obj->Z - CameraZr);
    const float lx = (float)CameraXLight / LIB_NORMAL_UNIT, ly = (float)CameraYLight / LIB_NORMAL_UNIT,
                lz = (float)CameraZLight / LIB_NORMAL_UNIT;
    U32 i;

    if (TypeProj == TYPE_3D && BodyLit && HdIsle_Active()) {
        b = FindObjectBody(obj, body);
        return b->data && (U32)body->NbGroupes == b->skin.groups && IsleBody(b, obj, body, groups, FALSE);
    }
    if (!Obj_IsoDepth.On || TypeProj != TYPE_ISO || !GpuRenderer_HasBodies())
        return FALSE;
    b = FindObjectBody(obj, body);
    if (b->data == NULL || (U32)body->NbGroupes != b->skin.groups)
        return FALSE;
    PoseBones(body, groups, bones);
    GpuBodyLight room;
    const HdPackLight *light = BodyLit ? HdScene_Light(&room) : NULL;
    if (light && !BodyCast)
        room.count = 0;

    for (i = 0; i < b->skin.vertices; i++) {
        GpuBodyVertex *v = &b->posed[i];
        float p[3], n[3], x, y, z, turn, length;
        HdSkin_Pose(b->skin.vertex + i * HDSKIN_VERTEX, bones, p, n);

        /* ProjectListIso, unrounded. */
        x = p[0] + ox;
        y = p[1] + oy;
        z = p[2] + oz;
        HdLight_Project(x, y, z, &v->x, &v->y);
        v->x = (float)XCentre + v->x * scale + HDBODY_SHIFT_X;
        v->y = (float)(YCentre + 1) + v->y * scale + HDBODY_SHIFT_Y;
        if (v->x < xMin)
            xMin = v->x;
        if (v->x > xMax)
            xMax = v->x;
        if (v->y < yMin)
            yMin = v->y;
        if (v->y > yMax)
            yMax = v->y;

        v->room = ((float)(Obj_IsoDepth.XZ + ISO_DEPTH_BIAS) + PointDepth(p)) / 65535.0f;
        v->own = 0.5f + (p[0] + p[2]) / HDBODY_REACH;

        length = (float)sqrt((double)(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]));
        turn = length > 0.0f ? (n[0] * lx + n[1] * ly + n[2] * lz) / length : 0.0f;
        v->light = HDBODY_AMBIENT + (turn > 0.0f ? turn * HDBODY_LAMP : 0.0f);
        if (light) {
            v->world[0] = p[0] + obj->X;
            v->world[1] = p[1] + obj->Y;
            v->world[2] = p[2] + obj->Z;
            for (int c = 0; c < 3; c++)
                v->normal[c] = length > 0 ? n[c] / length : (c == 1 ? 1.0f : 0.0f);
            HdLight_Sample(light, v->world, v->normal, v->ambient);
        }
    }

    /* What the 1997 spheres did as they were drawn: the box holds all of it. */
    if ((S32)floor((double)xMin) < ScreenXMin)
        ScreenXMin = (S32)floor((double)xMin);
    if ((S32)ceil((double)xMax) > ScreenXMax)
        ScreenXMax = (S32)ceil((double)xMax);
    if ((S32)floor((double)yMin) < ScreenYMin)
        ScreenYMin = (S32)floor((double)yMin);
    if ((S32)ceil((double)yMax) > ScreenYMax)
        ScreenYMax = (S32)ceil((double)yMax);

    IndexBody(b);
    return GpuRenderer_DrawBody(&b->texture, b->posed, b->skin.vertices, b->triangles, b->skin.indices, b->light,
                                light ? &room : NULL);
}

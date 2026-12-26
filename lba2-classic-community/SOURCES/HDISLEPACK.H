#ifndef HDISLEPACK_H
#define HDISLEPACK_H

#include "HDPACK.H"
#include <GPU/GPURENDERER.H>

/* LBHI v2. All offsets are bytes except the absolute U32 triangle indices.
   Keep the large arrays in the file allocation until the GL upload. */
struct HdIslePack {
    GpuIsle gpu;
    S32 cell[256], model[65536];
    GpuIsleRange range[65536];
    float height[256][65 * 65];
};

static inline S32 HdIsle_Number(float f) {
    return f >= -10000000.f && f <= 10000000.f;
}

static inline S32 HdIsle_Range(const GpuIsle *g, GpuIsleRange *r, const U8 *p, S32 ground, U32 *budget) {
    r->first = ReadLE_U32(p);
    r->count = ReadLE_U32(p + 4);
    if (r->first > g->indices || r->count > g->indices - r->first || r->count % 3 || r->count > *budget)
        return FALSE;
    /* Bound validation work even if many malicious ranges overlap. */
    *budget -= r->count;
    float lo[3] = {0}, hi[3] = {0};
    for (U32 i = 0; i < r->count; i++) {
        const U8 *v = g->vertex + 32 * ReadLE_U32(g->index + 4 * (r->first + i));
        if (!ground && v[28] >= g->layers)
            return FALSE;
        for (U32 j = 0; j < 3; j++) {
            float x = HdPack_Float(v + 4 * j);
            if (!i || lo[j] > x)
                lo[j] = x;
            if (!i || hi[j] < x)
                hi[j] = x;
        }
    }
    float d = 0;
    for (U32 j = 0; j < 3; j++) {
        r->centre[j] = (lo[j] + hi[j]) * .5f;
        d += (hi[j] - lo[j]) * (hi[j] - lo[j]);
    }
    r->radius = sqrtf(d) * .5f + 128.f;
    return TRUE;
}

static inline const char *HdIsle_Parse(const U8 *data, U32 bytes, HdIslePack *pack) {
    if (!data || bytes < 208 || bytes % 4 || memcmp(data, "LBHI", 4) ||
        ReadLE_U32(data + 4) != 2 || ReadLE_U32(data + 12) != bytes)
        return "invalid header";
    if (ReadLE_U32(data + 8) != HdPack_Sum(data + 12, bytes - 12))
        return "checksum mismatch";
    GpuIsle *g = &pack->gpu;
    float *e = g->env;
    for (U32 i = 0; i < 40; i++) {
        e[i] = HdPack_Float(data + 16 + 4 * i);
        if (!HdIsle_Number(e[i]) || (e[i] < 0 && i >= 3 && i != 35 && i != 36))
            return "invalid environment";
    }
    if (e[0]*e[0] + e[1]*e[1] + e[2]*e[2] < .000001f || e[16] <= e[15] || e[26] > 1 ||
        e[33] <= 0 || e[35]*e[35] + e[36]*e[36] > 1.000001f || e[37] > 1 || e[39] <= 0)
        return "invalid lighting or weather";
    g->size = ReadLE_U32(data + 176);
    g->layers = ReadLE_U32(data + 180);
    g->splat = ReadLE_U32(data + 184);
    g->aux = ReadLE_U32(data + 188);
    g->vertices = ReadLE_U32(data + 192);
    g->indices = ReadLE_U32(data + 196);
    U32 models = ReadLE_U32(data + 200);
    g->cubes = ReadLE_U32(data + 204);
    if (!g->size || g->size > 4096 || !g->layers || g->layers > 256 || !g->splat || g->splat > 4096 ||
        !g->aux || g->aux > 4096 || !g->vertices || g->vertices > 16000000 || !g->indices ||
        g->indices > 48000000 || g->indices % 3 || models > 65536 || !g->cubes || g->cubes > 256)
        return "invalid counts";
    U64 page = (U64)g->size * g->size * g->layers * 4;
    U32 splat = g->splat * g->splat * 4, aux = g->aux * g->aux * 4;
    if (208 + 2 * page + 4 * g->layers + 32 * g->vertices + 4 * g->indices + 16 * models +
        (U64)g->cubes * (60 + 2 * splat + aux) > bytes)
        return "truncated arrays";
    g->albedo = data + 208;
    g->material = g->albedo + page;
    const U8 *p = g->material + page;
    for (U32 i = 0; i < g->layers; i++, p += 4) {
        g->repeat[i] = HdPack_Float(p);
        if (!HdIsle_Number(g->repeat[i]) || g->repeat[i] < 0)
            return "invalid repeat";
    }
    g->vertex = p;
    for (U32 i = 0; i < g->vertices; i++, p += 32) {
        if (p[15] || p[31] || p[29] > 15 || !(p[12] | p[13] | p[14]) ||
            !HdIsle_Number(HdPack_Float(p)) || !HdIsle_Number(HdPack_Float(p + 4)) ||
            !HdIsle_Number(HdPack_Float(p + 8)) || !HdIsle_Number(HdPack_Float(p + 16)) ||
            !HdIsle_Number(HdPack_Float(p + 20)))
            return "invalid vertex";
    }
    g->index = p;
    for (U32 i = 0; i < g->indices; i++, p += 4)
        if (ReadLE_U32(p) >= g->vertices)
            return "invalid index";
    U32 budget = 96000000;
    memset(pack->model, -1, sizeof pack->model);
    memset(pack->cell, -1, sizeof pack->cell);
    for (U32 i = 0; i < models; i++, p += 16) {
        U32 body = ReadLE_U32(p);
        if (body >= 65536 || pack->model[body] >= 0 || ReadLE_U32(p + 12) ||
            !HdIsle_Range(g, &pack->range[i], p + 4, FALSE, &budget) || !pack->range[i].count)
            return "invalid scenery";
        pack->model[body] = i;
    }
    for (U32 i = 0; i < g->cubes; i++) {
        GpuIsleCube *c = &g->cube[i];
        if (data + bytes - p < 60)
            return "missing cube";
        c->x = ReadLE_U32(p);
        c->z = ReadLE_U32(p + 4);
        if (c->x >= 16 || c->z >= 16 || pack->cell[c->z * 16 + c->x] >= 0 ||
            !HdIsle_Range(g, &c->ground, p + 8, TRUE, &budget) ||
            !HdIsle_Range(g, &c->plants, p + 16, FALSE, &budget))
            return "invalid cube";
        pack->cell[c->z * 16 + c->x] = i;
        /* Only the 65 by 65 lattice needs the engine's exact two rounds.
           Extra tessellation stays continuous on the GPU. */
        float *height = pack->height[i];
        for (U32 j = 0; j < 65 * 65; j++)
            height[j] = -1.e20f;
        for (U32 j = 0; j < c->ground.count; j++) {
            const U8 *v = g->vertex + 32 * ReadLE_U32(g->index + 4 * (c->ground.first + j));
            float x = HdPack_Float(v) / 512.f, z = HdPack_Float(v + 8) / 512.f;
            if (x >= 0 && x <= 64 && z >= 0 && z <= 64 && x == (S32)x && z == (S32)z)
                height[(S32)z * 65 + (S32)x] = HdPack_Float(v + 4);
        }
        S32 any = FALSE;
        for (U32 j = 0; j < 8; j++) {
            U32 k = c->layer[j] = ReadLE_U32(p + 24 + j * 4);
            if (k == 0xffffffffu)
                continue;
            if (k >= g->layers || g->repeat[k] < .0001f)
                return "invalid ground layer";
            any = TRUE;
        }
        if (!any && c->ground.count)
            return "missing ground layers";
        c->lights = ReadLE_U32(p + 56);
        p += 60;
        if (c->lights > 64 || data + bytes - p < 32 * c->lights + 2 * splat + aux)
            return "invalid cube length";
        for (U32 j = 0; j < c->lights; j++) {
            for (U32 k = 0; k < 8; k++, p += 4) {
                float f = c->light[j][k] = HdPack_Float(p);
                if (!HdIsle_Number(f) || (k >= 3 && f < 0) || (k == 3 && !f) || (k == 7 && f))
                    return "invalid light";
            }
        }
        c->maps[0] = p;
        c->maps[1] = p + splat;
        c->maps[2] = p + 2 * splat;
        p += 2 * splat + aux;
        for (U32 j = 3; j < aux; j += 4)
            if (c->maps[2][j])
                return "invalid auxiliary map";
    }
    /* The sky's panorama and the looped waves of the sea. */
    if (data + bytes - p < 20)
        return "missing sky";
    g->skyWidth = ReadLE_U32(p);
    g->skyHeight = ReadLE_U32(p + 4);
    g->waveSize = ReadLE_U32(p + 8);
    g->waveFrames = ReadLE_U32(p + 12);
    g->bed = ReadLE_U32(p + 16);
    p += 20;
    if (!g->skyWidth || g->skyWidth > 16384 || !g->skyHeight || g->skyHeight > 4096 || !g->waveSize ||
        g->waveSize > 1024 || !g->waveFrames || g->waveFrames > 128 || g->bed >= g->layers || g->repeat[g->bed] < .0001f)
        return "invalid sky or waves";
    U64 sky = (U64)g->skyWidth * g->skyHeight * 4, waves = (U64)g->waveSize * g->waveSize * g->waveFrames * 4;
    if ((U64)(data + bytes - p) != sky + waves)
        return "invalid length of sky or waves";
    g->sky = p;
    g->waves = p + sky;
    return NULL;
}

#endif

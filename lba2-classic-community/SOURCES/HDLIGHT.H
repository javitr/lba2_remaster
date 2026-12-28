#ifndef HDLIGHT_H
#define HDLIGHT_H

#include "HDPACK.H"

/* ProjectListIso relative to the projected grid corner, in engine pixels. */
static inline void HdLight_Project(float x, float y, float z, float *u, float *v) {
    *u = (x - z) * 3.0f / 64.0f;
    *v = ((x + z) * 6.0f - y * 15.0f) / 256.0f;
}

/* Affine in u, v and x + z. The room shader interpolates the first two
   terms across a tile and adds the third from the depth texture. */
static inline void HdLight_Recover(float u, float v, float xz, float p[3]) {
    p[0] = xz * 0.5f + u * (32.0f / 3.0f);
    p[1] = (xz * 6.0f - v * 256.0f) / 15.0f;
    p[2] = xz * 0.5f - u * (32.0f / 3.0f);
}

/* World-unit margin for a flagstone on a cell face and sampled bake depth. */
#define HD_REVEAL_MARGIN 12.0f

static inline void HdLight_RevealBounds(const S32 cell[3], const S32 size[3], float lo[3], float hi[3]) {
    for (S32 i = 0; i < 3; i++) {
        const S32 first = i == 2 && cell[i] <= 0 ? 0 : cell[i] - 1;
        lo[i] = (float)(first * size[i]) - HD_REVEAL_MARGIN;
        hi[i] = (float)((cell[i] + 2) * size[i]) + HD_REVEAL_MARGIN;
    }
}

/* The squared normal weights are constant over the eight neighbours.
   Read only the three faces that contribute. Edges repeat the last centre. */
static inline void HdLight_Sample(const HdPackLight *l, const float p[3], const float n[3], float rgbv[4]) {
    U32 at[3][2], face[3], stride = 20;
    float w[3][2], weight[3];
    for (int i = 0; i < 3; i++) {
        float t = p[i] / (i == 1 ? 256.0f : 512.0f) - 0.5f;
        const U32 last = l->size[i] - 1;
        t = t < 0 ? 0 : t > last ? (float)last : t;
        const U32 j = (U32)t;
        at[i][0] = j * stride;
        at[i][1] = (j < last ? j + 1 : last) * stride;
        stride *= l->size[i];
        w[i][1] = t - j;
        w[i][0] = 1.0f - w[i][1];
        face[i] = i * 6 + (n[i] < 0 ? 3 : 0);
        weight[i] = n[i] * n[i];
    }
    memset(rgbv, 0, 4 * sizeof(float));
    for (int k = 0; k < 8; k++) {
        const int x = k & 1, y = (k >> 1) & 1, z = k >> 2;
        const float f = w[0][x] * w[1][y] * w[2][z] / 255.0f;
        const U8 *b = l->cells + at[0][x] + at[1][y] + at[2][z];
        for (int c = 0; c < 3; c++)
            rgbv[c] += f * (weight[0] * b[face[0] + c] + weight[1] * b[face[1] + c] + weight[2] * b[face[2] + c]);
        rgbv[3] += f * b[18];
    }
    for (int c = 0; c < 3; c++)
        rgbv[c] *= l->scale;
}

#endif /* HDLIGHT_H */

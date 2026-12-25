#ifndef HDSKIN_H
#define HDSKIN_H

#include "HDPACK.H"

/* The HD pack of one body (HDBODY.H): the file's layout, its check, and how a
 * vertex follows the bones, over plain numbers for the host test
 * (tests/hd_skin). Little-endian, and a whole number of words.
 *
 *   char[4] "LBHB"   U32 version   U32 checksum of every word after this one
 *   U32 skeleton     HdSkin_Skeleton of the 1997 body it was modelled on
 *   float[3]         the red, green and blue sums of the palette its colours
 *                    were made for
 *   U32 groups, vertices, indices, texW, texH
 *   vertices x HDSKIN_VERTEX bytes:
 *     float[3] place, float[3] normal   the body's own axes and world units,
 *                                       with every group at rest
 *     float[2] texture coordinates, 0 to 1 from the top left
 *     U8[4] groups, U8[4] weights       the weights add up to 255
 *   indices x U16    triangles, counterclockwise from outside; an odd number of
 *                    them is followed by one U16 of padding
 *   texW x texH x 4 bytes RGBA
 */
#define HDSKIN_VERSION 1
#define HDSKIN_HEADER 48
#define HDSKIN_VERTEX 40
#define HDSKIN_BONES 4
#define HDSKIN_MAX_GROUPS 30
#define HDSKIN_MAX_VERTICES 65535
#define HDSKIN_MAX_INDICES 300000
#define HDSKIN_MAX_SIZE 4096
#define HDSKIN_MAX_PLACE 16384.0f

typedef struct HdSkin {
    U32 skeleton;
    U32 groups;
    U32 vertices;
    U32 indices;
    U32 texW, texH;
    const U8 *vertex;
    const U8 *index;
    const U8 *rgba;
} HdSkin;

/* A group as it stands in a frame: the rows of its rotation, then its place, and
   the place of its pivot at rest. */
typedef struct HdBone {
    float m[9];
    float t[3];
    float rest[3];
} HdBone;

/* FNV-1a over a body's groups and points, four S16 each: what its bones hang from. */
static inline U32 HdSkin_Sum16(U32 h, const S16 *v, U32 count) {
    U32 i;
    for (i = 0; i < count; i++)
        h = (h ^ (U32)(U16)v[i]) * 16777619u;
    return h;
}

static inline U32 HdSkin_Skeleton(const S16 *groups, U32 nbGroups, const S16 *points, U32 nbPoints) {
    return HdSkin_Sum16(HdSkin_Sum16(2166136261u, groups, nbGroups * 4), points, nbPoints * 4);
}

/* TRUE when the file is whole, or FALSE with *why saying what is wrong with it. */
static inline S32 HdSkin_Parse(const U8 *data, U32 size, HdSkin *out, const char **why) {
    U32 i, k, at;
    *why = NULL;
    if (size < HDSKIN_HEADER || memcmp(data, "LBHB", 4) != 0) {
        *why = "not an HD body";
        return FALSE;
    }
    if (ReadLE_U32(data + 4) != HDSKIN_VERSION) {
        *why = "made for another version";
        return FALSE;
    }
    if (size % 4 != 0 || ReadLE_U32(data + 8) != HdPack_Sum(data + 12, size - 12)) {
        *why = "damaged";
        return FALSE;
    }
    out->skeleton = ReadLE_U32(data + 12);
    out->groups = ReadLE_U32(data + 28);
    out->vertices = ReadLE_U32(data + 32);
    out->indices = ReadLE_U32(data + 36);
    out->texW = ReadLE_U32(data + 40);
    out->texH = ReadLE_U32(data + 44);
    if (out->groups == 0 || out->groups > HDSKIN_MAX_GROUPS || out->vertices == 0 ||
        out->vertices > HDSKIN_MAX_VERTICES || out->indices == 0 || out->indices > HDSKIN_MAX_INDICES ||
        out->indices % 3 != 0 || out->texW == 0 || out->texW > HDSKIN_MAX_SIZE || out->texH == 0 ||
        out->texH > HDSKIN_MAX_SIZE) {
        *why = "a size is out of range";
        return FALSE;
    }
    at = HDSKIN_HEADER;
    out->vertex = data + at;
    at += out->vertices * HDSKIN_VERTEX;
    out->index = data + at;
    at += (out->indices + 1) / 2 * 4;
    out->rgba = data + at;
    at += out->texW * out->texH * 4;
    if (at != size) {
        *why = "not as long as its parts";
        return FALSE;
    }
    for (i = 0; i < out->vertices; i++) {
        const U8 *v = out->vertex + i * HDSKIN_VERTEX;
        U32 weight = 0;
        for (k = 0; k < 8; k++) {
            const float f = HdPack_Float(v + k * 4);
            if (!(f >= -HDSKIN_MAX_PLACE && f <= HDSKIN_MAX_PLACE)) { /* nor NaN */
                *why = "a vertex is out of range";
                return FALSE;
            }
        }
        for (k = 0; k < HDSKIN_BONES; k++) {
            weight += v[36 + k];
            if (v[32 + k] >= out->groups) {
                *why = "a vertex hangs from a group it does not have";
                return FALSE;
            }
        }
        if (weight != 255) {
            *why = "a vertex's weights do not add up";
            return FALSE;
        }
    }
    for (i = 0; i < out->indices; i++) {
        if ((U32)(out->index[i * 2] | out->index[i * 2 + 1] << 8) >= out->vertices) {
            *why = "a triangle has a vertex it does not have";
            return FALSE;
        }
    }
    return TRUE;
}

/* A vertex of the pack in the frame the bones stand in: its place and its normal,
   whose length is no longer one where groups blend. */
static inline void HdSkin_Pose(const U8 *vertex, const HdBone *bones, float place[3], float normal[3]) {
    float p[3], n[3];
    S32 i, k;
    for (i = 0; i < 3; i++) {
        p[i] = HdPack_Float(vertex + i * 4);
        n[i] = HdPack_Float(vertex + 12 + i * 4);
        place[i] = normal[i] = 0.0f;
    }
    for (k = 0; k < HDSKIN_BONES; k++) {
        const HdBone *b = &bones[vertex[32 + k]];
        const float w = (float)vertex[36 + k] / 255.0f;
        const float x = p[0] - b->rest[0], y = p[1] - b->rest[1], z = p[2] - b->rest[2];
        if (vertex[36 + k] == 0)
            continue;
        for (i = 0; i < 3; i++) {
            const float *m = b->m + i * 3;
            place[i] += w * (m[0] * x + m[1] * y + m[2] * z + b->t[i]);
            normal[i] += w * (m[0] * n[0] + m[1] * n[1] + m[2] * n[2]);
        }
    }
}

#endif /* HDSKIN_H */

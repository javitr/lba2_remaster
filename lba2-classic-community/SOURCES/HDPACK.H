#ifndef HDPACK_H
#define HDPACK_H

#include <SYSTEM/ADELINE_TYPES.H>
#include <SYSTEM/LE.H>

#include <math.h>
#include <stdio.h>
#include <string.h>

/* The HD pack of one room (HDSCENE.H): the file's layout, and its check over
 * plain bytes for the host test (tests/hd_pack). Everything is little-endian,
 * and the file is a whole number of words.
 *
 *   char[4] "LBHD"   U32 version   U32 checksum of every word after this one
 *   U32 grid         HdPack_Grid of the room it was modelled on
 *   float[3]         the red, green and blue sums of the palette the pictures
 *                    were lit for
 *   U32 pictures     then each:
 *     S32 left, top  its place in engine pixels from the grid's corner, the
 *                    lowest x, y and z of the room
 *     U32 width, height       in engine pixels
 *     U32 texW, texH          in texels
 *     texW x texH x 4 bytes   RGBA
 *     texW x texH x U16       x + z of what each texel shows, in world units;
 *                             0, nothing there
 *
 * Version 3 adds U32 lit after all pictures. If 1, each picture's alpha is
 * 255 minus the key's share of displayed brightness. Then float[3] to key,
 * float[3] linear key RGB, float scale, U32 nx, ny, nz, then 20 bytes per
 * cell, x fastest, then y, then z (HdPackLight below).
 *
 * A sprite's (HDSPRITE.H) is the same with one picture: grid is 0, left and top
 * count from the point its actor stands at, and x + z does too, plus
 * HDPACK_SPRITE_DEPTH.
 */
#define HDPACK_SPRITE_DEPTH 16384
#define HDPACK_VERSION 3
#define HDPACK_HEADER 32
#define HDPACK_PICTURE 24
#define HDPACK_MAX_PICTURES 32
#define HDPACK_MAX_SIZE 4096

static inline void HdPack_RoomName(char *name, size_t size, S32 cube, const U32 *variant) {
    if (variant)
        snprintf(name, size, "room_%03d_%08lx.hdp", (int)cube, (unsigned long)*variant);
    else
        snprintf(name, size, "room_%03d.hdp", (int)cube);
}

static inline void HdPack_PathsName(char *name, size_t size, S32 cube) {
    snprintf(name, size, "room_%03d_paths.hdp", (int)cube);
}

typedef struct HdPackPicture {
    S32 left, top;
    U32 width, height;
    U32 texW, texH;
    const U8 *rgba;
    const U8 *depth;
} HdPackPicture;

typedef struct HdPackLight {
    float direction[3], key[3], scale;
    U32 size[3];
    const U8 *cells; /* +X -X +Y -Y +Z -Z RGB, key visibility, zero */
} HdPackLight;

static inline float HdPack_Float(const U8 *p) {
    const U32 bits = ReadLE_U32(p);
    float f;
    memcpy(&f, &bits, sizeof f);
    return f;
}

/* FNV-1a, a word at a time: a room is tens of megabytes. Bytes past the last
   whole word are left out. */
static inline U32 HdPack_Sum(const U8 *p, U32 size) {
    U32 h = 2166136261u, i;
    for (i = 0; i + 4 <= size; i += 4)
        h = (h ^ ReadLE_U32(p + i)) * 16777619u;
    return h;
}

static inline const char *HdPack_ReadLight(const U8 *p, U32 bytes, HdPackLight *light) {
    HdPackLight l;
    U32 i, count = 1;
    double length = 0;
    if (bytes < 4 || ReadLE_U32(p) > 1)
        return "missing or invalid light flag";
    if (!ReadLE_U32(p))
        return bytes == 4 ? NULL : "data after unlit pictures";
    if (bytes < 44)
        return "cut short before light cells";
    for (i = 4; i <= 28; i += 4)
        if ((ReadLE_U32(p + i) & 0x7f800000u) == 0x7f800000u)
            return "non-finite light";
    for (i = 0; i < 3; i++) {
        l.direction[i] = HdPack_Float(p + 4 + 4 * i);
        length += (double)l.direction[i] * l.direction[i];
        l.key[i] = HdPack_Float(p + 16 + 4 * i);
        l.size[i] = ReadLE_U32(p + 32 + 4 * i);
        if (l.key[i] < 0 || !l.size[i] || l.size[i] > (i == 1 ? 25u : 64u))
            return "light colour or grid out of range";
        count *= l.size[i];
    }
    l.scale = HdPack_Float(p + 28);
    if (l.direction[1] <= 0 || l.scale <= 0 || bytes - 44 != count * 20)
        return "invalid light direction, scale or cell count";
    length = sqrt(length);
    for (i = 0; i < 3; i++)
        l.direction[i] = (float)(l.direction[i] / length);
    l.cells = p + 44;
    for (i = 0; i < count; i++)
        if (l.cells[i * 20 + 19])
            return "invalid light cell padding";
    if (light)
        *light = l;
    return NULL;
}

/* How many pictures the file holds, written to out (room for
   HDPACK_MAX_PICTURES), or -1 with *why saying what is wrong with it. */
static inline S32 HdPack_Parse(const U8 *data, U32 size, HdPackPicture *out, const char **why,
                               HdPackLight *light = NULL) {
    U32 at = HDPACK_HEADER, count, i;
    *why = NULL;
    if (light)
        memset(light, 0, sizeof *light);
    if (size < HDPACK_HEADER || memcmp(data, "LBHD", 4) != 0) {
        *why = "not an HD pack";
        return -1;
    }
    const U32 version = ReadLE_U32(data + 4);
    if (version != 2 && version != HDPACK_VERSION) {
        *why = "made for another version";
        return -1;
    }
    if (size % 4 != 0 || ReadLE_U32(data + 8) != HdPack_Sum(data + 12, size - 12)) {
        *why = "damaged";
        return -1;
    }
    count = ReadLE_U32(data + 28);
    if (count == 0 || count > HDPACK_MAX_PICTURES)
        *why = "its number of pictures is out of range";
    for (i = 0; *why == NULL && i < count; i++) {
        HdPackPicture *p = &out[i];
        U32 texels;
        if (size - at < HDPACK_PICTURE) {
            *why = "cut short";
            break;
        }
        p->left = (S32)ReadLE_U32(data + at);
        p->top = (S32)ReadLE_U32(data + at + 4);
        p->width = ReadLE_U32(data + at + 8);
        p->height = ReadLE_U32(data + at + 12);
        p->texW = ReadLE_U32(data + at + 16);
        p->texH = ReadLE_U32(data + at + 20);
        at += HDPACK_PICTURE;
        if (p->left < -HDPACK_MAX_SIZE || p->left > HDPACK_MAX_SIZE || p->top < -HDPACK_MAX_SIZE ||
            p->top > HDPACK_MAX_SIZE || p->width == 0 || p->height == 0 || p->width > HDPACK_MAX_SIZE ||
            p->height > HDPACK_MAX_SIZE || p->texW == 0 || p->texH == 0 || p->texW > HDPACK_MAX_SIZE ||
            p->texH > HDPACK_MAX_SIZE || p->texW * p->texH % 2 != 0) {
            *why = "a picture is out of range";
            break;
        }
        texels = p->texW * p->texH;
        if (size - at < texels * 6) {
            *why = "cut short";
            break;
        }
        p->rgba = data + at;
        p->depth = data + at + texels * 4;
        at += texels * 6;
    }
    if (*why == NULL && version == 3) {
        for (i = 16; i < 28; i += 4)
            if ((ReadLE_U32(data + i) & 0x7f800000u) == 0x7f800000u)
                *why = "non-finite palette";
        if (!*why)
            *why = HdPack_ReadLight(data + at, size - at, light);
    } else if (*why == NULL && at != size)
        *why = "longer than its pictures";
    return *why != NULL ? -1 : (S32)count;
}

#endif /* HDPACK_H */

#ifndef LIB_GPUMODAL
#define LIB_GPUMODAL

#include <SYSTEM/ADELINE_TYPES.H>

/* A shaded background can be copied to Screen or BufSpeak and restored
   later, including under another panel. Keep both the backdrop shade and
   the panel shade, identified by the bytes the UI actually copies. */
typedef struct GpuModalPixel {
    U8 log;
    U8 index[2], alpha[2];
} GpuModalPixel;

static inline void GpuModal_FlattenRow(U8 *log, const U8 *flat, S32 x0, S32 x1, S32 begin) {
    for (S32 x = x0; x <= x1; x++) {
        if (begin) {
            if (log[x] == flat[x])
                log[x] = 0;
        } else if (log[x] == 0) {
            log[x] = flat[x];
        }
    }
}

static inline U32 GpuModal_Overlay(const GpuModalPixel *p, U8 scene, U8 ink, U32 colour) {
    if (!scene || !ink)
        return colour; /* bars and deliberate black */
    if (ink == scene)
        return 0;
    for (int n = 0; n < 2; n++)
        if (ink == p->index[n])
            return (U32)p->alpha[n] << 24;
    return colour;
}

static inline U8 GpuModal_Shade(GpuModalPixel *p, U8 scene, U8 ink, U8 shaded, U8 alpha) {
    const U32 under = GpuModal_Overlay(p, scene, ink, 0xFF000000u) >> 24;
    if (under == 255)
        return shaded;
    /* A CLUT row can send a dark colour to itself or to zero. Keep the
       result distinct from the original and the UI's opaque black. */
    const U8 opacity = (U8)(under + ((255 - under) * alpha + 127) / 255);
    for (int n = 0; n < 2; n++)
        if (p->index[n] && p->alpha[n] == opacity)
            return p->index[n];
    const int slot = p->index[0] ? 1 : 0;
    while (!shaded || shaded == scene || (slot && shaded == p->index[0]))
        shaded++;
    p->index[slot] = shaded;
    p->alpha[slot] = opacity;
    return shaded;
}

#endif

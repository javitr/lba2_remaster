#ifndef LIB_GPUFADE
#define LIB_GPUFADE

#include <SYSTEM/ADELINE_TYPES.H>

/* A palette ramp presents the same target many times. Fit a single
   translucent colour to the change in the three channel means. The
   largest fractional change sets the opacity needed to reach all three
   means, including the endpoints of fades to black and white. A menu's own
   palette moves each entry its own way: a colour that leaves the entries
   further from it than they were is no fade, and nothing is drawn. */
static inline U32 GpuFade_FromPalette(const U32 *base, const U8 *palette) {
    S32 src[3] = {0, 0, 0}, dst[3] = {0, 0, 0};
    S32 alpha = 0;
    bool solid = true;
    for (int i = 0; i < 256; i++) {
        for (int c = 0; c < 3; c++) {
            src[c] += (base[i] >> (16 - 8 * c)) & 255;
            dst[c] += palette[i * 3 + c];
            if (palette[i * 3 + c] != palette[c])
                solid = false;
        }
    }
    if (solid)
        return 0xFF000000u | ((U32)palette[0] << 16) | ((U32)palette[1] << 8) | palette[2];
    for (int c = 0; c < 3; c++) {
        const S32 diff = dst[c] - src[c];
        const S32 range = diff > 0 ? 255 * 256 - src[c] : src[c];
        if (range) {
            const S32 a = ((diff > 0 ? diff : -diff) * 255 + range / 2) / range;
            if (a > alpha)
                alpha = a;
        }
    }
    if (!alpha)
        return 0;
    U32 colour = alpha;
    for (int c = 0; c < 3; c++) {
        const S32 v = (src[c] + (dst[c] - src[c]) * 255 / alpha + 128) / 256;
        colour = (colour << 8) | (U8)(v < 0 ? 0 : v > 255 ? 255 : v);
    }
    S32 before = 0, after = 0;
    for (int i = 0; i < 256; i++) {
        for (int shift = 16, c = 0; c < 3; shift -= 8, c++) {
            const S32 from = (base[i] >> shift) & 255, to = palette[i * 3 + c];
            const S32 veiled = from + (((S32)((colour >> shift) & 255) - from) * alpha) / 255;
            before += to > from ? to - from : from - to;
            after += to > veiled ? to - veiled : veiled - to;
        }
    }
    return after < before ? colour : 0;
}

static inline S32 GpuFade_Luma(U32 rgb) {
    return (3 * ((rgb >> 16) & 255) + 6 * ((rgb >> 8) & 255) + (rgb & 255) + 5) / 10;
}

/* A flash can clip the highlights while leaving black alone. Fit the
   luminance pairs in eight-level bands, pooling adjacent bands that run
   backwards. Interpolate through their centres, anchored at black. Keep
   ordinary ramps (including their rounding) and unrelated palettes on
   the original path. TRUE selects the curve instead of the overlay. */
static inline bool GpuFade_Fit(const U32 *base, const U8 *palette, U32 *fade, U8 *curve) {
    *fade = GpuFade_FromPalette(base, palette);
    if (!*fade || (*fade >> 24) == 255)
        return false;

    struct Band {
        S32 x, y, n;
    } bands[32] = {};
    S32 src[256], dst[256], error = 0, change = 0;
    const S32 alpha = *fade >> 24, tint = GpuFade_Luma(*fade);
    for (int i = 0; i < 256; i++) {
        src[i] = GpuFade_Luma(base[i]);
        const U8 *p = palette + 3 * i;
        dst[i] = (3 * p[0] + 6 * p[1] + p[2] + 5) / 10;
        const S32 d = dst[i] - src[i];
        const S32 e = d - (tint - src[i]) * alpha / 255;
        change += d < 0 ? -d : d;
        error += e < 0 ? -e : e;
        if (src[i]) {
            Band &b = bands[src[i] / 8];
            b.x += src[i];
            b.y += dst[i];
            b.n++;
        }
    }
    if (error <= 2 * 256)
        return false;

    S32 count = 0;
    for (int i = 0; i < 32; i++) {
        if (!bands[i].n)
            continue;
        Band b = bands[i];
        while (count && bands[count - 1].y * b.n > b.y * bands[count - 1].n) {
            const Band &prev = bands[--count];
            b.x += prev.x;
            b.y += prev.y;
            b.n += prev.n;
        }
        bands[count++] = b;
    }
    if (count < 2)
        return false;
    S32 x = 0, y = 0;
    curve[0] = 0;
    for (int i = 0; i < count; i++) {
        const Band &b = bands[i];
        const S32 end = (b.x + b.n / 2) / b.n, value = (b.y + b.n / 2) / b.n;
        for (S32 j = x + 1; j <= end; j++)
            curve[j] = (U8)(y + ((value - y) * (j - x) + (end - x) / 2) / (end - x));
        x = end;
        y = value;
    }
    for (S32 j = x + 1; j < 256; j++)
        curve[j] = (U8)y;

    S32 residual = 0;
    for (int i = 0; i < 256; i++) {
        const S32 e = dst[i] - curve[src[i]];
        residual += e < 0 ? -e : e;
    }
    if (residual * 4 >= error * 3 || residual * 2 >= change)
        return false;
    *fade = 0;
    return true;
}

/* Fade over a translucent black shade, in straight alpha. The UI has
   already taken its colour from the ramped palette. */
static inline U32 GpuFade_OverShade(U32 shade, U32 fade) {
    if (!shade || !fade || (shade >> 24) == 255)
        return shade ? shade : fade;
    const U32 f = fade >> 24;
    const U32 a = f + ((shade >> 24) * (255 - f) + 127) / 255;
    U32 colour = a;
    for (int shift = 16; shift >= 0; shift -= 8)
        colour = (colour << 8) | (((fade >> shift) & 255) * f + a / 2) / a;
    return colour;
}

#endif

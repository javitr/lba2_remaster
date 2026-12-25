#ifndef LIB386_ISODEPTH_H
#define LIB386_ISODEPTH_H

#include <SYSTEM/ADELINE_TYPES.H>

/* Depth for the interior view, per pixel (HdScene).
 *
 * The iso view looks along one fixed direction: going one brick towards the
 * viewer adds a brick to x, a brick to z and 1.6 layers to y. So x + z, in world
 * units, orders any two points that share a pixel, and a room of 64 x 64 bricks
 * of 512 units fits the 16 bits a depth target has.
 *
 * What draws in a room is flat on the screen: a brick is a picture, and so is a
 * sprite. Its depth is a surface instead of one number per picture, or a floor
 * tile nearer the viewer would hide the feet standing behind it:
 *
 *   ISO_SURFACE_FRONT  the three faces a box turns to the viewer. A solid brick.
 *   ISO_SURFACE_BACK   the three faces it turns away. A sloped brick, which an
 *                      actor stands inside.
 *   ISO_SURFACE_SPRITE a moving picture, from the back corner of its cell: the
 *                      cell's back faces, so it is in front of whatever stands
 *                      behind the cell or under it, and to either side of the
 *                      cell the planes of its front faces and its floor: the
 *                      bricks of the next cells cover it.
 *
 * Each is planes that are linear on the screen.
 * Plain arithmetic, host tested (tests/iso_depth). */

#define ISO_SURFACE_FRONT 0
#define ISO_SURFACE_BACK 1
#define ISO_SURFACE_SPRITE 2

/* World units each is drawn nearer than it stands. A picture is in front of the
   floor and walls it touches, but behind a slope in its cell or the next. An
   actor is in front of the slope it stands on too, and its feet are at the
   floor's own depth, where pixel rounding would let the floor through. */
#define ISO_DEPTH_SPRITE 32
#define ISO_DEPTH_SLOPE 48
#define ISO_DEPTH_BIAS 80

/* x + z to the depth a vertex carries (GpuVertex.ZO: smaller is nearer). */
static inline U16 IsoDepth_ZO(S32 xz) {
    const S32 zo = 65535 - xz;
    return (U16)(zo < 0 ? 0 : zo > 65535 ? 65535
                                         : zo);
}

/* A front or back surface's x + z at a pixel (a picture's, inside its cell). (dx, dy) is the pixel from the corner's place
   on the screen, xz the corner's x + z. On a plane of constant x or z a pixel
   across is 64/3 units; on a level plane a pixel down is 256/6. */
static inline S32 IsoDepth_Surface(S32 kind, S32 dx, S32 dy, S32 xz) {
    const S32 side = (dx < 0 ? -dx : dx) * 64 / 3;
    const S32 level = dy * 128 / 3;
    if (kind == ISO_SURFACE_FRONT)
        return xz + (level < -side ? level : -side);
    return xz + (level > side ? level : side);
}

/* A point of an actor, moved towards the viewer until it is in front of the back
   of its cell: a hand through the wall behind it stays drawn, as in 1997, where
   only bricks in front of the cell covered an actor. (px, py, pz) is the point
   and (bx, by, bz) the cell's back corner, both from the actor's origin. Returns
   the point's x + z, also from that origin. */
static inline S32 IsoDepth_Point(S32 px, S32 py, S32 pz, S32 bx, S32 by, S32 bz) {
    S32 push = 0;
    if (bx - px > push)
        push = bx - px;
    if (bz - pz > push)
        push = bz - pz;
    if ((by - py) * 5 / 4 > push)
        push = (by - py) * 5 / 4;
    return px + pz + 2 * push;
}

/* A rectangle of pixels cut along the surface's edges, so each piece is on one
   plane and its corners' depths interpolate exactly: convex pieces, each half of
   the surface on its own and a picture's cell apart from its sides; x and y from the
   surface's corner on the screen, xz its x + z from there. Each is
   cut down the middle first, so a slanted cut starts at the corner itself; where
   it leaves the rectangle it rounds to a whole pixel, the same in both pieces
   that share it. */
typedef struct IsoPiece {
    S32 n;
    S32 x[8];
    S32 y[8];
    S32 xz[8];
} IsoPiece;
#define ISO_MAX_PIECES 8

/* Keeps the part of a piece where a*x + b*y + c >= 0. */
static inline void IsoDepth_Cut(IsoPiece *p, S32 a, S32 b, S32 c) {
    IsoPiece out;
    S32 i;
    out.n = 0;
    for (i = 0; i < p->n; i++) {
        const S32 j = i + 1 < p->n ? i + 1 : 0;
        const S32 di = a * p->x[i] + b * p->y[i] + c;
        const S32 dj = a * p->x[j] + b * p->y[j] + c;
        if (di >= 0) {
            out.x[out.n] = p->x[i];
            out.y[out.n++] = p->y[i];
        }
        if ((di > 0 && dj < 0) || (di < 0 && dj > 0)) {
            /* From the inner end, so the two pieces of a cut agree. */
            const S32 up = p->y[i] < p->y[j] || (p->y[i] == p->y[j] && p->x[i] < p->x[j]);
            const S32 s = up ? i : j, e = up ? j : i;
            const double ds = (double)(up ? di : dj), de = (double)(up ? dj : di);
            const double t = ds / (ds - de);
            const double x = p->x[s] + t * (p->x[e] - p->x[s]);
            const double y = p->y[s] + t * (p->y[e] - p->y[s]);
            out.x[out.n] = (S32)(x + 32768.5) - 32768;
            out.y[out.n++] = (S32)(y + 32768.5) - 32768;
        }
    }
    *p = out;
}

static inline IsoPiece IsoDepth_Rect(S32 x0, S32 y0, S32 x1, S32 y1) {
    IsoPiece p;
    p.n = 4;
    p.x[0] = p.x[3] = x0;
    p.x[1] = p.x[2] = x1;
    p.y[0] = p.y[1] = y0;
    p.y[2] = p.y[3] = y1;
    return p;
}

/* (x0, y0) to (x1, y1), from the corner, right and bottom edges outside.
   Returns how many of the pieces have an area. */
static inline S32 IsoDepth_Split(S32 kind, S32 x0, S32 y0, S32 x1, S32 y1, IsoPiece out[ISO_MAX_PIECES]) {
    /* Front: the level face is above both edges, |x|/2 up from the corner.
       Back: it is below them, |x|/2 down. */
    const S32 s = kind == ISO_SURFACE_FRONT ? -1 : 1;
    S32 i, k, part, n = 0;
    for (k = -1; k <= 1; k += 2) { /* either side of the corner */
        for (part = 0; part < (kind == ISO_SURFACE_SPRITE ? 4 : 2); part++) {
            IsoPiece p;
            p.n = 4;
            p.x[0] = p.x[3] = x0;
            p.x[1] = p.x[2] = x1;
            p.y[0] = p.y[1] = y0;
            p.y[2] = p.y[3] = y1;
            IsoDepth_Cut(&p, k, 0, part < 2 ? 0 : -24);
            if (part < 2) { /* the level face, then the upright one */
                if (kind == ISO_SURFACE_SPRITE)
                    IsoDepth_Cut(&p, -k, 0, 24);
                IsoDepth_Cut(&p, part == 0 ? -k : k, part == 0 ? 2 * s : -2 * s, 0);
            } else { /* beyond a picture's cell, half a brick's 24 pixels out:
                        the floor, then the side */
                IsoDepth_Cut(&p, part == 2 ? k : -k, part == 2 ? 2 : -2, part == 2 ? -48 : 48);
            }
            if (p.n < 3)
                continue;
            for (i = 0; i < p.n; i++)
                p.xz[i] = part == 2   ? p.y[i] * 128 / 3
                          : part == 3 ? 1024 - k * p.x[i] * 64 / 3
                                      : IsoDepth_Surface(kind, p.x[i], p.y[i], 0);
            out[n++] = p;
        }
    }
    return n;
}

#endif /* LIB386_ISODEPTH_H */

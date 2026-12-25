/**
 * Host test for the interior view's per-pixel depth (LIB386/H/3D/ISODEPTH.H).
 *
 * The reference is geometry: a ray through the pixel, along the view's one
 * direction, against the box the surface stands for.
 */

#include "test_harness.h"

#include <3D/ISODEPTH.H>

#include <math.h>
#include <stdlib.h>

/* The view, from the box's corner: PRLIISO.CPP without its rounding. */
static double ScreenX(double x, double z) { return (x - z) * 3 / 64; }
static double ScreenY(double x, double y, double z) { return ((x + z) * 6 - y * 15) / 256; }

static void test_zo_orders_and_clamps(void) {
    ASSERT_EQ_INT(65535, IsoDepth_ZO(0));
    ASSERT_TRUE(IsoDepth_ZO(5000) < IsoDepth_ZO(4999));
    ASSERT_EQ_INT(0, IsoDepth_ZO(70000));
    ASSERT_EQ_INT(65535, IsoDepth_ZO(-10));
}

static void test_surface_is_the_box(void) {
    /* Points on each face project to a pixel whose surface depth is theirs. */
    for (double a = 0; a <= 512; a += 64) {
        for (double b = 0; b <= 256; b += 64) {
            /* Front corner at the origin: faces x = 0, z = 0, y = 0, the box behind them. */
            const double pts[3][3] = {{0, -b, -a}, {-a, -b, 0}, {-a, 0, -2.0 * b}};
            for (int i = 0; i < 3; i++) {
                const double *p = pts[i];
                const int dx = (int)floor(ScreenX(p[0], p[2]) + .5), dy = (int)floor(ScreenY(p[0], p[1], p[2]) + .5);
                ASSERT_TRUE(abs(IsoDepth_Surface(ISO_SURFACE_FRONT, dx, dy, 0) - (int)(p[0] + p[2])) <= 24);
                /* Back corner at the origin: the same faces the other way. */
                ASSERT_TRUE(abs(IsoDepth_Surface(ISO_SURFACE_BACK, -dx, -dy, 0) + (int)(p[0] + p[2])) <= 24);
            }
        }
    }
}

static void test_front_is_nearer_than_back(void) {
    /* A brick's front corner is a brick, a layer and a brick from its back one:
       27 - 15 = 9 rows lower on the screen, x + z 1024 more. */
    for (int dy = -24; dy < 15; dy++)
        for (int dx = -24; dx <= 24; dx++) {
            const int half = abs(dx) / 2;
            if (dy < -24 + half + 1 || dy > 15 - half - 1)
                continue; /* outside the brick's outline */
            ASSERT_TRUE(IsoDepth_Surface(ISO_SURFACE_FRONT, dx, dy, 1024) >=
                        IsoDepth_Surface(ISO_SURFACE_BACK, dx, dy + 9, 0) - 64);
        }
}

static void test_point_is_pushed_out_of_the_wall(void) {
    /* Inside the cell: its own depth. */
    ASSERT_EQ_INT(300, IsoDepth_Point(100, 50, 200, 0, 0, 0));
    /* 40 units into the wall behind: along the view to the wall's face. */
    ASSERT_EQ_INT(-40 + 200 + 80, IsoDepth_Point(-40, 50, 200, 0, 0, 0));
    /* Under the floor: a layer is 5/8 of a brick along the view. */
    ASSERT_EQ_INT(300 + 2 * 50, IsoDepth_Point(100, -40, 200, 0, 0, 0));
    /* The wall's own surface at that pixel is never nearer than the hand. */
    for (int in = 1; in < 400; in += 7)
        for (int z = 0; z < 512; z += 31) {
            const int wall = 0 + (0 - (-in - z)); /* on x = 0 where x - z = -in - z */
            ASSERT_TRUE(IsoDepth_Point(-in, 0, z, 0, -4096, 0) >= wall);
        }
}

static void test_split_covers_every_pixel_once(void) {
    static const int rects[][4] = {{-24, -24, 24, 15}, {-24, -10, 5, 9}, {3, 2, 20, 30}, {-17, -23, -4, 11}, {-60, -80, 70, 40}, {-1, -1, 1, 1}, {-7, -5, 9, 11}, {-23, -19, 17, 13}, {-3, -21, 5, 7}, {1, -3, 4, 8}, {-9, 1, -2, 3}};
    for (int kind = 0; kind < 3; kind++)
        for (size_t r = 0; r < sizeof(rects) / sizeof(rects[0]); r++) {
            IsoPiece p[ISO_MAX_PIECES];
            const int n = IsoDepth_Split(kind, rects[r][0], rects[r][1], rects[r][2], rects[r][3], p);
            int twice = 0;
            ASSERT_TRUE(n >= 1 && n <= ISO_MAX_PIECES);
            for (int k = 0; k < n; k++) {
                ASSERT_TRUE(p[k].n >= 3 && p[k].n <= 6);
                int area = 0;
                for (int i = 0; i < p[k].n; i++) {
                    const int j = (i + 1) % p[k].n;
                    area += p[k].x[i] * p[k].y[j] - p[k].x[j] * p[k].y[i];
                }
                ASSERT_TRUE(area >= 0); /* one winding */
                twice += area;
            }
            /* Two pieces' shared cut has the same two ends: every slanted side
               is walked once each way, or a pixel on it could be missed. */
            for (int k = 0; k < n; k++)
                for (int i = 0; i < p[k].n; i++) {
                    const int j = (i + 1) % p[k].n;
                    if (p[k].x[i] == p[k].x[j] || p[k].y[i] == p[k].y[j])
                        continue;
                    int back = 0;
                    for (int l = 0; l < n; l++)
                        for (int m = 0; m < p[l].n; m++) {
                            const int o = (m + 1) % p[l].n;
                            back += p[l].x[m] == p[k].x[j] && p[l].y[m] == p[k].y[j] && p[l].x[o] == p[k].x[i] &&
                                    p[l].y[o] == p[k].y[i];
                        }
                    ASSERT_EQ_INT(1, back);
                }
            ASSERT_EQ_INT(2 * (rects[r][2] - rects[r][0]) * (rects[r][3] - rects[r][1]), twice);
        }
}

static void test_sprite_keeps_to_its_cell(void) {
    /* A picture three bricks wide, its cell the nearest one. */
    IsoPiece p[ISO_MAX_PIECES];
    const int n = IsoDepth_Split(ISO_SURFACE_SPRITE, -72, -60, 72, 40, p);
    int inside = 0, outside = 0;
    for (int k = 0; k < n; k++) {
        double cx = 0, cy = 0;
        for (int i = 0; i < p[k].n; i++) {
            cx += (double)p[k].x[i] / p[k].n;
            cy += (double)p[k].y[i] / p[k].n;
        }
        const bool in = fabs(cx) < 24;
        for (int i = 0; i < p[k].n; i++) {
            const int x = p[k].x[i], y = p[k].y[i], got = p[k].xz[i] + ISO_DEPTH_SPRITE;
            if (in) { /* in front of the back of its cell, behind a slope there */
                const int back = IsoDepth_Surface(ISO_SURFACE_BACK, x, y, 0);
                inside++;
                ASSERT_TRUE(got > back && got < back + ISO_DEPTH_SLOPE);
                continue;
            }
            /* Beyond it: in front of the solid brick beside the cell, whose face
               is the cell's own front plane, and of the floor; behind the slope
               one cell nearer, whose back is those same planes. */
            const int face = 1024 - abs(x) * 64 / 3, floor = y * 128 / 3, far = face > floor ? face : floor;
            outside++;
            ASSERT_TRUE(got > far);
            ASSERT_TRUE(got < far + ISO_DEPTH_SLOPE);
        }
    }
    ASSERT_TRUE(inside >= 12 && outside >= 12);
}

int main(void) {
    RUN_TEST(test_zo_orders_and_clamps);
    RUN_TEST(test_surface_is_the_box);
    RUN_TEST(test_front_is_nearer_than_back);
    RUN_TEST(test_point_is_pushed_out_of_the_wall);
    RUN_TEST(test_split_covers_every_pixel_once);
    RUN_TEST(test_sprite_keeps_to_its_cell);
    TEST_SUMMARY();
    return test_failures != 0;
}

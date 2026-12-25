// Host-only fixture for the actual span hook. Model ShadeBoxBlk's inclusive clip.
#include "SHADOW_EDGE.H"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static int pixels[10][32];
extern "C" void Log_Raw(const char *, ...) {}
extern "C" void ShadeBoxBlk(S32 left, S32 y, S32 right, S32 last, S32 shade) {
    assert(y == last && y >= 0 && y < 10);
    for (int x = left; x <= right; ++x)
        if (x >= 0 && x < 32)
            pixels[y][x] += shade;
}

int main() {
    ShadowEdge_Begin(42, 0, 0, true, true, 12);
    for (int y = 2; y <= 7; ++y) {
        assert(ShadowEdge_Span(-3, y, 7, 0, 31));
        assert(ShadowEdge_Span(12, y, 36, 0, 31));
    }
    ShadowEdge_End();
    for (int y = 0; y < 10; ++y)
        for (int x = 0; x < 32; ++x) {
            bool inside = y >= 2 && y <= 7 && (x <= 7 || x >= 12);
            bool edge = y == 2 || y == 7 || x == 7 || x == 12;
            assert(pixels[y][x] == (inside ? (edge ? 6 : 12) : 0));
        }

    memset(pixels, 0, sizeof pixels);
    ShadowEdge_Begin(42, 0, 0, true, true, 12);
    for (int y = 0; y < 5; ++y) {
        assert(ShadowEdge_Span(1, y, 3, 0, 31));
        assert(ShadowEdge_Span(5, y, 20, 0, 31));
    }
    ShadowEdge_End();
    assert(pixels[0][1] == 12 && pixels[2][2] == 12);
    assert(pixels[2][5] == 6 && pixels[2][6] == 12);
    // A second footprint overlaps the first. It must not inherit its rows.
    ShadowEdge_Begin(42, 0, 0, true, true, 12);
    assert(ShadowEdge_Span(5, 2, 20, 0, 31));
    ShadowEdge_End();
    assert(pixels[2][5] == 18 && pixels[2][6] == 24 && pixels[3][6] == 12);
    ShadowEdge_Begin(42, 0, 4, true, false, 12);
    assert(!ShadowEdge_Span(0, 0, 4, 0, 31));
    ShadowEdge_End();
    ShadowEdge_Begin(0, 0, 0, false, true, 12);
    assert(!ShadowEdge_Span(0, 0, 4, 0, 31));
    ShadowEdge_End();
    puts("PASS clipped split rows, gap, inner edge, overlap, tiny spans, NPC and indoor fallback");
}

#include "SHADOW_EDGE.H"

#include "FLOW.H"
#include <SYSTEM/LIMITS.H>
#include <SYSTEM/LOG.H>
#include <stdlib.h>

static bool Enabled(const char *name) {
    const char *v = getenv(name);
    return v && v[0] == '1' && !v[1];
}

static bool Trace(void) {
    static const bool trace = Enabled("LBA2_SHADOW_TRACE");
    return trace;
}

/* DrawLineShade emits at most two ordered intervals per scan line. Keep
   only those intervals until the next row is known. Original endpoints
   survive clipping so a screen edge cannot create a new vertical rim. */
struct Span {
    S32 left, right, y;
};

static Span spans[2 * ADELINE_MAX_Y_RES];
static S32 count;
static S32 strength;

void ShadowEdge_Begin(S32 cube, U32 time, S32 key, bool exterior, bool hero, U32 level) {
    static const bool soft = Enabled("LBA2_SOFT_SHADOW");
    /* A detached TYPE_SHADOW carries a rotation instead of an actor ID. */
    strength = soft && exterior && hero && level >= 2 && level <= 15 ? (S32)level : 0;
    count = 0;
    if (Trace())
        Log_Raw("[shadow] begin %d %u %d %d %d %u", (int)cube, (unsigned)time, (int)key,
                (int)exterior, (int)hero, (unsigned)level);
}

bool ShadowEdge_Span(S32 left, S32 y, S32 right, S32 clipLeft, S32 clipRight) {
    if (Trace())
        Log_Raw("[shadow] row %d %d %d %d %d", (int)y, (int)left, (int)right,
                (int)clipLeft, (int)clipRight);
    if (!strength || count >= 2 * ADELINE_MAX_Y_RES)
        return false;
    spans[count].left = left;
    spans[count].right = right;
    spans[count].y = y;
    ++count;
    return true;
}

static bool Covered(S32 i, S32 step, S32 x) {
    const S32 neighbor = spans[i].y + step;
    for (i += step; i >= 0 && i < count; i += step) {
        const Span &s = spans[i];
        if ((s.y - neighbor) * step > 0)
            break;
        if (s.y == neighbor && x >= s.left && x <= s.right)
            return true;
    }
    return false;
}

void ShadowEdge_End(void) {
    if (!count)
        return;
    const S32 edge = (strength + 1) / 2;
    for (S32 i = 0; i < count; ++i) {
        const Span &s = spans[i];
        /* Preserve short spans, thin footprints and coincident runs. */
        if (s.right - s.left < 4 || spans[count - 1].y - spans[0].y < 3 ||
            (i && spans[i - 1].y == s.y && spans[i - 1].right >= s.left) ||
            (i + 1 < count && spans[i + 1].y == s.y && spans[i + 1].left <= s.right)) {
            ShadeBoxBlk(s.left, s.y, s.right, s.y, strength);
            continue;
        }
        S32 start = s.left;
        S32 level = edge;
        for (S32 x = s.left + 1; x <= s.right; ++x) {
            const S32 next = x < s.right && Covered(i, -1, x) && Covered(i, 1, x) ? strength : edge;
            if (next != level) {
                ShadeBoxBlk(start, s.y, x - 1, s.y, level);
                start = x;
                level = next;
            }
        }
        ShadeBoxBlk(start, s.y, s.right, s.y, level);
    }
    count = 0;
}

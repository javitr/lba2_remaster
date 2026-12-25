#include "test_harness.h"
#include "CINEMA_RESTORE.H"

#include <string.h>

static void check_restore(S32 bars, S32 picture, S32 flattened, U8 restored) {
    static U8 plate[480][640], overlay[480][640], expected[480][640];
    Screen = plate;
    Log = overlay;
    ModeDesiredX = 640;
    ModeDesiredY = 480;
    ClipWindowXMin = 0;
    ClipWindowXMax = 639;
    ClipWindowYMin = bars;
    ClipWindowYMax = 479 - bars;
    UnsetClip();
    memset(plate, 73, sizeof plate);
    memset(overlay, 19, sizeof overlay);
    for (S32 y = 0; y < 480; ++y) {
        TabOffLine[y] = y * 640;
        const bool exposed = (y >= bars && y < 40) || (y >= 439 && y < 480 - bars);
        memset(expected[y], exposed ? restored : 19, 640);
    }

    Cinema_RestoreBands(picture, flattened);
    ASSERT_MEM_EQ(expected, overlay, sizeof overlay);
}

static void test_plate_restore(void) {
    check_restore(0, 0, 0, 73);
    check_restore(17, 1, 1, 73);
}

static void test_picture_shows_through(void) {
    check_restore(17, 1, 0, 0);
    check_restore(0, 1, 0, 0);
}

int main(void) {
    RUN_TEST(test_plate_restore);
    RUN_TEST(test_picture_shows_through);
    TEST_SUMMARY();
    return test_failures != 0;
}

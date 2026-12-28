/**
 * Host test for the HD room pack's reader (SOURCES/HDPACK.H): a good pack gives
 * its pictures, and a damaged one gives a reason and nothing else.
 */

#include "test_harness.h"

#include "HDPACK.H"
#include "HDLIGHT.H"

#include <string.h>

#include <vector>

typedef std::vector<U8> Bytes;

static void Put32(Bytes &b, U32 v) {
    for (int i = 0; i < 4; i++)
        b.push_back((U8)(v >> (8 * i)));
}

static void PutFloat(Bytes &b, float f) {
    U32 v;
    memcpy(&v, &f, sizeof v);
    Put32(b, v);
}

static void Seal(Bytes &b) {
    const U32 sum = HdPack_Sum(&b[12], (U32)b.size() - 12);
    for (int i = 0; i < 4; i++)
        b[8 + i] = (U8)(sum >> (8 * i));
}

/* Two pictures of 2 x 4 texels, half a pixel each. */
static Bytes Pack(void) {
    Bytes b;
    b.push_back('L');
    b.push_back('B');
    b.push_back('H');
    b.push_back('D');
    Put32(b, 2); /* Keep the original format as a fixture. */
    Put32(b, 0);
    Put32(b, 0xCAFE);
    for (int i = 0; i < 3; i++)
        PutFloat(b, 100.0f * (i + 1));
    Put32(b, 2);
    for (int m = 0; m < 2; m++) {
        Put32(b, (U32)(-416 + m));
        Put32(b, (U32)-216);
        Put32(b, 1);
        Put32(b, 2);
        Put32(b, 2);
        Put32(b, 4);
        for (int i = 0; i < 2 * 4 * 6; i++)
            b.push_back((U8)(i + m));
    }
    Seal(b);
    return b;
}

static HdPackPicture s_out[HDPACK_MAX_PICTURES];

static bool Refused(const Bytes &b) {
    const char *why = NULL;
    return HdPack_Parse(b.empty() ? (const U8 *)"" : &b[0], (U32)b.size(), s_out, &why) == -1 && why != NULL;
}

static void test_reads_the_pictures(void) {
    const Bytes b = Pack();
    const char *why = "";
    ASSERT_EQ_INT(2, HdPack_Parse(&b[0], (U32)b.size(), s_out, &why));
    ASSERT_TRUE(why == NULL);
    ASSERT_EQ_INT(-416, s_out[0].left);
    ASSERT_EQ_INT(-415, s_out[1].left);
    ASSERT_EQ_INT(-216, s_out[1].top);
    ASSERT_EQ_INT(2, (int)s_out[1].height);
    ASSERT_EQ_INT(4, (int)s_out[1].texH);
    ASSERT_EQ_INT(1, s_out[1].rgba[0]);
    ASSERT_EQ_INT(33, s_out[1].depth[0]);
    ASSERT_TRUE(HdPack_Float(&b[16]) == 100.0f);
}

static void test_any_changed_byte_is_refused(void) {
    const Bytes good = Pack();
    for (size_t i = 0; i < good.size(); i++) {
        Bytes b = good;
        b[i] ^= 0x10;
        ASSERT_TRUE(Refused(b));
    }
}

static void test_any_length_but_its_own_is_refused(void) {
    const Bytes good = Pack();
    for (size_t n = 0; n < good.size(); n++) {
        Bytes b(good.begin(), good.begin() + n);
        ASSERT_TRUE(Refused(b));
        if (n > 12) { /* and with a sum that agrees */
            Seal(b);
            ASSERT_TRUE(Refused(b));
        }
    }
    Bytes longer = good;
    longer.push_back(0);
    Seal(longer);
    ASSERT_TRUE(Refused(longer));
}

static void test_sizes_out_of_range_are_refused(void) {
    /* The first picture's width, height, texW and texH, and the count. */
    static const int at[] = {40, 44, 48, 52, 28};
    static const U32 bad[] = {0, 0xFFFFFFFFu, 0x40000000u, 5000};
    for (size_t f = 0; f < sizeof(at) / sizeof(at[0]); f++)
        for (size_t v = 0; v < sizeof(bad) / sizeof(bad[0]); v++) {
            Bytes b = Pack();
            for (int i = 0; i < 4; i++)
                b[at[f] + i] = (U8)(bad[v] >> (8 * i));
            Seal(b);
            ASSERT_TRUE(Refused(b));
        }
}

static void Set32(Bytes &b, size_t at, U32 value) {
    for (int i = 0; i < 4; i++)
        b[at + i] = (U8)(value >> (i * 8));
    Seal(b);
}

static Bytes LitPack(void) {
    Bytes b = Pack();
    b[4] = HDPACK_VERSION;
    Put32(b, 1);
    PutFloat(b, 0);
    PutFloat(b, 3);
    PutFloat(b, 4);
    PutFloat(b, 2);
    PutFloat(b, 1);
    PutFloat(b, 0);
    PutFloat(b, 2);
    for (int i = 0; i < 3; i++)
        Put32(b, 2);
    for (int i = 0; i < 8; i++) {
        for (int c = 0; c < 18; c++)
            b.push_back((U8)(20 * i + c));
        b.push_back((U8)(255 - i * 30));
        b.push_back(0);
    }
    Seal(b);
    return b;
}

static void test_light_layout(void) {
    Bytes b = LitPack();
    HdPackLight l;
    const char *why;
    ASSERT_EQ_INT(2, HdPack_Parse(&b[0], (U32)b.size(), s_out, &why, &l));
    ASSERT_TRUE(l.direction[1] == 0.6f && l.direction[2] == 0.8f);
    ASSERT_TRUE(l.key[0] == 2 && l.key[2] == 0 && l.scale == 2);
    ASSERT_TRUE(l.cells == &b[Pack().size() + 44]);
    ASSERT_EQ_INT(33, s_out[1].depth[0]);
    b = Pack();
    ASSERT_EQ_INT(2, HdPack_Parse(&b[0], (U32)b.size(), s_out, &why, &l));
    ASSERT_TRUE(!l.cells);
    b[4] = 3;
    Put32(b, 0);
    Seal(b);
    ASSERT_EQ_INT(2, HdPack_Parse(&b[0], (U32)b.size(), s_out, &why, &l));
    ASSERT_TRUE(!l.cells);
    Put32(b, 0);
    Seal(b);
    ASSERT_TRUE(Refused(b));
    b = Pack();
    b.resize(b.size() - HDPACK_PICTURE - 48);
    b[4] = 3;
    Put32(b, 0);
    Set32(b, 12, 0);
    Set32(b, 28, 1);
    ASSERT_EQ_INT(1, HdPack_Parse(&b[0], (U32)b.size(), s_out, &why, &l));
    ASSERT_TRUE(!l.cells);
}

static void test_bad_light(void) {
    const Bytes good = LitPack();
    const size_t at = Pack().size();
    for (size_t n = at; n < good.size(); n++) {
        Bytes b(good.begin(), good.begin() + n);
        Seal(b);
        ASSERT_TRUE(Refused(b));
    }
    static const U32 bad[][2] = {{0, 2}, {8, 0}, {8, 0xbf800000}, {16, 0xbf800000}, {28, 0},
                                 {32, 0}, {32, 65}, {36, 26}, {40, 65}, {40, 0xffffffff}, {40, 1}};
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        Bytes b = good;
        Set32(b, at + bad[i][0], bad[i][1]);
        ASSERT_TRUE(Refused(b));
    }
    for (size_t i = 4; i <= 28; i += 4) {
        Bytes b = good;
        Set32(b, at + i, 0x7f800000);
        ASSERT_TRUE(Refused(b));
        Set32(b, at + i, 0xffc00001);
        ASSERT_TRUE(Refused(b));
    }
    Bytes b = good;
    Set32(b, 16, 0x7fc00000);
    ASSERT_TRUE(Refused(b));
    b = good;
    b.back() = 1;
    Seal(b);
    ASSERT_TRUE(Refused(b));
    b = good;
    Put32(b, 0);
    Seal(b);
    ASSERT_TRUE(Refused(b));
}

static void test_cube_and_visibility(void) {
    const Bytes b = LitPack();
    HdPackLight l;
    const char *why;
    ASSERT_EQ_INT(2, HdPack_Parse(&b[0], (U32)b.size(), s_out, &why, &l));
    for (int k = 0; k < 8; k++) {
        float p[] = {256.f + 512 * (k & 1), 128.f + 128 * (k & 2), 256.f + 128 * (k & 4)};
        for (int face = 0; face < 6; face++) {
            float n[3] = {0}, v[4];
            n[face / 2] = face & 1 ? -1.f : 1.f;
            HdLight_Sample(&l, p, n, v);
            for (int c = 0; c < 3; c++)
                ASSERT_NEAR_F((20 * k + 3 * face + c) * 2.f / 255, v[c], 0.000001f);
            ASSERT_NEAR_F((255 - 30 * k) / 255.f, v[3], 0.000001f);
        }
    }
    float p[] = {384, 256, 640}, n[] = {-0.6f, 0, 0.8f}, v[4];
    HdLight_Sample(&l, p, n, v);
    const float cell = 0.25f + 2 * 0.5f + 4 * 0.75f;
    ASSERT_NEAR_F((20 * cell + 3 * 0.36f + 12 * 0.64f) * 2 / 255, v[0], 0.000001f);
    ASSERT_NEAR_F((255 - 30 * cell) / 255, v[3], 0.000001f);
    p[0] = -100;
    p[1] = p[2] = 50000;
    HdLight_Sample(&l, p, n, v);
    ASSERT_NEAR_F(75.f / 255, v[3], 0.000001f);
}

static void test_room_place(void) {
    const float points[][3] = {{0, 0, 0}, {512, 0, 0}, {0, 256, 512}, {18344, 427, 1207}, {32400, 6400, 32000}};
    for (size_t i = 0; i < sizeof points / sizeof points[0]; i++) {
        const float *p = points[i];
        float u, v, world[3];
        HdLight_Project(p[0], p[1], p[2], &u, &v);
        if (i == 1)
            ASSERT_TRUE(u == 24 && v == 12);
        HdLight_Recover(u, v, p[0] + p[2], world);
        for (int j = 0; j < 3; j++)
            ASSERT_TRUE(world[j] == p[j]);
    }
}

static bool inside_reveal(const float p[3], const float lo[3], const float hi[3]) {
    for (int i = 0; i < 3; i++)
        if (p[i] < lo[i] || p[i] > hi[i])
            return false;
    return true;
}

static void test_labyrinth_reveal(void) {
    const S32 cell[3] = {40, 8, 10}, size[3] = {512, 256, 512};
    float lo[3], hi[3];
    HdLight_RevealBounds(cell, size, lo, hi);
    const float lower[3] = {39 * 512, 7 * 256, 9 * 512};
    const float upper[3] = {42 * 512, 10 * 256, 12 * 512};
    ASSERT_TRUE(inside_reveal(lower, lo, hi));
    ASSERT_TRUE(inside_reveal(upper, lo, hi));
    for (int i = 0; i < 3; i++) {
        ASSERT_TRUE(lo[i] == lower[i] - HD_REVEAL_MARGIN);
        ASSERT_TRUE(hi[i] == upper[i] + HD_REVEAL_MARGIN);
        float p[3] = {lower[0], lower[1], lower[2]};
        p[i] = lo[i];
        ASSERT_TRUE(inside_reveal(p, lo, hi));
        p[i] -= 1;
        ASSERT_TRUE(!inside_reveal(p, lo, hi));
        p[i] = hi[i];
        ASSERT_TRUE(inside_reveal(p, lo, hi));
        p[i] += 1;
        ASSERT_TRUE(!inside_reveal(p, lo, hi));
    }
    const S32 edge[3] = {40, 8, 0};
    HdLight_RevealBounds(edge, size, lo, hi);
    ASSERT_TRUE(lo[2] == -HD_REVEAL_MARGIN);
    ASSERT_TRUE(hi[2] == 2 * 512 + HD_REVEAL_MARGIN);
}

static void test_room_pack_name(void) {
    char name[32];
    const U32 variant = 0x00ab12cdu, zero = 0;
    HdPack_RoomName(name, sizeof name, 15, NULL);
    ASSERT_TRUE(strcmp(name, "room_015.hdp") == 0);
    HdPack_RoomName(name, sizeof name, 15, &variant);
    ASSERT_TRUE(strcmp(name, "room_015_00ab12cd.hdp") == 0);
    HdPack_RoomName(name, sizeof name, 38, &zero);
    ASSERT_TRUE(strcmp(name, "room_038_00000000.hdp") == 0);
    HdPack_PathsName(name, sizeof name, 26);
    ASSERT_TRUE(strcmp(name, "room_026_paths.hdp") == 0);
}

int main(void) {
    RUN_TEST(test_room_pack_name);
    RUN_TEST(test_reads_the_pictures);
    RUN_TEST(test_any_changed_byte_is_refused);
    RUN_TEST(test_any_length_but_its_own_is_refused);
    RUN_TEST(test_sizes_out_of_range_are_refused);
    RUN_TEST(test_light_layout);
    RUN_TEST(test_bad_light);
    RUN_TEST(test_cube_and_visibility);
    RUN_TEST(test_room_place);
    RUN_TEST(test_labyrinth_reveal);
    TEST_SUMMARY();
    return test_failures != 0;
}

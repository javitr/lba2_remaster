/**
 * Host test for the HD body pack (SOURCES/HDSKIN.H): a good pack gives its
 * parts, a damaged one a reason and nothing else, and a vertex follows its bones.
 */

#include "test_harness.h"

#include "HDSKIN.H"

#include <math.h>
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

static void PutVertex(Bytes &b, float x, float y, float z, int g0, int w0, int g1, int w1) {
    const float f[8] = {x, y, z, 1.0f, 0.0f, 0.0f, 0.25f, 0.75f};
    const int t[8] = {g0, g1, 0, 0, w0, w1, 0, 0};
    for (int i = 0; i < 8; i++)
        PutFloat(b, f[i]);
    for (int i = 0; i < 8; i++)
        b.push_back((U8)t[i]);
}

/* One triangle of two groups, and a texture of 2 x 1. */
static Bytes Pack(void) {
    Bytes b;
    b.push_back('L');
    b.push_back('B');
    b.push_back('H');
    b.push_back('B');
    Put32(b, HDSKIN_VERSION);
    Put32(b, 0);
    Put32(b, 0xCAFE);
    for (int i = 0; i < 3; i++)
        PutFloat(b, 100.0f);
    Put32(b, 2);
    Put32(b, 3);
    Put32(b, 3);
    Put32(b, 2);
    Put32(b, 1);
    PutVertex(b, 0, 0, 0, 0, 255, 0, 0);
    PutVertex(b, 0, 110, 0, 1, 255, 0, 0);
    PutVertex(b, 0, 110, 0, 0, 51, 1, 204);
    for (int i = 0; i < 3; i++) {
        b.push_back((U8)i);
        b.push_back(0);
    }
    b.push_back(0);
    b.push_back(0);
    for (int i = 0; i < 8; i++)
        b.push_back((U8)i);
    Seal(b);
    return b;
}

static HdSkin s_out;

static bool Refused(const Bytes &b) {
    const char *why = NULL;
    return !HdSkin_Parse(b.empty() ? (const U8 *)"" : &b[0], (U32)b.size(), &s_out, &why) && why != NULL;
}

static void test_reads_the_parts(void) {
    const Bytes b = Pack();
    const char *why = "";
    ASSERT_TRUE(HdSkin_Parse(&b[0], (U32)b.size(), &s_out, &why));
    ASSERT_TRUE(why == NULL);
    ASSERT_EQ_INT(0xCAFE, (int)s_out.skeleton);
    ASSERT_EQ_INT(3, (int)s_out.vertices);
    ASSERT_EQ_INT(2, s_out.index[4]);
    ASSERT_EQ_INT(7, s_out.rgba[7]);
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
    for (size_t n = 0; n <= good.size() + 4; n++) {
        Bytes b(good.begin(), good.begin() + (n < good.size() ? n : good.size()));
        b.resize(n);
        if (n == good.size())
            continue;
        if (n > 12)
            Seal(b);
        ASSERT_TRUE(Refused(b));
    }
}

static void Poke32(Bytes &b, size_t at, U32 v) {
    for (int i = 0; i < 4; i++)
        b[at + i] = (U8)(v >> (8 * i));
}

static void test_values_out_of_range_are_refused(void) {
    static const U32 bad[] = {0, 0xFFFFFFFFu, 0x40000000u, 0x10000003u};
    for (size_t at = 28; at < 48; at += 4) /* groups, vertices, indices, texW, texH */
        for (size_t v = 0; v < 4; v++) {
            Bytes b = Pack();
            Poke32(b, at, bad[v]);
            Seal(b);
            ASSERT_TRUE(Refused(b));
        }
    const size_t vertex = HDSKIN_HEADER, index = vertex + 3 * HDSKIN_VERTEX;
    Bytes b = Pack();
    Poke32(b, vertex, 0x7FC00000u); /* not a number */
    Seal(b);
    ASSERT_TRUE(Refused(b));
    b = Pack();
    b[vertex + 32] = 2; /* a third group */
    Seal(b);
    ASSERT_TRUE(Refused(b));
    b = Pack();
    b[vertex + 36] = 254; /* a weight short */
    Seal(b);
    ASSERT_TRUE(Refused(b));
    b = Pack();
    b[index] = 3; /* a fourth vertex */
    Seal(b);
    ASSERT_TRUE(Refused(b));
}

static bool Near(float a, float b) {
    return fabs((double)(a - b)) < 0.001;
}

/* Group 0 stands still at (1000, 0, 0); group 1 hangs from (0, 100, 0) and turns a
   quarter round z, which takes x to y and y to -x. */
static void test_a_vertex_follows_its_bones(void) {
    const Bytes b = Pack();
    const char *why;
    static const HdBone bones[2] = {{{1, 0, 0, 0, 1, 0, 0, 0, 1}, {1000, 0, 0}, {0, 0, 0}},
                                    {{0, -1, 0, 1, 0, 0, 0, 0, 1}, {1000, 100, 0}, {0, 100, 0}}};
    float p[3], n[3];
    ASSERT_TRUE(HdSkin_Parse(&b[0], (U32)b.size(), &s_out, &why));
    HdSkin_Pose(s_out.vertex, bones, p, n);
    ASSERT_TRUE(Near(p[0], 1000) && Near(p[1], 0) && Near(n[0], 1) && Near(n[1], 0));
    HdSkin_Pose(s_out.vertex + HDSKIN_VERTEX, bones, p, n);
    ASSERT_TRUE(Near(p[0], 990) && Near(p[1], 100) && Near(n[0], 0) && Near(n[1], 1));
    /* A fifth of the first group's (1000, 110), the rest of the second's. */
    HdSkin_Pose(s_out.vertex + 2 * HDSKIN_VERTEX, bones, p, n);
    ASSERT_TRUE(Near(p[0], 992) && Near(p[1], 102) && Near(n[0], 0.2f) && Near(n[1], 0.8f));
}

static void test_the_skeleton_is_told_apart(void) {
    S16 groups[8] = {0, 0, 2, 0, 0, 1, 1, 0}, points[12] = {0, 0, 0, 0, 0, 100, 0, 0, 5, -5, 5, 1};
    const U32 was = HdSkin_Skeleton(groups, 2, points, 3);
    for (int i = 0; i < 20; i++) {
        S16 *v = i < 8 ? &groups[i] : &points[i - 8];
        *v ^= 1;
        ASSERT_TRUE(HdSkin_Skeleton(groups, 2, points, 3) != was);
        *v ^= 1;
    }
    ASSERT_TRUE(HdSkin_Skeleton(groups, 2, points, 3) == was);
}

int main(void) {
    RUN_TEST(test_reads_the_parts);
    RUN_TEST(test_any_changed_byte_is_refused);
    RUN_TEST(test_any_length_but_its_own_is_refused);
    RUN_TEST(test_values_out_of_range_are_refused);
    RUN_TEST(test_a_vertex_follows_its_bones);
    RUN_TEST(test_the_skeleton_is_told_apart);
    TEST_SUMMARY();
    return test_failures != 0;
}

/**
 * Host test for the HD room pack's reader (SOURCES/HDPACK.H): a good pack gives
 * its pictures, and a damaged one gives a reason and nothing else.
 */

#include "test_harness.h"

#include "HDPACK.H"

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
    Put32(b, HDPACK_VERSION);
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

int main(void) {
    RUN_TEST(test_reads_the_pictures);
    RUN_TEST(test_any_changed_byte_is_refused);
    RUN_TEST(test_any_length_but_its_own_is_refused);
    RUN_TEST(test_sizes_out_of_range_are_refused);
    TEST_SUMMARY();
    return test_failures != 0;
}

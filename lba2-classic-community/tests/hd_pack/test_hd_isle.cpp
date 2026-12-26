#include "HDISLEPACK.H"
#include "HDISLE.H"
#include <3D/PROJ.H>
#include <cstdio>
#include <cmath>

static int failures;
#define CHECK(expr) do { if (!(expr)) { std::printf("line %d: %s\n", __LINE__, #expr); failures++; } } while (0)

static HdIslePack pack;
static U8 bytes[476];

static void Word(int i, U32 w) {
    for (int j = 0; j < 4; j++)
        bytes[4*i+j] = (U8)(w >> (8*j));
}

static void Number(int i, float f) {
    U32 w;
    memcpy(&w, &f, 4);
    Word(i, w);
}

static const char *Parse(U32 size = sizeof bytes) {
    Word(3, size);
    Word(2, HdPack_Sum(bytes+12, size-12));
    return HdIsle_Parse(bytes, size, &pack);
}

static void Make() {
    memset(bytes, 0, sizeof bytes);
    memcpy(bytes, "LBHI", 4);
    Word(1, 2);
    Number(5, 1);
    Number(20, 32000);
    Number(37, 256);
    Number(42, 1);
    Number(43, 1);
    for (int i = 44; i < 52; i++)
        Word(i, i == 48 || i == 49 ? 3 : 1);
    Word(52, 0xffffffffu);
    Word(53, 0xff808080u);
    Number(54, 512);
    for (int i = 0; i < 3; i++) {
        Number(55+8*i, i*512.f);
        Word(58+8*i, 0x7f00);
        Word(61+8*i, 0xffffffffu);
        Word(79+i, i);
    }
    Word(82, 17); // model 17 uses all three absolute indices
    Word(84, 3);
    Word(86, 2);
    Word(87, 4);
    Word(89, 3);
    Word(91, 3);
    for (int i = 93; i <= 99; i++)
        Word(i, 0xffffffffu);
    Word(100, 1);
    Number(104, 512);
    Number(105, 2);
    Word(109, 255);
    Word(111, 0x8040ff);
    for (int i = 112; i < 116; i++)
        Word(i, 1);
}

static void Reader() {
    Make();
    CHECK(!Parse());
    CHECK(pack.cell[66] == 0 && pack.cell[67] == -1 && pack.model[17] == 0);
    CHECK(pack.gpu.cube[0].maps[2] == bytes + 444 && pack.gpu.cube[0].light[0][4] == 2);
    CHECK(pack.gpu.sky == bytes + 468 && pack.gpu.waves == bytes + 472);
    CHECK(pack.gpu.cube[0].ground.centre[0] == 512 && pack.gpu.vertex == bytes + 220);
    for (U32 size = 12; size < sizeof bytes; size++)
        CHECK(Parse(size));
    Make();
    CHECK(!Parse());
    bytes[215] ^= 1;
    CHECK(HdIsle_Parse(bytes, sizeof bytes, &pack));
    const U32 bad[][2] = {
        {0, 0}, {1, 1}, {5, 0}, {6, 0x7f800000}, {20, 0}, {30, 0x40000000}, {37, 0},
        {39, 0x40000000}, {41, 0x40000000}, {43, 0}, {44, 0}, {45, 257}, {46, 4097},
        {47, 0}, {48, 16000001}, {49, 48000003}, {50, 65537}, {51, 257}, {54, 0},
        {55, 0x7fc00000}, {58, 0}, {58, 0xff007f00}, {59, 0xff800000}, {62, 1},
        {62, 0x1000}, {62, 0xff000000}, {79, 3}, {82, 65536}, {83, 0xffffffff},
        {84, 2}, {85, 1}, {86, 16}, {87, 16}, {88, 1}, {89, 4}, {90, 2}, {91, 1},
        {92, 1}, {100, 65}, {100, 0}, {101, 0x7fc00000}, {104, 0}, {108, 1}, {111, 0xff000000},
        {112, 0}, {112, 2}, {113, 4097}, {114, 2}, {115, 0}, {116, 1}
    };
    for (const auto &test : bad) {
        Make();
        Word(test[0], test[1]);
        if (!Parse()) {
            std::printf("accepted bad word %u\n", test[0]);
            failures++;
        }
    }
}

/* The island follows CameraPathFloat, including x87 half-pixel ties.
   Check the integer reference independently. Even for identical rotation
   and focal length, its exact quotient can break a tie differently. */
static void Projection() {
    GpuIsleView v;
    for (int i = 0; i < 8; i++) {
        const int width = i & 1 ? 3440 : 640, height = i & 1 ? 1440 : 480;
        SetProjection(width/2, height/2-(i&2 ? 48 : 0), 64, 600+i*45, i < 4 ? 600+i*45 : 790);
        SetFollowCamera(16384, 1024, 16384, i < 4 ? 0 : 267, i < 4 ? 0 : i*313, 0, 7600);
        const U32 factor = (U32)((1ULL << 32)/48000);
        HdIsle_Camera(&v, factor);
        for (int x = 0; x <= 32768; x += 512) {
            for (int z = 0; z <= 32768; z += 512) {
                int y = (x+z)%1379;
                float point[4];
                S32 projected = HdIsle_Corner(&v, x, (float)y, z, point);
                for (int k = 0; k < (i < 4 ? 2 : 1); k++) {
                    const T_CAMERA_PATH &path = k ? CameraPathInteger : CameraPathFloat;
                    path.WorldRotate(x,y,z);
                    int visible = path.Project(X0,Y0,Z0);
                    CHECK(visible == projected);
                    if (!visible)
                        continue;
                    if (!k) {
                        CHECK(Xp == v.centre[0] + point[0]);
                        CHECK(Yp == v.centre[1] + point[1]);
                    } else {
                        CHECK(Xp == v.centre[0] + std::nearbyint((x-v.rotated[0])*(double)v.ratio[0]/point[2]));
                        CHECK(Yp == v.centre[1] + std::nearbyint((v.rotated[1]-y)*(double)v.ratio[0]/point[2]));
                    }
                    CHECK(((*path.Zr-Z0)*factor >> 16) == std::floor((double)point[2]*v.factor/65536.));
                }
            }
        }
    }
}

int main() {
    Reader();
    Projection();
    std::printf("HD isle: %d failures\n", failures);
    return failures != 0;
}

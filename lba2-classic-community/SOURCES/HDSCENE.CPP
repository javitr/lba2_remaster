#include "C_EXTERN.H"
#include "HDSCENE.H"
#include "HDBODY.H"
#include "HDISLE.H"
#include "HDPACK.H"
#include "HDLIGHT.H"
#include "DIRECTORIES.H"
#include "GRILLE.H" /* the grid: GetAdrColonneCube, Map2Screen */

#include <3D/ISODEPTH.H>
#include <GPU/GPURENDERER.H>
#include <OBJECT/AFF_OBJ.H>
#include <SVGA/SCREEN.H>
#include <SYSTEM/LOG.H>

#include <stdio.h>
#include <stdlib.h>

/* See HDSCENE.H. */

/* ── The room's pictures ──────────────────────────────────────────────────── */

static HdPackPicture ListPicture[HDPACK_MAX_PICTURES];
static GpuPicture ListGpu[HDPACK_MAX_PICTURES];
static HdPackLight Light;
static GpuLightTile Tiles[HDPACK_MAX_PICTURES];
static GpuBodyLight RoomLight;
static S32 NbPicture = 0;
static U8 *PackData = NULL;
static U8 *PackIndex = NULL; /* every picture's index bytes, one after another */
static S32 PackCube = -1;    /* the cube and grid last asked for, found or not */
static U32 PackGrid;
static U32 NormalGrid;
static S32 NormalGridKnown;
static float PackLight[3];   /* the palette sums its pictures were lit for */
static U8 IndexPalette[768]; /* the palette the index bytes are for */
static U32 PictureVersion = 0;

static S32 RoomOn = FALSE;      /* this room has per-pixel depth */
static S32 RoomPicture = FALSE; /* and its pictures stand for its bricks */
static S32 InLog = FALSE;       /* the object being drawn went to Log */
static S32 ShadowRow = 0;       /* the screen row of x + z = 0 on the shadow's level */
static S32 CoverX, CoverY, CoverZ;

static void FreePack(void) {
    S32 n;
    for (n = 0; n < NbPicture; n++)
        GpuRenderer_ForgetPicture(&ListGpu[n]);
    NbPicture = 0;
    RoomLight.count = 0;
    memset(ListGpu, 0, sizeof ListGpu);
    memset(ListPicture, 0, sizeof ListPicture);
    memset(&Light, 0, sizeof Light);
    memset(PackLight, 0, sizeof PackLight);
    free(PackData);
    free(PackIndex);
    PackData = PackIndex = NULL;
}

U8 *HdScene_ReadPack(const char *name, U32 *size, const char **why, U32 limit) {
    char path[ADELINE_MAX_PATH];
    const char *dir = getenv("LBA2_HD_PACKS");
    U8 *data = NULL;
    FILE *f;
    S64 length;

    *why = NULL;
    if (dir != NULL && dir[0] != 0) {
        snprintf(path, sizeof path, "%s/%s", dir, name);
    } else {
        char folder[ADELINE_MAX_PATH];
        GetCfgPath(folder, sizeof folder, "hd");
        snprintf(path, sizeof path, "%s/%s", folder, name);
    }

    f = fopen(path, "rb");
    if (f == NULL)
        return NULL;
    length = fseek(f, 0, SEEK_END) == 0 ? ftell(f) : -1;
    /* A 32-bit long cannot report the end of a large material array.
       Measure from 2 GiB before EOF, still within the U32 file format. */
    if (limit > 0x80000000u && length < 0 && fseek(f, -2147483647L - 1, SEEK_END) == 0) {
        length = ftell(f);
        if (length >= 0)
            length += 0x80000000u;
    }
    fseek(f, 0, SEEK_SET);
    if (length > 0 && length < limit)
        data = (U8 *)malloc((size_t)length);
    if (length <= 0) {
        *why = "empty";
    } else if (data == NULL) {
        *why = "does not fit in memory";
    } else if (fread(data, 1, (size_t)length, f) != (size_t)length ||
               (limit > 0x80000000u && fgetc(f) != EOF)) {
        *why = "cannot be read";
        free(data);
        data = NULL;
    }
    fclose(f);
    *size = (U32)length;
    return data;
}

static const char *TryPack(const char *name, U32 grid, S32 normal) {
    const char *why;
    S32 n, count;
    U32 size = 0, texels = 0;

    PackData = HdScene_ReadPack(name, &size, &why);
    if (!PackData)
        return why ? why : "missing";
    count = HdPack_Parse(PackData, size, ListPicture, &why, &Light);
    if (count > 0) {
        const U32 sum = ReadLE_U32(PackData + 12);
        if (normal) {
            NormalGrid = sum;
            NormalGridKnown = TRUE;
        }
        if (sum != grid)
            why = "grid sum differs";
    }

    for (n = 0; n < count; n++)
        texels += ListPicture[n].texW * ListPicture[n].texH;
    if (why == NULL) {
        PackIndex = (U8 *)calloc(texels, 1);
        if (PackIndex == NULL)
            why = "does not fit in memory";
    }
    if (why != NULL) {
        FreePack();
        return why;
    }
    texels = 0;
    PictureVersion++;
    for (n = 0; n < count; n++) {
        const HdPackPicture *p = &ListPicture[n];
        GpuPicture *g = &ListGpu[n];
        g->rgba = p->rgba;
        g->depth = p->depth;
        g->index = PackIndex + texels;
        g->texW = p->texW;
        g->texH = p->texH;
        g->version = g->indexVersion = PictureVersion;
        texels += p->texW * p->texH;
    }
    NbPicture = count;
    for (n = 0; n < 3; n++)
        PackLight[n] = HdPack_Float(PackData + 16 + 4 * n);
    memset(IndexPalette, 0, sizeof IndexPalette);
    return NULL;
}

static void LoadPack(S32 cube, U32 grid) {
    if (cube == PackCube && grid == PackGrid)
        return;
    const S32 newCube = cube != PackCube;
    if (newCube)
        NormalGridKnown = FALSE;
    PackCube = cube;
    PackGrid = grid;
    FreePack();

    char name[32];
    const char *normalWhy = NULL;
    const char *why = NULL;
    const S32 normal = newCube || (NormalGridKnown && grid == NormalGrid);
    if (normal) {
        HdPack_RoomName(name, sizeof name, cube, NULL);
        normalWhy = TryPack(name, grid, TRUE);
    }
    if (!normal || normalWhy) {
        HdPack_RoomName(name, sizeof name, cube, &grid);
        why = TryPack(name, grid, FALSE);
    }
    if (why && normalWhy)
        Log_Info("[hd] %s (%s), normal pack (%s): the 1997 bricks stay", name, why, normalWhy);
    else if (why)
        Log_Info("[hd] %s (%s): the 1997 bricks stay", name, why);
    else
        Log_Info("[hd] %s in %d picture(s)", name, (int)NbPicture);
}

/* By 32 levels a colour. */
S32 HdScene_IndexColours(U8 done[768], const U8 *rgba, U8 *index, U32 texels, const U8 *palette) {
    static S16 nearest[32768];
    static U8 nearestPalette[768];
    U32 i;
    S32 c;

    if (!palette)
        palette = PtrPal;
    if (palette == NULL || palette == PtrPalBlack || memcmp(done, palette, 768) == 0)
        return FALSE;
    memcpy(done, palette, 768);
    if (memcmp(nearestPalette, palette, 768) != 0) {
        memcpy(nearestPalette, palette, 768);
        memset(nearest, 0xFF, sizeof nearest);
    }
    for (i = 0; i < texels; i++) {
        const U8 *t = rgba + i * 4;
        S16 *slot = &nearest[(t[0] >> 3) << 10 | (t[1] >> 3) << 5 | (t[2] >> 3)];
        if (*slot < 0) {
            S32 best = 0x7FFFFFFF;
            for (c = 1; c < 256; c++) { /* 0 is the hole */
                const S32 r = (S32)palette[c * 3] - t[0], g = (S32)palette[c * 3 + 1] - t[1],
                          b = (S32)palette[c * 3 + 2] - t[2];
                const S32 d = 3 * r * r + 6 * g * g + b * b;
                if (d < best) {
                    best = d;
                    *slot = (S16)c;
                }
            }
        }
        index[i] = (U8)*slot;
    }
    return TRUE;
}

static void IndexPictures(void) {
    U8 done[768];
    S32 n;

    memcpy(done, IndexPalette, 768);
    for (n = 0; n < NbPicture; n++) {
        const HdPackPicture *p = &ListPicture[n];
        memcpy(done, IndexPalette, 768);
        if (HdScene_IndexColours(done, p->rgba, PackIndex + (ListGpu[n].index - PackIndex), p->texW * p->texH))
            ListGpu[n].indexVersion = ++PictureVersion;
    }
    memcpy(IndexPalette, done, 768);
}

/* ── The room ─────────────────────────────────────────────────────────────── */

/* Where a cell's near-bottom-left corner, its lowest x, y and z, is on the
   screen. Map2Screen gives the cell's drawing, whose box starts half a brick
   left of its corner and a layer above it. */
static void CellCorner(S32 x, S32 y, S32 z, S32 *xs, S32 *ys) {
    Map2Screen(x - StartXCube, y - StartYCube, z - StartZCube);
    *xs = XScreen + 24;
    *ys = YScreen + 15;
}

/* FALSE when the backend cannot draw them: the bricks stay, over whatever it did. */
static S32 DrawPictures(void) {
    S32 n, xs, ys;
    CellCorner(0, 0, 0, &xs, &ys);
    RoomLight.originX = (float)xs;
    RoomLight.originY = (float)ys;
    HdLight_Recover(1, 1, 0, RoomLight.ray);
    RoomLight.dx = RoomLight.ray[0];
    RoomLight.dy = RoomLight.ray[1];
    HdLight_Recover(0, 0, 1, RoomLight.ray);
    RoomLight.tiles = Tiles;
    RoomLight.count = 0;
    memcpy(RoomLight.direction, Light.direction, sizeof Light.direction);
    memcpy(RoomLight.key, Light.key, sizeof Light.key);
    for (n = 0; n < NbPicture; n++) {
        const HdPackPicture *p = &ListPicture[n];
        const S32 x = xs + p->left, y = ys + p->top;
        if (x + (S32)p->width <= 0 || x >= (S32)ModeDesiredX || y + (S32)p->height <= 0 || y >= (S32)ModeDesiredY)
            continue;
        if (!GpuRenderer_DrawPicture(&ListGpu[n], x, y, (S32)p->width, (S32)p->height, TRUE, 0, PackLight, PtrPalCurrent))
            return FALSE;
        GpuLightTile *tile = &Tiles[RoomLight.count++];
        tile->picture = &ListGpu[n];
        tile->x = (float)x;
        tile->y = (float)y;
        tile->w = (float)p->width;
        tile->h = (float)p->height;
    }
    return TRUE;
}

void HdScene_BeginRoom(S32 labyrinth) {
    HdScene_CoverEnd();
    RoomPicture = FALSE;
    RoomOn = HdScene && !labyrinth && HdScene_Available() && GpuRenderer_IsSceneInterior();
    GpuRenderer_SetIsoDepth(RoomOn);
    if (!RoomOn)
        return;
    LoadPack(NumCube, HdPack_Sum(GetAdrColonneCube(0, 0), SIZE_CUBE_X * SIZE_CUBE_Y * SIZE_CUBE_Z * 2));
    if (NbPicture == 0)
        return;
    IndexPictures();
    RoomPicture = DrawPictures();
}

S32 HdScene_DrawBrick(S32 brick, S32 xs, S32 ys, S32 x, S32 y, S32 z, S32 col) {
    GpuIsoSurface s;
    if (!RoomOn)
        return GpuRenderer_DrawBrick(brick, xs, ys, GpuRenderer_IsoWorldZO(x, y, z));
    if (RoomPicture)
        return TRUE;
    s.cornerX = xs + 24;
    s.xz = (x + z) * SIZE_BRICK_XZ;
    if (col > 1) {
        /* A slope: an actor stands inside its cell. */
        s.kind = ISO_SURFACE_BACK;
        s.cornerY = ys + 15;
        s.xz += ISO_DEPTH_SLOPE;
    } else {
        s.kind = ISO_SURFACE_FRONT;
        s.cornerY = ys + 24;
        s.xz += 2 * SIZE_BRICK_XZ;
    }
    return GpuRenderer_DrawBrickSurface(brick, xs, ys, &s);
}

/* ── What moves in it ─────────────────────────────────────────────────────── */

/* The room may have gone to Log since (a brick bank too large for the page). */
static S32 DepthOn(void) {
    return RoomOn && GpuRenderer_IsSceneInterior();
}

S32 HdScene_HasRoomPicture(void) {
    return HdScene && RoomPicture && DepthOn();
}

const HdPackLight *HdScene_Light(GpuBodyLight *room) {
    if (!Light.cells || !HdScene_HasRoomPicture() || !RoomLight.count)
        return NULL;
    if (room)
        *room = RoomLight;
    return &Light;
}

void HdScene_Cover(S32 x, S32 y, S32 z) {
    GpuIsoSurface s;
    if (!DepthOn())
        return;
    x = x < 0 ? 0 : x / SIZE_BRICK_XZ;
    y = y < 0 ? 0 : y / SIZE_BRICK_Y;
    z = z < 0 ? 0 : z / SIZE_BRICK_XZ;
    CoverX = x * SIZE_BRICK_XZ;
    CoverY = y * SIZE_BRICK_Y;
    CoverZ = z * SIZE_BRICK_XZ;
    s.kind = ISO_SURFACE_SPRITE;
    CellCorner(x, y, z, &s.cornerX, &s.cornerY);
    s.xz = CoverX + CoverZ;
    GpuRenderer_SetSpriteSurface(&s);
}

void HdScene_CoverBody(S32 xo, S32 yo, S32 zo, S32 x, S32 y, S32 z) {
    if (HdIsle_Active()) {
        Obj_DrawBody = HdBody_Draw;
        return;
    }
    if (!DepthOn())
        return;
    HdScene_Cover(x, y, z);
    Obj_IsoDepth.On = TRUE;
    Obj_IsoDepth.XZ = xo + zo;
    Obj_IsoDepth.BackX = CoverX - xo;
    Obj_IsoDepth.BackY = CoverY - yo;
    Obj_IsoDepth.BackZ = CoverZ - zo;
    Obj_DrawBody = HdBody_Draw;
}

void HdScene_CoverEnd(void) {
    Obj_IsoDepth.On = FALSE;
    Obj_DrawBody = NULL;
    InLog = FALSE;
    GpuRenderer_SetSpriteSurface(NULL);
}

void HdScene_DrewInLog(void) {
    InLog = TRUE;
}

S32 HdScene_DepthCovers(void) {
    return !InLog && DepthOn();
}

void HdScene_ShadowAt(S32 x, S32 y, S32 z) {
    S32 xs, ys;
    if (!DepthOn())
        return;
    CellCorner(0, 0, 0, &xs, &ys);
    ShadowRow = ys - y * 15 / SIZE_BRICK_Y;
    /* On a slope the ground around rises through that level: a brick of the
       next step by up to a layer, a picture's ground, which has its own slope,
       by no more than the shadow's half width. */
    if (WorldColBrick(x, y, z) > 1 || WorldColBrick(x, y - 1, z) > 1)
        ShadowRow -= RoomPicture ? 8 : 15 + 2;
}

S32 HdScene_ShadowBegin(S32 level) {
    if (!DepthOn())
        return FALSE;
    GpuRenderer_ShadowBeginIso(level, ShadowRow);
    return TRUE;
}

U16 HdScene_DotDepth(S32 x, S32 y, S32 z) {
    if (!DepthOn())
        return 0;
    return IsoDepth_ZO(ISO_DEPTH_BIAS + IsoDepth_Point(x, y, z, CoverX, CoverY, CoverZ));
}

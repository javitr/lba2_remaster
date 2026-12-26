#include "C_EXTERN.H"
#include "HDISLE.H"
#include "HDISLEPACK.H"
#include "HDSCENE.H"
#include "3DEXT/TERRAIN.H"
#include <3D/SINTABF.H>
#include <PLATFORM/PLATFORM.H>
#include <POLYGON/POLY.H>
#include <SYSTEM/LOG.H>
#include <stdio.h>
#include <stdlib.h>

static HdIslePack *Pack;
static char LoadedIsland[ADELINE_MAX_PATH];
static U8 *Bytes;
static GpuIsleView View;
static S32 Active, Cell;
static U8 Palette[768], Lookup[32768];

void HdIsle_End(void) {
    Active = FALSE;
    if (Pack)
        GpuRenderer_IsleFree();
    free(Pack);
    free(Bytes);
    Pack = NULL;
    Bytes = NULL;
    LoadedIsland[0] = 0;
}

S32 HdIsle_Active(void) {
    return Active && GpuRenderer_IsActive() && !GpuRenderer_GetSoftwarePolys();
}

static void Load(void) {
    char name[ADELINE_MAX_PATH + 12];
    const char *why = NULL;
    U32 size = 0;
    HdIsle_End();
    strcpy(LoadedIsland, IslandName);
    snprintf(name, sizeof name, "isle_%s.hdp", LoadedIsland);
    Bytes = HdScene_ReadPack(name, &size, &why, 0xffffffffu);
    if (Bytes) {
        Pack = (HdIslePack *)calloc(1, sizeof *Pack);
        why = Pack ? HdIsle_Parse(Bytes, size, Pack) : "out of memory";
    } else if (!why)
        why = "missing";
    if (why) {
        Log_Warn("[hd] %s (%s), using the 1997 island", name, why);
        free(Pack);
        free(Bytes);
        Pack = NULL;
        Bytes = NULL;
    }
}

static void IndexPalette(void) {
    static U8 rgb[32768 * 4];
    if (!PtrPalCurrent || !memcmp(Palette, PtrPalCurrent, sizeof Palette))
        return;
    for (U32 i = 0; i < 32768; i++) {
        rgb[4 * i] = (U8)((i >> 10) * 8 + 4);
        rgb[4 * i + 1] = (U8)(((i >> 5) & 31) * 8 + 4);
        rgb[4 * i + 2] = (U8)((i & 31) * 8 + 4);
    }
    HdScene_IndexColours(Palette, rgb, Lookup, 32768, PtrPalCurrent);
}

void HdIsle_Begin(void) {
    if (GpuRenderer_GetSoftwarePolys())
        return;
    Active = FALSE;
    if (!HdScene || !HdScene_Available()) {
        if (LoadedIsland[0])
            HdIsle_End();
        return;
    }
    if (strcmp(LoadedIsland, IslandName))
        Load();
    if (!Pack)
        return;
    /* Decide before suppressing a single polygon, including the horizon. */
    for (S32 i = 0; i < 256; i++)
        if ((IsleMapIndex[i] & 127) && Pack->cell[i] < 0) {
            Log_Warn("[hd] isle_%s.hdp lacks cell %d, using the 1997 island", LoadedIsland, i);
            free(Pack);
            free(Bytes);
            Pack = NULL;
            Bytes = NULL;
            return;
        }
    IndexPalette();
    if (!GpuRenderer_IsleReady(&Pack->gpu, Palette, Lookup)) {
        Log_Warn("[hd] isle_%s.hdp unavailable on this renderer, using the 1997 island", LoadedIsland);
        GpuRenderer_IsleFree();
        free(Pack);
        free(Bytes);
        Pack = NULL;
        Bytes = NULL;
        return;
    }
    Active = TRUE;
    View.count = View.grids = 0;
    View.origin[0] = CurrentCubeX * 32768.f;
    View.origin[1] = CurrentCubeY * 32768.f;
    View.sea = Y_SEA;
    HdIsle_Camera(&View, Fill_ZBuffer_Factor);
    /* The horizon only visits the island's cells next to the current one.
       Complete the ocean everywhere else: outside the island, in phantom cells
       and in the island's cells too far away for their land to be drawn. */
    for (S32 z = -3; z <= 3; z++)
        for (S32 x = -3; x <= 3; x++) {
            S32 a = CurrentCubeX + x, b = CurrentCubeY + z;
            if (abs(x) <= 1 && abs(z) <= 1 && a >= 0 && a < 16 && b >= 0 && b < 16 &&
                (IsleMapIndex[16 * b + a] & 127))
                continue;
            GpuIsleDraw *d = &View.draw[View.count++];
            d->cube = -1;
            d->range = NULL;
            d->x = x * 32768.f;
            d->z = z * 32768.f;
            d->y = View.sea;
            d->water = 65535;
        }
}

void HdIsle_Cell(S32 x, S32 z) {
    Cell = -1;
    if (!HdIsle_Active() || (U32)x >= 16 || (U32)z >= 16)
        return;
    Cell = Pack->cell[16 * z + x];
    if (Cell < 0 || View.count + 3 > 2048 || View.grids >= 9)
        return;
    const GpuIsleCube *c = &Pack->gpu.cube[Cell];
    for (S32 i = 0; i < 3; i++) {
        GpuIsleDraw *d = &View.draw[View.count++];
        d->range = i == 0 ? &c->ground : i == 1 ? &c->plants : NULL;
        d->cube = Cell;
        d->x = (x - CurrentCubeX) * 32768.f;
        d->z = (z - CurrentCubeY) * 32768.f;
        d->y = d->range ? 0.f : View.sea;
        d->cosine = 1;
        d->sine = 0;
        d->water = CubeBitField;
        if (!i) {
            d->grid = View.grids++;
            for (S32 k = 0; k < 65 * 65; k++)
                HdIsle_Corner(&View, (S32)d->x + (k % 65) * 512, Pack->height[Cell][k],
                              (S32)d->z + (k / 65) * 512, View.corner[d->grid][k]);
        }
    }
}

S32 HdIsle_Decor(U32 body, S32 x, S32 y, S32 z, S32 beta) {
    if (!HdIsle_Active() || Cell < 0 || body >= 65536 || Pack->model[body] < 0 || View.count >= 2048)
        return FALSE;
    GpuIsleDraw *d = &View.draw[View.count++];
    d->range = &Pack->range[Pack->model[body]];
    d->cube = Cell;
    d->x = x + (S32)Pack->gpu.cube[Cell].x * 32768.f - View.origin[0];
    d->y = (float)y;
    d->z = z + (S32)Pack->gpu.cube[Cell].z * 32768.f - View.origin[1];
    d->cosine = CosTabF[beta & 4095];
    d->sine = SinTabF[beta & 4095];
    return TRUE;
}

void HdIsle_Shadow(void) {
    if (HdIsle_Active()) {
        View.time = (float)(g_platform.system.ticks_ms() % 86400000) * .001f;
        GpuRenderer_IslePass(&View, TRUE);
    }
}

void HdIsle_Colour(void) {
    if (HdIsle_Active()) {
        GpuRenderer_IslePass(&View, FALSE);
        GpuRenderer_ReadbackDepthBuffer();
    }
}

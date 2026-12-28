#include "C_EXTERN.H"
#include "HDSPRITE.H"
#include "HDPACK.H"
#include "HDSCENE.H"

#include <GPU/GPURENDERER.H>
#include <SVGA/SCREENXY.H>
#include <SYSTEM/LOG.H>

#include <stdio.h>
#include <stdlib.h>

/* See HDSPRITE.H. */

/* As many different ones as a room shows, with room to spare. */
#define MAX_HD_SPRITE 16

typedef struct HdSprite {
    S32 num;  /* the sprite last asked for here, found or not */
    U8 *data; /* NULL: the 1997 one stays */
    U8 *index;
    HdPackPicture picture;
    GpuPicture gpu;
    U8 indexPalette[768];
    float light[3];
    U32 lastUse;
} HdSprite;

static HdSprite ListSprite[MAX_HD_SPRITE];
static S32 NbSprite = 0;
static U32 SpriteUse = 0;
static U32 SpriteVersion = 0;

static void FreeSprite(HdSprite *s) {
    if (s->data != NULL)
        GpuRenderer_ForgetPicture(&s->gpu);
    free(s->data);
    free(s->index);
    s->data = s->index = NULL;
}

static void LoadSprite(HdSprite *s, S32 num) {
    static HdPackPicture list[HDPACK_MAX_PICTURES];
    char name[32];
    const char *why = NULL;
    U32 size = 0, i;

    memset(s, 0, sizeof *s);
    s->num = num;
    snprintf(name, sizeof name, "sprite_%03d.hdp", (int)num);
    s->data = HdScene_ReadPack(name, &size, &why);
    if (s->data == NULL && why == NULL)
        return; /* no such file: most sprites */
    HdPackLight light;
    if (why == NULL && HdPack_Parse(s->data, size, list, &why, &light) > 1)
        why = "more than one picture";
    if (why == NULL && light.cells)
        why = "a room light in a sprite";
    if (why == NULL) {
        s->picture = list[0];
        s->index = (U8 *)calloc(s->picture.texW * s->picture.texH, 1);
        if (s->index == NULL)
            why = "does not fit in memory";
    }
    if (why != NULL) {
        Log_Warn("[hd] %s is unusable (%s): the 1997 sprite stays", name, why);
        FreeSprite(s);
        return;
    }
    for (i = 0; i < 3; i++)
        s->light[i] = HdPack_Float(s->data + 16 + 4 * i);
    s->gpu.rgba = s->picture.rgba;
    s->gpu.depth = s->picture.depth;
    s->gpu.index = s->index;
    s->gpu.texW = s->picture.texW;
    s->gpu.texH = s->picture.texH;
    s->gpu.version = s->gpu.indexVersion = ++SpriteVersion;
    Log_Info("[hd] sprite %d, %u x %u", (int)num, (unsigned)s->picture.texW, (unsigned)s->picture.texH);
}

/* The sprite's pack, read the first time it is asked for. */
static HdSprite *FindSprite(S32 num) {
    HdSprite *s = NULL;
    S32 n;
    SpriteUse++;
    for (n = 0; n < NbSprite; n++) {
        if (ListSprite[n].num == num) {
            ListSprite[n].lastUse = SpriteUse;
            return &ListSprite[n];
        }
        if (s == NULL || ListSprite[n].lastUse < s->lastUse)
            s = &ListSprite[n];
    }
    if (NbSprite < MAX_HD_SPRITE)
        s = &ListSprite[NbSprite++];
    else
        FreeSprite(s);
    LoadSprite(s, num);
    s->lastUse = SpriteUse;
    return s;
}

S32 HdSprite_Draw(S32 sprite, S32 x, S32 y, S32 z) {
    HdSprite *s;
    S32 left, top;

    if (!HdScene_HasRoomPicture())
        return FALSE;
    s = FindSprite(sprite);
    if (s->data == NULL)
        return FALSE;
    if (HdScene_IndexColours(s->indexPalette, s->gpu.rgba, s->index, s->gpu.texW * s->gpu.texH))
        s->gpu.indexVersion = ++SpriteVersion;

    PtrProjectPoint(x, y, z);
    left = Xp + s->picture.left;
    top = Yp + s->picture.top;
    if (!GpuRenderer_DrawPicture(&s->gpu, left, top, (S32)s->picture.width, (S32)s->picture.height,
                                 FALSE, x + z - HDPACK_SPRITE_DEPTH, s->light,
                                 PtrPalCurrent, NULL))
        return FALSE;
    ScreenXMin = left;
    ScreenYMin = top;
    ScreenXMax = left + (S32)s->picture.width - 1;
    ScreenYMax = top + (S32)s->picture.height - 1;
    return TRUE;
}

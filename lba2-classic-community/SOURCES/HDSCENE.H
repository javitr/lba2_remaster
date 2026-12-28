#ifndef HDSCENE_H
#define HDSCENE_H

#include <SYSTEM/ADELINE_TYPES.H>

/* HD interiors: a room modelled anew in place of its 1997 bricks, and depth in
 * place of the 1997 wall paste.
 *
 * With HdScene on, an interior that GpuScene draws on a backend with pictures
 * (OpenGL) gets three things:
 *
 *   - A room with a pack is drawn from it: the view never turns, so the pack is
 *     the modelled, lit room as that view sees it, with the depth of every
 *     texel. It is hd/room_NNN.hdp beside lba2.cfg, NNN the cube, or in the
 *     folder LBA2_HD_PACKS names. Without one, with a damaged one, or while a
 *     zone has changed the room's blocks, the bricks stay.
 *   - Every pixel of the room has a depth (3D/ISODEPTH.H), and what moves in it
 *     is tested against that. In 1997 an actor was drawn whole and the bricks in
 *     front of it pasted back over it (DrawOverBrick), which would put 1997
 *     pixels over the new room.
 *
 *   - A body with a pack is drawn from it (HDBODY.H), and a sprite actor
 *     (HDSPRITE.H).
 *
 * The room is still the grid's: collisions, sounds, scripts and the software
 * plate never see any of this. Off, nothing here runs. A labyrinth's hidden
 * bricks are drawn by hand over the room, so it keeps the paste. */

extern S32 HdScene;

/* The menus offer HD, and the key works, when the renderer can draw it. A preference change
   always invalidates the picture, even on a backend without pictures. */
extern S32 HdScene_Available(void);
extern void HdScene_Toggle(void);
extern void HdScene_Changed(S32 value);
extern S32 HdScene_FrameMode(S32 mode);

/* RefreshGrille: before an interior's bricks. */
extern void HdScene_BeginRoom(S32 labyrinth);

/* Is the current GPU room drawn from its pack? */
extern S32 HdScene_HasRoomPicture(void);
/* After setting the reveal's legacy clip rectangle. Coordinates are grid cells. */
extern void HdScene_DrawPaths(S32 x, S32 y, S32 z);
struct HdPackLight;
struct GpuBodyLight;
extern const struct HdPackLight *HdScene_Light(struct GpuBodyLight *room);

/* The room's brick at (x, y, z), drawn at (xs, ys) on the target. FALSE when it
   has to go to Log instead, as GpuRenderer_DrawBrick answers. col is its
   collision shape. */
extern S32 HdScene_DrawBrick(S32 brick, S32 xs, S32 ys, S32 x, S32 y, S32 z, S32 col);

/* AffOneObject: what is drawn next stands in the cell of (x, y, z), world units,
   the point the 1997 paste chose its bricks by. The body form takes the body's
   own place too. Until HdScene_CoverEnd. */
extern void HdScene_Cover(S32 x, S32 y, S32 z);
extern void HdScene_CoverBody(S32 xo, S32 yo, S32 zo, S32 x, S32 y, S32 z);
extern void HdScene_CoverEnd(void);

/* It went to Log after all, where no depth reaches it. */
extern void HdScene_DrewInLog(void);

/* Is what was just drawn already hidden by what is in front of it? Then the
   paste must not run. */
extern S32 HdScene_DepthCovers(void);

/* A shadow, level at a world point: tested, so it does not climb the walls. The
   second starts its spans; FALSE: not here, draw it flat. */
extern void HdScene_ShadowAt(S32 x, S32 y, S32 z);
extern S32 HdScene_ShadowBegin(S32 level);

/* The depth of a flow's dot at a world point; 0, the nearest, when off. */
extern U16 HdScene_DotDepth(S32 x, S32 y, S32 z);

/* A file of the hd folder, whole, for the caller to free. NULL with *why NULL:
   there is no such file. NULL with *why: it cannot be used. */
extern U8 *HdScene_ReadPack(const char *name, U32 *size, const char **why, U32 limit = 0x20000000u);

/* The palette index nearest each texel, which the target keeps under every pixel
   for the blends and the menus' copy of the scene. done is the palette it was
   last worked out for: FALSE, with nothing touched, when that is still the
   scene's. */
extern S32 HdScene_IndexColours(U8 done[768], const U8 *rgba, U8 *index, U32 texels, const U8 *palette = NULL);

#endif /* HDSCENE_H */

#ifndef HDBODY_H
#define HDBODY_H

#include <SYSTEM/ADELINE_TYPES.H>
#include <OBJECT/AFF_OBJ.H>

/* HD bodies: a skinned model in place of a 1997 body's polygons, under HdScene
 * in rooms and on islands (HDSCENE.H, HDISLE.H).
 *
 * The engine still poses the 1997 body: its groups' matrices, its points, its box
 * and everything that reads them are as they were. The model hangs from those
 * matrices, each vertex from up to four groups, so every animation of the game
 * moves it. It is hd/body_NNN.hdp, NNN the body's number in BODY.HQR; without
 * one, with a damaged one, or with one made for another skeleton, the 1997
 * polygons stay. */

/* Check before sorting a separate shadow. Enable only around ObjectDisplay. */
extern S32 HdBody_PrepareLight(const T_OBJ_3D *obj);
extern void HdBody_CastIsle(const T_OBJ_3D *obj);
extern void HdBody_SetLight(S32 lit, S32 cast);
/* For Obj_DrawBody (AFF_OBJ.H): TRUE when the model was drawn. */
extern S32 HdBody_Draw(const T_OBJ_3D *obj, const T_BODY_HEADER *body, const TYPE_MAT *groups);

#endif /* HDBODY_H */

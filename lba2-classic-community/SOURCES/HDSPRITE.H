#ifndef HDSPRITE_H
#define HDSPRITE_H

#include <SYSTEM/ADELINE_TYPES.H>

/* HD sprite actors: a modelled object in place of a 1997 sprite that is really
 * one, a door or a painting, in a room drawn from its pack (HDSCENE.H).
 *
 * It is hd/sprite_NNN.hdp, NNN the sprite's number: the object baked in the
 * light of its room as the fixed view sees it, with the depth of every texel
 * (HDPACK.H). The actor moves it, so the room's own depth hides a door that
 * slides into its wall. The 1997 clip rectangle, a little wider, stops one that
 * would come out of the wall's far end. The engine still decides where the actor is and when. Without a pack, with a damaged one
 * or in a 1997 room, the 1997 sprite stays. */

/* 1997 pixels the clip rectangle grows by, where the depth decides. */
#define HD_SPRITE_SLACK 4

/* For AffOneObject: the sprite of an actor at a world point. TRUE when drawn,
   with ScreenXMin to ScreenYMax round it as after AffGraph. */
extern S32 HdSprite_Draw(S32 sprite, S32 x, S32 y, S32 z);

#endif /* HDSPRITE_H */

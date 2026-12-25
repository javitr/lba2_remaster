#ifndef HDSPRITE_H
#define HDSPRITE_H

#include <SYSTEM/ADELINE_TYPES.H>

/* HD sprite actors: a modelled object in place of a 1997 sprite that is really
 * one, a door or a painting, in a room drawn from its pack (HDSCENE.H).
 *
 * It is hd/sprite_NNN.hdp, NNN the sprite's number: the object baked in the
 * light of its room as the fixed view sees it, with the depth of every texel
 * (HDPACK.H). The actor moves it, so the room's own depth hides a door that
 * slides into its wall, and the 1997 clip rectangle is not needed. The engine
 * still decides where the actor is and when. Without a pack, with a damaged one
 * or in a 1997 room, the 1997 sprite stays. */

/* For AffOneObject: the sprite of an actor at a world point. TRUE when drawn,
   with ScreenXMin to ScreenYMax round it as after AffGraph. */
extern S32 HdSprite_Draw(S32 sprite, S32 x, S32 y, S32 z);

#endif /* HDSPRITE_H */

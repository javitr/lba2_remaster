#ifndef CINEMA_RESTORE_H
#define CINEMA_RESTORE_H

#include <SVGA/BOX.H>
#include <SVGA/CLIP.H>
#include <SVGA/CPYBLOCK.H>
#include <SVGA/SCREEN.H>

static inline void Cinema_RestoreBands(S32 roomPicture, S32 flattened) {
    const S32 right = (S32)ModeDesiredX - 1;
    const S32 bottom = (S32)ModeDesiredY - 41;
    /* Screen holds the software bricks. Reveal the room picture through
       index 0 in Log, except while a modal needs its copy in Screen. */
    if (roomPicture && !flattened) {
        Box(0, ClipWindowYMin, right, 39, 0);
        Box(0, bottom, right, ClipWindowYMax, 0);
        return;
    }
    CopyBlock(0, ClipWindowYMin, right, 39, Screen, 0, ClipWindowYMin, Log);
    CopyBlock(0, bottom, right, ClipWindowYMax, Screen, 0, bottom, Log);
}

#endif /* CINEMA_RESTORE_H */

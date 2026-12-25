#include "HDSCENE.H"
#include "COMMON.H"
#include "CONFIG_FILE.H"

#include <GPU/GPURENDERER.H>
#include <GPU/RENDER_GL.H> /* GpuScene */

S32 HdScene = FALSE;
static S32 redraw = FALSE;

S32 HdScene_Available(void) {
    return GpuScene && GpuRenderer_HasPictures();
}

void HdScene_Toggle(void) {
    const T_SETTING *row = ConfigFile_Setting("HdScene");
    if (row)
        Settings_Cycle(row, *row->value, NULL);
}

void HdScene_Changed(S32 value) {
    (void)value;
    redraw = TRUE;
}

/* Only the main loop consumes the request, after the simulation has read
   FirstTime. A camera cut already draws the whole scene and keeps its rules. */
S32 HdScene_FrameMode(S32 mode) {
    const S32 repaint = redraw && mode == AFF_OBJETS_FLIP;
    redraw = FALSE;
    return repaint ? AFF_REPAINT_FLIP : mode;
}

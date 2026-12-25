/* Engine seams for the config and UI-input regressions. The held-key fixture
 * supplies physical key state; these stubs control console isolation without
 * linking the renderer or opening a controller.
 */
#include <string.h>
#include <SYSTEM/ADELINE_TYPES.H>
#include <GPU/GPURENDERER.H>
#include <GPU/RENDER_GL.H>
#include <SYSTEM/KEYBOARD.H>
#include <SVGA/DIRTYBOX.H>
#include <SVGA/SCREEN.H>

#include "CONSOLE/CONSOLE.H"
#include "CONFIG_FILE.H"
#include "HDSCENE.H"
#include "JOYSTICK.H"
#include "TOUCH_INPUT.H"

// --- Keyboard state MyGetInput() copies out ---------------------------------
S32 Key = 0;
S32 MyKey = 0;
S32 AsciiMode = 0;
S32 DemoSlide = 0;
U8 TabKeys[TABKEYS_NUM_KEYS];
int TestConsoleOpen = 0;
int TestConsoleSuppress = 0;
S32 TestTouchGameplay = 0;
int TestPresents = 0;
int TestStaticBoxes = 0;
bool AppActive = true;

S32 GpuScene = 0;
S32 TestPictures = 0;
S32 GpuRenderer_HasPictures(void) { return TestPictures; }
Console_CvarSetFn TestConsoleSet = NULL;
void *TestConsoleContext = NULL;
void Console_RegisterCvarCoerced(const char *name, void *, Console_CvarType type, Console_CvarSetFn set,
                                 void *ctx, const char *) {
    if (!strcmp(name, "hdscene") && type == CONSOLE_CVAR_BOOL) {
        TestConsoleSet = set;
        TestConsoleContext = ctx;
    }
}

const T_SETTING *ConfigFile_Setting(const char *key) {
    static const T_SETTING hd = {"HdScene", NULL, "hdscene", &HdScene, SETTING_OR_DEFAULT, FALSE, 0, 1,
                                 NULL, NULL, HdScene_Changed, NULL, NULL, SETTING_NOT_RECORDED, SETTING_BEFORE(FALSE)};
    return !strcmp(key, hd.key) ? &hd : NULL;
}

// --- Screen geometry the console's forced present reads ---------------------
U32 ModeDesiredX = 640;
U32 ModeDesiredY = 480;

extern "C" {
void BoxStaticAdd(S32, S32, S32, S32) { TestStaticBoxes++; }
void BoxUpdate(void) { TestPresents++; }
int Console_IsOpen(void) { return TestConsoleOpen; }
void Console_Update(void) {}
int Console_GetToggleScancode(void) { return 0; }
void Console_Pressed(int) {}
int Console_ShouldSuppressInputThisFrame(void) { return TestConsoleSuppress; }
int Console_InputIsolated(void) { return TestConsoleOpen || TestConsoleSuppress; }

void GetJoys(U32 *) {}
void TouchInput_SetGameplay(S32 gameplay) { TestTouchGameplay = gameplay; }
void TouchInput_EndGameplayPoll(void) {}
U32 JoystickFirstPressedScancode(void) { return 0; }
S32 Joystick_IsButtonScancode(U32) { return 0; }
}

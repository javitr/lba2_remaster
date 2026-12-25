#ifndef HDISLE_H
#define HDISLE_H

#include <3D/CAMERA.H>
#include <3D/X87REAL.H>
#include <3D/DATAMAT.H>
#include <GPU/GPURENDERER.H>
#include <string.h>

/* Save the live perspective before the horizon steps the camera. */
static inline void HdIsle_Camera(GpuIsleView *v, U32 factor) {
    v->eye[0] = (float)CameraX;
    v->eye[1] = (float)CameraY;
    v->eye[2] = (float)CameraZ;
    v->rotated[0] = (float)CameraXr;
    v->rotated[1] = (float)CameraYr;
    v->rotated[2] = (float)CameraZr;
    memcpy(v->rotation, &MatriceWorld.F.M11, sizeof v->rotation);
    v->centre[0] = (float)XCentre;
    v->centre[1] = (float)YCentre;
    v->ratio[0] = FRatioX;
    v->ratio[1] = FRatioY;
    v->nearZ = (float)NearClip;
    v->factor = (float)factor;
}

/* LongRotatePointF then LongProjectPoint3D. A GPU double can round
   factor * x the other way at an exact half-pixel on x87 hosts. */
static inline S32 HdIsle_Corner(const GpuIsleView *v, S32 x, float y, S32 z, float *out) {
    out[3] = y;
    if (y < -1.e10f)
        return FALSE;
    S32 r[3];
    for (S32 j = 0; j < 3; j++) {
        const float *m = v->rotation + j * 3;
        r[j] = X87Round((X87_REAL)x * m[0] + (X87_REAL)y * m[1] + (X87_REAL)z * m[2]) - (S32)v->rotated[j];
    }
    out[2] = (float)-r[2];
    if (out[2] < v->nearZ || r[2] >= 0)
        return FALSE;
    const X87_REAL scale = (X87_REAL)v->ratio[0] / -r[2];
    out[0] = (float)X87Round(r[0] * scale);
    out[1] = (float)X87Round(r[1] * scale * v->ratio[1]);
    return TRUE;
}

void HdIsle_Begin(void);
void HdIsle_End(void);
S32 HdIsle_Active(void);
void HdIsle_Cell(S32 x, S32 z);
S32 HdIsle_Decor(U32 body, S32 x, S32 y, S32 z, S32 beta);
void HdIsle_Shadow(void);
void HdIsle_Colour(void);

#endif

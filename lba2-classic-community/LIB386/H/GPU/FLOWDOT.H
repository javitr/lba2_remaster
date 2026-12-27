#ifndef LIB_GPU_FLOWDOT_H
#define LIB_GPU_FLOWDOT_H

#include <SYSTEM/ADELINE_TYPES.H>

// A flow's colours run along one bank of 16, so the bank decides for all its
// dots: red, orange, yellow and the flash colours are fire. Brown dust (1),
// sand (2) and the greys, greens and blues are not.
static inline bool FlowDot_IsSpark(U8 colour) {
    const U8 bank = colour >> 4;
    return bank == 4 || bank == 5 || bank == 6 || bank == 15;
}

// Horizontal motion is linear, so a moving dot gives its age in the same
// 20-unit steps as AnimParticleFlow. A vertical arc is ambiguous at any
// given height; use its launch direction in that case.
static inline S32 FlowDot_PreviousY(S32 y, S32 xFromOrigin, S32 zFromOrigin,
                                   S32 vx, S32 vy, S32 vz, S32 weight) {
    const S64 age = vx ? (S64)xFromOrigin / vx : vz ? (S64)zFromOrigin / vz : 0;
    const S64 previous = age - 1;
    return (S32)(y - vy + (weight * age * age) / 20 - (weight * previous * previous) / 20);
}

#endif

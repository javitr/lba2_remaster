#ifndef SHADOW_EDGE_H
#define SHADOW_EDGE_H

#include <SYSTEM/ADELINE_TYPES.H>

/* Bracket one projected footprint. Only software spans enter this hook.
   A true result means the hook owns shading that inclusive interval. */
void ShadowEdge_Begin(S32 cube, U32 time, S32 key, bool exterior, bool hero, U32 level);
bool ShadowEdge_Span(S32 left, S32 y, S32 right, S32 clipLeft, S32 clipRight);
void ShadowEdge_End(void);

#endif

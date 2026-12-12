#ifndef WATCOM_COMPAT_H
#define WATCOM_COMPAT_H

#ifndef _WIN32
#ifdef _FORTIFY_SOURCE
#undef _FORTIFY_SOURCE
#endif
#define _FORTIFY_SOURCE 0
#endif

#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>
#include <ctype.h>
#include <math.h>

/* Watcom-Modifikatoren fuer GCC/Clang/MSVC neutralisieren, damit alle
   Spiel-Einheiten einheitlich die Standard-Aufrufkonvention nutzen. */
#ifndef __far
#define __far
#endif
#ifndef _far
#define _far
#endif
#ifndef __near
#define __near
#endif
#ifndef _near
#define _near
#endif
#ifndef __interrupt
#define __interrupt
#endif
#ifndef _interrupt
#define _interrupt
#endif
#ifndef __loadds
#define __loadds
#endif
#ifndef __watcall
#define __watcall
#endif
#ifndef __based
#define __based(x)
#endif
#ifndef __segment
#define __segment unsigned short
#endif

#ifndef _disable
#define _disable() ((void)0)
#endif
#ifndef _enable
#define _enable() ((void)0)
#endif

/* Vereinheitliche __pascal und __stdcall im Spielcode auf __cdecl */
#ifdef __pascal
#undef __pascal
#endif
#define __pascal

#ifdef __stdcall
#undef __stdcall
#endif
#define __stdcall

#ifndef _WIN32
#ifndef __cdecl
#define __cdecl
#endif
#ifndef _cdecl
#define _cdecl
#endif
#ifndef __fastcall
#define __fastcall
#endif
#ifndef _fastcall
#define _fastcall
#endif
#endif

#ifndef FP_SEG
#define FP_SEG(p) ((unsigned short)(((uintptr_t)(p) >> 16) & 0xFFFF))
#endif
#ifndef FP_OFF
#define FP_OFF(p) ((unsigned int)(uintptr_t)(p))
#endif
#ifndef MK_FP
#define MK_FP(seg, off) ((void *)(((uintptr_t)(seg) << 4) + (uintptr_t)(off)))
#endif

#ifdef __cplusplus
extern "C" {
#endif
unsigned char *port_get_vram(void);
int port_inp(unsigned port);
int port_outp(unsigned port, int val);
unsigned short port_bios_keybrd(unsigned cmd);
void port_sound(unsigned freq);
void port_nosound(void);
void dsa_platform_run_pending_3d_actions(void);
#ifndef _WIN32
char *itoa(int val, char *buf, int radix);
int stricmp(const char *a, const char *b);
int strnicmp(const char *a, const char *b, size_t n);
#ifndef _lrotl
static inline unsigned long _lrotl(unsigned long val, int shift) {
    unsigned int s = (unsigned int)shift & 31u;
    uint32_t v = (uint32_t)val;
    return (unsigned long)((v << s) | (v >> ((32u - s) & 31u)));
}
#endif
#ifndef _lrotr
static inline unsigned long _lrotr(unsigned long val, int shift) {
    unsigned int s = (unsigned int)shift & 31u;
    uint32_t v = (uint32_t)val;
    return (unsigned long)((v >> s) | (v << ((32u - s) & 31u)));
}
#endif
#endif
#ifdef __cplusplus
}
#endif

/* Original-Compilerflag -zp1: 1-Byte-Struktur-Packing fuer alle Spielstrukturen */
#pragma pack(1)

#endif /* WATCOM_COMPAT_H */

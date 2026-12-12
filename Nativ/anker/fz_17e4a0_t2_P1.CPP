/* === Beschreibung (Katalog) ===
 * Einheit fz_17e4a0_t2 (0x180330 - 0x187aa1)
 *
 * Überblick
 * Diese Einheit enthält den 3D-Polygon-Clipper (f_180330, f_1803e4) der BRender-Rendering-Pipeline sowie die
 * nachgeschalteten handgeschriebenen Assembler-Dreiecks- und Polygon-Rasterizer (f_180bf4 bis f_187568), die
 * 3D-Polygone mit Perspektivprojektion, Schattierung und Texturierung in den Bildpuffer zeichnen.
 === Ende Beschreibung === */
// OPT -5r -oneatx -zp1 -s
// P1 1/2 gleich (C: f_180330 GLEICH bis auf Alignpad 8/16; f_1803e4 offen) + 13 ASM
// CC wcc386
// fz_17e4a0_t2.c (Schatten ueber Riva, Attic 1996) - Pass 1 BRender-Teil, Code 0x180330-0x187AA1
// f_180330 Vertex-Interpolation, f_1803e4 Polygon-Clipper. Rest (0x180C40..0x187AA1) handgeschriebener Assembler-Rasterizer.
#include <string.h>
#pragma inline_depth(0)
struct V { unsigned char fl; char b1; unsigned short s2; int i4; int u; int v; int x; int y; int z; int sx; int sy; int i24; };
extern struct V d_1c9330[];
extern struct V d_1c90d8[];
extern int d_1a9a78, d_1a9a7c, d_1a9a80, d_1a9a84, d_1a9a90, d_1a9a94, d_1a9a98, d_1a9a9c, d_1a9aa0, d_1a9aa4, d_1a9ad8, d_1a9adc;
int MD(int a, int b, int c);
#pragma aux MD = "imul ebx" "idiv ecx" parm [eax] [ebx] [ecx] modify exact [eax edx] value [eax];
int M0x(int a, int b, int c);
#pragma aux M0x = "imul ebx" "idiv ecx" parm [eax] [ebx] [ecx] modify exact [eax edx] value [eax];
int M0y(int a, int b, int c);
#pragma aux M0y = "imul ebx" "idiv ecx" parm [eax] [ebx] [ecx] modify [eax ebx ecx edx] value [eax];
int M1x(int a, int b, int c);
#pragma aux M1x = "imul ebx" "idiv ecx" parm [eax] [ecx] [ebx] modify exact [eax edx] value [eax];
int M1y(int a, int b, int c);
#pragma aux M1y = "imul ebx" "idiv ecx" parm [eax] [ecx] [ebx] modify [eax ebx ecx edx] value [eax];
int M2x(int a, int b, int c);
#pragma aux M2x = "imul ebx" "idiv ecx" parm [ebx] [eax] [ecx] modify exact [eax edx] value [eax];
int M2y(int a, int b, int c);
#pragma aux M2y = "imul ebx" "idiv ecx" parm [ebx] [eax] [ecx] modify [eax ebx ecx edx] value [eax];
int M3x(int a, int b, int c);
#pragma aux M3x = "imul ebx" "idiv ecx" parm [ecx] [eax] [ebx] modify exact [eax edx] value [eax];
int M3y(int a, int b, int c);
#pragma aux M3y = "imul ebx" "idiv ecx" parm [ecx] [eax] [ebx] modify [eax ebx ecx edx] value [eax];
int M4x(int a, int b, int c);
#pragma aux M4x = "imul ebx" "idiv ecx" parm [ebx] [ecx] [eax] modify exact [eax edx] value [eax];
int M4y(int a, int b, int c);
#pragma aux M4y = "imul ebx" "idiv ecx" parm [ebx] [ecx] [eax] modify [eax ebx ecx edx] value [eax];
int M5x(int a, int b, int c);
#pragma aux M5x = "imul ebx" "idiv ecx" parm [ecx] [ebx] [eax] modify exact [eax edx] value [eax];
int M5y(int a, int b, int c);
#pragma aux M5y = "imul ebx" "idiv ecx" parm [ecx] [ebx] [eax] modify [eax ebx ecx edx] value [eax];
int MD3(int a, int b, int c);
#pragma aux MD3 = "imul edx" "idiv ebx" parm [eax] [edx] [ebx] modify exact [eax edx] value [eax];
int FM(int a, int b);
#pragma aux FM = "imul ebx" "shrd eax,edx,16" parm [eax] [ebx] modify exact [eax edx] value [eax];
unsigned char f_16d2c9(int *p);
#pragma aux f_16d2c9 "*";
void f_180330(struct V *p1, struct V *p2, int p3, int p4);
int f_1803e4(int n);
#pragma aux f_180330 "*";
#pragma aux f_1803e4 "*";

#define MDX(a) M0y((a), p3, p4)
#define STEP(f) p2->f = p1->f + MDX(p1[1].f - p1->f);
//@ f_180330
/* === Beschreibung (Katalog) ===
 * - Adresse: 0x180330
 * - Aufgabe im Spiel: Interpoliert beim Clipping einer Polygonkante gegen eine Frustum-Ebene alle 3D-Koordinaten
 *   (x, y, z) und Texturkoordinaten (u, v) linear zwischen zwei benachbarten Eckpunkten (p1[0] und p1[1]) anhand
 *   des Bruchverhältnisses p3 / p4. Anschließend markiert die Funktion den neuen Schnittpunkt (p2) mit s2 =
 *   0xffff als noch nicht auf den Bildschirm projiziert und berechnet seine Clipping-Outcodes über f_16d2c9.
 * - Eingaben: Zeiger auf das aktuelle Kanten-Eckpunktpaar (p1), Zeiger auf den Ziel-Schnittpunkt (p2) sowie
 *   Zähler (p3) und Nenner (p4) des Schnittverhältnisses.
 * - Rückgabewert: Keiner (void).
 * - Wichtige Variablen:
 *   - Felder des Ziel-Vertex p2: x, y, z (3D-Raumkoordinaten), u, v (Texturkoordinaten), s2 (Projektions-Kennung
 *     0xffff) und fl (Frustum-Outcode-Bitmaske).
 === Ende Beschreibung === */
void f_180330(struct V *p1, struct V *p2, int p3, int p4)
{
    STEP(x)
    STEP(y)
    STEP(z)
    STEP(u)
    STEP(v)
    p2->s2 = 0xffff;
    p2->fl = f_16d2c9(&p2->x);
}

//@ f_1803e4
/* === Beschreibung (Katalog) ===
 * - Adresse: 0x1803e4
 * - Aufgabe im Spiel: Schneidet (clippt) ein Polygon mit n Eckpunkten im Wechsel zwischen den beiden globalen
 *   Vertex-Puffern d_1c9330 und d_1c90d8 nach dem Sutherland-Hodgman-Verfahren gegen alle sechs Ebenen des
 *   Sichtpyramidenstumpfs (Near 0x10, Far 0x20, Links 0x01, Rechts 0x02, Oben 0x04, Unten 0x08). Nach dem
 *   Clipping projiziert die Funktion alle neu entstandenen Schnittpunkte (s2 == 0xffff) auf die
 *   2D-Bildschirmkoordinaten (sx, sy) und begrenzt sie auf das zulässige Viewport-Rechteck (d_1a9a78 bis
 *   d_1a9a84).
 * - Eingaben: Die ursprüngliche Anzahl n der Eckpunkte des Polygons im Puffer d_1c9330.
 * - Rückgabewert: Die neue Anzahl der Eckpunkte nach dem Clipping (oder 0, falls das Polygon vollständig
 *   außerhalb des Sichtbereichs liegt).
 * - Wichtige Variablen:
 *   - Globale Ping-Pong-Puffer d_1c9330 und d_1c90d8: Halten die bis zu 14 Polygon-Eckpunkte während der sechs
 *     Clipping-Phasen.
 *   - Globale Frustum-Ebenenparameter (d_1a9ad8, d_1a9adc, d_1a9a90 bis d_1a9a9c) und Viewport-Grenzen (d_1a9a78
 *     bis d_1a9a84, d_1a9aa0, d_1a9aa4).
 *   - Lokale Outcode-Vereinigung (org) und Puffer-Umschalt-Flag (flag): Steuern, gegen welche Frustum-Ebenen
 *     tatsächlich geschnitten werden muss und in welchem Puffer das Endergebnis liegt.
 === Ende Beschreibung === */
int f_1803e4(int n)
{
    int flag;
    int org;
    if (n > 14) return n;
    flag = 1;
    org = 0;
    {
        int i = 0;
        struct V *q = d_1c9330;
        if (n > 0) {
            do { org |= q->fl; i++; q++; } while (i < n);
        }
    }
    if (org != 0) {
        if (org & 0x10) {
            struct V *d, *s;
            int c;
            if (n < 3) return 0;
            s = flag ? d_1c9330 : d_1c90d8;
            d = flag ? d_1c90d8 : d_1c9330;
            *(struct V *)((char *)s + ((n*5)<<3)) = *s;
            flag ^= 1;
            c = n + 1;
            n = 0;
            goto ab6_check1;
            do {
                int a, b;
                if (((s->fl ^ 0x10) & 0x10) != 0) {
                    if (++n > 14) return n;
                    *d++ = *s;
                }
                if ((s->fl ^ s[1].fl) & 0x10) {
                    a = d_1a9ad8 + s->z;
                    b = -(s[1].z - s->z);
                    if (a != 0 && b != 0) {
                        if (++n > 14) return n;
                        f_180330(s, d++, a, b);
                    }
                }
                s++;
ab6_check1: --c;
            } while(c!=0);
        }
        if (org & 0x20) {
            struct V *d, *s;
            int c;
            if (n < 3) return 0;
            s = flag ? d_1c9330 : d_1c90d8;
            d = flag ? d_1c90d8 : d_1c9330;
            *(struct V *)((char *)s + ((n*5)<<3)) = *s;
            flag ^= 1;
            c = n + 1;
            n = 0;
            goto ab6_check2;
            do {
                int a, b;
                if (((s->fl ^ 0x20) & 0x20) != 0) {
                    if (++n > 14) return n;
                    *d++ = *s;
                }
                if ((s[1].fl ^ s->fl) & 0x20) {
                    a = s->z + d_1a9adc;
                    b = -(s[1].z - s->z);
                    if (a != 0 && b != 0) {
                        if (++n > 14) return n;
                        f_180330(s, d++, a, b);
                    }
                }
                s++;
ab6_check2: --c;
            } while(c!=0);
        }
        if (org & 1) {
            struct V *d, *s;
            int c;
            if (n < 3) return 0;
            s = flag ? d_1c9330 : d_1c90d8;
            d = flag ? d_1c90d8 : d_1c9330;
            *(struct V *)((char *)s + ((n*5)<<3)) = *s;
            flag ^= 1;
            c = n + 1;
            n = 0;
            goto ab6_check3;
            do {
                int a, b;
                if (((s->fl ^ 1) & 1) != 0) {
                    if (++n > 14) return n;
                    *d++ = *s;
                }
                if ((s[1].fl ^ s->fl) & 1) {
                    int plane = d_1a9a94;
                    a = FM(s->z, plane) - s->x;
                    b = (s[1].x - s->x) - FM(s[1].z - s->z, plane);
                    if (a != 0 && b != 0) {
                        if (++n > 14) return n;
                        f_180330(s, d++, a, b);
                    }
                }
                s++;
ab6_check3: --c;
            } while(c!=0);
        }
        if (org & 2) {
            struct V *d, *s;
            int c;
            if (n < 3) return 0;
            s = flag ? d_1c9330 : d_1c90d8;
            d = flag ? d_1c90d8 : d_1c9330;
            *(struct V *)((char *)s + ((n*5)<<3)) = *s;
            flag ^= 1;
            c = n + 1;
            n = 0;
            goto ab6_check4;
            do {
                int a, b;
                if (((s->fl ^ 2) & 2) != 0) {
                    if (++n > 14) return n;
                    *d++ = *s;
                }
                if ((s[1].fl ^ s->fl) & 2) {
                    int plane = d_1a9a90;
                    a = FM(s->z, plane) - s->x;
                    b = (s[1].x - s->x) - FM(s[1].z - s->z, plane);
                    if (a != 0 && b != 0) {
                        if (++n > 14) return n;
                        f_180330(s, d++, a, b);
                    }
                }
                s++;
ab6_check4: --c;
            } while(c!=0);
        }
        if (org & 4) {
            struct V *s, *d;
            int c;
            if (n < 3) return 0;
            s = flag ? d_1c9330 : d_1c90d8;
            d = flag ? d_1c90d8 : d_1c9330;
            *(struct V *)((char *)s + ((n*5)<<3)) = *s;
            flag ^= 1;
            c = n + 1;
            n = 0;
            goto ab6_check5;
            do {
                int a, b;
                if (((s->fl ^ 4) & 4) != 0) {
                    if (++n > 14) return n;
                    *d++ = *s;
                }
                if ((s->fl ^ s[1].fl) & 4) {
                    int plane = d_1a9a98;
                    a = FM(s->z, plane) - s->y;
                    b = (s[1].y - s->y) - FM(s[1].z - s->z, plane);
                    if (a != 0 && b != 0) {
                        if (++n > 14) return n;
                        f_180330(s, d++, a, b);
                    }
                }
                s++;
ab6_check5: --c;
            } while(c!=0);
        }
        if (org & 8) {
            struct V *s, *d;
            int c;
            if (n < 3) return 0;
            s = flag ? d_1c9330 : d_1c90d8;
            d = flag ? d_1c90d8 : d_1c9330;
            *(struct V *)((char *)s + ((n*5)<<3)) = *s;
            flag ^= 1;
            c = n + 1;
            n = 0;
            goto ab6_check6;
            do {
                int a, b;
                if (((s->fl ^ 8) & 8) != 0) {
                    if (++n > 14) return n;
                    *d++ = *s;
                }
                if ((s->fl ^ s[1].fl) & 8) {
                    int plane = d_1a9a9c;
                    a = FM(s->z, plane) - s->y;
                    b = (s[1].y - s->y) - FM(s[1].z - s->z, plane);
                    if (a != 0 && b != 0) {
                        if (++n > 14) return n;
                        f_180330(s, d++, a, b);
                    }
                }
                s++;
ab6_check6: --c;
            } while(c!=0);
        }
    }
    if (flag != 1) memcpy(d_1c9330, d_1c90d8, n * 0x28);
    {
        int i = 0;
        struct V *v = d_1c9330;
        if (n > 0) {
            do {
                if (v->s2 == 0xffff) {
                    v->sx = MD3(d_1a9aa0, v->x, v->z);
                    v->sy = MD3(d_1a9aa4, v->y, v->z);
                    if (v->sx < d_1a9a78) v->sx = d_1a9a78;
                    else if (v->sx > d_1a9a7c) v->sx = d_1a9a7c;
                    if (v->sy < d_1a9a80) v->sy = d_1a9a80;
                    else if (v->sy > d_1a9a84) v->sy = d_1a9a84;
                }
                i++; v++;
            } while (i < n);
        }
    }
    return n;
}


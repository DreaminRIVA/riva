/* === Beschreibung (Katalog) ===
 * Einheit fz_199700_t2 (0x19c820 - 0x19d630)
 *
 * Überblick
 * Diese Einheit bildet den zweiten Teil des handgeschriebenen Assembler-Animations-/Video-Dekoders (0x19c820 bis
 * 0x19d630) und enthält die zentrale Steuer- und Dispatch-Funktion f_19c820 sowie weitere Delta-/Rasterizer- und
 * Paletten-Routinen (f_19ca43 bis f_19d560).
 === Ende Beschreibung === */
// OPT -4r -oneatx -zp1 -s -of -os
// P1 0/6 gleich (alle 6 handgeschriebener Assembler, nicht nachgebaut)
// CC wcc386
// fz_199700_t2 0x19C820-0x19D630: nur ASM, siehe fz_199700_t2.rest
//@ f_19c820
/* === Beschreibung (Katalog) ===
 * - Adresse: 0x19c820
 * - Aufgabe im Spiel: Initialisiert und steuert die Dekodierung eines komprimierten Video-/Animations-Frames:
 *   Sie richtet die vier Teilpuffer (d_1a9f00 bis d_1a9f0c) innerhalb des Arbeitsbereichs base ein, lädt das
 *   erste 32-Bit-Wort aus dem Bitstrom stream (mit Bitzähler d_1a9fc0 = 0x21), wählt anhand der Flags im
 *   Steuerblock control den passenden Satz von vier Dekoder-Routinen (d_1a9f50 bis d_1a9f5c aus fz_199700_t1)
 *   aus und arbeitet anschließend die Befehlsliste in control ab.
 * - Eingaben: Zeiger auf den komprimierten Bitstrom (stream), Basiszeiger des Arbeits-/Tabellenspeichers (base)
 *   und Zeiger auf den Steuerblock (control).
 * - Rückgabewert: Status- bzw. Ergebniswert des Dekodierlaufs.
 * - Wichtige Variablen:
 *   - Globale Teilpuffer-Zeiger d_1a9f00, d_1a9f04, d_1a9f08, d_1a9f0c und Basisadresse d_1a9fa4.
 *   - Globale Dekoder-Funktionszeiger d_1a9f50, d_1a9f54, d_1a9f58, d_1a9f5c sowie der Bitzähler d_1a9fc0.
 *   - Globale Blockparameter d_1a9f60 bis d_1a9f88 und Befehlszeiger d_1a9fa0.
 === Ende Beschreibung === */
#pragma aux f_19c820 "*" parm caller [] modify [eax ebx ecx edx ebp edi esi];
extern void f_199f40(void);
extern void f_199f90(void);
extern void f_19a2a0(void);
extern void f_19a2f0(void);
extern void f_19aab0(void);
extern void f_19ab00(void);
extern void f_19b9f0(void);
extern void f_19ba40(void);
extern void f_19bd30(void);
extern void f_19bd80(void);
extern void f_19c540(void);
extern void f_19c584(void);
extern void f_19c690(void);
extern void f_19c6e0(void);
extern unsigned d_1a9f00;
extern unsigned d_1a9f10;
extern unsigned d_1a9f04;
extern volatile unsigned d_1a9f08;
extern volatile unsigned d_1a9f0c;
extern unsigned d_1a9f44;
extern unsigned d_1a9f48;
extern unsigned d_1a9f4c;
extern unsigned d_1a9f50;
extern unsigned d_1a9f54;
extern unsigned d_1a9f58;
extern unsigned d_1a9f5c;
extern unsigned d_1a9f60;
extern unsigned d_1a9f64;
extern unsigned d_1a9f68;
extern unsigned d_1a9f6c;
extern unsigned d_1a9f70;
extern unsigned d_1a9f74;
extern unsigned d_1a9f78;
extern volatile unsigned d_1a9f80;
extern volatile unsigned d_1a9f84;
extern volatile unsigned d_1a9f88;
extern volatile unsigned d_1a9f9c;
extern void f_199e20_(void);
extern volatile unsigned d_1a9fa0;
extern volatile unsigned d_1a9fa4;
extern unsigned d_1a9fa8;
extern volatile unsigned d_1a9fac;
extern volatile unsigned char d_1a9fc0;
extern volatile unsigned short d_1a9fd0;
extern unsigned d_1a9fe0;
extern unsigned d_1aa0f0;
extern unsigned d_1aa0f4;
extern unsigned d_1aa0f8;
#define R8(a)  (*(unsigned char *)(a))
#define R16(a) (*(unsigned short *)(a))
#define R32(a) (*(unsigned *)(a))
typedef struct { unsigned v[4]; } G4;
// BLIND: f_19c820 hier komplett neu aus dem Original-Assembler schreiben (orig.sh fz_199700_t2 f_19c820).
// Die folgende Deklaration stammt aus einer alten Fassung und darf geaendert werden.
int f_19c820(unsigned *stream, unsigned char *base, unsigned char *control);


int f_19c820(unsigned *stream, unsigned char *base, unsigned char *control)
{
    unsigned *sp;
    unsigned *dp;
    unsigned char *cp;
    unsigned a, b, v;
    unsigned short op;
    int i;

    d_1a9fa4 = (unsigned)base;
    sp = (unsigned *)(base + 0x7410);
    dp = (unsigned *)&d_1a9f10;
    v = *sp++;
    d_1a9fd0 = (unsigned short)v;
    i = 4;
    do {
        G4 *gp = (G4 *)sp;
        G4 *gq = (G4 *)dp;
        *gq = *gp;
        a = gq->v[0];
        *(unsigned *)gq->v[1] = a;
        *(unsigned *)gq->v[2] = a;
        *(unsigned *)gq->v[3] = a;
        sp += 4; dp += 4;
    } while (--i);
    a = (unsigned)base + 0x10; d_1a9f00 = a;
    a += 0x2000; d_1a9f04 = a;
    a += 0x1000; d_1a9f08 = a;
    a += 0x4000; d_1a9f0c = a;

    cp = control;
    v = *stream++;
    d_1a9fc0 = 0x21;
    d_1a9fac = (cp[0] & 1) ^ 1;
    if (!(cp[1] & 1)) {
        if (d_1a9fac & 1) { d_1a9f50 = (unsigned)f_19ba40; d_1a9f54 = (unsigned)f_19bd80; d_1a9f58 = (unsigned)f_19c584; d_1a9f5c = (unsigned)f_19c6e0; }
        else { d_1a9f50 = (unsigned)f_19b9f0; d_1a9f54 = (unsigned)f_19bd30; d_1a9f58 = (unsigned)f_19c540; d_1a9f5c = (unsigned)f_19c690; }
        d_1a9fa8 = 0;
    } else {
        if (d_1a9fac & 1) { d_1a9f50 = (unsigned)f_199f90; d_1a9f54 = (unsigned)f_19a2f0; d_1a9f58 = (unsigned)f_19c584; d_1a9f5c = (unsigned)f_19ab00; }
        else { d_1a9f50 = (unsigned)f_199f40; d_1a9f54 = (unsigned)f_19a2a0; d_1a9f58 = (unsigned)f_19c540; d_1a9f5c = (unsigned)f_19aab0; }
        d_1a9fa8 = 1;
    }
    if (d_1a9fac & 1) {
        d_1a9f9c = *(unsigned *)(cp + 4);
        d_1a9f80 = *(unsigned short *)(cp + 8);
        cp += 10;
        d_1a9fa0 = (unsigned)cp;
        for (;;) {
            if (!(d_1a9fac & 1)) break;
            a = d_1a9fa0;
            cp = (unsigned char *)a;
            op = *(unsigned short *)cp;
            if (op >= 0xfffd) {
                if (op == 0xfffe) goto skip;
                if (op > 0xfffe) break;
                f_199e20_();
                if (d_1a9f70 != 0) break;
                continue;
            }
            ((void (*)(void))d_1a9f9c)();
skip:
            cp += 2;
            d_1a9f60 = R16(cp);
            a = R16(cp + 2);
            d_1a9f74 = a; d_1a9f68 = a;
            d_1a9f6c = *(unsigned short *)(cp + 4);
            d_1a9f84 = *(unsigned short *)(cp + 6);
            d_1a9f88 = *(unsigned short *)(cp + 8);
            cp += 10;
            d_1a9f70 = *(unsigned short *)(cp + 4);
            a = R32(cp);
            cp += 6;
            d_1a9fa0 = (unsigned)cp;
            cp = (unsigned char *)a;
            
        }
    }
    return (int)v;
}


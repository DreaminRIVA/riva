/* === Beschreibung (Katalog) ===
 * Einheit fz_199700_t1 (0x199700 - 0x19c820)
 *
 * Überblick
 * Diese Einheit enthält einen komplett in handgeschriebenem Assembler realisierten Bitstrom-, Animations- und
 * Videodekoder-Kernel (0x199700 bis 0x19c820, insgesamt 285 Assembler-Einsprungpunkte). Er umfasst die
 * Bitstrom-Dekompressionsroutinen (f_199700 bis f_199f10), die Dekoder-Schleifen für verschiedene Block- und
 * Darstellungsmodi (f_199f40 bis f_19ab00 sowie f_19b9f0 bis f_19c803) und eine große Anzahl kleiner
 * Bit-/Byte-Rotations- und Entpack-Mikrostubs (f_19ac43 bis f_19b9e4).
 === Ende Beschreibung === */
// P3 0/1 gleich (suche.py 26.10.2026, Basis fz_199700_t1_P1.CPP)
// ASM-Einheit: alle 285 Funktionen Handassembler, nicht nachgebaut (Einbau als .asm)
//@ f_199700
/* === Beschreibung (Katalog) ===
 * - Adresse: 0x199700 - 0x199aff
 * - Aufgabe im Spiel: Handgeschriebene Bitstrom-Dekompressionsroutinen, die aus einem 32-Bit-wortweise gelesenen
 *   Eingabestrom (esi) über ein Schieberegister (ebp) und den globalen Bitzähler d_1a9fc0 komprimierte Daten und
 *   Sprung-/Längen-Offsets in den Zielpuffer (edi) entpacken.
 * - Eingaben: Zeiger auf den komprimierten Bitstrom (esi), Zielpuffer (edi) und aktuelles Bit-Schieberegister
 *   (ebp).
 * - Rückgabewert: Keiner (modifiziert den Zielpuffer und die Registerzeiger).
 * - Wichtige Variablen:
 *   - Globaler Bitzähler d_1a9fc0: Zählt die verbleibenden Bits im aktuellen 32-Bit-Wort herunter, bevor das
 *     nächste Wort aus esi nachgeladen wird.
 === Ende Beschreibung === */
extern unsigned char d_1a9fc0;
void f_199700(unsigned *stream, unsigned *output, unsigned bits);
#pragma aux f_199700 "*" parm [esi] [edi] [ebp] modify [eax ebx ecx edx esi edi ebp];
void f_199700(unsigned *stream, unsigned *output, unsigned bits)
{
    // haelt die Registerzuteilung wie im Original
    unsigned char val;
    unsigned *c = (unsigned *)-2;
    unsigned d = 0x80000000;

    for (;;) {
        if (!--d_1a9fc0) {
            bits = *(volatile unsigned *)stream;
            stream++;
            (volatile unsigned char &)d_1a9fc0 = 0x20;
        }
        unsigned old = bits;
        bits >>= 1;
        if (old & 1) {
            if (c != (unsigned *)-2) {
                d -= (unsigned)c;
                c = output;
                output++;
                continue;
            }
            d -= (unsigned)output;
            *(unsigned char *)c = (unsigned char)d;
            output++;
            continue;
        }
        if (c == (unsigned *)-1) {
            return;
        }
        if (d_1a9fc0 >= (unsigned char)9) {
            unsigned tmp1 = bits;
            (unsigned char &)d_1a9fc0 -= 8;
            bits >>= 8;
            val = (unsigned char)tmp1;
        } else {
            unsigned char shift = d_1a9fc0;
            unsigned tmp = bits;
            (unsigned char &)d_1a9fc0 += 0x18;
            val = (unsigned char)tmp;
            tmp = *(unsigned *)stream;
            shift--;
            bits = tmp;
            tmp <<= shift;
            d = tmp - (unsigned)stream;
            shift -= 9;
            val |= (unsigned char)tmp;
            shift ^= 0xff;
            stream++;
            bits >>= shift;
            c = output;
        }
        *output = val;
        output++;
        if (c != (unsigned *)-2) {
            d = (unsigned)output;
            d -= (unsigned)c;
            *c = d;
        }
    }
}

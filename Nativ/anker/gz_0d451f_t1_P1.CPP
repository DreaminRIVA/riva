/* === Beschreibung (Katalog) ===
 * Einheit gz_0d451f_t1 (0x0D451F - 0x0D4720)
 *
 * Überblick
 * Die Einheit gz_0d451f_t1 enthält den CD-ROM-Durchsatzbenchmark (f_0d451f), der beim Start bzw. der
 * Laufwerksprüfung die Lesegeschwindigkeit des CD-ROM-Laufwerks misst, sowie zwei Getter-Funktionen für Felder
 * des Mus-Steuerobjekts (f_0d46cf, f_0d46f5).
 === Ende Beschreibung === */
// OPT -4r -od -zp1 -s
// gz_0d451f.cpp (Schatten über Riva, Attic 1996) - rekonstruiert 21.10.2026, Phase 4
// Code 0xD451F-0xD4720. Musik-Messung + zwei Getter (unoptimiertes Modul, Claude800 29.10.)
struct Mus { short f_0d3c();  };
void f_0d2f90(short a,short b);
void f_0d4070(Mus *m);
void f_0d3df6(Mus *m);
extern unsigned char d_1a96a4;
extern unsigned d_1c3914;
void *f_13d570(unsigned n);
void f_13d5d0(void *p);
void f_0d448c(short a, short b, void *p);
unsigned f_0d4394();
void f_0d3f25(Mus *m, short s);
struct M2 { char pad[0x3c]; short s3c; };
//@ f_0d451f
/* === Beschreibung (Katalog) ===
 * - Zweck im Spiel: Misst die Datenübertragungsrate des ermittelten CD-ROM-Laufwerks: Schaltet den Mauszeiger
 *   auf das Sanduhr-Symbol (f_0d2f90(5, 1)), stellt über f_0d3df6 sicher, dass die Spiel-CD eingelegt ist,
 *   bestimmt aus dem ersten Zeichen des CD-Pfads d_1a96a4 die Laufwerksnummer c (0 = A, 3 = D), reserviert einen
 *   24-KB-Testpuffer (sz = 0x6000 über f_13d570), liest in einer zeitgesteuerten Schleife (f_0d4394, Systemtimer
 *   d_1c3914) wiederholt Sektoren über f_0d448c von der CD und berechnet daraus einen auf 0..127 (0x7f)
 *   begrenzten Geschwindigkeitskennwert res.
 * - Eingaben:
 *   - p1 (Zeiger auf das Mus-/CD-Steuerobjekt M2).
 *   - p2 (Messdauer-Intervall für lim = a + p2 + 1).
 *   - p3 (Unbenutzter Parameter).
 * - Rückgabewert: unsigned char - Ermittelter CD-ROM-Geschwindigkeitskennwert (0..0x7f).
 * - Wichtige Variablen:
 *   - c (Nullbasierter Laufwerksindex 0..25, berechnet aus dem Laufwerksbuchstaben in d_1a96a4).
 *   - buf (Temporärer 24-KB-Lesepuffer).
 *   - n (Anzahl der im Messfenster gelesenen 24-KB-Blöcke).
 *   - res (Berechneter Durchsatzwert, gekappt auf 0x7f).
 === Ende Beschreibung === */
unsigned char f_0d451f(M2 *p1, int p2, int p3)
{

  unsigned char c;
  void *buf;
  unsigned x1;
  unsigned sz;
  unsigned res;
  unsigned x2;
  int one;
  res=0; x1=0; sz=0x6000; x2=0; one=1;

  f_0d2f90(5,(short)(one & 0xffff));
  f_0d4070((Mus*)p1);
  f_0d3df6((Mus*)p1);
  c = d_1a96a4;
  if (c < 0x61) c += 0x20;
  c -= 0x61;
  buf = f_13d570(sz);
  if (buf) {
    unsigned a, lim, b, n;
    unsigned t;
    f_0d448c(c, sz >> 11, buf);
    a = f_0d4394();
    lim = a + p2 + 1;
    b = 0; n = 0;
    t = d_1c3914;
    do { if (f_0d4394() - 1 == a) break; } while (t + 0x14 != d_1c3914);
    t = d_1c3914;
    do {
      f_0d448c(c, sz >> 11, buf);
      n++;
      b = f_0d4394();
      if (n >= 100 && b <= a) { res = n * sz * 0xb6 / ((d_1c3914 - t) * 100000); break; }
    } while (b < lim);
    if (res == 0) res = n * sz / 50000;
    if (res > 0x7f) res = 0x7f;
    f_13d5d0(buf);
  } else res = 0;
  f_0d3f25((Mus*)p1, p1->s3c);
  { int one2=1;
    f_0d2f90(0,(short)(one2 & 0xffff)); }
  return res;
}

//@ f_0d46cf
/* === Beschreibung (Katalog) ===
 * - Zweck im Spiel: Gibt das 32-Bit-Status-/Konfigurationsfeld bei Offset +0x50 des Mus-Objekts p zurück.
 * - Eingaben:
 *   - p (Zeiger auf das Mus-Objekt).
 * - Rückgabewert: int - Wert bei *(int *)(p + 0x50).
 * - Wichtige Variablen: Keine.
 === Ende Beschreibung === */
int f_0d46cf(char *p)
{
  return *(int *)(p + 0x50);
}

//@ f_0d46f5
/* === Beschreibung (Katalog) ===
 * - Zweck im Spiel: Gibt das 32-Bit-Bereitschaftsfeld bei Offset +0x4c (i4c) des Mus-Objekts p zurück.
 * - Eingaben:
 *   - p (Zeiger auf das Mus-Objekt).
 * - Rückgabewert: int - Wert bei *(int *)(p + 0x4c).
 * - Wichtige Variablen: Keine.
 === Ende Beschreibung === */
int f_0d46f5(char *p)
{
  return *(int *)(p + 0x4c);
}

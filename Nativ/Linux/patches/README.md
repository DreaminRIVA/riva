# Portkorrekturen Linux-Port

`tools/prepare_sources.py` wendet diese Quellpatches nach der Watcom-Umwandlung an (gleiches Verfahren wie im Windows-Port, Kontext muss exakt passen).

- Die übrigen 19 Patches sind identisch mit denen des Windows-Ports (Beschreibung im Windows-Port unter `patches/README.md`). Linux-eigen sind nur die drei folgenden:
- `tdmalloc_neu.patch`: wie im Windows-Port (Szenendatei über `f_15e469`), unter Linux aber über die Port-Dateifunktionen `f_1452bc`/`f_15e65b`/`f_15e836` statt `FILE *`-Aufrufen; leere Szenendateien früher Port-Spielstände werden übersprungen.
- `fz_15689d_t1.patch`: `d_1a9ba0`/`d_1a9ba4` als `unsigned char` statt `int` deklariert.
- `gz_133de0_t3.patch`: `f_134030` liefert `int` statt `short`.

Plattform-Zusatzheader stehen in `inc_extra/` (`io.h`, erweitertes `watcom_compat.h`) und ersetzen beim Vorbereiten die erzeugten Fassungen.

K115, 12.12.2026: Diese Patches wurden aus dem bisherigen Linux-Arbeitsstand `src/` abgeleitet. Eine frische Vorbereitung aus `Quelle/` ergibt `src/` MD5-gleich mit diesem Stand.

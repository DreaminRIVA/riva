# Nativen Windows-Port selbst bauen

Diese Anleitung gilt für einen frischen Klon des Repos `riva`. Gebraucht werden nur der Repo-Inhalt und die eigene Installation von *DSA 3: Schatten über Riva* (GOG *Realms of Arkania 3* bzw. V1.12). Das Ergebnis ist bis auf PE-Zeitstempel und PE-Prüfsumme bytegleich mit den veröffentlichten EXEs.

## Voraussetzungen

| Was | Version / Hinweis |
| --- | --- |
| Windows 10 oder 11 (64 Bit) | Gebaut wird mit dem Windows-Compiler, auch wenn man aus WSL startet. |
| Python | 3.10 oder neuer. Entweder Windows-Python (`py`/`python`) oder `python3` in WSL. |
| TDM-GCC | **9.2.0, 64 Bit mit 32-Bit-Unterstützung** (`gcc --version` zeigt `gcc.exe (tdm64-1) 9.2.0`). Installer `tdm64-gcc-9.2.0.exe` von der TDM-GCC-Seite (Standardordner `C:\TDM-GCC-64`) oder als Teil von Embarcadero Dev-C++ 6.3 (`C:\Program Files (x86)\Embarcadero\Dev-Cpp\TDM-GCC-64`). Mit einem anderen GCC läuft der Port vermutlich auch, ist aber nicht bytegleich. |
| Eigene `RIVA.EXE` | 2.477.899 Bytes, MD5 `fb8f5fc3ba5454c7344c17aaf362de35` (GOG-Fassung). |

Nicht nötig: Watcom, DOSBox, SDL2-DLLs. Den Linux-Port beschreibt `Nativ/Linux/BAUEN.md`. SDL2-Ersatz (`third_party/SDL2`) und `stb_vorbis` liegen im Repo.

## Woher kommen die Spieldaten?

Der Bau liest aus der eigenen `RIVA.EXE` nur den Aufbau des Datensegments (Symbole und Relokationen). In die EXE gelangt kein einziges Originalbyte. Die Daten lädt der Port erst beim Spielstart aus der Installation des Spielers.

`bauen_port.py` sucht die `RIVA.EXE` in dieser Reihenfolge:

1. `--riva-exe PFAD`
2. `Original\RIVA.EXE` im Repo (neben `Nativ\`)
3. `Build\RIVA.EXE` im Repo
4. Ordner aus `SPIELPFAD.txt` im Repo
5. GOG-Standardordner, z. B. `C:\Program Files (x86)\GOG Galaxy\Games\Realms of Arkania 3`

## Bauen

Aus dem Repo-Ordner (dort, wo `Quelle\`, `Bauen\` und `Nativ\` liegen):

```bat
py Nativ\bauen_port.py
```

oder aus WSL:

```bash
python3 Nativ/bauen_port.py
```

Liegt TDM-GCC nicht an einem der Standardorte: `--mingw "D:\Pfad\TDM-GCC-64\bin"` angeben oder die Umgebungsvariable `RIVA_MINGW` setzen.

Weitere Schalter: `--fix 0|1|2|alle` (Standard `alle`), `--riva-exe PFAD`, `--no-prepare`, `--quellen-erzwingen`.

## Was passiert

1. `tools/prepare_sources.py` erzeugt `Nativ/src/` (576 Einheiten): die 571 Einheiten aus `Quelle/cpp`, die fünf C++-Anker aus `Nativ/anker/`, Watcom-Eigenheiten in Standard-C++ übersetzt, danach die Portkorrekturen aus `Nativ/patches/` (Kontext muss exakt passen, sonst Abbruch). Weicht eine schon vorhandene Datei in `Nativ/src/cpp` vom neu erzeugten Stand ab, bricht der Schritt ab, statt sie zu überschreiben.
2. `tools/gen_data.py` erzeugt aus der `RIVA.EXE` den Reservierungsblock des Datensegments (`riva_dgroup.S`, 0 Originalbytes).
3. Alle Einheiten werden mit `g++ -m32 -mabi=sysv -std=gnu++98 -fpermissive -funsigned-char -O1` in drei Fix-Stufen übersetzt (`FIX_BUGS=0/1/2`), `tools/normalize_objs.py` gleicht die Symbolnamen an.
4. Plattformschicht (`platform/`), SDL2-Ersatz und `stb_vorbis` werden übersetzt und gelinkt. Zwei feste Erzeugnisse kommen aus `Nativ/generated/` (Funktionsnamen für das Absturzprotokoll, DOS/4GW-Nullseite für den Endkampf).

Arbeitsordner: `Nativ\arbeit\build`. Ergebnis in `Nativ\build\`:

| Datei | Fix-Stufe |
| --- | --- |
| `RIVA_PORT_ORIG.EXE` | `FIX_BUGS=0`, Originalverhalten |
| `RIVA_PORT_WICHTIG.EXE` | `FIX_BUGS=1`, wichtige Fehlerkorrekturen |
| `RIVA_PORT_ALLES.EXE` | `FIX_BUGS=2`, alle Fehlerkorrekturen |
| `RIVA_PORT.EXE` | Kopie von `RIVA_PORT_WICHTIG.EXE` |

Ein erster Bau dauert je nach Rechner etwa 5 bis 15 Minuten. Danach werden nur geänderte Einheiten neu übersetzt.

## Prüfen

Vergleich mit den EXEs aus dem Release-Paket (`Riva_Nativ_1.0_Test.zip`, Ordner `bin`):

```bat
py Nativ\tools\exe_vergleich.py Nativ\build C:\Pfad\zum\entpackten\Riva_Nativ\bin
```

Erwartet: dreimal `GLEICH (bis auf PE-Zeitstempel/Pruefsumme)`.

Optional die Rechteprüfung (kein 64-Byte-Fenster aus der `RIVA.EXE` in den gebauten EXEs; braucht `Original\RIVA.EXE`):

```bat
py Nativ\tools\pruefe_port_rechte.py --exe-dir Nativ\build
```

## Spielen mit der eigenen EXE

Die Startdateien `Nativ\Riva_starten_*.bat` finden die EXEs in `Nativ\build\` von selbst (zuerst wird `bin\` gesucht, dann `build\`). Details stehen in `START_HIER.md`.

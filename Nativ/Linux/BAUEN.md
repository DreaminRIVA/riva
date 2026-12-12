# Linux-Port selbst bauen

Diese Anleitung gilt für einen frischen Klon des Repos `riva`. Der Linux-Port liegt unter `Nativ/Linux/` und nutzt `Quelle/`, `Bauen/baustand.tgz`, `Nativ/anker/` und `Nativ/generated/` mit. Gebraucht werden nur der Repo-Inhalt und die eigene `RIVA.EXE` von *DSA 3: Schatten über Riva* (GOG *Realms of Arkania 3* bzw. V1.12).

## Voraussetzungen

| Was | Version / Hinweis |
| --- | --- |
| Linux x86_64 (auch WSL) | 32-Bit-Bau mit `-m32`. |
| Python | 3.10 oder neuer (`python3`). |
| GCC mit 32-Bit-Unterstützung | z. B. Debian/Ubuntu: `gcc-multilib g++-multilib`. Das Paket 1.0.1 wurde mit Ubuntu-GCC 15.2.0 (`15.2.0-16ubuntu1`, `gcc-15-multilib`, `g++-15-multilib`) gebaut. |
| SDL2 für i386 | z. B. `libsdl2-dev:i386` (Paket 1.0.1: SDL2 2.32.10 aus Ubuntu 26.04). |
| Eigene `RIVA.EXE` | 2.477.899 Bytes, MD5 `fb8f5fc3ba5454c7344c17aaf362de35`, nach `Original/RIVA.EXE` im Repo kopieren. |

## Bauen

Aus dem Repo-Ordner:

```bash
cp "/pfad/zu/Realms of Arkania 3/RIVA.EXE" Original/RIVA.EXE
python3 Nativ/Linux/bauen_port.py --linux --build-dir /tmp/riva_bau --out-dir Nativ/Linux/build
```

1. `tools/prepare_sources.py` erzeugt `Nativ/Linux/src/` aus `Quelle/`, `Nativ/anker/`, den Linux-Patches in `Nativ/Linux/patches/` und den Zusatzheadern in `Nativ/Linux/inc_extra/`.
2. `tools/gen_data.py` erzeugt aus der `RIVA.EXE` den Reservierungsblock des Datensegments (0 Originalbytes).
3. Alle 576 Einheiten werden in drei Fix-Stufen übersetzt, dazu die Plattformschicht (`platform/`) und `stb_vorbis`.
4. Gelinkt wird mit den Schaltern aus `link_linux.rsp` (schreibt das Skript in den Bauordner):
   - Lader fest `/lib/ld-linux.so.2` (Standardort der 32-Bit-glibc),
   - Suchpfad (RPATH) nur `$ORIGIN/../lib:$ORIGIN/lib`, also der Ordner `lib/` des Pakets,
   - `-rpath-link` (nur für den Linker) auf den Ordner, in dem der Compiler `libSDL2.so` findet.
   Nach dem Linken bricht `bauen_port.py` ab, wenn Lader oder RPATH einen anderen Pfad enthalten (z. B. `/tmp/...` einer ausgepackten Toolchain).

Ein leerer `--build-dir` ergibt einen vollständig frischen Bau. Ohne `--build-dir` wird `~/.cache/riva_linux_build` weiterverwendet; geänderte Schalter übersetzen dort die 576 Einheiten neu, die Plattformdateien `riva_3d_brender.cpp` und `stb_vorbis.c` aber nur nach Dateizeit. Für ein Paket deshalb immer einen leeren Bauordner nehmen.

Ergebnis im `--out-dir`: `RIVA_PORT_ORIG`, `RIVA_PORT_WICHTIG`, `RIVA_PORT_ALLES`, `RIVA_PORT` (= WICHTIG). Weitere Schalter: `--fix 0|1|2|alle`, `--no-prepare`, `--release-kopieren` (zusätzlich nach `release/bin/`).

## Paket schnüren

```bash
python3 Nativ/Linux/tools/paket_linux.py --bin-ordner Nativ/Linux/build --ziel /tmp/riva_paket --tar DSA3_Riva_Linux_x86.tar.gz
```

- Kopiert Startskripte und Texte, die vier Programme nach `bin/` und sammelt die Bibliotheken ein: alles, was die Programme und `libSDL2` nach sich ziehen (SDL2, X11, Wayland, PulseAudio, ALSA, libstdc++, libgcc_s …, Dateiname = SONAME) nach `lib/`, die 32-Bit-glibc mit Lader nach `lib/glibc/`.
- `lib/glibc/` liegt absichtlich nicht im RPATH: Die Startskripte starten das Programm über `lib/glibc/ld-linux.so.2 --library-path lib/glibc:lib`. So braucht das Spiel keine 32-Bit-Pakete des Systems und läuft auch mit älterer System-glibc. Wer die System-glibc nutzen will: `RIVA_SYSTEM_GLIBC=1` oder `bin/RIVA_PORT_*` direkt starten (dann 32-Bit-glibc ab 2.38 nötig).
- Einzige Änderung an fremden Bibliotheken: der feste Suchpfad von `libpulse.so.0` (`/usr/lib/i386-linux-gnu/pulseaudio`) wird auf `$ORIGIN` umgeschrieben, damit `libpulsecommon` aus `lib/` kommt.
- `lib/BIBLIOTHEKEN.txt` nennt Bibliothek, Ubuntu-Paket und Version, `lib/lizenzen/` enthält die Copyright-Dateien der Pakete.
- Das tar.gz ist reproduzierbar (Eigentümer 0/0, feste Zeit, sortiert).

## Prüfen

```bash
python3 Nativ/Linux/tools/pruefe_linux_paket.py start   --tar DSA3_Riva_Linux_x86.tar.gz --spiel KOPIE_DES_SPIELORDNERS --aus /tmp/p1
python3 Nativ/Linux/tools/pruefe_linux_paket.py replays --tar DSA3_Riva_Linux_x86.tar.gz --spiel KOPIE_DES_SPIELORDNERS --aus /tmp/p2
python3 Nativ/Linux/tools/pruefe_linux_paket.py rechte  --tar DSA3_Riva_Linux_x86.tar.gz --riva-exe Original/RIVA.EXE --aus /tmp/p3
```

`start`, `ldd` und `replays` laufen in einer bubblewrap-Sandbox (`bwrap`): `/tmp`, `/home`, `/mnt` leer, Umgebung geleert, Paket frisch entpackt, Spielordner schreibgeschützt. Mit `--system-glibc ORDNER` bekommt die Sandbox eine 32-Bit-glibc wie nach `apt install libc6-i386`, ohne hat sie gar keine 32-Bit-Bibliotheken. `--anzeige` reicht X-Server und PulseAudio hinein, sonst laufen SDL-Dummy-Treiber. `replays` spielt die 12 Läufe aus `tests/*.rpl` (drei Fix-Stufen) und vergleicht sie mit `--windows-exe-ordner` gegen den Windows-Port. `rechte` prüft die Programme gegen jedes 64-Byte-Fenster der `RIVA.EXE` (Soll: 0) und die übrigen Dateien gegen die nicht-trivialen Fenster.

## Bytegleichheit

- Zwei frische Bauten mit derselben Toolchain sind bytegleich (geprüft: Bau aus dem Repo-Klon = Bau im Arbeitsordner, alle vier Programme gleich MD5). Mit dem GCC und SDL2 der eigenen Distribution entsteht ein Programm mit anderen Bytes.
- Paket 1.0 (19.11.2026) war ein schrittweise gewachsener Bau (180 Einheiten und das BRender-Objekt ohne die später ergänzten Schalter `-maccumulate-outgoing-args -fstore-merging -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=0 -fno-stack-protector`) mit dem Lader einer ausgepackten Bau-Toolchain unter `/tmp` (lief deshalb nur dort, wo diese Toolchain lag). Paket 1.0.1 ist ein frischer, einheitlicher Bau aus diesem Quelltext.
- 1.0.1 behebt außerdem einen Absturz in der Kanalisation (BRender-Beleuchtung `f_1735c4`): In `platform/riva_3d_brender.cpp` fehlten nach zwei Funktionen die `#undef` für `local_3c/38/34`, wodurch `int local_34;` in `f_173374` zu einem Feld mit 2 Elementen wurde (undefiniertes Verhalten).

## Spielen mit dem eigenen Build

Die Startskripte (`Riva_starten_*.sh`, `start_riva.sh`) in `Nativ/Linux/` suchen die Programme in `bin/`, dann in `build/`. Ohne `lib/glibc/` starten sie das Programm direkt (dann gilt die System-glibc). Spielpfad und Bedienung: `LIESMICH_LINUX.txt` und `START_HIER.md`.

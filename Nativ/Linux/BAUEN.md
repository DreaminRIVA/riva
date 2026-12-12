# Linux-Port selbst bauen

Diese Anleitung gilt für einen frischen Klon des Repos `riva`. Der Linux-Port liegt unter `Nativ/Linux/` und nutzt `Quelle/`, `Bauen/baustand.tgz`, `Nativ/anker/` und `Nativ/generated/` mit. Gebraucht werden nur der Repo-Inhalt und die eigene `RIVA.EXE` von *DSA 3: Schatten über Riva* (GOG *Realms of Arkania 3* bzw. V1.12).

## Voraussetzungen

| Was | Version / Hinweis |
| --- | --- |
| Linux x86_64 (auch WSL) | 32-Bit-Bau mit `-m32`. |
| Python | 3.10 oder neuer (`python3`). |
| GCC mit 32-Bit-Unterstützung | z. B. Debian/Ubuntu: `gcc-multilib g++-multilib`. Die veröffentlichten Programme wurden mit Ubuntu-GCC 15.2.0 (`15.2.0-16ubuntu1`, Pakete `gcc-15-multilib`, `g++-15-multilib`) gebaut. |
| SDL2 für i386 | z. B. `libsdl2-dev:i386` (veröffentlicht: SDL2 2.32.10). |
| Eigene `RIVA.EXE` | 2.477.899 Bytes, MD5 `fb8f5fc3ba5454c7344c17aaf362de35`, nach `Original/RIVA.EXE` im Repo kopieren. |

## Bauen

Aus dem Repo-Ordner:

```bash
cp "/pfad/zu/Realms of Arkania 3/RIVA.EXE" Original/RIVA.EXE
python3 Nativ/Linux/bauen_port.py --linux
```

1. `tools/prepare_sources.py` erzeugt `Nativ/Linux/src/` aus `Quelle/`, `Nativ/anker/`, den Linux-Patches in `Nativ/Linux/patches/` und den Zusatzheadern in `Nativ/Linux/inc_extra/`.
2. `tools/gen_data.py` erzeugt aus der `RIVA.EXE` den Reservierungsblock des Datensegments (0 Originalbytes).
3. Alle 576 Einheiten werden in drei Fix-Stufen übersetzt und gegen das System-SDL2 gelinkt.

Arbeitsordner: `~/.cache/riva_linux_build` (änderbar mit `--build-dir`). Ergebnis in `Nativ/Linux/build/`: `RIVA_PORT_ORIG`, `RIVA_PORT_WICHTIG`, `RIVA_PORT_ALLES`, `RIVA_PORT` (= WICHTIG). Mit `--release-kopieren` landen sie zusätzlich in `release/bin/`.

Weitere Schalter: `--fix 0|1|2|alle`, `--no-prepare`, `--out-dir`.

## Bytegleichheit

- Zwei frische Bauten mit derselben Toolchain sind bytegleich (geprüft: Bau aus dem Repo-Klon = Bau im Arbeitsordner, alle vier Programme gleich MD5).
- Mit dem veröffentlichten Linux-Paket 1.0 (`DSA3_Riva_Linux_x86.tar.gz`) ist ein frischer Bau **nicht** bytegleich. Dieses Paket stammt aus einem schrittweisen Bau, in dem 180 der 576 Einheiten noch ohne die später ergänzten Schalter `-maccumulate-outgoing-args -fstore-merging -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=0 -fno-stack-protector` übersetzt waren. Ein frischer Bau übersetzt alle Einheiten einheitlich mit diesen Schaltern.
- Die veröffentlichten Programme wurden mit einer ausgepackten Ubuntu-Toolchain unter `/tmp/linux_tc` gebaut (GCC 15.2.0, SDL2 2.32.10); deshalb steht dieser Pfad als `rpath` in den Programmen. Mit dem GCC und SDL2 der eigenen Distribution entsteht ein Programm mit anderen Bytes.
- Stand 12.12.2026: Der frische Bau ist gebaut und auf Originalbytes geprüft (0 Treffer im 64-Byte-Fenster), aber noch nicht im Spiel getestet.

## Spielen mit dem eigenen Build

Die Startskripte (`Riva_starten_*.sh`, `start_riva.sh`) in `Nativ/Linux/` suchen die Programme in `bin/`, dann in `build/`. Spielpfad und Bedienung: `LIESMICH_LINUX.txt` und `START_HIER.md`.

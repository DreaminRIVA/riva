#!/usr/bin/env python3
"""
paket_linux.py (K116, 12.12.2026) - schnuert das Linux-Paket DSA3_Riva_Linux_x86.tar.gz.

Aufbau des Pakets (wie 1.0, Ordner lib/ erweitert):
  bin/RIVA_PORT, RIVA_PORT_ORIG, RIVA_PORT_WICHTIG, RIVA_PORT_ALLES   (32-Bit-ELF, Lader /lib/ld-linux.so.2,
                                                                       RPATH $ORIGIN/../lib:$ORIGIN/lib)
  lib/       libSDL2, libstdc++, libgcc_s und alles, was sie nach sich ziehen (ohne glibc), Dateiname = SONAME
  lib/glibc/ 32-Bit-glibc mit Lader ld-linux.so.2; die Startskripte starten das Programm ueber diesen Lader,
             damit das Paket ohne 32-Bit-Pakete des Systems und mit aelterer System-glibc laeuft.
             Liegt bewusst NICHT im RPATH (sonst mischte der System-Lader eine fremde libc ein).
  lib/lizenzen/  Copyright-Dateien der Ubuntu-Pakete, aus denen die Bibliotheken stammen
  lib/BIBLIOTHEKEN.txt  Liste: Bibliothek, Paket, Version
  Startskripte, LIESMICH_LINUX.txt, Probenlog/ ... aus release/

Die Bibliotheken werden dort gesucht, wo der Compiler libSDL2.so findet (g++ -m32 -print-file-name=...),
bzw. in --lib-ordner. Ein fester RUNPATH einer Bibliothek (libpulse: /usr/lib/i386-linux-gnu/pulseaudio)
wird in der Paketkopie auf $ORIGIN umgeschrieben (gleiche Stelle, mit Nullbytes aufgefuellt).

Aufruf:
  python3 tools/paket_linux.py --bin-ordner BAUAUSGABE --ziel ORDNER [--tar DATEI.tar.gz]
"""
from __future__ import annotations

import argparse
import gzip
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile

PORT_DIR = Path(__file__).resolve().parents[1]
PROGRAMME = ["RIVA_PORT", "RIVA_PORT_ORIG", "RIVA_PORT_WICHTIG", "RIVA_PORT_ALLES"]
GLIBC = {"ld-linux.so.2", "libc.so.6", "libm.so.6", "libpthread.so.0", "libdl.so.2", "librt.so.1",
         "libresolv.so.2", "libutil.so.1", "libanl.so.1", "libmvec.so.1"}
# Kleine Stummel-Bibliotheken der glibc, die aeltere Systembibliotheken (z. B. GL-Treiber) noch verlangen
GLIBC_ZUSATZ = ["libpthread.so.0", "libdl.so.2", "librt.so.1"]
# SONAME -> Ubuntu-Paket (fuer Lizenz und Version)
PAKETE = {
    "libSDL2-2.0.so.0": "libsdl2-2.0-0", "libasound.so.2": "libasound2t64", "libpulse.so.0": "libpulse0",
    "libpulsecommon-17.0.so": "libpulse0", "libsamplerate.so.0": "libsamplerate0", "libX11.so.6": "libx11-6",
    "libX11-xcb.so.1": "libx11-xcb1", "libXext.so.6": "libxext6", "libXcursor.so.1": "libxcursor1",
    "libXi.so.6": "libxi6", "libXfixes.so.3": "libxfixes3", "libXrandr.so.2": "libxrandr2",
    "libXss.so.1": "libxss1", "libXrender.so.1": "libxrender1", "libXau.so.6": "libxau6",
    "libXdmcp.so.6": "libxdmcp6", "libxcb.so.1": "libxcb1", "libdrm.so.2": "libdrm2", "libgbm.so.1": "libgbm1",
    "libwayland-egl.so.1": "libwayland-egl1", "libwayland-client.so.0": "libwayland-client0",
    "libwayland-cursor.so.0": "libwayland-cursor0", "libxkbcommon.so.0": "libxkbcommon0",
    "libdecor-0.so.0": "libdecor-0-0", "libdbus-1.so.3": "libdbus-1-3", "libexpat.so.1": "libexpat1",
    "libffi.so.8": "libffi8", "libsndfile.so.1": "libsndfile1", "libsystemd.so.0": "libsystemd0",
    "libasyncns.so.0": "libasyncns0", "libapparmor.so.1": "libapparmor1", "libFLAC.so.14": "libflac14",
    "libvorbis.so.0": "libvorbis0a", "libvorbisenc.so.2": "libvorbisenc2", "libopus.so.0": "libopus0",
    "libogg.so.0": "libogg0", "libmpg123.so.0": "libmpg123-0t64", "libmp3lame.so.0": "libmp3lame0",
    "libgcc_s.so.1": "lib32gcc-s1", "libstdc++.so.6": "lib32stdc++6", "glibc": "libc6-i386",
}
FESTE_ZEIT = 1765497600  # 12.12.2025 00:00 UTC: feste mtime im tar, damit gleiche Eingaben gleiches Paket geben


def elf_dynamik(pfad: Path) -> tuple[list[str], list[tuple[int, str]]]:
    """NEEDED-Liste und (Dateiposition, Text) aller RPATH/RUNPATH-Eintraege einer ELF32-Datei."""
    d = pfad.read_bytes()
    if d[:4] != b"\x7fELF" or d[4] != 1:
        raise SystemExit(f"ABBRUCH: keine 32-Bit-ELF-Datei: {pfad.name}")
    e_phoff = struct.unpack_from("<I", d, 28)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", d, 42)
    loads, dyn = [], None
    for i in range(e_phnum):
        p_type, p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<IIIII", d, e_phoff + i * e_phentsize)
        if p_type == 1:
            loads.append((p_vaddr, p_offset, p_filesz))
        elif p_type == 2:
            dyn = (p_offset, p_filesz)
    if dyn is None:
        return [], []
    eintraege = [struct.unpack_from("<iI", d, dyn[0] + k) for k in range(0, dyn[1], 8)]
    strtab_va = next(v for t, v in eintraege if t == 5)
    strtab = next(off + strtab_va - va for va, off, sz in loads if va <= strtab_va < va + sz)

    def text(v: int) -> str:
        return d[strtab + v:d.index(b"\0", strtab + v)].decode("latin-1")

    needed = [text(v) for t, v in eintraege if t == 1]
    pfade = [(strtab + v, text(v)) for t, v in eintraege if t in (15, 29)]
    return needed, pfade


def compiler_datei(name: str) -> Path | None:
    env = os.environ.copy()
    env["PATH"] = f"{Path.home() / '.local' / 'bin'}:{env.get('PATH', '')}"
    try:
        p = subprocess.run(["bash", "-c", f"g++ -m32 -print-file-name={name}"], env=env, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(os.path.normpath(p)) if p and os.path.isabs(p) and os.path.exists(p) else None


def finde(soname: str, ordner: list[Path]) -> Path:
    for o in ordner:
        if (o / soname).exists():
            return o / soname
    raise SystemExit(f"ABBRUCH: {soname} in keinem Bibliotheksordner gefunden.")


def paket_version(doc: Path, paket: str, datei: Path | None = None) -> str:
    if datei is not None and datei.name == "libc.so.6":
        d = datei.read_bytes()
        i = d.find(b"GNU C Library (")
        if i >= 0:
            return d[i + 15:d.index(b")", i)].decode("latin-1").split()[-1]
    log = doc / paket / "changelog.Debian.gz"
    if log.is_file():
        try:
            erste = gzip.open(log, "rt", encoding="utf-8", errors="replace").readline()
            if "(" in erste:
                return erste.split("(", 1)[1].split(")", 1)[0]
        except OSError:
            pass
    return "-"


def main() -> int:
    ap = argparse.ArgumentParser(description="Linux-Paket von Schatten ueber Riva schnueren")
    ap.add_argument("--bin-ordner", type=Path, required=True, help="Bauausgabe mit RIVA_PORT* (bauen_port.py --out-dir)")
    ap.add_argument("--ziel", type=Path, required=True, help="Paketordner (wird neu angelegt, darf nicht existieren)")
    ap.add_argument("--tar", type=Path, help="zusaetzlich dieses tar.gz schreiben")
    ap.add_argument("--lib-ordner", action="append", type=Path, default=[],
                    help="32-Bit-Bibliotheksordner (Standard: wo der Compiler libSDL2.so und libc.so.6 findet)")
    args = ap.parse_args()

    ziel = args.ziel.resolve()
    if ziel.exists() and any(ziel.iterdir()):
        raise SystemExit(f"ABBRUCH: {ziel} existiert und ist nicht leer.")

    ordner = [p.resolve() for p in args.lib_ordner]
    sdl = compiler_datei("libSDL2.so")
    libc = compiler_datei("libc.so.6")
    if sdl:
        for o in (sdl.parent, sdl.resolve().parent, sdl.parent / "pulseaudio"):
            if o.is_dir() and o not in ordner:
                ordner.append(o)
    glibc_ordner = libc.resolve().parent if libc else Path("/usr/lib32")
    if not ordner:
        raise SystemExit("ABBRUCH: kein Bibliotheksordner (libSDL2.so nicht gefunden, --lib-ordner angeben).")

    # 1. Abhaengigkeitshuelle (ohne glibc)
    gefunden: dict[str, Path] = {}
    offen: list[str] = []
    for prog in PROGRAMME:
        offen += elf_dynamik(args.bin_ordner / prog)[0]
    while offen:
        so = offen.pop()
        if so in GLIBC or so in gefunden:
            continue
        gefunden[so] = finde(so, ordner + [glibc_ordner])  # libstdc++/libgcc_s liegen bei der 32-Bit-glibc
        offen += elf_dynamik(gefunden[so])[0]
    unbekannt = [so for so in gefunden if so not in PAKETE]
    if unbekannt:
        raise SystemExit("ABBRUCH: Paketzuordnung fehlt fuer " + ", ".join(sorted(unbekannt)))

    # 2. Paketordner aus release/ (ohne bin, lib, Probenlogs)
    rel = PORT_DIR / "release"
    ziel.mkdir(parents=True, exist_ok=True)
    for quelle in sorted(rel.rglob("*")):
        teil = quelle.relative_to(rel)
        if teil.parts[0] in ("bin", "lib", "Probenlogs", "Spielstaende") or "__pycache__" in teil.parts:
            continue
        if quelle.is_dir():
            (ziel / teil).mkdir(parents=True, exist_ok=True)
        else:
            (ziel / teil).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(quelle, ziel / teil)
            os.chmod(ziel / teil, 0o755 if quelle.suffix in (".sh", ".py") else 0o644)
    (ziel / "bin").mkdir()
    for prog in PROGRAMME:
        shutil.copyfile(args.bin_ordner / prog, ziel / "bin" / prog)
        os.chmod(ziel / "bin" / prog, 0o755)

    # 3. Bibliotheken
    lib = ziel / "lib"
    (lib / "glibc").mkdir(parents=True)
    (lib / "lizenzen").mkdir()
    umgeschrieben = []
    for so, quelle in sorted(gefunden.items()):
        daten = bytearray(quelle.read_bytes())
        for pos, pfad in elf_dynamik(quelle)[1]:
            if not all(t.startswith("$ORIGIN") for t in pfad.split(":")):
                neu = b"$ORIGIN"
                daten[pos:pos + len(pfad)] = neu + b"\0" * (len(pfad) - len(neu))
                umgeschrieben.append(f"{so}: {pfad} -> $ORIGIN")
        (lib / so).write_bytes(bytes(daten))
        os.chmod(lib / so, 0o644)
    glibc_namen = ["ld-linux.so.2", "libc.so.6", "libm.so.6"] + GLIBC_ZUSATZ
    for so in glibc_namen:
        shutil.copyfile(finde(so, [glibc_ordner]), lib / "glibc" / so)
        os.chmod(lib / "glibc" / so, 0o755 if so == "ld-linux.so.2" else 0o644)
    for so in [so for g in gefunden.values() for so in elf_dynamik(g)[0] if so in GLIBC] + ["libm.so.6", "libc.so.6"]:
        if so not in glibc_namen:
            raise SystemExit(f"ABBRUCH: {so} (glibc) wird verlangt, ist aber nicht in lib/glibc.")

    # 4. Lizenzen und Liste
    # .../usr/lib/i386-linux-gnu/libSDL2.so -> .../usr/share/doc
    doc = (sdl.parent.parent.parent if sdl else Path("/usr")) / "share" / "doc"
    if not doc.is_dir():
        doc = glibc_ordner.parent / "share" / "doc"
    zeilen = ["Mitgelieferte Bibliotheken (32 Bit, unveraendert aus den genannten Ubuntu-Paketen;",
              "Lizenztexte in lizenzen/<Paket>.copyright). Quelltexte: https://launchpad.net/ubuntu/+source/<Quellpaket>",
              ""]
    libc_version = paket_version(doc, "libc6-i386", glibc_ordner / "libc.so.6")
    for so, quelle in sorted(gefunden.items()) + [("glibc/" + n, glibc_ordner / n) for n in glibc_namen]:
        paket = PAKETE["glibc" if so.startswith("glibc/") else so]
        cp = doc / paket / "copyright"
        if not cp.is_file() and paket in ("lib32gcc-s1", "lib32stdc++6"):
            # Doku-Verweis lib32gcc-s1 -> gcc-16-base; diese Datei hat das Bausystem selbst (gleiche GCC-Lizenz)
            cp = next((c for c in (doc / "gcc-16-base" / "copyright", Path("/usr/share/doc/gcc-16-base/copyright"),
                                   Path("/usr/share/doc/libgcc-s1/copyright")) if c.is_file()), cp)
        if not cp.is_file():
            raise SystemExit(f"ABBRUCH: Lizenzdatei fehlt: {paket}/copyright")
        shutil.copyfile(cp, lib / "lizenzen" / f"{paket}.copyright")
        os.chmod(lib / "lizenzen" / f"{paket}.copyright", 0o644)
        zeilen.append(f"{so:28s} {paket:22s} {libc_version if so.startswith('glibc/') else paket_version(doc, paket)}")
    if umgeschrieben:
        zeilen += ["", "Einzige Aenderung: fester Suchpfad auf $ORIGIN (Paketordner lib/) umgestellt:"]
        zeilen += ["  " + u for u in umgeschrieben]
    (lib / "BIBLIOTHEKEN.txt").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    os.chmod(lib / "BIBLIOTHEKEN.txt", 0o644)

    print(f"Paketordner: {len(gefunden)} Bibliotheken in lib/, {len(glibc_namen)} in lib/glibc/, "
          f"{len(umgeschrieben)} Suchpfade umgeschrieben")

    # 5. tar.gz (Wurzel = Paketinhalt wie 1.0; Eigentuemer 0/0, feste Zeit, sortiert)
    if args.tar:
        puffer = io.BytesIO()
        with tarfile.open(fileobj=puffer, mode="w", format=tarfile.GNU_FORMAT) as tf:
            for p in sorted(ziel.rglob("*")):
                info = tf.gettarinfo(str(p), arcname=str(p.relative_to(ziel)))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                info.mtime = FESTE_ZEIT
                info.mode = 0o755 if p.is_dir() else (os.stat(p).st_mode & 0o777)
                if p.is_file():
                    with open(p, "rb") as f:
                        tf.addfile(info, f)
                else:
                    tf.addfile(info)
        args.tar.parent.mkdir(parents=True, exist_ok=True)
        with open(args.tar, "wb") as f:
            with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0, compresslevel=9) as gz:
                gz.write(puffer.getvalue())
        print(f"Paket: {args.tar.name} ({args.tar.stat().st_size:,} Bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

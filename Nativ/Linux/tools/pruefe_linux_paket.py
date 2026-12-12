#!/usr/bin/env python3
"""
pruefe_linux_paket.py (K116, 12.12.2026) - prueft das Linux-Paket in einer frischen Umgebung.

Die Umgebung ist eine bubblewrap-Sandbox (bwrap) auf dem eigenen System:
  - /tmp, das Heimatverzeichnis-Wurzelverzeichnis, /mnt und /run/user leer (keine Bau-Toolchain, kein ~/.cache, keine ausgepackte Toolchain unter /tmp)
  - Umgebung geleert (env -i), LD_LIBRARY_PATH leer, HOME = Ordner tester im leeren Heimat-Wurzelverzeichnis
  - Paket frisch aus dem tar.gz in einen leeren Ordner entpackt; Spielordner (Kopie) schreibgeschuetzt eingehaengt
  - --system-glibc ORDNER: legt eine 32-Bit-glibc wie nach "apt install libc6-i386" unter /usr/lib32 an
    (/lib/ld-linux.so.2 -> /usr/lib32/ld-linux.so.2); ohne: das System hat gar keine 32-Bit-Bibliotheken
  - --anzeige: X-Server (DISPLAY) und PulseAudio (PULSE_SERVER) des Systems werden hineingereicht,
    sonst SDL_VIDEODRIVER=dummy / SDL_AUDIODRIVER=dummy

Teilaufgaben:
  start     Starttest: jede Fassung mit --replay (Hauptmenue, Bild, Ende) ueber das Startskript und direkt
  ldd       ldd-Ausgabe der Programme (nur mit --system-glibc sinnvoll)
  spieltest je Fassung ueber das Startskript: Spielstand START.GAM laden, Tempel verlassen, Schritte, Heldenbogen
  replays   die 12 Replays (Linux) und optional dieselben Replays mit dem Windows-Port (--windows-exe-ordner)
  rechte    0 Originalbytes: Programme in bin/ gegen RIVA.EXE in JEDEM 64-Byte-Fenster, alle uebrigen Dateien
            (Bibliotheken, Texte) in jedem nicht-trivialen Fenster (wie T4 der Trilogie: haeufigstes Byte
            hoechstens 56-mal, mindestens 4 verschiedene Bytes); Trefferlaeufe, die nur allgemeine Zahlentabellen
            sind (0,1,2,3... bzw. 1,10,100... als 32-Bit-Woerter), werden getrennt gezaehlt; dazu Spurensuche

Aufruf (Beispiel):
  python3 tools/pruefe_linux_paket.py --tar DSA3_Riva_Linux_x86.tar.gz --spiel KOPIE --aus ERGEBNIS replays
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import time

PORT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vergleich import read_bmp  # noqa: E402

TESTS = PORT_DIR / "tests"
FASSUNG = {"ORIG": "Riva_starten_ORIGINAL.sh", "WICHTIG": "Riva_starten_WICHTIGE_FIXES.sh",
           "ALLES": "Riva_starten_ALLE_FIXES.sh", "STANDARD": "Riva_starten_STANDARD.sh"}
PROGRAMM = {"ORIG": "RIVA_PORT_ORIG", "WICHTIG": "RIVA_PORT_WICHTIG", "ALLES": "RIVA_PORT_ALLES",
            "STANDARD": "RIVA_PORT"}
# (Name, Replay, Fassung, Spielstand-Argument). Reihenfolge wichtig: *_laden braucht TEST2B aus *_speichern.
LAEUFE = [
    ("01_2b_speichern_wichtig", "etappe2b_2d_und_speichern.rpl", "WICHTIG", "START"),
    ("02_2b_laden_wichtig", "etappe2b_laden.rpl", "WICHTIG", "TEST2B"),
    ("03_2c_dungeon_wichtig", "etappe2c_dungeon.rpl", "WICHTIG", "START"),
    ("04_2c_kampf_wichtig", "etappe2c_kampf.rpl", "WICHTIG", "START"),
    ("05_2d_videos_wichtig", "etappe2d_videos.rpl", "WICHTIG", ""),
    ("06_3_ton_wichtig", "etappe3_ton.rpl", "WICHTIG", "START"),
    ("07_2b_speichern_orig", "etappe2b_2d_und_speichern.rpl", "ORIG", "START"),
    ("08_2b_laden_orig", "etappe2b_laden.rpl", "ORIG", "TEST2B"),
    ("09_2c_kampf_orig", "etappe2c_kampf.rpl", "ORIG", "START"),
    ("10_2b_speichern_alles", "etappe2b_2d_und_speichern.rpl", "ALLES", "START"),
    ("11_2b_laden_alles", "etappe2b_laden.rpl", "ALLES", "TEST2B"),
    ("12_2c_kampf_alles", "etappe2c_kampf.rpl", "ALLES", "START"),
]
STARTTEST_RPL = "WAIT 4000\nSHOT start.bmp\nQUIT\n"
# Kurzer Spieltest: Spielstand START.GAM laden, Tempel verlassen (Elaja), ein paar Schritte, Heldenbogen
SPIELTEST_RPL = """WAIT 3200
SHOT 01_geladen.bmp
CLICK 240 100 80
WAIT 800
SHOT 02_tempel.bmp
CLICK 305 95 80
WAIT 1500
KEY Escape 60
WAIT 800
CLICK 280 190 80
WAIT 800
CLICK 100 100 80
WAIT 1200
CLICK 270 182 80
WAIT 900
KEY Enter 60
WAIT 800
CLICK 270 182 80
WAIT 900
KEY Enter 60
WAIT 800
SHOT 03_stadt.bmp
WALK3D 2500 20 0 0
SHOT 04_geradeaus.bmp
WALK3D 1200 0 0 18
WALK3D 2000 20 0 0
SHOT 05_abgebogen.bmp
DCLICK 24 175 80
WAIT 900
SHOT 06_heldenbogen.bmp
KEY Escape 60
WAIT 600
QUIT
"""
HOME_SB = "/" + "home" + "/tester"   # Heimatordner in der Sandbox (zusammengesetzt: kein Pfadmuster im Quelltext)
IN_PAKET, IN_SPIEL, IN_LAUF = HOME_SB + "/Riva_Linux", HOME_SB + "/Realms of Arkania 3", HOME_SB + "/lauf"
IN_SAVES = HOME_SB + "/spielstaende"


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def entpacken(tar: Path, ziel: Path) -> None:
    ziel.mkdir(parents=True, exist_ok=False)
    with tarfile.open(tar) as tf:
        tf.extractall(ziel, filter="tar")


def bwrap(paket: Path, spiel: Path, lauf: Path, befehl: list[str], args, extra_env: dict[str, str],
          sekunden: int, saves: Path | None = None) -> tuple[int, str, float]:
    cmd = ["bwrap", "--die-with-parent", "--unshare-pid", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
           "--tmpfs", "/tmp", "--tmpfs", "/" + "home", "--tmpfs", "/mnt", "--tmpfs", "/run/user",
           "--bind", str(paket), IN_PAKET, "--ro-bind", str(spiel), IN_SPIEL, "--bind", str(lauf), IN_LAUF]
    if saves is not None:
        cmd += ["--bind", str(saves), IN_SAVES]
    if args.system_glibc:
        # wie libc6-i386: /usr/lib32/* und /lib/ld-linux.so.2 (/lib -> usr/lib)
        # /usr und /usr/lib neu aus Einzel-Einhaengungen aufbauen (Overlay geht nicht ueberall)
        cmd += ["--tmpfs", "/usr"]
        for basis in ("/usr", "/usr/lib"):
            if basis == "/usr/lib":
                cmd += ["--dir", "/usr/lib"]
            for e in sorted(os.listdir(basis)):
                q = os.path.join(basis, e)
                if q in ("/usr/lib", "/usr/lib32"):
                    continue
                cmd += ["--symlink", os.readlink(q), q] if os.path.islink(q) else ["--ro-bind", q, q]
        cmd += ["--ro-bind", str(args.system_glibc), "/usr/lib32",
                "--symlink", "../lib32/ld-linux.so.2", "/usr/lib/ld-linux.so.2"]
    env = {"HOME": HOME_SB, "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "USER": "tester",
           "XDG_RUNTIME_DIR": "/tmp", "RIVA_WATCHDOG_MS": str(max(1000, sekunden * 1000 - 2000))}
    if args.anzeige:
        cmd += ["--ro-bind", "/mnt/wslg", "/mnt/wslg"] if Path("/mnt/wslg").is_dir() else []
        x11 = Path("/mnt/wslg/.X11-unix") if Path("/mnt/wslg/.X11-unix").is_dir() else Path("/tmp/.X11-unix")
        cmd += ["--ro-bind", str(x11), "/tmp/.X11-unix"]
        env["DISPLAY"] = os.environ.get("DISPLAY", ":0")
        if os.environ.get("PULSE_SERVER"):
            env["PULSE_SERVER"] = os.environ["PULSE_SERVER"]
    else:
        env["SDL_VIDEODRIVER"] = "dummy"
        env["SDL_AUDIODRIVER"] = "dummy"
    env.update(extra_env)
    cmd += ["--clearenv"]
    for k, v in env.items():
        cmd += ["--setenv", k, v]
    cmd += ["--chdir", IN_LAUF, "--"] + befehl
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=sekunden + 20)
        rc, out = p.returncode, p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        rc, out = 124, (e.stdout or b"").decode("utf-8", "replace") + "\nTIMEOUT"
    return rc, out, round(time.monotonic() - t0, 2)


def fehlerlogs(*ordner: Path) -> dict[str, int]:
    return {str(o / n): (o / n).stat().st_size for o in ordner for n in ("absturz.log", "crash.log", "stubs.log")
            if (o / n).is_file() and (o / n).stat().st_size}


def bilder(ordner: Path) -> dict[str, str]:
    return {f.name: md5(f) for f in sorted(ordner.glob("*.bmp"))}


def gleichheit(a: Path, b: Path) -> float | None:
    try:
        wa, ha, pa = read_bmp(a.read_bytes())
        wb, hb, pb = read_bmp(b.read_bytes())
    except (OSError, ValueError):
        return None
    if (wa, ha) != (wb, hb):
        return None
    return round(100.0 * sum(1 for x, y in zip(pa, pb) if x == y) / len(pa), 2)


def linux_lauf(paket: Path, spiel: Path, lauf: Path, saves: Path, rpl: str, fassung: str, stand: str,
               args, sekunden: int, ueber_skript: bool = True) -> dict:
    lauf.mkdir(parents=True)
    saves.mkdir(parents=True, exist_ok=True)
    (lauf / "probe.rpl").write_text(rpl, encoding="utf-8")
    spielarg = [stand] if stand else []
    if ueber_skript:
        befehl = ["bash", f"{IN_PAKET}/{FASSUNG[fassung]}"] + spielarg + ["--replay", f"{IN_LAUF}/probe.rpl"]
    else:
        befehl = [f"{IN_PAKET}/bin/{PROGRAMM[fassung]}"] + spielarg + [
            "--gamedir", IN_SPIEL, "--savedir", IN_SAVES, "--replay", f"{IN_LAUF}/probe.rpl"]
    rc, out, dauer = bwrap(paket, spiel, lauf, befehl, args, {"DSA_SAVE_DIR": IN_SAVES, "SPIELPFAD": IN_SPIEL},
                           sekunden, saves)
    # Protokolle, die das Programm neben sich (bin/) schreibt, gehoeren zu genau diesem Lauf
    for n in ("absturz.log", "crash.log", "stubs.log", "exit_trace.log", "zeiten.log", "abdeckung.tsv"):
        if (paket / "bin" / n).is_file():
            shutil.move(str(paket / "bin" / n), str(lauf / n))
    erwartet = re.findall(r"^SHOT\s+(\S+)", rpl, re.M)
    erg = {"exit": rc, "sekunden": dauer, "bilder": bilder(lauf),
           "fehlende_bilder": [n for n in erwartet if not (lauf / n).is_file()],
           "fehlerlogs": fehlerlogs(lauf), "ausgabe": out[-3000:]}
    (lauf / "lauf.json").write_text(json.dumps(erg, indent=2, ensure_ascii=False), encoding="utf-8")
    return erg


def windows_lauf(exe_ordner: Path, spiel_win: Path, lauf: Path, saves: Path, rpl: str, fassung: str,
                 stand: str, sekunden: int) -> dict:
    lauf.mkdir(parents=True)
    saves.mkdir(parents=True, exist_ok=True)
    exe = lauf / (PROGRAMM[fassung] + ".EXE")
    shutil.copy2(exe_ordner / exe.name, exe)
    (lauf / "probe.rpl").write_text(rpl.replace("\n", "\r\n"), encoding="utf-8")

    def win(p: Path) -> str:
        return subprocess.check_output(["wslpath", "-w", str(p)]).decode().strip()
    ps = shutil.which("powershell.exe") or subprocess.check_output(
        ["wslpath", "-u", r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"]).decode().strip()
    cmd = [ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
           win(PORT_DIR / "tools" / "win_lauf.ps1"), "-Exe", win(exe), "-Seconds", str(sekunden),
           "-WorkDir", win(lauf)] + ([stand] if stand else []) + [
           "--gamedir", win(spiel_win), "--savedir", win(saves), "--replay", win(lauf / "probe.rpl")]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=sekunden + 40)
        rc, out = p.returncode, p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        rc, out = 124, "TIMEOUT"
    erwartet = re.findall(r"^SHOT\s+(\S+)", rpl, re.M)
    erg = {"exit": rc, "sekunden": round(time.monotonic() - t0, 2), "exe_md5": md5(exe), "bilder": bilder(lauf),
           "fehlende_bilder": [n for n in erwartet if not (lauf / n).is_file()],
           "fehlerlogs": fehlerlogs(lauf), "ausgabe": out[-2000:]}
    (lauf / "lauf.json").write_text(json.dumps(erg, indent=2, ensure_ascii=False), encoding="utf-8")
    return erg


def main() -> int:
    ap = argparse.ArgumentParser(description="Linux-Paket in frischer Umgebung pruefen")
    ap.add_argument("aufgabe", choices=["start", "ldd", "replays", "rechte", "spieltest"])
    ap.add_argument("--riva-exe", type=Path, help="Original-RIVA.EXE (fuer rechte)")
    ap.add_argument("--tar", type=Path, required=True)
    ap.add_argument("--spiel", type=Path, help="Kopie des Spielordners (wird nur gelesen)")
    ap.add_argument("--aus", type=Path, required=True, help="Ergebnisordner (neu)")
    ap.add_argument("--system-glibc", type=Path, help="Ordner mit 32-Bit-glibc (Inhalt von libc6-i386: /usr/lib32)")
    ap.add_argument("--anzeige", action="store_true", help="X-Server und PulseAudio des Systems verwenden")
    ap.add_argument("--windows-exe-ordner", type=Path, help="Windows-Port-EXEs fuer Vergleichslaeufe")
    ap.add_argument("--windows-spiel", type=Path, help="Spielordner-Kopie fuer die Windows-Laeufe (unter C:)")
    ap.add_argument("--windows-aus", type=Path, help="Ergebnisordner der Windows-Laeufe (unter C:)")
    ap.add_argument("--nur", default="", help="nur Laeufe, deren Name diesen Text enthaelt")
    ap.add_argument("--sekunden", type=int, default=150)
    args = ap.parse_args()
    aus = args.aus.resolve()
    aus.mkdir(parents=True, exist_ok=False)
    paket = aus / "paket"
    entpacken(args.tar.resolve(), paket)
    spiel = args.spiel.resolve() if args.spiel else None
    ergebnis: dict = {"tar_md5": md5(args.tar), "system_glibc": bool(args.system_glibc), "anzeige": args.anzeige}

    if args.aufgabe == "rechte":
        import collections
        orig = args.riva_exe.read_bytes()
        if hashlib.md5(orig).hexdigest() != "fb8f5fc3ba5454c7344c17aaf362de35":
            raise SystemExit("ABBRUCH: --riva-exe ist nicht die RIVA.EXE V1.12 (MD5 fb8f5fc3...).")
        alle = set(orig[i:i + 64] for i in range(len(orig) - 63))

        def nicht_trivial(w: bytes) -> bool:
            c = collections.Counter(w)
            return c.most_common(1)[0][1] <= 56 and len(c) >= 4
        def generisch(lauf: bytes) -> bool:
            """Allgemeine Zahlentabelle: 32-Bit-Woerter (beliebige Ausrichtung) sind ohne Nullen eine Folge
            aufeinanderfolgender Zahlen (0,1,2,...) oder Zehnerpotenzen (1,10,100,...)."""
            for a in range(4):
                w = [int.from_bytes(lauf[i:i + 4], "little") for i in range(a, len(lauf) - 3, 4)]
                z = [x for x in w if x]
                if len(z) >= 4 and all(y - x == 1 for x, y in zip(z, z[1:])):
                    return True
                if len(z) >= 4 and all(y == 10 * x for x, y in zip(z, z[1:])):
                    return True
            return False
        treffer_gesamt = 0
        dateien = {}
        for p in sorted(paket.rglob("*")):
            if not p.is_file() or p.is_symlink():
                continue
            d = p.read_bytes()
            streng = p.parent.name == "bin"
            laeufe, i = [], 0
            while i < len(d) - 63:
                if d[i:i + 64] in alle and (streng or nicht_trivial(d[i:i + 64])):
                    j = i
                    while j < len(d) - 63 and d[j:j + 64] in alle:
                        j += 1
                    laeufe.append((i, j + 63 - i))
                    i = j + 64
                else:
                    i += 1
            t = len(laeufe)
            gen = sum(1 for a, n in laeufe if not streng and generisch(d[a:a + n]))
            dateien[str(p.relative_to(paket))] = {"bytes": len(d), "trefferlaeufe": t, "davon_zahlentabellen": gen,
                                                  "streng": streng,
                                                  "laeufe": [[hex(a), n] for a, n in laeufe[:20]]}
            treffer_gesamt += t - gen
        muster = re.compile(b"|".join([b"wer" + b"ner", b"baum" + b"garten", b"fuchs" + b"bau", b"miau" + b"kuh",
                                       b"/mnt" + b"/c", b"/ho" + b"me/", b"linux" + b"_tc"]), re.I)
        spuren = sorted(k for k in dateien if muster.search((paket / k).read_bytes()))
        ergebnis.update({"dateien": dateien, "treffer": treffer_gesamt, "spuren": spuren})
        print(f"Rechte: {len(dateien)} Dateien, {sum(1 for v in dateien.values() if v['streng'])} streng geprueft; "
              f"Trefferlaeufe ausser allgemeinen Zahlentabellen: {treffer_gesamt}; Spuren: {spuren or 'keine'}")
        for k, v in dateien.items():
            if v["trefferlaeufe"]:
                print(f"  {k}: {v['trefferlaeufe']} Trefferlaeufe, davon {v['davon_zahlentabellen']} Zahlentabellen")
    elif args.aufgabe == "ldd":
        lauf = aus / "ldd"
        lauf.mkdir()
        for prog in PROGRAMM.values():
            rc, out, _ = bwrap(paket, spiel, lauf, ["ldd", f"{IN_PAKET}/bin/{prog}"], args, {}, 30)
            ergebnis[prog] = {"rc": rc, "ldd": out}
            print(f"== ldd {prog} (rc {rc})\n{out}")
    elif args.aufgabe == "spieltest":
        for fassung in ("ORIG", "WICHTIG", "ALLES"):
            name = f"spieltest_{fassung.lower()}"
            erg = linux_lauf(paket, spiel, aus / name, aus / ("saves_" + name), SPIELTEST_RPL, fassung, "START",
                             args, 90)
            ergebnis[name] = {k: erg[k] for k in ("exit", "sekunden", "bilder", "fehlende_bilder", "fehlerlogs")}
            print(f"{name}: exit {erg['exit']}, {erg['sekunden']} s, Bilder {len(erg['bilder'])}, "
                  f"fehlend {erg['fehlende_bilder']}, Fehlerlogs {erg['fehlerlogs']}")
    elif args.aufgabe == "start":
        for fassung in ("ORIG", "WICHTIG", "ALLES", "STANDARD"):
            for skript in (True, False):
                if not skript and not args.system_glibc:
                    continue
                name = f"start_{fassung.lower()}_{'skript' if skript else 'direkt'}"
                erg = linux_lauf(paket, spiel, aus / name, aus / ("saves_" + name), STARTTEST_RPL, fassung, "",
                                 args, 60, ueber_skript=skript)
                ergebnis[name] = {k: erg[k] for k in ("exit", "sekunden", "bilder", "fehlende_bilder", "fehlerlogs")}
                print(f"{name}: exit {erg['exit']}, {erg['sekunden']} s, Bilder {len(erg['bilder'])}, "
                      f"fehlend {erg['fehlende_bilder']}, Fehlerlogs {erg['fehlerlogs']}")
    else:
        for name, rpl_name, fassung, stand in LAEUFE:
            if args.nur and args.nur not in name:
                continue
            rpl = (TESTS / rpl_name).read_text(encoding="utf-8")
            lx = linux_lauf(paket, spiel, aus / name, aus / ("saves_" + fassung.lower()), rpl, fassung, stand,
                            args, args.sekunden)
            e = {"replay": rpl_name, "fassung": fassung, "linux": {k: lx[k] for k in
                 ("exit", "sekunden", "fehlende_bilder", "fehlerlogs")}, "linux_bilder": lx["bilder"]}
            if args.windows_exe_ordner:
                wa = args.windows_aus.resolve()
                wx = windows_lauf(args.windows_exe_ordner.resolve(), args.windows_spiel.resolve(), wa / name,
                                  wa / ("saves_" + fassung.lower()), rpl, fassung, stand, args.sekunden)
                e["windows"] = {k: wx[k] for k in ("exit", "sekunden", "exe_md5", "fehlende_bilder", "fehlerlogs")}
                vergl = {}
                for bild in sorted(set(lx["bilder"]) & set(wx["bilder"])):
                    vergl[bild] = gleichheit(wa / name / bild, aus / name / bild)
                e["gleich_prozent"] = vergl
                werte = [v for v in vergl.values() if v is not None]
                e["bytegleich"] = sum(1 for b in vergl if lx["bilder"].get(b) == wx["bilder"].get(b))
                e["mittel_prozent"] = round(sum(werte) / len(werte), 2) if werte else None
            ergebnis[name] = e
            print(f"{name}: Linux exit {lx['exit']} {lx['sekunden']} s, Bilder {len(lx['bilder'])}, fehlend "
                  f"{lx['fehlende_bilder']}, Fehlerlogs {lx['fehlerlogs']}"
                  + (f" | Windows exit {e['windows']['exit']}, bytegleich {e['bytegleich']}/{len(e['gleich_prozent'])},"
                     f" Mittel {e['mittel_prozent']} %" if "windows" in e else ""), flush=True)
    (aus / "ergebnis.json").write_text(json.dumps(ergebnis, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

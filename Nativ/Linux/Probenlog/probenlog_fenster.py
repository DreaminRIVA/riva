#!/usr/bin/env python3
"""probenlog_fenster.py - Live-Probenlog-Fenster fuer DSA 3: Schatten ueber Riva (Linux / macOS).

Plattformunabhaengiges Gegenstueck zu Probenlog/probenlog_fenster.ps1.
Oeffnet ein eigenes Fenster (Tkinter-GUI, oder bei fehlendem Tkinter ein Terminal-Fenster
bzw. Live-Konsolenausgabe) und zeigt alle Talent-, Zauber-, Eigenschafts- und Kampfproben
aus PROBEN.CSV (Codepage 437) laufend als Klartext an.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import probenlog  # noqa: E402


def format_zeile_gui(zeile: str) -> tuple[str, str] | None:
    t = zeile.split(";")
    if len(t) < 2:
        return None
    typ = t[0]
    held = t[1].strip() or "(Held)"
    try:
        if typ == "T" and len(t) >= 15:
            nr, tw, mod = int(t[2]), int(t[3]), int(t[4])
            a1, v1, w1 = probenlog.attr_name(int(t[5])), t[6], int(t[7])
            a2, v2, w2 = probenlog.attr_name(int(t[8])), t[9], int(t[10])
            a3, v3, w3 = probenlog.attr_name(int(t[11])), t[12], int(t[13])
            erg = int(t[14])
            name = probenlog.talent_name(nr)
            info = (
                f"[Talent] {held:<10} {name:<16} ({a1} {v1}/{a2} {v2}/{a3} {v3}) "
                f"TW {tw:2d} Mod {probenlog.mod_text(mod):>3} -> [{w1:2d}, {w2:2d}, {w3:2d}] "
            )
            if erg == 99:
                return info + "GLÜCKLICH (Doppel-1!)", "lucky"
            if erg <= -98:
                return info + "PATZER (Doppel-20!)", "crit"
            if erg > 0:
                return info + f"OK (Rest +{erg - 1})", "ok"
            return info + "MISS", "fail"

        if typ == "Z" and len(t) >= 15:
            nr, zw, mod = int(t[2]), int(t[3]), int(t[4])
            a1, v1, w1 = probenlog.attr_name(int(t[5])), t[6], int(t[7])
            a2, v2, w2 = probenlog.attr_name(int(t[8])), t[9], int(t[10])
            a3, v3, w3 = probenlog.attr_name(int(t[11])), t[12], int(t[13])
            erg = int(t[14])
            name = probenlog.zauber_name(nr)
            info = (
                f"[Zauber] {held:<10} {name:<20} ({a1} {v1}/{a2} {v2}/{a3} {v3}) "
                f"ZW {zw:2d} Mod {probenlog.mod_text(mod):>3} -> [{w1:2d}, {w2:2d}, {w3:2d}] "
            )
            if erg == 99:
                return info + "GLÜCKLICH (Doppel-1!)", "lucky"
            if erg <= -98:
                return info + "PATZER (Doppel-20!)", "crit"
            if erg > 0:
                return info + f"OK (Rest +{erg - 1})", "ok"
            return info + "MISS", "fail"

        if typ == "A" and len(t) >= 7:
            a = probenlog.attr_name(int(t[2]))
            wert, mod, w, erg = int(t[3]), int(t[4]), int(t[5]), int(t[6])
            ziel = wert - mod
            info = f"[Attr]   {held:<10} {a} {wert:2d} (Mod {probenlog.mod_text(mod):>3}, Ziel <={ziel:2d}) -> W20 = {w:2d}  "
            if erg > 0:
                return info + f"OK (Diff +{erg})", "ok"
            return info + f"MISS (Diff {erg})", "fail"

        if typ in ("AT", "PA", "FK") and len(t) >= 6:
            ziel, mod, w, erg = int(t[2]), int(t[3]), int(t[4]), int(t[5])
            info = f"[{typ:<2}]     {held:<10} Ziel {ziel:2d} (Mod {probenlog.mod_text(mod):>3}) -> W20 = {w:2d}  "
            if erg >= 2:
                return info + "KRITISCHER TREFFER!", "lucky"
            if erg == 1:
                return info + "OK", "ok"
            if erg <= -1:
                return info + "PATZER!", "crit"
            return info + "FEHL", "fail"
    except ValueError:
        pass
    return None


def run_tk_window(csv_path: str) -> bool:
    if os.environ.get("DSA_NO_TK", "0") == "1":
        return False
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") and sys.platform != "darwin":
        return False
    try:
        import tkinter as tk
        from tkinter import scrolledtext
    except Exception:
        return False

    try:
        root = tk.Tk()
    except Exception:
        return False

    root.title(f"DSA 3: Schatten über Riva – Live-Probenlog ({os.path.basename(csv_path)})")
    root.geometry("940x440")
    root.configure(bg="#141414")

    header = tk.Label(
        root,
        text=f"DSA 3: Schatten über Riva — Live-Probenlog ({csv_path})",
        bg="#1f1f1f",
        fg="#e0c068",
        font=("Monospace", 10, "bold"),
        anchor="w",
        padx=8,
        pady=4,
    )
    header.pack(fill=tk.X)

    txt = scrolledtext.ScrolledText(
        root,
        bg="#101010",
        fg="#d8d8d8",
        insertbackground="#ffffff",
        font=("Monospace", 10),
        wrap=tk.WORD,
        state=tk.DISABLED,
    )
    txt.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
    txt.tag_config("ok", foreground="#7cd97c")
    txt.tag_config("fail", foreground="#f07878")
    txt.tag_config("crit", foreground="#ff50ff")
    txt.tag_config("lucky", foreground="#ffd858")
    txt.tag_config("info", foreground="#d8d8d8")

    state = {"pos": 0}
    csv_soll = Path(csv_path)

    def append_line(line: str, tag: str = "info"):
        txt.configure(state=tk.NORMAL)
        txt.insert(tk.END, line + "\n", tag)
        txt.see(tk.END)
        txt.configure(state=tk.DISABLED)

    def poll_csv():
        gef = probenlog.finde_csv(csv_soll)
        if gef is not None:
            try:
                groesse = gef.stat().st_size
                if groesse < state["pos"]:
                    state["pos"] = 0
                if groesse > state["pos"]:
                    with open(gef, "rb") as f:
                        f.seek(state["pos"])
                        daten = f.read()
                        state["pos"] = f.tell()
                    text = daten.decode("cp437", errors="replace")
                    for z in text.splitlines():
                        if z.strip():
                            res = format_zeile_gui(z.strip())
                            if res:
                                append_line(res[0], res[1])
            except OSError:
                pass
        root.after(200, poll_csv)

    root.after(100, poll_csv)
    root.mainloop()
    return True


def launch_terminal_fallback(csv_path: str) -> bool:
    if os.environ.get("DSA_PROBENLOG_IN_TERM", "0") == "1":
        return False
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return False
    py_script = os.path.join(SCRIPT_DIR, "probenlog.py")
    env = os.environ.copy()
    env["DSA_PROBENLOG_IN_TERM"] = "1"
    terms = [
        ("x-terminal-emulator", ["-e", sys.executable, py_script, csv_path]),
        ("gnome-terminal", ["--", sys.executable, py_script, csv_path]),
        ("konsole", ["-e", sys.executable, py_script, csv_path]),
        ("xfce4-terminal", ["-x", sys.executable, py_script, csv_path]),
        ("mate-terminal", ["-x", sys.executable, py_script, csv_path]),
        ("xterm", ["-hold", "-e", sys.executable, py_script, csv_path]),
    ]
    for exe, args in terms:
        if shutil.which(exe):
            try:
                proc = subprocess.Popen([exe] + args, env=env)
                proc.wait()
                return True
            except Exception:
                continue
    return False


def main():
    args = [a for a in sys.argv[1:] if a not in ("--live", "--fenster", "--gui", "--once")]
    if not args:
        print(__doc__)
        sys.exit(1)
    csv_path = args[0]
    if "--once" in sys.argv:
        gef = probenlog.finde_csv(Path(csv_path))
        if gef is not None and gef.is_file():
            text = gef.read_bytes().decode("cp437", errors="replace")
            for z in text.splitlines():
                if z.strip():
                    probenlog.format_zeile(z.strip())
        return
    if "--headless" not in sys.argv:
        if run_tk_window(csv_path):
            return
        if launch_terminal_fallback(csv_path):
            return
    sys.argv = [sys.argv[0], csv_path]
    probenlog.main()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass

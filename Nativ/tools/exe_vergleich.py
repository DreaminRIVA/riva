#!/usr/bin/env python3
"""
exe_vergleich.py - Vergleicht selbst gebaute Port-EXEs mit veroeffentlichten EXEs.

Zwei PE-Dateien gelten als GLEICH, wenn sie bis auf den PE-Zeitstempel (TimeDateStamp)
und die PE-Pruefsumme (CheckSum) byteweise uebereinstimmen. Beide Felder setzt der Linker
bei jedem Bau neu; alles andere (Code, Daten, Importe) muss identisch sein.

Aufruf:
  python tools/exe_vergleich.py <eigener_ordner_oder_exe> <vergleichs_ordner_oder_exe>
Bei Ordnern werden RIVA_PORT_ORIG.EXE, RIVA_PORT_WICHTIG.EXE und RIVA_PORT_ALLES.EXE verglichen.
Rueckgabe 0 = alle GLEICH, 1 = Abweichung.
"""

import hashlib
import struct
import sys
from pathlib import Path

NAMEN = ["RIVA_PORT_ORIG.EXE", "RIVA_PORT_WICHTIG.EXE", "RIVA_PORT_ALLES.EXE"]


def ohne_stempel(daten: bytes) -> bytes:
    b = bytearray(daten)
    pe = struct.unpack_from("<I", b, 0x3C)[0]
    if b[pe:pe + 4] != b"PE\0\0":
        raise ValueError("keine PE-Datei")
    b[pe + 8:pe + 12] = b"\0\0\0\0"            # COFF TimeDateStamp
    b[pe + 24 + 64:pe + 24 + 68] = b"\0\0\0\0"  # Optional Header CheckSum
    return bytes(b)


def vergleiche(a: Path, b: Path) -> bool:
    da, db = a.read_bytes(), b.read_bytes()
    if da == db:
        print(f"GLEICH (vollstaendig)   {a.name}  MD5 {hashlib.md5(da).hexdigest()}")
        return True
    if len(da) != len(db):
        print(f"ANDERS (Laenge {len(da)} != {len(db)})  {a.name}")
        return False
    na, nb = ohne_stempel(da), ohne_stempel(db)
    if na == nb:
        print(f"GLEICH (bis auf PE-Zeitstempel/Pruefsumme)  {a.name}  {len(da):,} Bytes")
        return True
    n = sum(1 for x, y in zip(na, nb) if x != y)
    print(f"ANDERS ({n} Bytes verschieden)  {a.name}")
    return False


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    a, b = Path(sys.argv[1]), Path(sys.argv[2])
    paare = [(a / n, b / n) for n in NAMEN] if a.is_dir() else [(a, b)]
    ok = True
    for x, y in paare:
        if not x.is_file() or not y.is_file():
            print(f"FEHLT: {x if not x.is_file() else y}")
            ok = False
            continue
        ok = vergleiche(x, y) and ok
    print("ERGEBNIS: " + ("alle GLEICH" if ok else "ABWEICHUNG"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

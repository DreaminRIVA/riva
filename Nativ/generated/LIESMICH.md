# Feste Erzeugnisse für den Bau

Diese beiden Dateien bindet `platform/riva_crt_and_stubs.cpp` ein. Ihr Erzeuger ist nicht mehr vorhanden, deshalb liegen sie fest im Repo; `bauen_port.py` kopiert sie vor dem Übersetzen der Plattformschicht nach `build/generated/` (Windows- und Linux-Port).

- `riva_symtab.inc`: Funktionsnamen und -adressen für das Absturzprotokoll `absturz.log` (nur Namen `f_xxxxxx`, keine Originalbytes). Der Linux-Bau wandelt sie in ELF-Schreibweise um.
- `riva_dos_ivt.inc`: Die unterste Speicherseite (0x0000–0x0FFF) wie unter DOSBox mit DOS/4GW zur Laufzeit gemessen, XOR 0xA5. Wird für den Endkampf im Spiegelsaal gebraucht, wo das Original über einen Nullzeiger aus dieser Seite liest. Enthält keine Bytes aus `RIVA.EXE`.

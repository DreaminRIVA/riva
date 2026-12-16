# Experimenteller 640-×-480-Build für DOS

Benötigt Python 3.10 oder neuer und eine bytegleiche `RIVA.EXE` der deutschen
Version 1.12. Die Eingabedatei kann aus dem deutschen Watcom-Build kommen.
Den Zielordner vorher anlegen und die erzeugte EXE in einer separaten Kopie
der deutschen Spieldaten als `RIVA.EXE` verwenden.

```text
python Bauen/SVGA/build_riva_640.py Build/RIVA.EXE test/RIVA.EXE
```

Der experimentelle Build schaltet im Stadt-Spielstand auf VESA 101h um.
Spielstandmenü und Dialoge verwenden VGA. Für den geprüften S3-Pfad gelten
640 × 480 Pixel und 64 KiB große VESA-Bänke. DOSBox 0.74-2.1 mit `svga_s3`
und derselbe Spielstand dienen als Referenz. Mit `vgaonly` wurde der
Rückfall auf 320 × 200 mit wiederhergestellter Spielpalette geprüft.
Der DOS-Mausbereich und die Bewegungs- und Klickzonen folgen dem 3D-Viewport.
Im VESA-Modus wird der Cursor über den 3D-Puffer ausgegeben.
Bei Inaktivität nutzt die Stadt Rivas VESA-Schoner für die volle
Auflösung. Der Schoner tauscht vollständige Zeilen über VESA-Bänke
und stellt sie bei Maus- oder Tastatureingabe wieder her.
Der Stadtkompass bleibt in seiner Originalgröße und wird anhand der
aktuellen Viewportbreite oben mittig ausgerichtet.
Interne Kartenereignisse lassen die VESA-Ausgabe aktiv. Wenn ein
Ereignis eine modale Oberfläche öffnet, verwendet deren eigener
Aufruf den normalen VGA-Wechsel.

Nach einem Ortsbesuch stellt f_121fd0 die Stadtansicht bei aktivierter
SVGA-Erweiterung wieder in 640 × 480 her. Offene Dialoge und der
VGA-Rückfall behalten die ursprünglichen Abmessungen.

Der Testbuild schreibt Messdateien wie `PRE.BIN` und `SVGA.BIN` auf das
gemountete Laufwerk C:. Spielstände und Programmdateien bleiben in der
lokalen Testkopie. Der Standard-Build übernimmt den experimentellen Patch
erst mit einem späteren Integrationsschritt.

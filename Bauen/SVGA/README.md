# Experimenteller 640-×-480-Build für DOS

Benötigt Python 3.10 oder neuer und eine bytegleiche `RIVA.EXE` der deutschen
Version 1.12. Die Eingabedatei kann aus dem deutschen Watcom-Build kommen.
Den Zielordner vorher anlegen und die erzeugte EXE in einer separaten Kopie
der deutschen Spieldaten als `RIVA.EXE` verwenden.

```text
python Bauen/SVGA/build_riva_640.py Build/RIVA.EXE test/RIVA.EXE
```

## Optionaler Menütest unter DOS

```text
python Bauen/SVGA/build_riva_640.py --svga-ui Build/RIVA.EXE test-ui/RIVA.EXE
```

Für diesen Versuch einen eigenen Zielordner und eine Kopie der Spielstände
verwenden. Bei aktivem VESA-Stadtbild bleiben F7 und die Auswahldialoge
wie die Beenden-Abfrage im Modus 101h. Das Spiel zeichnet weiterhin mit
320 × 200 logischen Pixeln. Es nutzt Bank 5 außerhalb der sichtbaren Fläche
und vergrößert das Bild vor der Eingabeabfrage auf 640 × 480. Dabei werden
die Farbwerte der Bedienelemente unverändert übernommen. Jeder Menüpixel
wird horizontal verdoppelt, fünf Zeilen ergeben zwölf Ausgabezeilen.
Die Schriften erhalten keine zusätzlichen Details.

Beim Öffnen zeichnet Riva die Stadt einmal ohne Cursor in 640 × 480.
Eine zweite Seite im DOS-Bildpuffer benötigt zusätzlich 300 KiB und nimmt
Stadt und Menü zusammen auf. An transparenten Stellen (Farbindex 0)
bleiben die einzelnen Stadtpixel erhalten. Der Zeiger verwendet im Menü
weiterhin die ursprünglichen Trefferflächen. Ohne Mausbewegung stellt Riva
beim Schließen die genaue Startposition wieder her. Nach einer Bewegung
liegt der Zeiger auf dem ersten Bildpunkt des gewählten Menüpixels.
Die Rundung beträgt maximal eine Spalte und zwei Zeilen.

Vorausgesetzt wird das getestete S3-Profil mit 64-KiB-Bänken und mindestens
512 KiB Videospeicher. In DOSBox zum Prüfen `scaler=none` und `aspect=false`
einstellen. Im Stadtspielstand F7 öffnen, mit Esc schließen und zweimal die
Beenden-Abfrage abbrechen. Die DOSBox-Aufnahmen sollten durchgängig
640 × 480 zeigen. Außerhalb des Menüs und des Zeigers sollte die ruhende
Stadt pixelgleich bleiben. Den Zeiger in F7 auch nach rechts unten bewegen
und mit Esc schließen. Anschließend Laden mit Bestätigung und Mauswahl prüfen.
Ohne den Schalter bleibt die bisherige VGA-Menüausgabe erhalten.

Getestet wurden Laden und Abbrechen, die Beenden-Abfrage sowie die Rückkehr
zur Stadt. Speichern, Texteingabe und andere Unterdialoge sind noch offen.
Für die übrigen 2D-Oberflächen gilt weiterhin der bisherige Moduswechsel.
Der Menütest lässt STEP.BIN und EARLY.BIN aus Platzgründen aus.
In LATER.BIN bezeichnet die letzte Zahl die gesamte Pufferhöhe von 960
Zeilen. Die beiden sichtbaren Maße stehen vor der Zeilenbreite.

## Stadt und VGA-Rückfall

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

### Strg+V und die Stadtmaske

Beim Wechsel aus der Maske ruft `f_122020` die Viewport-Funktion
`f_164880` direkt auf. Ohne Anpassung bleibt auch die freie Sicht in
320 × 200. Der Aufruf bei `0x12203d` verwendet deshalb dieselbe Prüfung
wie die Rückkehr vom Ortsbesuch bei `0x121fec`. Sie setzt Zeichenfläche
und Sichtfenster erst nach erfolgreicher VESA-Initialisierung und außerhalb
eines offenen modalen Dialogs auf 640 × 480. Die gerahmte Ansicht bleibt VGA.

Prüfung mit deutscher Version 1.12 in DOSBox (S3, 35.000 Zyklen):
In der freien Stadt viermal Strg+V drücken und nach jedem Wechsel warten.
Erwartete Bildgrößen einschließlich Start sind 640 × 480, 320 × 200,
640 × 480, 320 × 200 und 640 × 480. Danach mit Pfeil links drehen.
Die Palette nach jeder Rückkehr mit der Startpalette vergleichen.
Bei `machine=vgaonly` müssen alle Ansichten in 320 × 200 bleiben.
DOSBox kann dabei 640 × 400 ausgeben. Im Test bestanden alle sechs PNGs
aus identischen 2 × 2-Pixelblöcken. Beide Rückkehrbilder waren im
VGA-Test pixelgleich mit dem Startbild. Unter S3 blieb die Palette gleich,
897 Pixel am rechten Rand wichen ab. Die Ursache ist noch offen.

Der Testbuild schreibt Messdateien wie `PRE.BIN` und `SVGA.BIN` auf das
gemountete Laufwerk C:. Spielstände und Programmdateien bleiben in der
lokalen Testkopie. Der Standard-Build übernimmt den experimentellen Patch
erst mit einem späteren Integrationsschritt.

# Experimenteller 640-×-480-Build für DOS

Benötigt Python 3.10 oder neuer und eine bytegleiche `RIVA.EXE` der deutschen
Version 1.12. Die Eingabedatei kann aus dem deutschen Watcom-Build kommen.
Den Zielordner vorher anlegen und die erzeugte EXE in einer separaten Kopie
der deutschen Spieldaten als `RIVA.EXE` verwenden.

```text
python Bauen/SVGA/build_riva_640.py Build/RIVA.EXE test/RIVA.EXE
```

## Gerahmte Stadt in SVGA

```text
python Bauen/SVGA/build_riva_640.py --framed Build/RIVA.EXE test-framed/RIVA.EXE
```

Der Modus setzt die Stadtmaske aus den laufend gezeichneten VGA-Elementen
für 640 × 480 zusammen. Das 3D-Sichtfenster misst 496 × 415 Pixel.
Riva zeichnet das geladene Innenrahmenbitmap transparent über das
rechteckige 3D-Bild. Die Ornamente an den Seiten verwenden doppelte
Pixelbreiten. Innen- und Außenmaske verwenden dieselbe Verteilung der
Originalzeilen über die Höhe. Die fünf Zeilen der unteren Kante bleiben
über der Ortszeile erhalten. Die obere und untere Zierleiste wird
durchgehend aus dem AIF-Bild in `DATA/RIVA.ALF` skaliert. Die Flächen
neben den Porträts und unter dem Seitenmenü verwenden den dunkelsten
Steinfarbton derselben Maske. Unter den Schaltflächen bleibt die originale
Abschlusskante erhalten. Ortsname, Logo, Schaltflächen und Porträts
behalten ihre Größe. Mit Strg+V wechselt man zur freien
Sicht in 640 × 480 und zurück.
Heldenbogen und andere modale Oberflächen verwenden die ursprüngliche
VGA-Ausgabe. In diesem Profil steht keine Menüskalierung zur Verfügung.
Beim Wechsel kann kurz die VGA-Anordnung der Stadtmaske sichtbar sein.
Beim Rückwechsel übernimmt der SVGA-Rahmen die VGA-Maske ohne Cursor,
damit wiederholte Rahmenstreifen kein Mausbild enthalten.

Linker Doppelklick ins gerahmte 3D-Sichtfenster und Leertaste verwenden
denselben Interaktionsbefehl. Die Doppelklickprüfung berücksichtigt die
Position und Größe des SVGA-Sichtfensters. Die Rahmenflächen und
Bedienelemente behalten ihre eigenen Klickaktionen.

Der Bildschirmschoner verwendet im SVGA-Modus den originalen
VESA-Zeileneffekt für 640 × 480. Die VGA-Maske wird vor dem Effekt im
Arbeitsspeicher gesichert. Nach einem VGA-Dialog und nach dem Aufwachen
stellt derselbe Ablauf Palette, Mausbereich und den Inhalt der
separaten VESA-Bank für den Rahmen wieder her. Beim Schoner bleibt der
Bildschirm im VESA-Modus.

### Änderungen seit Rahmen 09

- Rahmen 10 verbreiterte die Seitenornamente. Rahmen 11 ersetzte die
  angenäherte Kontur durch das geladene `PLAYPART.NVF` (Ressource
  `0x40005`). Die Stadt wird zuerst gezeichnet. Der Innenrahmen liegt
  anschließend transparent darüber, einschließlich der Sockelüberhänge.
- Rahmen 12 identifizierte `PLAYCITY.AIF` (Ressource `0x40000`) in
  `DATA/RIVA.ALF` als Vorlage der Stadt. Daraus stammen der Rand oberhalb
  der Ortszeile, die Zierleisten und der dunkle Hintergrundfarbton.
  Rahmen 13 band die obere Spitze der Kerze an die mittige Heldenleiste.
- Rahmen 14 bis 16 erprobten Pflaster, Steinabschnitte und Übergänge.
  Rahmen 17 behält die Originalleisten und füllt die zusätzlichen Flächen
  im ausgewählten dunklen Originalfarbton (Index 207).

In DOSBox wurden beide Rahmenlayer mit den dekodierten Originalpixeln
verglichen. Die Bewertung für Rahmen 17 ergab im Stadtspielstand 640 × 480
mit 496 × 415 großem Sichtfenster und ein pixelgleiches Bild zur gewählten
Vorschau. Beim Laden eines anderen 3D-Gebiets richtet der Modus die
VESA-Bank für den originalen Neuaufbau der Außenmaske ein. Der Wechsel
von Riva nach SEWER01 mit `PLAYDUNG.AIF` und zurück zu `PLAYCITY.AIF`
wurde in DOSBox in beiden Richtungen geprüft.

### Prüfung in DOSBox

Mit der deutschen Version 1.12 und einem Stadtspielstand starten
(`svga_s3`, 35.000 Zyklen). Die Menüs über Rahmen, Logo und Rechtsklick
öffnen. Nach dem Schließen prüfen, ob der Cursor die ganze Stadtmaske
erreicht. Zwei Heldenporträts per Maus tauschen und die Heldenbögen an
beiden Positionen per Doppelklick öffnen. Im VGA-Heldenbogen den Zeiger
über die spätere Ortszeile bewegen und mit Esc zur Stadt zurückkehren.
Die Rahmenstreifen und die Heldenleiste auf Zeigerreste prüfen.

Vor einer erreichbaren Tür im 3D-Sichtfenster außerhalb der bisherigen
VGA-Klickgrenzen doppelklicken. Derselbe Klick auf den Rahmen soll keine
Türinteraktion auslösen. Den Bildschirmschoner auf zwei Minuten stellen.
Zwei reguläre Durchläufe einmal mit einer Taste und einmal mit
Mausbewegung beenden. Im ersten Stadtbild nach jedem Wecken Rahmen,
Heldenleiste und Seitenleiste prüfen.

Bei einem Wechsel des ersten
handlungsfähigen Helden kann die Kamera ihre Höhe ändern. Das hängt
wie im Original von der Heldenklasse ab.

Im Referenzspielstand wurden Karte, Magieauswahl, Optionen,
Gegenstandsverteiler, Spielpunkte, Tagebuch und Uhr geprüft. Auch
Gruppenteilung, Gruppenwechsel, Wiedervereinigung sowie Speichern
und Laden in einer Testkopie wurden geprüft. Nach dem Laden stimmten
3D-Bild und Palette mit dem Ausgangszustand überein. Kleine
Bildabweichungen an Rand und Bedienelementen blieben sichtbar.

## Optionaler Menütest unter DOS

Für die Stadt gibt es zwei ganzzahlige Menügrößen. Beide werden aus
derselben deutschen Originaldatei gebaut. Die Zielordner vorher anlegen.

| Variante | Menüfläche | Abstand links und oben |
|---|---|---|
| A · Originalpixel | 320 × 200 | 160 und 140 Pixel |
| B · Doppelte Größe | 640 × 400 | 0 und 40 Pixel |

```text
python Bauen/SVGA/build_riva_640.py --menu-scale 1 Build/RIVA.EXE test-a/RIVA.EXE
python Bauen/SVGA/build_riva_640.py --menu-scale 2 Build/RIVA.EXE test-b/RIVA.EXE
```

Die Größe gilt für F7 und die unterstützten Auswahldialoge. Die Stadt
und der Kompass bleiben unverändert. Bei A entspricht ein Menüpixel
einem Bildpunkt, bei B einem Block von 2 × 2 Bildpunkten. Liegt der
Stadtzeiger außerhalb der Menüfläche, beginnt er in deren Mitte.
Die Maus bleibt während des Menüs auf die logische Fläche begrenzt.
Bei unveränderter Menüposition kehrt sie exakt zum Ausgangspunkt zurück.

Zum Testen in einer Spielkopie F7 und dann Einfügen drücken. A und B
zeichnen das Eingabefeld vor jeder Tastaturabfrage neu. Einen Namen
eingeben, mit Rücktaste korrigieren und mit Esc abbrechen. Danach einen
freien Namen eingeben, mit Enter speichern, das Menü verlassen und nach
einigen Schritten den neuen Stand wieder laden. Die ursprüngliche
Eingabelogik und das GAM-Format bleiben erhalten.

### Speicher und Auflösung

`riva_ab_capture.py` bündelt VBE-Modus, Bildgröße und logische Menügröße.
Aus ihnen ergeben sich unter anderem Menüursprung, Mausgrenzen und die
erste freie 64-KiB-Bank. Unterstützt wird weiterhin nur VBE 101h mit
640 × 480 und 8 Bit pro Pixel. Weitere Modi benötigen eigene Prüfungen
für Zeilenbreite, Bankwechsel und Projektion.

Falls der zusätzliche Code die letzte LE-Seite füllt, nutzt der Builder
bei Bedarf bis zu zwei weitere Seiten à 4096 Byte vor der Datengruppe.
Er passt die Seitentabellen an und vergleicht alle Relokationen vor und
nach der Erweiterung. Die Ladeadresse der Datengruppe bleibt erhalten.
Bei einer Überschneidung bricht der Build ab. Solange der Platz reicht,
bleibt die bisherige Seitenaufteilung bestehen.

### Variante C · historischer Vergleich

Für die bisherige Variante C bleibt der folgende Aufruf verfügbar.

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

Bei C wurden Laden und Abbrechen, die Beenden-Abfrage sowie die Rückkehr
zur Stadt geprüft. Die Korrektur der Dateinameneingabe gilt nur für A und B.
Bei beiden gelang Speichern mit Rücktaste, Abbrechen und erneutem Laden.
Weitere Unterdialoge sind einzeln zu prüfen.
Für die übrigen 2D-Oberflächen gilt weiterhin der bisherige Moduswechsel.
Der Menütest lässt STEP.BIN und EARLY.BIN aus Platzgründen aus.
In LATER.BIN bezeichnet die letzte Zahl die gesamte Pufferhöhe von 960
Zeilen. Die beiden sichtbaren Maße stehen vor der Zeilenbreite.

## Stadt und VGA-Rückfall

Der experimentelle Build schaltet im Stadt-Spielstand auf VESA 101h um.
Ohne Menüoption verwenden Spielstandmenü und Dialoge VGA. Für den geprüften S3-Pfad gelten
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
Aufruf die für diese Oberfläche gewählte Ausgabe.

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

## Hinweise zur Weiterentwicklung

Der Watcom-Build bleibt die Referenz. Das Python-Werkzeug erzeugt daraus
eine neue DOS/4GW-EXE. Im Spiel werden weder Python noch ein zusätzlicher
Treiber für die Menüzeichnung benötigt. Die Adressen gelten nur für das
deutsche LE-Abbild 1.12 mit MD5 `fb8f5fc3ba5454c7344c17aaf362de35`.
Python ohne `-O` und ohne `PYTHONOPTIMIZE` starten, damit die Prüfungen
der Originalbefehle und Relokationen aktiv bleiben.

### Vom Raster bis zum Bildschirm

1. `build_riva_640.py` wählt das Profil. `raster_workspace.py` reserviert
   zwei Kantentabellen für je 768 Zeilen und die Kehrwerttabelle im
   erweiterten Datenobjekt. Es korrigiert die LE-Relokationen, Abstände
   und Tabelleninitialisierung. Die Reserve bestimmt keine Bildauflösung.
2. `raster_pitch.py` korrigiert feste Zeilenabstände in Himmel, Rasterblöcken
   und transparenten Texturen. Der Pitch bezeichnet Bytes je Pufferzeile.
   Ein 320 × 200 großes Sichtfenster kann bereits einen Pitch von 640 haben.
   `overlay_pitch.py` berechnet für Zugriffe auf den 3D-Puffer die
   Zeilenadresse mit 32 Bit. Das betrifft Lesen und Zeichnen von Overlays.
3. `span_limits.py` behält die entrollten Originalschleifen für bis zu
   320 horizontale bzw. 200 vertikale Pixel. Größere transparente Spannen
   benötigen eine Schleife, weil ein berechneter Sprung sonst außerhalb
   des Originalblocks landen kann. Beide Endpixel zählen mit.
4. `riva_ab_capture.py` erzeugt die x86-Routinen und verbindet sie mit der
   EXE. Der Einsprung bei `0x1750bc` führt zur Bildausgabe. Bei aktivem
   S3-Modus gelangen 307.200 Farbindexbytes über das Bankfenster ins Bild.
   Im VGA-Rückfall müssen auch Palette, Viewport und Mausbereich stimmen.

### Adressen und Zustände

Alle Adressen sind virtuelle LE-Adressen. Für Code gilt
`Dateiposition = Beginn der Codeseiten + Adresse − Basis des Codeobjekts`.
Für Daten ist der erste Seiteneintrag des zweiten Objekts maßgeblich.
`branch()` berechnet relative Sprünge ab dem Folgekommando. `disp()`
verwendet einen zur Laufzeit bestimmten Bezugspunkt. Bei einem Verweis
auf ein umgesetztes Adressfeld zuerst dessen Inhalt lesen. Neue Eingriffe
gegen Originalbytes, Befehlsgrenzen und überlappende Relokationen prüfen.

| Stelle im deutschen Build | Aufgabe und Grund |
|---|---|
| `0x1218d2`, `0x121fec` | Stadt nach Laden bzw. Ortsbesuch wiederherstellen. `vesa_seen` merkt den erfolgreichen Modus, `vesa_active` die aktuelle Ausgabe. Offene Dialoge schützen. |
| `0x0ce7d4`, `0x0ce7ea` | Eintritt und Rückkehr eines Dialogs zuordnen. `modal_token` verhindert eine vorzeitige Rückkehr aus verschachtelten Fenstern. Die Kartenereignisse in `f_11f790` benötigen selbst keinen VGA-Wechsel. |
| `0x0d3761`, `0x0693e0` | Bewegungen und Klicks auf dieselben vergrößerten Zonen abbilden. Die ursprüngliche Aktion hängt von der aktuellen Spielzone ab. |
| `0x05bbcc`, `0x0bebd2` | F7 und Auswahlfenster vor der Eingabeabfrage darstellen. Nur bei `ui_active` die zusätzliche Bildseite verwenden. |
| `0x0a6866` | A und B stellen auch vor der blockierenden Tastaturabfrage des Editors das Bild dar. Andernfalls verarbeitet das Spiel unsichtbar die Eingabe. |

Der Bildschirmbereich ab A0000h zeigt jeweils die ausgewählte Bank.
Direktes Wiederherstellen eines alten VGA-Cursorrechtecks kann deshalb
Stadtpixel überschreiben. In der Stadt wird der Zeiger im 3D-Puffer
gezeichnet. Beim Menüaufbau bleibt die erste Seite ohne Cursor erhalten.
Die zweite Seite erhält bei jedem Durchlauf eine frische Kopie und die
sichtbaren Menüpixel. Nach der Ausgabe wieder die Menübank auswählen.

Für A und B gilt je Achse bei Eintritt innerhalb des Menüs
`logisch = (physisch − Ursprung) // Faktor`. Nach Bewegung gilt beim
Schließen `physisch = Ursprung + logisch × Faktor`. Ohne Bewegung den
gespeicherten Stadtpunkt verwenden. Das vermeidet Rundungsfehler und
bewahrt auch eine ursprüngliche Position außerhalb der Menüfläche.

### Prüffolge für Änderungen

- Für Rasteränderungen zuerst mit identischer Kamera bei 320 × 200
  Tabellen und Pitch getrennt variieren. Stimmen Renderpuffer und
  Bildspeicher überein, liegen sichtbare Streifen bereits vor der Kopie.
  Transparente Bäume und die Rechtecke von Kompass und Zeiger getrennt prüfen.
- In der ruhenden SVGA-Stadt `PRE.BIN` und `SVGA.BIN` desselben Frames
  vergleichen. Zusätzlich Palette und tatsächliche Aufnahmegröße prüfen.
  Zeitgesteuerte Bewegung kann unterschiedliche Kamerastände ergeben.
- Beide Bildschirmränder erreichen, drehen, gehen, Doppelklick und
  Leertaste vor einem interaktiven Gebäude testen. Den Schoner mit Taste
  und Maus beenden. Am verschlossenen Haus die zweite Meldung abwarten.
- F7, Abbruch, Auswahl, Texteingabe und Laden aus einer Spielkopie prüfen.
  Außerhalb der Zeigerbereiche das ruhende Stadtbild vergleichen.
  Den Gegenlauf mit `machine=vgaonly` durchführen. DOSBox kann VGA als
  640 × 400 aufnehmen, obwohl das Spiel 320 × 200 zeichnet.
- Bei Änderungen der LE-Seiten beide Erweiterungsgrößen und die Ablehnung
  einer dritten Seite prüfen. Die ursprünglichen 55.936 Relokationen des
  vorbereiteten Abbilds müssen beim Einfügen der Seiten erhalten bleiben.
  In DOSBox wurde Zusatzcode auf der ersten neuen Seite ausgeführt.
  Für die zweite Seite liegt eine Strukturprüfung vor. Tests auf echter
  DOS-Hardware stehen aus.

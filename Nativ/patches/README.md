# Erhaltene Portkorrekturen

`prepare_sources.py` wendet diese Quellpatches nach der Watcom-Umwandlung an.
Der Kontext muss exakt passen; bei geänderter Ausgangsquelle bricht der Aufbau
mit dem betroffenen Patch und der Quellzeile ab.

- `mouse.patch`: Nullprüfung des Hintergrundrechtecks aus dem geprüften G52-Stand.
- `xdialog_t2.patch`: G52-Korrektur für erschöpfte Gesprächsthemen einschließlich Zeigerprüfungen.
- `ch_skill.patch`: bestehende Deklarationsreihenfolge der nativen Arbeitsfassung erhalten.

Astra AR1, 18.11.2026: frische Erzeugung aller 576 Einheiten in einer getrennten
Port-Arbeitsablage ergab nach Anwendung dieser Patches null Abweichungen zum
geprüften Quellstand. Die Originalquellen werden nicht verändert.

- `gz_068f40.patch`: kooperative Plattform-/Timer-Pumpe am Hintergrundzyklus f_069460, damit Kampf-Animationsschleifen weiterlaufen (AR1, drei Varianten mit Sieg/Niederlage geprüft).

- `gz_06ac20.patch`: Zieltyp0 zuerst prüfen; unveränderte Standard-Klangentscheidung ohne Monsterabfrage über Null (Original-ASM 0x6b055–0x6b076, AR1).

- `gz_085d60_t1.patch`: KI-Zielbyte vorzeichenlos gegen0xff prüfen (Original0x863f0).
- `gz_0d3860_t1a.patch`: Mausrechtecke über expliziteZeiger, einheitlicheAufrufkonvention beiSichern/Wiederherstellen.
- `chapter.patch`: Watcom-DestruktorSlot0/Flag2fürFontobjekt, verhindertfalschenGlyphenaufrufbeimKapitel-/GameOver-Ende.

AR1 02:28: ErneuteErzeugungaller576EinheitenmitallenKampfkorrekturen: nullByteunterschiedezumArbeitsstand. Patch-KontextjetztwieQuellenbytegetreuüberLatin1gelesen; vorherUTF8/Latin1-MischungbeiUmlautenimKommentar.

- `hyperhlp_t2.patch`: f_09e220 liefert Textbreite/-höhe über einen expliziten Ausgabepuffer, wie von allen Layout-Aufrufern erwartet. Behebt reproduzierten F1-Absturz durch verschobene Parameter.
- `fz_15689d_t4.patch`: f_15d90c und f_15dadc liefern Linkrechteck beziehungsweise Ankerposition über die vorhandenen Ausgabezeiger der Hilfenavigation. Original-Assembler unter arbeit/AR1/hilfe_rechteck_original.asm. In der fünften Abgabe mit allen drei Varianten geprüft.


AR1,18.11.03:14: `fz_15689d_t3a1.patch` ergänzt die explizite Arraykonstruktor-Übergabe in f15bcf0. Zusammen mit `hyperhlp_t2.patch` und `fz_15689d_t4.patch` besteht die private F1-/Verweisprobe hilfe_06. Die zugehörigen Datentabellen- und Laufzeitkorrekturen stehen in gen_data.py und riva_crt_and_stubs.cpp; fünf geprüfte Einheiten nach frischer Quellerzeugung unverändert reproduziert. Offizielle Variantenabnahme in Abgabe5 mit zwölf bestandenen Läufen abgeschlossen.

- `dialog_t1.patch`: Initialisierungsbuffer ab d1c21b4 statt falsch interpretierter memset-Rückgabe; eindeutiges Altportmuster (103malDeut in Sonderphasen) wird beim Laden der Dialogdatei berichtigt, andere Gesprächswerte bleiben erhalten.
- `diskmen2_t1.patch`: überspringt die leeren Punktverzeichnisse aus frühen Port-Spielständen trotz deren fehlerhafter Blocklänge. Neue Spielstände erhalten durch den korrigierten CRT-Attributfilter keine solchen Einträge.

- `exposami.patch`: f0696b0 gibt den initialisierten Objektzeiger explizit zurück. Original EAX bleibt self; Aufrufer benötigt diesen Wert. Verhindert Abhängigkeit von zufälliger Registerbelegung.

- `gz_020420_t1.patch`: Friedhofsdispatcher f0211c0 reicht this an die Grab-, Totengräberhaus- und Beinhausaktionen weiter. OriginalEAX bleibt erhalten; parameterlose Castaufrufe verursachten bei normalem Beinhausbesuch einen Absturz. Beleg `arbeit/AR1/beinhaus_vor_this`, Original `friedhof_dispatch_original.asm`.

- `tdmalloc_neu.patch`: f11f6e0 lädt die Szenendatei über f15e469, damit der virtuelle DOS-Pfad auf den Windows-Spielordner abgebildet wird. Original11f735 ruft dieselbe Schnittstelle; vorheriger direkter fopen-Aufruf umging die Port-Pfadübersetzung. Kandidatenlaufabnahme unter arbeit/AR1/szenenpfad_pruefung.json; frische576Quellen ohne Abweichungen reproduziert.

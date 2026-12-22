# Änderungen

PiconManager ("Picon Manager by VTi") lädt Picons für die Sender der Bouquets aus den Picon-Sets von
[picons.vuplus-support.org](http://picons.vuplus-support.org/) und anderen Quellen.

English: [CHANGELOG.md](CHANGELOG.md).

## 2.8.2 - 2026-12-22

- Picons sichern: „Sichern als“ hat eine dritte Auswahl, „nur Listen der Sender“ - keine Picons, nur welche Sender ein
  Picon haben und welche nicht, auch wenn der Picon-Ordner noch leer ist. Für die Sender der Bouquets oder für alle
  TV- und Radiosender der Senderliste (auch die in keinem Bouquet), als Text mit ausgerichteten Spalten zum Lesen in
  jedem Editor oder als CSV.
- Die Listen nennen den Dateinamen, den ein fehlendes Picon braucht, und TV oder Radio. CSV-Dateien sind mit
  Semikolons getrennt, wenn die Sprache des Receivers ein Dezimalkomma hat: Excel öffnete sie dort in einer Spalte.

## 2.8.1 - 2026-12-20

- Picons laden / wiederherstellen: Freier Platz und die Flash-Grenzen werden vor dem Schreiben geprüft, wie beim
  Download (ein Archiv mit allen Picons landete ohne Warnung im internen Flash).
- Mehr: „Picon aus dem TV-Bild (experimentell)“ sucht das Senderlogo in etwa einer Minute Videobilder des laufenden
  Senders (das Logo steht still, das Bild dahinter bewegt sich; nur die oberen Ecken) und bietet es im
  Bouquet-Picons-Editor wie ein eigenes Bild an (Picon-Stil, Speichern, Rückgängig). Mehrere Funde (die andere
  obere Ecke, eine Einblendung neben dem Logo und ihre Teile): LINKS / RECHTS wechselt zwischen ihnen. Am besten
  klappt es mit deckenden, farbigen Logos; ein weißes, durchscheinendes Logo liefert nur die Form, eine
  still stehende Spielstand-Einblendung kann stattdessen gefunden werden. Nur sichtbar, wenn das Image das
  Videobild abgreifen kann.
- Tastenleiste: LINKS / RECHTS wird angezeigt, wo es etwas tut (die Funde aus dem TV-Bild, „Behalten“ bei „Gleicher
  Name, anderes Bild“), MENU („Stile“) im Picon-Stil-Fenster; vorher nannte sie nur der Hilfetext.
- Mehr: „Info: Plugin, System, Berichte“ - Seiten (LINKS / RECHTS) mit Version, Lizenz (GPLv3) und Quelle des
  Plugins; Image, die Picon-Ordner mit ihren Picons und dem freien Platz, freier Flash, Python / Pillow, die
  Programme für 7z- / RAR-Importe und das TV-Bild, die wichtigsten Einstellungen; die Berichte (GELB):
  Debug-Protokoll (sein Ende, BLAU leert es), letzte Picon-Prüfung, Sender ohne Picon des letzten Downloads,
  Änderungen des Bouquet-Picons-Editors und Zusammenführen / Verschieben, Sets des Picon-Ordners und eigene
  Quellen. GRÜN schreibt alles in piconmanager-info.txt neben der Logdatei (sonst /tmp) für einen Forenbeitrag.

## 2.8.0 - 2026-12-20

- Picon-Ordner: Ohne vom Nutzer gewählten Ordner nimmt das Plugin den Ordner, aus dem das Image seine Picons zeigt,
  und sucht ihn bei jedem Öffnen neu (er stand ab dem Start von enigma2 fest: vor dem Einhängen eines Laufwerks oder
  dem ersten Picon der Flash-Ordner, auch wenn die Picons auf dem USB-Stick lagen). Hat das Image noch kein Picon
  gezeigt, der Ordner mit den meisten Picons.
- Picon-Ordner: Ein gewählter Ordner ohne Picons, während genau ein anderer Ordner Picons der Sender hat: einmal die
  Frage, diesen zu verwenden.
- GELB: alle Picon-Ordner der Box in einer Liste - automatisch (der Ordner des Images), die Ordner mit Picons der
  Sender und des Frontdisplays (Anzahl, Laufwerk, Set), die üblichen Ordner, die ein eingehängtes Laufwerk bekommen
  kann, und der Dateibrowser für jeden anderen Ordner. Ein Hinweis, wenn mehrere Ordner Picons der Sender haben.
- ROT öffnet den Bouquet-Picons-Editor (es schaltete durch die Laufwerke; GELB listet sie jetzt).
- Mehr: "Picon-Ordner aufräumen" führt mehrere Picon-Ordner in einem zusammen: Picons, die der gewählte Ordner nicht
  hat, werden kopiert, dieselbe Datei doppelt ist keine Frage, bei einem Picon mit gleichem Namen, aber anderem Bild
  behält der Nutzer das des Zielordners, das neuere oder wählt jedes einzeln (beide nebeneinander). Danach werden die
  anderen Ordner in <Ordner>.merged-<Datum und Uhrzeit> umbenannt (das Image findet sie nicht mehr). Rückgängig machen
  und diese Sicherungsordner löschen im selben Menü. Ordner fürs Frontdisplay (piconlcd) werden nur untereinander
  zusammengeführt; ein Ordner picon_lcd (openATV sucht ihn nicht) kann in piconlcd umbenannt werden. Freier Platz und
  die Flash-Grenzen werden geprüft, die Picon-Pfade der Multi-Path-Einstellungen von openATV, die einen
  zusammengeführten Ordner nannten, können auf den Zielordner umgestellt werden.
- Mehr: "Picon-Ordner auf ein anderes Laufwerk verschieben" verschiebt einen Picon-Ordner (z. B. aus dem vollen
  Flash) in den Ordner picon (piconlcd) eines anderen Laufwerks, den das Image von selbst findet; Set und Einstellungen
  des Ordners gehen mit. Der alte Ordner wird in <Ordner>.merged-<Datum und Uhrzeit> umbenannt: gleich oder später
  löschen oder das Verschieben rückgängig machen in "Picon-Ordner aufräumen". Beim Löschen von Sicherungsordnern
  verschwindet auch ein Ordner, den sie leer zurücklassen (XPicons von XPicons/picon).
- Mehr: "Picons prüfen" zeigt aus Sicht des Picon-Renderers des Images, warum Sender der Bouquets kein Picon haben:
  defektes Bild, kaputter Link, Picon in einem anderen Ordner als dem, aus dem das Image zeigt (es bleibt beim ersten
  Ordner, in dem es ein Picon gefunden hat), oder in einem Ordner, in dem es nicht sucht, ein Dateiname, den es nie
  findet (Großbuchstaben, .PNG, Zeichen wie ? oder :, ein Punkt am Ende, Umlaute in anderer Unicode-Form), VTi-Namen,
  ein Picon unter einer älteren Service-Referenz (der Sender ist umgezogen), ein Picon in "removed". Es repariert
  solche Dateinamen (Links und Markierungen eigener Picons ziehen mit, nichts wird überschrieben), kopiert Picons
  umgezogener Sender unter den neuen Namen, löscht kaputte Links, legt Picons aus "removed" zurück und schreibt die
  Liste aller Sender in piconmanager-check.txt neben der Logdatei. Im Bouquet-Picons-Editor sagt MENU dasselbe für
  einen Sender.
- Frontdisplay: Ordner piconlcd werden gefunden und aktualisiert wie die anderen; der erste Download in einen schlägt
  einen Picon-Stil fürs Display vor.
- Aktualisierung der Picon-Ordner: Ein Ordner, den es nicht gibt (Laufwerk nicht eingehängt, durch Zusammenführen
  umbenannt), wird übersprungen.
- Schneller: Die Übersetzungen werden einmal nachgeschlagen (jeder Text suchte die Sprachdateien erneut auf dem
  Laufwerk; die Liste einer Picon-Prüfung mit 9000 Sendern brauchte 45 s, jetzt dauert die ganze Prüfung 3 s).
- Picon-Stil "holografisch": keine dunklen Ecken mehr bei Picons 220x88 und 400x160; eine fehlende Glas-Grafik lässt
  Form und Rahmen nicht mehr weg; Oberflächen und Texturen hellen die Farbe nicht mehr um eine Stufe auf.
- Die Flash-Warnung kommt nicht mehr für USB- / HDD-Laufwerke mit NTFS oder exFAT (ntfs-3g).
- Sicherung in einem anderen Namensformat: Die Prüfung des freien Platzes zählt jede Kopie (eine Picon-Datei kann
  unter mehreren Namen gesichert werden).
- Ein fehlgeschlagener Download sagt das (er brach nur ab); ein Programm für 7z- / rar-Archive, das sich nicht
  installieren ließ, wird nicht immer wieder angeboten; ein 7z- / rar-Eintrag, größer als ein Picon, wird nie
  entpackt, ein Link in so einem Archiv wird als Datei gespeichert.
- Logos und eigene Bilder größer als 4096 x 4096 Pixel werden nicht gelesen (Speicher des Receivers).
- Kleinere Korrekturen: Paletten-PNGs zeigen ihre echte Farbtiefe, die Restzeit eines Downloads wird gerundet (kein
  "60 min"), der Hinweis auf neue Sender ohne Picon wartet auf ein noch nicht eingehängtes Laufwerk, das Log nennt
  alle Optionen des Picon-Stils.
- "Picons prüfen": das Ergebnis ist ein Fenster mit der Zusammenfassung und den Reparaturen darunter (die
  Zusammenfassung war im Titel einer Liste abgeschnitten); die Reparaturen laufen im Hintergrund; kaputte Links und
  "removed" zählen Dateien, nicht Sender.
- "Picon-Ordner aufräumen": das Menü zeigt rechts den ganzen Eintrag und die Sicherungsordner eines Zusammenführens.
- Schneller, und die Oberfläche bleibt nicht mehr stehen: der Hintergrund eines Picon-Sets wird etwa 1,5-mal
  schneller gefunden, große IPTV-Logos werden zuerst verkleinert, die Transparenz eines Picons wird ohne Kopie des
  ganzen Bildes gelesen, pngquant wird einmal gesucht, eine Vorlage lädt, ohne die anderen Picons aufzuhalten. "Alle
  Picons löschen", der Hinweis auf neue Sender ohne Picon, die Platzprüfung eines Downloads, "Picons in ein anderes
  Namensformat umbenennen" und die Prüfungen des Bouquet-Picon-Editors laufen im Hintergrund; die Ordnerauswahl liest
  jeden Ordner nur einmal.
- Sets nach Namen: "RTL Nitro", "BBC News", "VOX up" und andere eigene Sender bekommen nicht mehr das Basislogo
  ("RTL", "BBC", "VOX"), wenn das Set kein Picon für sie hat.
- Picon-Ordner, in deren Pfad ein Ordnername mit "_" beginnt oder endet, bekommen einen eigenen Datenordner (zwei
  solche Pfade konnten sich einen teilen); die Daten ziehen von selbst um.

## 2.7.10 - 2026-12-17

- ROT "Laufwerk auswählen" bietet nur noch Picon-Ordner auf eingehängten Laufwerken an, die es gibt oder die sich in
  einem vorhandenen Ordner anlegen lassen (ohne USB-Stick ging es auf /media/usb/picon, der Download brach dann mit
  "ist nicht installiert" ab); nach dem letzten Ordner geht es wieder mit dem ersten weiter, ein Ordner, der nicht in
  der Liste ist (z. B. auf einem abgezogenen Laufwerk), wechselt zum ersten.
- Download (GRÜN): einen Picon-Ordner, den es noch nicht gibt, legt er erst nach einer Rückfrage an.
- Download (GRÜN): Warnung, wenn der Picon-Ordner im internen Flash liegt und der Download die Grenzen überschreitet,
  mit denen openATV Picon-Pakete (opkg) vom Flash fernhält: mehr als 8000 Dateien, mehr als 10 MB, weniger als 32 MB
  blieben frei oder zu wenige freie Dateieinträge (Inodes). Empfohlen wird ein Ordner auf HDD oder USB-Stick, auf
  Wunsch werden die Picons trotzdem im Flash gespeichert. Als Flash zählt wie bei opkg alles, was kein USB-, SATA-
  oder NVMe-Laufwerk und keine SD-Karte ist (Netzwerkfreigaben und RAM nicht); ein Update des Sets, das der Ordner
  schon hat, fragt nicht noch einmal.

## 2.7.9 - 2026-12-14

- Download-Fenster: die Text-Picons für die Sender ohne Picon nach einem Download zeigen ihren Fortschritt und etwa
  die restliche Zeit (das Fenster stand solange auf 100 %); ROT bricht sie ab (das Fenster ging zu, die Text-Picons
  liefen weiter).
- Download-Fenster: die zweite Zeile eines langen Set-Namens war abgeschnitten.
- Download-Fenster: etwa die restliche Zeit eines Downloads auf dem Balken (Sets mit Dateiliste; es zählen nur die
  Picons, die wirklich geladen werden, nicht die im Set fehlenden oder unveränderten).
- Download: die Aufträge werden in einem Thread zusammengestellt (Tausende IPTV-Sender machten die GUI sekundenlang
  beschäftigt).
- Download-Ergebnis: was die Sender bekommen haben - Picons geladen (unverändert, Symlinks), kein Picon im Set,
  Text-Picons erstellt und die Sender, die noch gar kein Picon haben (vorher "Erfolgreich" / "Fehler"; die Fehler waren
  die Sender, für die das Set kein Picon hat).
- IPTV-Sender, neue Einstellung "IPTV-Sender: Logo ohne Land und Zusätze suchen" (aus als Vorgabe): für einen Sender,
  für den das Set kein Logo hat, wird noch einmal ohne das Land vorne und Zusätze wie HD, FHD, RAW, HEVC gesucht
  ("DE | Sky Sport 2 FHD RAW" findet "Sky Sport 2"). Für die Logo-Sets, die SNP-Sets, die VTi-"by Name"-Sets und den
  Import von Picons aus einem Archiv; die Service-Referenz-Sets haben keine Namen.
- Import von Picons aus einem Archiv (zip, rar, 7z, tar): auch die anderen Schreibweisen eines Sendernamens ("hd", Land,
  Region, Zahlen als Ziffern); eine Picon-Datei, die sich mehrere Sender teilen, bekommt das Picon des DVB-Senders.
- IPTV-Einträge eines einzelnen Events (Spiel mit Datum oder Uhrzeit) bekommen kein Text-Picon.
- Logo-Sets (PiconBrowser ...) probieren auch die anderen Schreibweisen eines Sendernamens wie die SNP-Sets ("hd",
  Land, Region, Zahlen als Ziffern).
- Ein Download pro Picon-Datei: IPTV-Bouquets nutzen die Sat-Referenz eines Senders unter anderem Namen, beide luden ein
  anderes Logo in dieselbe Datei (das letzte gewann). Der Sender mit Logo kommt zuerst, ein DVB-Sender vor IPTV; ein
  IPTV-Sender ohne Logo, dessen Datei ein anderer Sender bekommt, gilt nicht mehr als "nicht gefunden".
- Download: keine Log-Zeile mehr für jeden Sender ohne Picon (die Liste folgt am Ende); Tausende davon (IPTV) machten
  die GUI kurz beschäftigt.
- Picon-Stil, Hintergrund aus den Picons eines Ordners: ein Set mit verschiedenen Hintergründen (z. B. Sky Go blau
  und weiß) ergab eine Mischung (ab drei: ein weißer Hintergrund, größtenteils von außen aufgefüllt). Die Picons werden
  jetzt nach den Farben an ihrem Rand in Gruppen sortiert; bei mehreren Gruppen wird die Gruppe in einer Liste mit
  Beispiel-Picons gewählt (Dateiname mit der Gruppennummer). Logos bis an den Rand bleiben in ihrer Gruppe; ein Set
  mit einem Hintergrund je Sender bekommt "kein gemeinsamer Hintergrund".
- Picon-Stil, neue Einstellung "Logo in einer Farbe" (weiß, schwarz, eine Farbe oder automatisch: weiß auf dunklem
  Hintergrund, schwarz auf hellem), wie die weißen Picon-Sets: weiße Teile innerhalb der farbigen Teile eines Logos
  (weiße Schrift in einem roten Kasten) werden zu Löchern, eine dünne Fuge hält die Teile auseinander. Für transparente
  Picons; ersetzt den Logo-Kontrast.
- Picon-Stil: schnelles Durchschalten einer Option erzeugt nicht mehr pro Schritt eine Vorschau (die letzte kam erst
  nach allen anderen, mit Relief und Glas eine Minute und mehr); die Listen von "Picon wählen" und der
  Hintergrund-Gruppen hatten in manchen Skins eine winzige Schrift.
- Bouquet-Picon-Editor, Text-Picon eines Senders: der mit BLAU gewählte Stil bleibt für die nächsten Text-Picons,
  solange der Editor offen ist (jedes begann wieder mit dem Stil der Einstellungen).
- Text-Picons haben das Dateidatum 1.1.2000 (die Zeit 0 zeigte im Windows-Dateimanager kein Datum); ein Download
  ersetzt sie weiterhin, wenn das Set ein Picon für den Sender hat.

## 2.7.8 - 2026-12-12

- Text-Picons: der Sendername als Picon, für Sender, für die keine Quelle ein Logo hat (Feeds, kleine Regionalsender,
  IPTV ohne Logo). Der Name wird auf bis zu 3 Zeilen umbrochen und so groß wie möglich gesetzt, im Picon-Stil (helle
  Schrift auf dunklem, dunkle auf hellem Hintergrund). Bouquet-Picons-Editor: MENU „Text-Picon für ...“ (Vorher /
  Nachher, BLAU ein anderer Stil) und „Text-Picons für die Sender ohne Picon“ (ohne die IPTV-Sender, solange die
  Downloads IPTV auslassen). Picon-Stil, Abschnitt „Text-Picons“
  (wird mit den Stilen gespeichert, exportiert und importiert, „Text-Picons erstellen“ selbst gehört nicht zum Stil;
  die Vorschau zeigt Text-Picons, solange eine seiner
  Optionen gewählt ist): „Text-Picons erstellen“ Ja: ein Download erstellt ein komplettes Set aus Text-Picons für alle
  Sender der Bouquets, statt die Picons des Sets zu laden (eigene Picons bleiben, der Bouquet-Picons-Editor kann es
  rückgängig machen); nur für fehlende Picons: nach einem Download bekommen die Sender ganz ohne Picon eines. Ein
  Text-Picon ist kein eigenes Picon: ein späterer Download ersetzt es, wenn das Set ein Picon für den Sender hat.
  Schriftart (automatisch, die Schriften des Images und des Skins, eigene Schriften in
  /etc/enigma2/PiconManager/fonts), Textfarbe (automatisch oder eine der Stil-Farben), fett / kursiv (für jede
  Schrift), unterstrichen, Kontur, Schatten, Großbuchstaben, höchstens so viele Zeilen, höchstens diese Schriftgröße.
- Picon-Stil: MENU „Hintergrund aus den Picons eines Ordners...“: der Hintergrund eines Picon-Sets aus seinen Picons
  gewonnen (je Pixel die Farbe, in der die meisten Picons übereinstimmen; in der Mitte unter den Logos die Farbe, die
  die meisten von bis zu 240 Picons dort haben und die den Hintergrund ringsum fortsetzt), als eigene Grafik in
  /etc/enigma2/PiconManager/backgrounds gespeichert und ausgewählt; neue Picons bekommen so den Look eines Sets, das
  nicht mehr gepflegt wird.
- Picon-Stil: fünf neue Hintergründe, so aus freien Picon-Sets gewonnen, 500x300: blue_waves, dark_stone_frame,
  film_strip_light, film_strip_stars, neon_frame.
- Unbenutzte Picons entfernen: BLAU „Einem Sender zuweisen“: das Picon wird das Picon eines Senders (auf seinen
  Service-Referenz-Namen umbenannt, danach ein eigenes Picon, rückgängig im Bouquet-Picons-Editor); die Sender, die dem
  Picon-Namen am ähnlichsten sind, zuerst, die ohne Picon vor denen mit einem (vor dem Ersetzen eines Picons eine
  Frage), IPTV-Sender mit „(IPTV)“ markiert (hinter den anderen, solange die Downloads IPTV auslassen), „Sender
  suchen“ mit der Tastatur.
- Einstellungen: „Bouquet-Picons-Editor auch im“ Menü der Senderliste (der Editor startet beim dort markierten
  Sender) und / oder im Erweiterungsmenü (beim laufenden Sender). „Bouquet-Picons-Editor: auf den Sender umschalten“:
  der Sender unter dem Cursor läuft nach einer Sekunde Ruhe; beim Beenden kommt der Sender von vorher zurück.
- Bouquet-Picons-Editor: eine Zeile mit Orbitalposition (oder Kabel, Terrestrisch, IPTV) und Provider des Senders.
- Mehr: „Picons sichern“ in eine ZIP-Datei oder einen Ordner (Zielordner frei wählbar): so wie sie sind (alle
  Picons des Ordners oder die der Sender) oder unter den Namen eines Namensformats, wahlweise mit CSV-Listen der
  Sender mit Picon, ohne Picon und ohne Dateinamen in diesem Format.
- Mehr: „Picons laden / wiederherstellen …“: eine Liste mit den Sicherungen und
  Archiven des Sicherungsordners (oder eines anderen Ordners) und den eigenen Quellen, dort angelegt und entfernt
  (Adresse http / https oder Pfad eines Archivs oder Ordners, gespeichert in /etc/enigma2/PiconManager/sources.txt:
  eine pro Zeile, wahlweise mit einem Namen für die Liste als „Name | Adresse“, auch am PC bearbeitbar: UTF-8,
  UTF-16 oder Windows-1252). Archive aller Art: zip (auch anderer Tools, Picons in einem Unterordner), tar.gz /
  .xz / .bz2 / .zst (zst braucht ein Image mit Python 3.14), ipk-/deb-Picon-Pakete (auch die alte tar.gz-Art und
  ihre Symlinks auf die Logos), 7z und rar (fehlen die Programme 7zip / unrar, wird
  die Installation angeboten). Dann alle Picons (bei einer Sicherung zuerst) oder nur die Picons der Sender, für
  die ein Download Picons lädt (Bouquets der Einstellungen, ohne IPTV / Radio, wenn sie ausgeschlossen sind),
  gefunden wie der Picon-Renderer sie sucht und gespeichert im Namensformat von „Speichern als“ (Service-Referenz:
  unter dem Namen des Senders wie beim Download; das Picon des Senders in den anderen Formaten geht, wie nach
  einem Download). Eigene Picons bleiben, wie sie sind; rückgängig im Bouquet-Picons-Editor (nicht bei mehr als
  25 MB geänderter Picons, die Undo-Kopien liegen im Flash: die Meldung sagt es).
- Mehr gruppiert, mit Linien dazwischen: Picons bearbeiten (Bouquet-Picons-Editor, unbenutzte Picons entfernen,
  in ein anderes Namensformat umbenennen), was die Downloads laden (Picon-Stil, Bouquets, Sets), sichern / laden,
  aktualisieren.
- Downloads prüfen jedes Picon: ein PNG mit Bildgröße und Endmarke; ein abgebrochenes Picon (weniger als der
  Server angekündigt hat) wird neu geladen, ein kaputtes ausgelassen (das Log nennt es). Picons aus Archiven auch.
- „Picons aller Sender speichern als ...“ ist vom MENU des Bouquet-Picons-Editors ins Mehr-Menü gewandert, als
  „Picons in ein anderes Namensformat umbenennen ...“ (es benennt den ganzen Piconordner um).
- Namensformat „Sendername UTF-8 (utf8snp)“: der Sendername klein geschrieben mit Leerzeichen, Umlauten und
  anderen Schriften, so wie ihn der Picon-Renderer von openATV zuerst sucht; für Downloads, die Umwandlung im
  Editor und Sicherungen.
- IPTV-Sender ohne IDs (4097:0:1:0:0:0:0:0:0:0:URL, aus m3u-Listen erstellte Bouquets) teilen sich einen
  Service-Referenz-Picon-Namen: ein darunter gespeichertes Picon war das Picon aller dieser Sender. Sie bekommen ihr
  Picon jetzt unter dem Sendernamen (Downloads, Editor, Text-Picons, Zuweisen), ein geteiltes
  Service-Referenz-Picon wird dafür entfernt.
- Übersetzungen: die neuen Texte in allen 13 Sprachen. locale/updatepot.sh wie bei ServiceApp / E2iPlayer: keine
  geratenen (fuzzy) Übersetzungen, keine Quellzeilen-Verweise, Prüfung mit msgfmt -c (die po-Dateien sortiert erst
  sein nächster Lauf).

## 2.7.7 - 2026-12-11

- Picon-Stil: 25 weitere Farben (Anthrazit, Silber, Creme, Stahlblau, Himmelblau, Eisblau, Cyan, Petrol, Türkis,
  Mint, Dunkelgrün, Smaragdgrün, Hellgrün, Dunkelrot, Bordeaux, Koralle, Bernstein, Braun, Kupfer, Bronze, Beige,
  Gold, Pflaume, Lavendel, Magenta), 42 insgesamt.
- Picon-Stil-Editor in Abschnitten (Hintergrund, Logo, Form und Rahmen, Ausgabe). Die Einstellungen früherer
  Versionen werden übernommen; die geladenen Picons bleiben gültig, solange nichts geändert wird.
- Hintergrundfarbe: Finish (Satin, Hochglanz, Metallic, Chrom, Verlauf linear oder radial, Perlmutt, Holografisch,
  Chamäleon), zweite Farbe für Verläufe und Chamäleon, Struktur (gebürstet, Leinen, Leder, gehämmert, Mosaik, Waben,
  Punkte, Streifen, Karo, Glitzer, Rost, Patina) und Vignette.
- Hintergrund und Glas-Effekt: eigene Grafik in einer eigenen Zeile.
- Logo: Effekt Schatten, Leuchten (mit Farbe) oder Relief; Logo-Kontrast "Dunkle Teile hell", "Helle Teile dunkel"
  oder automatisch (ersetzt "Dunkle Logoteile aufhellen"); die Spiegelung geht auch für Picons mit eigenem Hintergrund.
- Form: eckig, abgerundet, abgeschrägt, eingekerbt, Kissen, bauchig, Squircle, zwei Ecken, Sechseck und schräg,
  mit Stärke und runden Ecken für Kissen und bauchig. "Abgerundete Ecken" wird zur Form "Abgerundet".
- Rahmen: Linie oder 3D-Kante mit Breite, Farbe, Finish, zweiter Farbe und Deckkraft. Form und Rahmen gelten auch
  für Picons mit eigenem Hintergrund; das Logo hält Abstand zum inneren Rand des Rahmens.
- Stil-Vorschau: durch die Picons der Bouquet-Sender blättern (Gelb/Blau oder CH-/CH+) und Mehrfachansicht mit 4
  oder 6 Picons (Taste 0).
- Gruppe *OwnerPlugins*: die SNP-Logos von [OwnerPlugins/logos](https://github.com/OwnerPlugins/logos) (Lululla),
  etwa 40000, meist 220x132 transparent.
- "Nicht älter als X Tage" blendet die Logo-Sets (PiconsUpdater, OwnerPlugins, PiconBrowser) nicht mehr aus: sie
  ändern sich selten und werden ohnehin über ihre Listen geladen.
- Hauptfenster: die Vorschau zeigt beim Laden "Bitte warten..." und einen Hinweis, wenn es kein Vorschau-Picon gibt
  (vorher: ein leeres Feld).
- Tasten-Symbole (0, MENU, EPG, INFO, HELP, CH) einheitlich, ohne den weichen Schatten, der über dem TV-Bild als
  dunkler Rand zu sehen war; sie und die Ringe der Farbtasten skalieren jetzt mit dem Skin (scharf und rund in Full HD
  / WQHD, auf einer Linie mit den Tastentexten). Die Tastentexte passen in allen Sprachen.
- Die Senderübersicht heißt jetzt Bouquet-Picons-Editor.
- Bouquet-Picons-Editor nach Bouquets gruppiert (Taste EPG oder Einstellung): eine Zeile je Bouquet mit der Zahl der Sender
  und der ohne Picon, erst die TV-, dann die Radio-Bouquets; ein Sender in mehreren Bouquets steht in jedem davon
  („in 3 Bouquets“). CH+/CH- springen zum nächsten / vorigen Bouquet, MENU „Zum Bouquet springen“ und „Sender suchen“.
- Bouquet-Picons-Editor: eigene Picons. Ein in der Übersicht gespeichertes Picon (eingefügt, ausgewählt, aus allen Quellen,
  mit Stil, eigenes Bild) ist als eigenes Picon markiert (blau in der Liste); der Download und die Aktualisierung der
  Picon-Ordner behalten es und ersetzen oder löschen es nicht, auch nicht das Picon des Senders in den anderen
  Namensformaten (vorher kam ein von Hand ersetztes Picon mit dem nächsten Download zurück). Über MENU wird ein Picon
  als eigenes markiert oder die Markierung entfernt.
- Bouquet-Picons-Editor: MENU „Picon in allen Quellen suchen“: das Picon des Senders im Set des Picon-Ordners, in den
  PiconBrowser-Sets, bei PiconsUpdater und OwnerPlugins, im Picon-Stil und in der Picon-Größe des Ordners zum
  Durchblättern; GRÜN übernimmt eins. Taste 0 zeigt 4, 9 oder 16 Quellen nebeneinander (OBEN / UNTEN: die Reihe darüber /
  darunter).
- Bouquet-Picons-Editor: MENU „Picon-Stil auf dieses Picon anwenden“ und „Eigenes Bild“ (PNG, JPG … z. B. vom USB-Stick,
  auf die Picon-Größe skaliert, mit oder ohne Picon-Stil), jeweils mit Vorher-/Nachher-Vorschau. BLAU wählt dort und in
  „Picons aus allen Quellen“ einen Picon-Stil nur für dieses Picon; die Picon-Stil-Einstellungen bleiben, wie sie sind.
- Bouquet-Picons-Editor: Rasteransicht mit 12 Picons (Taste 0); GELB wechselt zwischen allen Sendern, nur denen ohne Picon
  und nur auffälligen Picons (defekt, sehr klein, andere Größe als die meisten, nicht transparent unter
  transparenten).
- Bouquet-Picons-Editor: Rückgängig. Jede Änderung der Übersicht lässt sich zurücknehmen (MENU „Rückgängig“), die letzten 30;
  die alten Picons liegen in /var/lib/PiconManager/undo (höchstens etwa 20 MB), nicht im Picon-Ordner.
- Picon-Stil: MENU speichert den Stil unter einem Namen, lädt und löscht gespeicherte Stile
  (/etc/enigma2/PiconManager/styles) und exportiert / importiert sie (piconmanager_style_*.json in /media/hdd,
  /media/usb oder /tmp) zum Weitergeben.
- Set pro Bouquet: ein Download für einige Bouquets behält Set und Picon-Stil der anderen Bouquets des Picon-Ordners.
  Die Aktualisierung der Picon-Ordner lädt jedes Set für die Sender seiner Bouquets (ein Sender in mehreren davon
  bekommt das neueste Set); vorher lud sie nur das letzte Set für alle Bouquets. Mehr > „Sets des Picon-Ordners“ zeigt
  sie an.
- Download: bekommen Sender kein Picon, fragt das Ergebnis, ob der Bouquet-Picons-Editor mit den Sendern ohne Picon
  geöffnet werden soll (um ihre Picons zu suchen und zuzuweisen); die Liste bleibt in missing_picons.txt.
- Neue Sender ohne Picon: nach einem Sendersuchlauf oder einer Änderung der Bouquets nennt eine Meldung die neuen
  Sender der Download-Bouquets ohne Picon; Ja öffnet den Bouquet-Picons-Editor mit ihnen (Einstellung, an).
- Dateien eines unterbrochenen Schreibvorgangs (Absturz, Stromausfall) werden beim nächsten Start des Editors oder
  eines Downloads entfernt.
- Im Picon-Ordner liegen nur Picons: die Hilfsdateien (Versionsliste, Set-Markierung, Sets pro Bouquet, eigene Picons,
  die Liste der Sender ohne Picon) liegen in /etc/enigma2/PiconManager/folders/<Picon-Ordner>; die früherer Versionen
  werden dorthin verschoben.
- Die Bildschirme passen sich einer geänderten GUI-Auflösung (HD, Full HD, WQHD) ohne Neustart der Box an.
- Übersetzungen: Spanisch, Türkisch, Russisch, Ukrainisch, Tschechisch, Slowakisch, Ungarisch und Griechisch neu.

## 2.7.6 - 2026-12-09

- Picon-Stil: vier neue Hintergründe in satiniertem Metall mit zwei weichen Lichtflecken: gold spotlight, silver
  spotlight, copper spotlight (für dunkle Logos) und anthracite spotlight (dunkel, für weiße Logos).
- Picon-Stil: die Hintergründe der GioppyGio-Picon-Sets Egami (dark wood aurora), Silver (brushed steel) und
  Elegant-Nero (black shine).
- Picon-Stil: Hintergrund espresso glow (dunkelbraun mit weichem Lichtschein in der Mitte, nach einem
  PiconsUpdater-Design).

## 2.7.5 - 2026-12-06

Weniger Web-Anfragen
- Nur neue und geänderte Picons mit einer Anfrage für das ganze Set statt einer Anfrage pro Picon: das
  Verzeichnislisting des Set-Ordners auf dem Picon-Server (Datum und Größe jeder Datei), die md5 des PiconBrowsers
  (`info/files.md5`), die Datei-sha des PiconsUpdaters (GitHub-Tree). Der Picon-Ordner merkt sich die Version jedes
  geladenen Picons (`.piconmanager_files`); ein Picon wird neu geladen, wenn das Set eine neue Version davon hat
  oder die Datei auf der Box geändert wurde.
- Picons, die das Set nicht hat, werden nicht mehr angefragt (kein "404" pro Sender ohne Picon).
- Die Listen von PiconBrowser und PiconsUpdater werden nur noch geladen, wenn sie sich geändert haben (ETag, "304").
- Neue Sets des PiconBrowsers erscheinen ohne Plugin-Update: das Plugin liest die Liste der Sets des PiconBrowsers
  (sets.json, mit Titel, Größe und Datum jedes Sets), sonst die Set-Repositories des PiconBrowsers auf GitHub; ohne
  beides die 9 bekannten Sets. Die 9 bekannten Sets bleiben, bis die Liste eines als nicht mehr aktiv führt.

Picon-Liste des Sets
- Vorschau, Zuordnung nach Namen und "Alle Picons des Sets laden" nutzen das Verzeichnislisting des Set-Ordners
  statt der `zz_picon_list.txt`, die der Uploader von Hand schreiben muss (Astra 19.2E XPicons: 1206 Picons auf dem
  Server, 1095 in der Liste). Ohne Listing nutzt das Plugin die Liste wie bisher.

Update verfügbar
- Der Hauptbildschirm zeigt, wie viele Picons des Sets im Ordner sich auf dem Server geändert haben, auch wenn der
  Uploader das Datum in der Picon-Liste nicht geändert hat.

Picon-Stil
- Die Hintergründe und Glaseffekte kommen aus dem Ordner `templates` dieses Repositorys: die Vorlagen des
  PiconsUpdaters und die Grafiken von E2_Piconizer (Credits in `templates/README.md`).
  Neu: 14 Hintergründe (black blue glow, black glass edge, blue, dark light beam, dark mesh, dark silver 3D, dark smoke,
  grey, grey waves, lightgrey, mirror glass wave, petrol glow, reflection, white) und 6 Glaseffekte (corner shine,
  curve, slant, soft wave, straight, swoosh).
- Das Logo wird ohne seine transparenten Ränder platziert: jedes Logo des Sets füllt denselben Platz auf dem
  Hintergrund. Ordner mit einem Hintergrund- oder Spiegel-Stil einer älteren Version bekommen ihre Picons einmal neu.
- Hintergrund in einer Farbe (17 Farben, Deckkraft 10 ... 100 %) und eigene Hintergründe: PNG-Dateien in
  `/etc/enigma2/PiconManager/backgrounds` (die Hintergründe von E2Piconizer in `/etc/enigma2/E2Piconizer/backgrounds`
  werden auch angeboten).
- Glaseffekt: das Glas der Vorlage, keins, die Glas-Grafiken der Vorlagen oder eigene
  (`/etc/enigma2/PiconManager/glass`).
- Abgerundete Ecken (Radius 5 ... 50 % der Picon-Höhe), auch für Picons mit eigenem Hintergrund.
- Rand um das Logo, Logo hoch / runter, Stärke und Höhe des Spiegeleffekts.
- Picon-Größen 50x30, 70x53, 100x43, 220x88 (ZPicons), 300x130, 400x160 (ZZPicons), 400x170 und 417x250.
- Die Optionen der Farbe und des Spiegeleffekts erscheinen nur, wenn sie genutzt werden; jede Option hat ihre eigene
  Beschreibung.
- Weißen Hintergrund entfernen: Logos auf Weiß (oft die Logos von IPTV-Anbietern) werden zu transparenten Logos und
  bekommen Hintergrund, Spiegelung und Glas des Stils.
- Dunkle Logoteile aufhellen: schwarze und dunkelgraue Schrift und Umrisse eines Logos werden auf dunklem Hintergrund
  (oder auf dem dunklen Skin) weiß; farbige Teile und Logos mit eigener weißer Fläche bleiben, wie sie sind.

Senderübersicht
- MENU öffnet ein Menü: ein Picon für den Sender auswählen (alle Picons des Ordners mit Vorschau,
  Service-Referenz-Picons mit den Namen ihrer Sender, die Liste startet beim ähnlichsten Namen, GELB: anderer
  Picon-Ordner, z. B. eines anderen Sets), die Logos von IPTV-Sendern laden, alle Picons in einem anderen
  Namensformat speichern.
- Logos für IPTV-Sender von Xtream-Codes-Anbietern: das Senderlogo des Anbieters (eine Anfrage pro Anbieter-Konto
  für alle seine Sender), als Service-Referenz-Picon im Picon-Stil gespeichert. Nur für Sender ohne Picon oder für
  den gewählten Sender. Das Konto steht nicht im Log. Ein Logo darf höchstens 15 s und 2 MB brauchen; EXIT bricht
  sofort ab. Wikimedia-Logos in einer Größe, die Wikimedia nicht mehr ausliefert, werden in der nächsten
  Standardgröße geladen.

Fehlerbehebungen
- Nur neue und geänderte Picons funktionierte mit dem Picon-Server nicht: Das Plugin fragte mit der Dateizeit plus
  einer Sekunde an (If-Modified-Since), der Server (nginx) antwortet aber nur bei genau gleicher Zeit mit "nicht
  geändert", so wurde bei jedem Download jedes Picon neu geladen.
- Picon-Entferner *Alle Picons löschen*: Set-Markierung, Versionsliste und `missing_picons.txt` werden mit gelöscht;
  vorher lud die Aktualisierung der Picon-Ordner das ganze Set wieder in den geleerten Ordner.

## 2.7.4 - 2026-12-06

Picon-Quellen
- Gruppe *picons/picons*: die 9 Sets des PiconBrowsers (100 / 220 / 400 px, hell oder dunkel transparent, dunkelblau).
- Gruppe *PiconsUpdater*: dessen transparente 220x132-Logos. Logos werden über Service-Referenz und Sendername
  gefunden.
- SNP-Sets für mehrere Länder: ein Sender, den das Set anders nennt (`comedycentralhdgermany`, `rtl2hd` für
  RTLZWEI HD, `13thstreethd`), bekommt sein Picon, gespeichert unter dem Namen, den der Receiver sucht.

Picon-Stil (eigener Screen mit Vorher-/Nachher-Vorschau, Vorschau-Picon wählbar, Ein-/Aus-Schalter)
- Hintergrund-Vorlagen des PiconsUpdaters und Spiegeleffekt, nur für transparente Picons.
- Picon-Größe: Picons auf 100x60 ... 500x300 skalieren.
- Weniger Farben mit pngquant (viel kleinere Dateien, wird auf Nachfrage installiert).
- Größe und Stil in einem Durchgang, etwa 5-mal schneller; das Log zeigt für jedes Picon, was gemacht wurde und wie
  lange es gedauert hat.

Aktualisierung der Picon-Ordner
- Jeder Picon-Ordner, in den das Plugin ein Set geladen hat (auch die Picon-Pfade von openATV, jeder mit eigenem Set
  und Stil), bekommt die neuen und geänderten Picons seines Sets: BLAU / *Picon-Ordner jetzt aktualisieren* oder
  regelmäßig mit dem Zeitplaner von openATV (Funktion *PiconManager: Picon-Ordner aktualisieren*).
- Der Hauptscreen zeigt an, wenn das Set des Ordners in der Liste eine neuere Version hat.
- Prüfung des freien Speichers vor einem Download.

Screens
- BLAU *Mehr*: Senderübersicht, unbenutzte Picons entfernen, Picon-Stil, Bouquets, Aktualisierung der Picon-Ordner,
  jeweils mit Erklärung.
- Senderübersicht: Größe, Farbtiefe und Dateigröße des Picons; öffnet viel schneller.
- Der Bouquet-Filter wird im Hauptscreen angezeigt; ROT geht durch alle Picon-Pfade des Images.
- Eigene Skin-Namen, damit Skins mit Screens der alten Klassennamen (MetrixHD) die neuen Widgets nicht verdecken.

Korrekturen (Code-Review)
- FAT-/exFAT-Laufwerke: ein Picon wird nie unter einer anderen Schreibweise seines Namens entfernt
  (`ProSieben.png` / `prosieben.png`).
- Picon-Entferner: die Picons der vom Jugendschutz ausgeblendeten Sender bleiben.
- Umwandlung in der Senderübersicht: ein Picon, das ein anderer Sender kopiert, wird nicht vorher überschrieben; die
  Tasten sind währenddessen aus.
- Fehlgeschlagene Downloads (keine Verbindung, Serverfehler, Laufwerk voll) zählen nicht mehr als "nicht gefunden":
  der Download ist dann nicht vollständig, und der Zeitplaner versucht es erneut.
- Logo-Namenslisten werden nach einem fehlgeschlagenen Laden und nach 6 Stunden neu geladen.
- Ein Picon, das den Stil nicht bekommen konnte, wird beim nächsten Mal neu geladen; ein Picon mit eigenem
  Hintergrund behält ihn beim Skalieren; es bleiben keine temporären Dateien zurück.
- Die Ordner-Aktualisierung bleibt nach einem Fehler nie auf "läuft"; Callbacks nach dem Schließen eines Screens
  tun nichts.
- Logo-Namen mit Pfad werden ignoriert; nur die Symlinks eines gelöschten Picons werden entfernt; If-Modified-Since
  auf FAT.

Übersetzungen: Polnisch, Niederländisch und Französisch neu, Italienisch vervollständigt.

## 2.7.3 - 2026-12-05

- Senderübersicht: jeder Sender mit seinem Picon, der Service-Referenz und dem Picon-Set; Picons kopieren, einfügen
  und löschen, alle Picons in einem anderen Namensformat speichern (Service-Referenz, SNP, VTi-Name).
- Sender mit gemeinsamem Picon bekommen einen Symlink statt einer Kopie; Sender ohne Picon stehen in
  `missing_picons.txt`.
- Das Download-Fenster lässt sich ausblenden (GRÜN), die Fortschrittsbalken zeigen die Prozente.
- Picon-Ordner im Einzelpfad-Modus von openATV: der Ordner, den der Picon-Renderer verwendet.
- Hauptscreen: Plugin-Name und Version, gerahmtes Vorschau-Picon, letzter Download darunter, Fortschritt unter den
  Filtern.
- EPG setzt / löscht das Standard-Picon, INFO / HELP zeigt alle Tasten.

## 2.7.2 - 2026-12-04

- Einstellungen: IPTV-Sender ausschließen, Radiosender ausschließen, vom Jugendschutz ausgeblendete Sender
  einbeziehen, alle Picons des Sets laden, nur neue und geänderte Picons laden (If-Modified-Since, Set-Markierung
  `.piconmanager_set`).
- Auswahl der Bouquets, deren Sender Picons bekommen.
- Das Picon-Set, das im Ordner liegt, wird als installiert markiert; Datum des letzten Downloads.
- Picon-Entferner: alle Picons löschen oder entfernte Picons in den Unterordner `removed` verschieben.
- Ordnerauswahl: neuen Ordner anlegen.
- Debug-Log, Farbtasten mit dem Skin skaliert.

## 2.7.1 - 2026-10-07

- PiconManager.pot neu erzeugt und die deutsche Übersetzung vervollständigt; englische Texte korrigiert.

## 2.7.0 - 2026-10-07

- Service-Name-Picon-Sets (SNP): Picons werden wie beim Picon-Renderer über den SNP-Namen gesucht; neue Einstellung,
  wie SNP-Picons gespeichert werden (Service-Referenz oder SNP-Name).
- Download-Fenster mit Fortschrittsbalken und Abbruch; eine Verbindung pro Download-Thread (etwa 3,5-mal schneller);
  temporäre Dateien und PNG-Prüfung, keine kaputten Picons nach Fehlern.
- Sets nach Namen: die Namensliste wird neu geladen, bessere Namenszuordnung, keine Logos verwandter Sender.
- Picon-Entferner: Symlinks richtig behandelt, benutzte Picons wie beim Picon-Renderer gefunden, Rückfrage vor dem
  Löschen.
- Mehrere Abstürze behoben (Senderauswahl abgebrochen, Zifferntasten vor dem Laden der Liste, Filter mit
  "Nicht älter als X Tage").

## 2.6.0 - 2025 / 2026

Recode von Lululla (Belfagor2005), Recode-Datum 2025-03-28, gepostet als "PiconManager (mod) V 2.5-r5"
(2025-05-02), Versionsangabe 2.6-r0 (2025-05-11); erster Tag v2.6.0, als das Plugin sein eigenes Repository bekam
(oe-alliance-plugins/PiconManager, 2026-04-01).
- Fortschrittsbalken beim Download, Download und Zähler korrigiert.
- Picons mit OK anzeigen (setScale(1) in der Vorschau), Picon-Pfad gesetzt und gespeichert.
- Unbenutzte Picons entfernen.
- Skin-Korrekturen, Prüfungen ohne Groß-/Kleinschreibung, Behandlung von Symlinks, Prüfung von Sonderzeichen.
- Ohne das Modul `six` (nur Python 3), Absturzkorrekturen (2025-10).

## 2.5 - 2022-06-21 ... 2025-05

- 2.5-r0 (2022-06-21, Oberhesse, Build 2022-06-17): `piconnames.py` -
  Picons nach Namen, die nicht der VTi-Schreibweise folgen, werden gefunden (Umlaute, `+` / `&`, ohne HD- /
  Regionszusatz, Grundlogo regionaler Sender wie WDR oder NDR); die Namensliste wird einmal vor dem Download gelesen.
  IPTV-Sender (4097:1...) werden als 1:1... gesucht, Referenzen mit Namen (`#SERVICE 1:0:19:...::ZDF`) funktionieren;
  ein lokales Picon unter dem kurzen Namen (`zdf.png` für `ZDF HD.png`) behält seinen Namen. Von jbleyel in
  oe-alliance-plugins übernommen (Python 3).
- 2.5-r1 (2022-08-16, MrServo): Imports aufgeräumt, die veralteten `twisted.web.client.downloadPage` / `getPage`
  ersetzt.
- 2.5-r2 (2023-01-04, MrServo): Absturz bei OK behoben, die Zahl der nicht gefundenen Picons wird nach dem
  Download angezeigt (0 ohne Fehler); Absturz bei ungültigem Ordner behoben (2023-01-15).
- 2.5-r3 (2023-08, MrServo): Code-Verbesserungen, falscher Pfadaufbau zurückgenommen.
- 2.5-r4 (2024-04-05, MrServo): Timeout für den Internetzugriff; deutsche Übersetzung aktualisiert (2025-05).

## 2.4 - 2016-11-29

V2.4-r0 (Code-Datum 2016-11-03), bis 2022 die Version im VTi-Image. openATV 6.5 (Python 3, 2020) hatte im
3rd-Party-Feed nur das alte 2.2-Paket, das dort nicht läuft; ab 2022 lief 2.4-r0 wieder auf openATV 7.1 (dort
Absturz bei OK).
- Filter "Nicht älter als X Tage" für die Picon-Sets.
- Standard-Picon auch für Sets nach Namen.
- IPTV-Dienste: der Picon-Name ohne die Stream-URL.
- Liste der nicht gefundenen Picons (`/tmp/picon_dl_err`, Debug-Einstellung).
- Der zweite Picon-Server (piconmanager.de) entfernt.
- 2017-08-01: Portierung für DreamOS (zombi): DreamOS-Skin, Picon-Ordner /media/usb|sdcard|network/piconpool und
  /data; sonst die Funktionen von 2.4.
- 2022-01-07: in oe-alliance-plugins aufgenommen, mit einer Python-3-Korrektur von jbleyel; 2022-01-08
  Absturzkorrekturen von MrServo; Einstellungen mit MENU geöffnet.

## 2.3 - 2016-10-18

- Sets mit Picons nach Namen (Picon-Name = Sendername) können geladen werden.
- 2016-07-23: Einstellung für den Abgleich mit dem zweiten Server.

## 2.2 - 2015-03-29

V2.2-r0, ab 2015-04-03 Teil des VTi-Images.
- Picon-Sets von picons.vuplus-support.org (und piconmanager.de) mit Gruppen, Filter nach Ersteller, Größe und
  Farbtiefe.
- Vorschau: zufälliges Picon des Sets (OK) oder das Standard-Picon eines gewählten Senders (INFO).
- Download der Picons der Bouquet-Sender in einen Picon-Ordner des gewählten Laufwerks; Ordner wählen oder anlegen.
- Tasten 1 / 3, 4 / 6, 7 / 9 für Ersteller, Größe und Farbtiefe, CH+ / CH- für die Gruppe.

## Vor 2.2

Das Plugin von einfall, ab 12/2014 von NaseDC, shadowrider und plnick als "PiconManager by VTi" weitergeführt; in
den Feeds von VTi und openATV.

- V2.1-r0 ... r2 (2015-02-15 / 16, maßgeblich plnick): Ersteller, Größe und Farbtiefe auch mit den Zifferntasten,
  Standard-Picon über die Kanalliste wählbar, neue Paketlisten, sichererer Picon-Upload für die Uploader; Fehler der
  Sendertaste behoben. Skins mit eigenem Screen für das Plugin brauchen die neuen Widgets
  `creatorname` / `creator`, `sizename` / `size`, `bitname` / `bit`.
- V2.0-r0 (2015-02-08, shadowrider und plnick): zwei Picon-Server (vuplus-support.org und piconmanager.de von
  Tekram3456, synchronisiert): ist der gewählte nicht erreichbar, wird der andere genommen; Server auch mit OK
  wählbar (Pakete ohne Neustart geladen), Debug-Log ein / aus, Filter bleiben bei CH+ / CH- erhalten, deutsche
  Übersetzung angepasst. Picon-Uploader legen ihrem Paket eine 00_picon_info.txt mit dem Datum des letzten Updates
  in der ersten Zeile bei.
- V1.1-r0 (2015-01-20): Serverumzug auf den Webspace von Tekram3456.
- V1.0-r0 / r1 (2015-01-14 / 17): Einstellungen (MENU) mit Filtern für Größe, Farbtiefe und Ersteller, mit
  "dauerhaft merken" gespeichert; Standard-Picon (EPG / INFO) ohne Neustart, wird angezeigt, wenn das Set es hat, OK
  zeigt weitere zufällige Picons; Meldung "Server temporarily unavailable", mehr Übersetzungen; Absturz bei leeren
  Listen und bei GRÜN behoben; neue Tasten-Symbole für HELP, MENU, INFO und CH+ / CH- (maggy).
- V0.2-r2 ... r4 (2015-01-06 ... 12): neue Picon-Pakete (Kabel BW), Versionsanzeige, bessere Suche in
  "Gruppe anzeigen", Update-Fehler behoben.
- 2015-01-04: wieder online mit neuem Webspace (gesponsert von logos2), neue URL.
- 2014-12-26, r2 ... r4 (shadowrider): Picon-Sets auf eine Sat-Position / einen Provider einschränkbar (CH+ / CH-),
  Standard-Picon (INFO / EPG) zum Vergleich der Sets, Hilfe; Picon-Ordner wird gespeichert, die neue Version ersetzt
  die alte.
- 2014-12-24 / 25: der HTTP-Zugriff auf den alten Picon-Server war gesperrt (2014-12-21); mit Zustimmung von einfall
  bauten NaseDC und shadowrider das Plugin für einen neuen Server um: erstes IPK "PiconManager by VTi" (0.1),
  Vorschau immer angezeigt, Liste zwischengespeichert; Absturz auf DMM-Receivern beim Beenden behoben. Ab 2014-12-26
  im openATV-Feed.
- 2014-08-15: einfalls PiconManager als Beta (2014-08-16 Übersetzung Deutsch / Englisch und kleine optische
  Anpassungen, 2014-08-20 Slider im Skin angepasst): lädt die Picons der Sender aus
  Picon-Paketen, die freiwillige Helfer aktuell halten (Sets von Stefanbenno6, Linuxlover2012 und anderen); ROT
  Laufwerk, GRÜN Download, GELB / BLAU Ordner wählen / anlegen, OK Vorschau, CH+ / CH- Gruppe, HELP.

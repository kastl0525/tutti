# Changelog

## 2.8.9 (2026-12-23)

Tablet, Werkzeugleiste beim Markieren:

- **Sie verdeckt keine Noten mehr.** Bisher lag im Querformat die letzte Notenzeile darunter und ließ sich nicht markieren. Jetzt liegt die Leiste unter der Seite.
- **„Fertig“ ist immer erreichbar**, auch auf 8-Zoll-Tablets im Hochformat und mit großer Systemschrift.
- Auf großen Tablets bleibt sie schmal und in der Mitte.

Sicherung:

- Ist ein altes Backup gerade geöffnet und lässt sich nicht löschen, gilt das neue trotzdem als gelungen, und die Kopie an den zweiten Ort entsteht.
- Wiederherstellen nennt eine volle Festplatte beim Namen, statt das Backup für beschädigt zu halten.

## 2.8.8 (2026-12-23)

- **Wiederherstellen auf einem neuen PC** klappt sofort, auch wenn Tutti dort noch nie lief. Ist die Backup-Datei beschädigt, sagt der Befehl das.
- **Beschädigte Anmeldung** (z. B. nach einem Stromausfall): Der Server läuft weiter, die Geräte synchronisieren, und das Tutti-Fenster fragt beim Start nach einem neuen Passwort.
- **Scheitert das tägliche Backup**, steht es in der Übersicht unter *Zu erledigen* und in den Einstellungen.
- **PocketBook: Märsche ohne Nummer zeigen „–“** statt ihrer Position, die je Stimme verschieden war. Die Direktwahl findet nur echte Nummern.
- Tablet: Wird eine Stimme entzogen, während ihre Noten offen sind, bleiben sie bis zum Schließen. Ist der Speicher voll, steht das in der Meldung.
- Web: Wer während des Hochladens die Seite wechselt, bleibt dort. Doppelt Enter legt Marsch oder Stimme nur einmal an. Der Autostart-Haken geht nach einem Fehler zurück. In Konzertmappen ist der richtige Menüpunkt markiert.
- „Flöte“ und „Flügelhorn“ mit Umlaut im Register-Filter und in der Auswahl am PocketBook. Die Fußzeile bei mehreren Bücherseiten wird nicht mehr abgeschnitten.
- Belegt ein anderes Programm Port 5000, erklärt es das Tutti-Fenster.
- Server-Fehler erscheinen auf Deutsch.

## 2.8.7 (2026-12-23)

Tutti-Fenster am Windows-PC:

- **Beschädigte Datenbank:** Das Fenster erklärt es und nennt den Befehl für die letzte Sicherung, statt mit einer technischen Meldung abzubrechen.
- **Stand und Web-Adresse bleiben aktuell**, auch wenn das WLAN erst nach Tutti bereit ist oder der Server im Betrieb stoppt.
- Eine unlesbare `tutti.toml` verhindert den Start nicht mehr, das Fenster weist darauf hin. Dateien aus dem Windows-Editor (mit BOM) funktionieren.
- Hinweis, wenn die Noten von einer neueren Tutti-Version stammen.
- Lässt sich der Autostart nicht ändern, steht der Grund im Fenster.

Server: Beschädigte TIFF-Dateien und unmögliche Nummern in der Adresse ergeben eine klare Meldung statt eines Server-Fehlers.

## 2.8.6 (2026-12-22)

- **Web: Die Kopfzeile passt in jede Fensterbreite.** „Einstellungen“ und „Abmelden“ ragen auf kleinen Laptops, Tablets und Handys nicht mehr hinaus.
- **Web, Bildeditor: Strg+S speichert immer**, auch gleich nach der Wahl einer Stimme oder an einem Regler.
- Tablet: Beginnt ein Konzertstück im Querformat auf der rechten Seite, zeigt die Kopfzeile seinen Namen.
- Tablet: *Zurück* wartet, bis das Synchronisieren fertig ist.
- PocketBook: Das Nummernfeld zeigt zusätzliche Tasten, wenn Nummern im Marschbuch andere Buchstaben als a, b, c enthalten (z. B. „31d“).
- Web: Mehrere Vorschauen zur selben Zeit stören einander nicht mehr. Bei Konzertstücken steht beim Löschen „Stück“. Knöpfe in der Notenansicht heißen für Vorlesehilfen wie auf dem Bildschirm.

## 2.8.5 (2026-12-22)

- **Server stürzt nicht mehr ab, wenn zwei PDFs gleichzeitig hochgeladen werden.**
- **Bilder mit durchsichtigem Hintergrund** (PNG aus Notenprogrammen) werden weiß statt schwarz. 16-Bit-Scans behalten ihre Graustufen.
- **PocketBook: Kommt eine ersetzte Seite beschädigt an, bleibt die alte lesbar.**
- PocketBook und Tablet: Antwortet unter der alten Adresse des Servers ein anderes Gerät, wird weitergesucht statt abgebrochen.
- PocketBook: Bei mehr als zehn Registern oder Stimmen blättern die Tasten in der Auswahl.
- Tablet: Neue Noten werden erst übernommen, wenn die aufgeschlagenen Noten geschlossen sind. Die Seite springt nicht mehr.
- Wiederherstellen: Ist der Datenordner unter Windows kurz gesperrt, wartet Tutti; klappt es nicht, bleiben die bisherigen Daten an ihrem Platz.
- Web, *Seiten verwalten*: Beim schnellen Wechsel der Stimme stehen nie die Seiten einer anderen Stimme da. Die Zahl der Stimmen richtet sich nach der Besetzung.
- Web, Bildeditor: Änderungen während des Speicherns bleiben als „nicht gespeichert“ sichtbar. Beim Drehen dreht sich der Zuschnitt mit.
- Sehr große PDF-Seiten (Plakate) werden beim Hochladen verkleinert.

## 2.8.4 (2026-12-22)

- **Zweiter Ort für Backups**: War der USB-Stick beim täglichen Backup nicht eingesteckt, holt Tutti die Kopie nach, sobald er wieder da ist. Ein neu eingetragener Ort bekommt das neueste Backup innerhalb von zehn Minuten.
- Backup: Abgebrochene Backups hinterlassen keine halben Dateien mehr. Werden währenddessen Seiten ersetzt oder gelöscht, bleibt das Backup trotzdem stimmig.
- **Tablet und PocketBook: Ein fremder Tutti-Server im selben WLAN ersetzt die Anmeldung zu Hause nicht mehr.** Zum Wechseln die Adresse in den Einstellungen eingeben.
- Tablet: Ist der Speicher voll, stürzt die App beim Markieren nicht mehr ab, sondern zeigt einen Hinweis; die Markierung bleibt sichtbar, bis sie gespeichert ist. Drehen direkt nach einem Strich verliert ihn nicht mehr.
- Tablet: Beim Öffnen der App meldet sich ein schon angemeldetes Tablet nie von selbst neu an.
- Seite ersetzen: Auch bei voller Festplatte oder einem Absturz mittendrin passen Datei und Prüfsumme wieder zusammen.
- Unter Windows gerade geöffnete Seiten werden nach dem Löschen beim nächsten Start weggeräumt.
- Autostart: Alte Einträge mit `%` im Pfad werden jetzt wirklich erneuert.
- Lizenzprüfung beim Bauen erkennt jede neue Bibliothek in exe, Tablet-App, PocketBook-App und Weboberfläche.

## 2.8.3 (2026-12-22)

- **Lizenzübersicht**: Alle fremden Bestandteile mit ihren Lizenztexten stecken jetzt in jedem Download: im Web unter *Einstellungen › Lizenzen*, auf dem Tablet unter *Einstellungen › Gerät › Lizenzen*, im PocketBook-Zip als `THIRD_PARTY_LICENSES.txt`. Dieselbe Datei liegt auch einzeln beim Release.

## 2.8.2 (2026-12-22)

- **Tablet: Noten gehen nicht mehr verloren**, wenn der Server das Tablet nicht mehr kennt (Gerät gelöscht, Backup zurückgespielt, fremder Tutti-Server im WLAN). Sie bleiben lesbar, bis dem Tablet wieder eine Stimme zugewiesen ist. Im Hintergrund meldet sich das Tablet nicht mehr von selbst neu an.
- Tablet: Schnell hintereinander gesetzte Markierungen werden immer in der richtigen Reihenfolge gespeichert.
- Wiederherstellen: Neue Seiten bekommen nie eine ID, die es nach dem Backup schon gab. Alte Markierungen können so nicht mehr auf falschen Noten landen.
- Seite ersetzen: Ist die Datei unter Windows gerade offen, wartet der Server kurz; klappt es nicht, bleibt die alte Seite gültig und das Synchronisieren läuft weiter.
- Backup: Es bleiben die letzten sieben Tage mit Backup (je Tag das neueste) und zusätzlich die letzten sieben Backups. Mehrere Starts am selben Tag machen nur noch ein Backup.
- Autostart funktioniert auch, wenn der Pfad Umlaute oder `%` enthält. Vorhandene Einträge erneuert der nächste Start.
- Große PDFs brauchen beim Hochladen viel weniger Arbeitsspeicher.
- Web: Unter *Besetzungen* ragen die Knöpfe bei langen Namen nicht mehr aus der Karte.

## 2.8.1 (2026-12-21)

- Tablet: Die vergrößerte Seite ragt nicht mehr über die Kopfzeile.
- Tablet: Die Werkzeugleiste hat immer dieselbe Breite und Höhe – oben die Werkzeuge mit *Rückgängig* und *Fertig*, darunter die Einstellungen des gewählten Werkzeugs.
- Tablet: Zeichen und Text in drei Größen (klein, mittel, groß). Ein gesetztes Zeichen oder einen Text antippen wählt es; die Größe-Knöpfe ändern dann seine Größe.

## 2.8.0 (2026-12-21)

- **Server-Fenster statt Konsole**: Die exe öffnet ein kleines Tutti-Fenster mit Stand („Läuft“), Web-Adresse, *Weboberfläche öffnen* und *Beenden*, dazu Autostart, Protokoll und Datenordner. Schließen versteckt es; Tutti läuft als Symbol neben der Uhr weiter (Doppelklick öffnet das Fenster, Rechtsklick › Beenden). Ist der Port belegt, zeigt das Fenster den Grund und *Erneut versuchen*.
- Das Passwort für die Weboberfläche wird beim ersten Start im Fenster festgelegt; `tutti-server.exe set-password` öffnet dasselbe Feld. Ein zweiter Start öffnet nur die Weboberfläche. Meldungen stehen in `logs\tutti.log`.
- Autostart startet Tutti als Symbol neben der Uhr. Für Fehlersuche: `tutti-server.exe --konsole`.

## 2.7.1 (2026-12-21)

- Weboberfläche knapper: keine Erklärsätze mehr unter Seitentiteln, kürzere leere Zustände und Hinweise (Musiker, Marschbücher, Konzertmappen, Besetzungen, Hochladen, Einstellungen, PocketBook-Installation, Übersicht). Neue Regel „Nicht übererklären“ in `docs/wording.md`.

## 2.7.0 (2026-12-21)

- **Sicherung an einem zweiten Ort**: Im Web unter *Einstellungen* einen Ordner auf USB-Stick oder Netzlaufwerk eintragen; jedes Backup wird dorthin kopiert (die letzten sieben bleiben). *Jetzt sichern* macht sofort ein Backup. Die Übersicht meldet, wenn Backups nur auf dem PC liegen oder die Kopie fehlschlug.
- **Wiederherstellen**: `tutti-server.exe restore <backup.zip>` prüft das Backup und spielt es zurück; die bisherigen Daten bleiben in `data.vor-wiederherstellung-<zeit>` (`docs/backup.md`).
- **Autostart**: Im Web unter *Einstellungen* oder mit `tutti-server.exe autostart on|off`; Tutti startet nach der Windows-Anmeldung minimiert.
- **App-Versionen**: Geräte melden ihre App-Version; das Web zeigt sie bei jedem Gerät, markiert veraltete mit „Update fällig“ und listet sie in der Übersicht. Datenbank-Schema v7 (vorher Kopie `data/tutti.vor-v7.db`).
- **Tablet-Update über den Server**: Die exe bringt die Tablet-App mit; Tablets mit älterer App zeigen „Neue App-Version“ und installieren sie mit einem Tipp. Das PocketBook weist nach dem Synchronisieren auf eine neuere Version hin (Aktualisieren weiter per USB).
- **Tablet**: Gesetzte Zeichen und Texte lassen sich verschieben; Tippen auf einen Text ändert oder löscht ihn.
- `docs/architecture.md` auf den heutigen Stand gebracht (Musiker, Tablet, Konzertmappen); GitHub Actions auf aktuelle Versionen.

## 2.6.0 (2026-12-21)

- Markierungen sind persönlich und bleiben nur auf dem Tablet. Die Sicherung auf dem Server aus 2.5.0 ist wieder entfernt: keine Geräte-API `/api/device/annotations` mehr, und beim ersten Start löscht der Server alle dort gesicherten Markierungen (Datenbank-Schema v6; vorher Kopie `data/tutti.vor-v6.db`). Markierungen auf den Tablets bleiben unverändert.
- Tablet-App: Wird im Web eine Seite ersetzt, auf der Markierungen liegen, bleiben sie stehen. Das Synchronisieren meldet es, und die Notenansicht zeigt auf der Seite „Markierungen prüfen“, bis *Erledigt* getippt wird.

## 2.5.0 (2026-12-21)

- Tablet-App überarbeitet, nach dem Design System „Tutti“: Instrument Sans, Moos und Messing, Karten mit Rahmen. Marschbücher und Konzertmappen als Karten mit den ersten Nummern; Stücke mit Seitenzahl und „markiert“, ab 9 Stücken mit Suche nach Nummer oder Name; Stimmenwahl als Kacheln; Einstellungen in Abschnitten.
- Markieren ausgebaut: Werkzeugleiste mit Stift (vier Farben, drei Strichstärken), Textmarker, Radierer, Musikzeichen (Atemzeichen, Fermate, Brille, pp bis ff, Crescendo, Decrescendo) und Text; Rückgängig gilt auch für den Radierer. Seiten lassen sich mit zwei Fingern vergrößern, auch beim Markieren. Der Bildschirm bleibt an, solange Noten offen sind.
- Markierungen werden auf dem Server gesichert, je Musiker: ein zweites Tablet oder eine Neuinstallation bekommt sie beim Synchronisieren. Vorhandene Markierungen werden beim ersten Synchronisieren hochgeladen. Neue Geräte-API `GET/PUT /api/device/annotations` (`docs/api.md`), Datenbank-Schema v5 (vorher Kopie `data/tutti.vor-v5.db`).
- Synchronisieren bequemer: Die App synchronisiert beim Öffnen und nach längerer Pause von selbst im Hintergrund und zeigt den Stand in der Kopfzeile. Stücke mit neuen Noten tragen „neu“, bis sie geöffnet werden. Noten nicht mehr zugewiesener Stimmen werden vom Tablet gelöscht; die Einstellungen zeigen den belegten Speicher.
- Enthält 2.4.4 (fester Signierschlüssel, Seiten-IDs nie doppelt, Blättern bei zwei Seiten, Drehen).

## 2.4.4 (2026-12-21)

- Tablet-App: Updates lassen sich über die vorhandene App installieren, Noten und Markierungen bleiben. Bisher war jedes Release anders signiert. **Fassungen bis 2.4.3 einmal deinstallieren**, dann 2.4.4 installieren.
- Tablet-App: Markierungen einer gelöschten Seite tauchen nicht mehr auf einer neu hochgeladenen auf. Der Server vergibt Seiten-IDs nicht mehr doppelt (Datenbank-Schema v4; vor der Umstellung entsteht die Kopie `data/tutti.vor-v4.db`).
- Tablet-App: Bei zwei Seiten nebeneinander blättert nur noch ein Tipp am Bildschirmrand, nicht mehr in der Mitte.
- Tablet-App: Beim Drehen des Tablets bleibt die aufgeschlagene Seite sichtbar.

## 2.4.3 (2026-12-20)

- Abstände der Weboberfläche einheitlich im 4-px-Raster: neue Tokens `--space-1` bis `--space-10` (je 4 px mehr), alle Abstände, Innenabstände und Ränder kommen daraus statt aus einzelnen Pixelwerten. Buttons sind so hoch wie Eingabefelder (42 px), damit Suchfeld, Auswahllisten und Buttons in einer Zeile bündig sind (z. B. Kacheln/Liste bei Musikern, „Automatisch nummerieren“). Editor und Seitenansicht passen weiterhin ohne Scrollen auf 1440 × 900.

## 2.4.2 (2026-12-20)

- Weboberfläche auf Design-System-Regeln geprüft und vereinheitlicht: Schriftgrößen nur noch aus der Skala (32/21/17/16/15/14), Ecken nur aus den Radius-Tokens, ein gemeinsamer Schatten nur für Toasts, Popover und Dialoge, Karten ohne Schatten. Neue Tokens `--fs-*`, `--radius-pill`, `--shadow-pop`, `--paper`.
- Barrierefreiheit: Im Dunkelmodus hatte der Logo-Link keinen Namen für Screenreader; die gesperrte Ablagefläche beim Hochladen war zu kontrastarm. Beides behoben, alle Seiten in Hell und Dunkel ohne Befund (axe, WCAG 2.1 AA).
- Texte nach `docs/wording.md` nachgezogen (Besetzungen ohne „du“, „Musikern zuweisen“ statt „Geräten“, „synchronisieren“ statt „Sync“, kein „Mappe“); der Hinweis beim ersten Start nennt `tutti-server.exe set-password`. „Anlegen“ bei eigenen Stimmen ist wie überall ein Hauptbutton.

## 2.4.1 (2026-12-20)

- Bildeditor: Stimmenauswahl in zwei Schritten, erst das Register (Horn), dann die Nummer (2); Register mit nur einer Stimme werden direkt gewählt. Der Button sagt, wohin gespeichert wird („Seite speichern als Horn 2“). Bearbeitungsregler kompakter, Seitenvorschaubilder neben dem Titel. Auf einem 1440 × 900-Bildschirm passt alles ohne Scrollen.
- Seiten scrollen nicht mehr von Haus aus: Notenbilder im Editor und in der Seitenansicht eines Marsches sind höchstens so hoch wie das Fenster, die lange Stimmenliste eines Marsches scrollt in sich, weniger Leerraum am Seitenende.
- Musiker in der Listenansicht: Die Stimmenauswahl wurde von der Tabelle abgeschnitten und ließ sich kaum bedienen. Behoben.

## 2.4.0 (2026-12-20)

- Neu: **Musiker.** Der Reiter *Musiker* ersetzt *Geräte*. Stimmen werden einem Musiker zugewiesen und gelten für alle seine Geräte. Neue Geräte stehen oben unter „Neue Geräte“ und werden mit einer Auswahl einem Musiker zugeordnet (oder einem neu angelegten). Ansicht als Kacheln oder Liste, mit Suche nach Name, Stimme oder Gerät und Filtern (ohne Stimme, ohne Gerät, mit Tablet, lange nicht synchronisiert, Register). Bestehende Zuweisungen werden beim ersten Start übernommen: jedes Gerät mit Stimmen wird ein Musiker mit seinem Namen; vorher legt der Server eine Kopie der alten Datenbank an (`data/tutti.vor-v3.db`).
- Neu: **Konzertmappen** für Konzerte und Proben, mit Stücken und Nummern wie im Marschbuch. Noten dafür werden im A4-Hochformat (1654 × 2339) gespeichert; der Bildeditor zeigt die Vorschau im Format des Ziels.
- Neu: **Tablet-App für Android** (erste Fassung): findet den Server im WLAN, meldet sich an, lädt Marschbücher und Konzertmappen der Stimme, blättert per Wischen, Tippen am Rand oder Pedal, zeigt quer zwei Seiten nebeneinander und erlaubt farbige Markierungen, die auf dem Tablet bleiben. Release-Datei `tutti-<version>-android.apk`, Anleitung in `docs/android.md`.
- PocketBook-App: Buttons, Zeilen, Kacheln und Karten haben jetzt dieselbe Form (gleiche Ecken und Rahmen); die schwarze Markierung des zuletzt benutzten Buchs bzw. Marsches entfällt, weil die Tasten nur blättern. Ein PocketBook bekommt weiterhin nur Marschbücher.
- Weboberfläche: Seiten nutzen die Bildschirmbreite besser (bis 1400 px statt 1040 px); restliche „bitte“ aus den Texten entfernt.

## 2.3.2 (2026-12-20)

- Texte in Weboberfläche und PocketBook-App überarbeitet: ohne „du“, kürzer und mit einheitlichen Begriffen. Was ein Gerät bekommt, heißt jetzt überall „Stimme“ (nicht mehr mal „Instrument“), dazu durchgehend „Marschbuch“, „Nummer“ und „synchronisieren“ statt „Sync“. Die Regeln stehen in `docs/wording.md`.

## 2.3.1 (2026-12-20)

- Eigene Stimmen lassen sich unter *Besetzungen* jetzt auch umbenennen. Der neue Name erscheint auf den PocketBooks beim nächsten Sync.
- Die Windows-exe trägt Produktname „Tutti“ und Version in ihren Dateieigenschaften (Explorer › Eigenschaften › Details); Voraussetzung für die beantragte Code-Signierung.
- Umbenennen-Felder bleiben nach einem Fehler (z. B. Name schon vergeben) offen, statt still zu scheitern.

## 2.3.0 (2026-12-20)

- Neu: **Besetzungen.** Unter *Besetzungen* legt der Kapellmeister Varianten an, zum Beispiel „Kirche“ oder „Kleine Besetzung“, und wählt für jede die benötigten Stimmen, registerweise mit „Alle …“. Beim Anlegen eines Marschbuchs wählt er eine Variante (oder „Alle Stimmen“); im Buch lässt sie sich jederzeit wechseln. Änderungen an einer Variante gelten für alle Bücher, die sie verwenden.
- Die Besetzung eines Buchs wirkt überall: Das Raster zeigt und zählt nur ihre Stimmen („7 von 10 Stimmen haben Noten“), der Bildeditor bietet nur sie zum Speichern an, und ein PocketBook bekommt das Buch nur, wenn sein Instrument dazugehört. Noten von Stimmen außerhalb der Besetzung bleiben erhalten, werden nur ausgeblendet und kommen zurück, wenn die Stimme wieder dazukommt.
- Neu: **Eigene Stimmen** zusätzlich zu den 30 Standardstimmen, z. B. „Akkordeon“ oder „Horn 1+2“, mit Register. Sie lassen sich in Besetzungen wählen, mit Noten bestücken und Geräten zuweisen.
- App: Eigene Stimmen erscheinen in der Instrumentauswahl unter „Eigene Stimmen“; ihr Name kommt vom Server und bleibt offline gespeichert. **Für eigene Stimmen braucht das PocketBook die App 2.3.0** (per USB im Web aktualisieren); ältere Apps ignorieren sie einfach.
- Datenbank-Schema v2; bestehende Daten werden beim ersten Start automatisch übernommen (alle Bücher zunächst „Alle Stimmen“).

## 2.2.2 (2026-12-20)

- Kapellen-Logo auch im **Standby**: Beim Installieren mit Logo schreibt der Server zusätzlich die beiden Standby-Bilder der Firmware (`system/resources/<Theme>/taskmgr_lock_background.bmp` hoch und `…_landscape.bmp` quer). Das Logo liegt dort klein unten rechts über dem Bildschirminhalt, der Rest ist durchsichtig (#808040). Vorhandene Bilder werden vorher als `*.vor-tutti` gesichert.

## 2.2.1 (2026-12-20)

- Kapellen-Logo: Erwartet jetzt ein Logo mit **transparentem Hintergrund** (PNG). Der Server wandelt es in Graustufen um und setzt den Hintergrund auf die Farbe #808040, die das PocketBook im Aus- und Schlafbild durchsichtig zeigt. Das Logo liegt dann über dem Bildschirminhalt statt eine Vollfläche zu zeigen. Ein fertiges PocketBook-Bild mit #808040-Hintergrund wird ebenfalls angenommen.

## 2.2.0 (2026-12-20)

- Neu: **Logo der Kapelle als Ausschaltbild.** Im Web unter Geräte das Logo einmal hochladen (PNG, JPG oder BMP). Beim Installieren oder Aktualisieren per USB setzt der Server es auf Wunsch als Bild, das das PocketBook ausgeschaltet bzw. im Schlaf zeigt. Er passt das Bild auf die Bildschirmgröße ein, trägt es in `global.cfg` ein (mit der Prüfsumme, die die Firmware erwartet) und sichert die alte Datei als `global.cfg.vor-tutti`.
- Das Logo wird im täglichen Backup mitgesichert.

## 2.1.0 (2026-12-19)

- Neu: **Tutti per USB auf ein PocketBook installieren** (Web › Geräte). Hängt ein PocketBook am Server-PC, installiert oder aktualisiert ein Klick die App, gibt ihr ein eigenes Symbol (statt des leeren Standardsymbols) und legt sie auf Wunsch in die Bodenleiste der Startseite. Die Startseiten-Dateien des Geräts werden vorher gesichert (`*.vor-tutti`). Danach PocketBook auswerfen und neu starten. Details: `docs/pocketbook-install.md`.
- Die Windows-exe enthält dafür die passende PocketBook-App.

## 2.0.3 (2026-12-19)

- Die Windows-exe trägt jetzt das Tutti-Symbol (i mit Achtelnote auf Moos) im Explorer, in der Taskleiste und im Konsolenfenster.

## 2.0.2 (2026-12-19)

- Server-Suche: Ist UDP 5001 von einem anderen Programm belegt (z. B. `tagsrv.exe`), findet das Gerät den Server jetzt trotzdem. Der Server hört zusätzlich auf UDP 47801, die App fragt auf beiden Ports. Beim Start meldet der Server nur noch einen Hinweis, solange einer der beiden Ports frei ist.
- App: Findet die Suche nichts, zeigt der Sync „Suche ohne Treffer – verwende gespeicherte Adresse …“ statt stillschweigend die gespeicherte Adresse zu nehmen.
- Server und App müssen beide auf 2.0.2 sein, damit der zweite Port genutzt wird. Ältere Kombinationen funktionieren weiter wie bisher.

## 2.0.1 (2026-12-19)

- App: „Server nicht erreichbar“ auf PCs mit mehreren Netzwerkadaptern (VPN, VirtualBox, Hyper-V, WSL) behoben. Das Gerät nahm bisher die erste gefundene Adresse, auch wenn sie nur zu einem virtuellen Adapter gehörte. Jetzt sammelt es alle Adressen, probiert zuerst die gespeicherte und dann die gefundenen und nimmt die erste, die antwortet. Eine von Hand eingegebene Adresse wird nicht mehr von der Suche überschrieben, solange sie erreichbar ist.
- App: Antwortet keine Adresse, nennt die Meldung die versuchte Adresse und den Port.

## 2.0.0 (2026-12-19)

Erste vollständige Version 2: Server, Web-Oberfläche und PocketBook-App neu aufgebaut. Gegenüber 2.0.0-rc6 keine Änderungen. Details stehen in den Einträgen der Release-Kandidaten darunter.

## 2.0.0-rc6 (2026-12-19)

- Geräte: Schnelle Klicks beim Zuweisen oder Entfernen von Instrumenten gehen nicht mehr verloren. Die Änderung erscheint sofort, die Anfragen gehen der Reihe nach an den Server.
- App: Server-Adresse in den Einstellungen von Hand eingeben („Eingeben“, z. B. `192.168.1.20` oder `192.168.1.20:5000`). Das ist für Netze gedacht, in denen die automatische Suche blockiert ist.
- App: Das Tutti-Logo erscheint auf dem Synchronisierungs-Bildschirm (`tools/gen_logo_c.py` erzeugt die Graustufen-Bitmap aus `docs/brand`).

## 2.0.0-rc5 (2026-12-19)

- Neue Startseite „Übersicht“: großer Einstieg zum Hochladen, Liste „Zu erledigen“ (Geräte ohne Instrument, Märsche ohne Noten, Geräte lange nicht synchronisiert) und alle Marschbücher.
- Marschbuch-Ansicht neu: Bücher links, Märsche in der Mitte, rechts die Besetzung des gewählten Marsches mit allen 30 Stimmen. Fehlende Stimmen sind gestrichelt und führen direkt zum Hochladen.
- „Noten hochladen“ als Knopf in der Kopfleiste.
- Dunkelmodus neu: warmes Graphit statt fast schwarzem Grund mit grellem Gelb.
- Neues Logo: Wortmarke „tutti“ in Literata mit Legatobogen und Achtelnote; Farben Moos und Senf daraus abgeleitet (`docs/brand`). Neues Favicon und App-Symbol.

## 2.0.0-rc4 (2026-12-17)

- Web-Oberfläche neu gestaltet: Tannengrün und Messing statt Creme/Bordeaux, eine Schrift (Instrument Sans), Navigation oben, größere Schrift, Anzeigenummern als Messing-Plaketten, Marschliste auch auf dem Handy lesbar. Ein Test sperrt typische KI-Design-Muster (Monospace-Labels, Großbuchstaben-Labels, Serifen-Reflex, Creme-Hintergrund).
- PocketBook: Instrument auch ohne WLAN/Server wechselbar – Auswahl aus der zuletzt bekannten Zuweisung, beschränkt auf Instrumente, deren Noten schon auf dem Gerät sind.

## 2.0.0-rc3 (2026-12-17)

- Server fragt beim ersten Start (Doppelklick) das Web-Passwort direkt im Fenster ab.
- Windows: Erkennungs-Port 5001 wird exklusiv gebunden; klarere Meldung, wenn er nicht verfügbar ist.
- PocketBook: WLAN-Status richtig auswerten (`NET_CONNECTED` ist eine Bitmaske) – rc2 meldete immer „Kein WLAN“.

## 2.0.0-rc2 (2026-12-17)

- PocketBook-App im Release als Zip (`tutti-<version>-pocketbook.zip`); rc1 enthielt die App nicht, weil GitHub den `.app`-Dateinamen ablehnte.

## 2.0.0-rc1 (2026-12-16)

Erster Release-Kandidat; vor 2.0.0 steht der Test am echten PocketBook Era und der Windows-exe aus (`docs/device-test.md`).

Kompletter Neuaufbau als Monorepo (`server/`, `web/`, `app/`). Keine Kompatibilität zu v1.

- Server als Python-Paket mit REST-API auf IDs, Auslieferung als Windows-`.exe`.
- Web-Oberfläche neu in Svelte, ohne CDN-Abhängigkeiten.
- PocketBook-App in testbare Module zerlegt; Sync über ein Manifest pro Instrument.
- Geräte registrieren sich mit Token; Geräte lassen sich im Web löschen.
- Login gegen Durchprobieren gedrosselt.
- Ein gemeinsamer Instrument-Katalog in `shared/instruments.json`.
- Server-Erkennung per UDP mit neuem Protokoll v2, Ankündigung auf jedem Netzwerk-Interface.
- Tägliches Backup (Datenbank + Notenbilder), die letzten 7 bleiben.
- Releases per GitHub Actions: Windows-exe, PocketBook-App und Prüfsummen bei jedem Versions-Tag.

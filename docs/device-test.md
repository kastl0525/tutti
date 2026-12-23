# Gerätetest

Was nur am echten Gerät und am Windows-PC sichtbar wird, in einer Reihenfolge. Alles andere prüft die CI (siehe unten).

Testdaten: `python tools/gen_testdata.py <ordner>` legt an

- `tutti-testdaten.zip`: Backup mit vier Sammlungen („Marschbuch Test“, „Großes Marschbuch“, „Kirche Test“, „Konzert Test“) und den Musikern Test A (Horn 1), Test B (Horn 1, Posaune 2) und Test C (Horn 2, Akkordeon)
- `Marsch neu.png` und `Konzertstueck neu.pdf`: zum Hochladen beim Test

## Vorbereitung

- Echte Noten in Tutti? Zuerst *Einstellungen › Sicherung › Jetzt sichern*, das Backup außerhalb des Tutti-Ordners ablegen und Tutti beenden (es kann immer nur ein Tutti laufen).
- Neuen Ordner anlegen, z. B. `C:\Tutti-Test`, darin `tutti-server.exe` und `tutti-testdaten.zip`.
- Auf dem Tablet zuerst die APK der **vorigen** Version installieren (Schritt 6 testet das Update).
- Ein PocketBook oder Tablet, das schon am echten Server angemeldet war, muss dort nach dem Test neu zugeordnet werden (*Musiker › Neue Geräte*).

## Windows-PC

| # | Schritt | Erwartung | ok |
|---|---|---|---|
| 1 | Im Ordner `cmd` öffnen, `tutti-server.exe restore tutti-testdaten.zip` | Nach ein paar Sekunden: „Backup tutti-testdaten.zip wiederhergestellt.“ | [ ] |
| 2 | exe doppelklicken, Passwort festlegen, *Weboberfläche öffnen*, anmelden | Fenster zeigt „Läuft“ und die Adresse; im Web vier Sammlungen, drei Musiker | [ ] |
| 3 | Dieselbe Adresse am Handy im WLAN öffnen | Anmeldeseite erscheint (Windows-Firewall lässt Tutti durch) | [ ] |
| 4 | „Nach der Windows-Anmeldung starten“ anhaken, Fenster schließen, PC neu starten | Symbol neben der Uhr, Web erreichbar; Klick auf das Symbol öffnet das Fenster. Haken danach wieder wegnehmen | [ ] |

## Tablet

| # | Schritt | Erwartung | ok |
|---|---|---|---|
| 5 | App starten; im Web das neue Gerät „Test A“ zuordnen; *Erneut synchronisieren* | Server ohne Eingabe gefunden, „Wartet auf Stimmen“, danach „16 Seiten geladen“ | [ ] |
| 6 | Auf einer Seite einen Strich markieren; Bibliothek: „Neue App-Version … auf dem Server“ › *Installieren* | Android fragt nach und installiert über die alte App; Noten und Strich sind noch da | [ ] |
| 7 | Konzertmappen › Konzert Test › „Böhmischer Abend“: wischen, am Rand tippen, Bluetooth-Pedal; auf Seite 3 quer drehen und zurück | Blättert seitenweise und am Ende ins nächste Stück; quer liegen 3 und 4 nebeneinander, hochkant wieder 3 | [ ] |
| 8 | „Böhmischer Abend“ Seite 1 *Markieren*: Stift, Textmarker, „mf“ setzen, ziehen und vergrößern, Text setzen und ändern, Radierer, Rückgängig, Fertig; App schließen und öffnen | Stift und Finger treffen genau; „letzte Zeile“ unten auf der Seite ist sichtbar und markierbar; alles ist noch da | [ ] |
| 9 | Mit zwei Fingern vergrößern, verschieben, „100 %“ | Bleibt scharf, nie über den Rand hinaus | [ ] |
| 10 | Noten 15 Minuten offen liegen lassen | Bildschirm bleibt an | [ ] |
| 11 | Im Web bei „Böhmischer Abend“, Horn 1, die Seite 1 durch `Konzertstueck neu.pdf` (Seite 1) ersetzen; am Tablet synchronisieren | „1 Seite mit Markierungen hat neue Noten“; auf der Seite steht „NEUE FASSUNG“, die Markierungen sind da, *Erledigt* blendet den Hinweis aus | [ ] |
| 12 | WLAN aus, App schließen und öffnen | Noten und Markierungen lesbar, „Server nicht erreichbar“ stört nicht | [ ] |

## PocketBook

| # | Schritt | Erwartung | ok |
|---|---|---|---|
| 13 | Per USB anstecken, Web › Musiker › *Tutti aktualisieren*, auswerfen, neu starten; synchronisieren, im Web „Test B“ zuordnen, erneut synchronisieren, Horn 1 wählen | „Synchronisiert“; Marschbuch Test und Kirche Test sind da, das Konzert nicht | [ ] |
| 14 | „Marschbuch Test“, `123`: `31a`, dann `2` | `31a` öffnet „Kaiser's / Marsch“; `2` „nicht gefunden“; „Übungsmarsch ohne Nummer“ trägt „–“ | [ ] |
| 15 | Stimme Posaune 2 wählen (126 Seiten) und mittendrin das WLAN ausschalten, z. B. am Router | „Server nicht erreichbar“ oder „Kein WLAN“, „Die bisherigen Noten bleiben erhalten“; das Gerät bleibt bedienbar | [ ] |
| 16 | WLAN an, erneut synchronisieren | Es fehlen nur noch die restlichen Seiten, danach ist „Großes Marschbuch“ vollständig | [ ] |
| 17 | WLAN aus, Einstellungen › Stimme *Ändern*, Horn 1 | Hinweis „Offline: Stand vom letzten Synchronisieren …“, Wechsel sofort und ohne Sync | [ ] |
| 18 | Im Web das PocketBook „Test C“ zuordnen, synchronisieren, Akkordeon wählen; danach zu Horn 2 wechseln | Akkordeon unter „Eigene Stimmen“, nur Kirche Test. Horn 2: nur Marschbuch Test, denn Horn 2 gehört nicht zur Besetzung „Kirche“ | [ ] |
| 19 | PC und PocketBook im Hotspot des Handys, synchronisieren | Server wird gefunden (manche Handys sperren die Suche: dann Adresse unter Einstellungen › Server eingeben) | [ ] |

## Danach

Tutti beenden, den Testordner löschen, das echte Tutti starten, Geräte synchronisieren und im Web neu zuordnen. Markierungen aus dem Test landen nie auf echten Noten (die Testseiten haben eigene IDs ab 500 001).

Geprüft am: ____________ · Version: ____________ · PocketBook-Firmware: ____________ · Tablet: ____________

## Prüft die CI bei jeder Änderung

- **Notfall mit der fertigen exe** (`tools/e2e_exe.py`, unter Windows): Backup, Rechner fällt aus, leerer Ordner, Wiederherstellen, alle Daten und Seiten gleich, Geräte noch angemeldet; laufender Server und beschädigtes Backup werden abgelehnt.
- **Tablet-App gegen den echten Server** (`tools/e2e_tablet.py`): Suche, Anmelden, Zuordnen, Laden, ersetzte Seite mit Markierung, entzogene Stimmen, eigene Stimme, Besetzung, Server weg, Tablet gelöscht, Update laden.
- **PocketBook-App** ohne Gerät (`make -C app test`): Manifest, Abbruch und Fortsetzen, Suche, Ablauf, Blättern, Layout.

## Am PocketBook Era schon geprüft

Am 21.12.2026 mit App-Version 2.7.0:

| # alt | Schritt | Erwartung |
|---|---|---|
| 1 | App starten | Leeres Bücherraster „Noch keine Stimme gewählt.“, Querformat, kein Systempanel |
| 1a | Era per USB an den Server-PC, Web › Musiker › „Tutti installieren“ (Bodenleiste angehakt), auswerfen, neu starten | Tutti in den Programmen und in der Bodenleiste, jeweils mit eigenem Symbol (i mit Achtelnote), nur einmal vorhanden |
| 1b | Web › Musiker: Kapellen-Logo hochladen, Era anstecken, „Tutti aktualisieren“ mit „Kapellen-Logo als Ausschaltbild“, auswerfen, neu starten, dann einmal in den Standby und einmal ausschalten | Standby: Logo klein unten rechts über dem Bildschirminhalt (hoch und quer). Ausschalten: Logo groß in der Mitte; Einstellungen am Gerät unverändert (Sprache, Tasten, Licht) |
| 2 | Einstellungen (`=`) → „Jetzt synchronisieren“ | Tutti-Logo oben; „WLAN wird verbunden …“ → „Server wird gesucht …“ → „Gerät wird angemeldet …“ → „Wartet auf Stimmen“ mit Seriennummer |
| 3 | Web → Musiker | Gerät erscheint unter „Neue Geräte“, Seriennummer stimmt mit Schritt 2 überein; Musiker anlegen und das Gerät zuordnen |
| 4 | Im Web Horn 1 und Posaune 2 zuweisen, am Gerät erneut synchronisieren | Auswahl zeigt nur „Horn“ und „Posaune“, darunter nur die zugewiesene Stimme |
| 5 | Horn 1 wählen | Sync startet sofort, Fortschrittsbalken, Ergebnis „Synchronisiert“ mit Anzahl neu/unverändert/entfernt |
| 6 | Schließen | Bücher als Kacheln, Namen mit Umlauten korrekt, Märsche als Liste mit Nummer links (ohne Nummer „–“) |
| 7 | Discovery im Heim-WLAN | Server wird ohne eingetippte IP gefunden; Einstellungen zeigen Name und Adresse |
| 8a | Einstellungen › Server „Eingeben“: zuerst `1.2.3.4:abc`, dann die IP des PCs (z. B. `192.168.1.20`) | Ungültige Eingabe wird mit Beispiel abgelehnt; gültige Adresse steht danach in der Zeile „Server“ mit `:5000`; Synchronisieren klappt auch, wenn die Suche blockiert ist |
| 9 | Im Web Horn 1 entziehen, am Gerät synchronisieren | Stimmenauswahl erscheint (nur Posaune 2); Horn-Noten bleiben lesbar, bis neu gewählt wird |
| 10 | Gerät im Web löschen, am Gerät synchronisieren | Gerät meldet sich neu an: „Wartet auf Stimmen … Das Gerät wurde neu angemeldet“, erscheint wieder im Web; lokale Noten bleiben |
| 13 | Blättern per Taste (vor/zurück) über Marschgrenzen | Letzte Seite → erste Seite des nächsten Marsches; erste Seite → letzte des vorigen; an den Enden bleibt die Seite stehen |
| 14 | Blättern per Touch (rechte/linke Hälfte) | wie 13; Tipp auf die Fußzeile → Marschliste |
| 16 | Ziffernblock mit unbekannter Nummer | „„…“ nicht gefunden“, Block bleibt offen; Tipp daneben schließt ihn |
| 17 | Helligkeit − / + | Frontlicht ändert sich sofort in 10er-Schritten; Wert bleibt nach Neustart der App |
| 18 | Standby (Einschalttaste) während einer Notenseite, wieder aufwecken | Seite wird neu gezeichnet, kein weißer Bildschirm |
| 19 | App mit `X` schließen, erneut öffnen | Stimme, Server und Bibliothek sind noch da, Systempanel nach dem Schließen wieder sichtbar |

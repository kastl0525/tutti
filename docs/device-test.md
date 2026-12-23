# Gerätetest PocketBook Era (U700)

Manueller Abnahmetest der App auf einer echten Era (Firmware U700.6.8.x). Alles, was ohne Gerät prüfbar ist (Konfiguration, Manifest, Sync-Planung, Abbruch/Wiederaufnahme, Discovery-Protokoll, Ablauf, Navigation, Layout), deckt `make -C app test` ab; hier geht es um das, was nur am Gerät sichtbar wird.

## Vorbereitung

- [ ] Server läuft (`tutti-server.exe`), Passwort gesetzt, ein Buch mit mindestens drei Märschen, davon einer mit Anzeigenummer `31a`, einer mit zwei Seiten, Namen mit Umlauten/Apostroph/Schrägstrich (z. B. „Gruß aus Seeham“, „Kaiser's / Marsch“), Stimme Horn 1 und Posaune 2 befüllt.
- [ ] `tutti.app` (CI-Artefakt `tutti.app` oder `make -C app`) nach `applications/` auf die Era kopieren. Alte Gerätedaten: `/mnt/ext1/tutti/` löschen.

## Ablauf

| # | Schritt | Erwartung | ok |
|---|---|---|---|
| 1 | App starten | Leeres Bücherraster „Noch keine Stimme gewählt.“, Querformat, kein Systempanel | [x] |
| 1a | Era per USB an den Server-PC, Web › Musiker › „Tutti installieren“ (Bodenleiste angehakt), auswerfen, neu starten | Tutti in den Programmen und in der Bodenleiste, jeweils mit eigenem Symbol (i mit Achtelnote), nur einmal vorhanden | [x] |
| 1b | Web › Musiker: Kapellen-Logo hochladen, Era anstecken, „Tutti aktualisieren“ mit „Kapellen-Logo als Ausschaltbild“, auswerfen, neu starten, dann einmal in den Standby und einmal ausschalten | Standby: Logo klein unten rechts über dem Bildschirminhalt (hoch und quer). Ausschalten: Logo groß in der Mitte; Einstellungen am Gerät unverändert (Sprache, Tasten, Licht) | [x] |
| 2 | Einstellungen (`=`) → „Jetzt synchronisieren“ | Tutti-Logo oben; „WLAN wird verbunden …“ → „Server wird gesucht …“ → „Gerät wird angemeldet …“ → „Wartet auf Stimmen“ mit Seriennummer | [x] |
| 3 | Web → Musiker | Gerät erscheint unter „Neue Geräte“, Seriennummer stimmt mit Schritt 2 überein; Musiker anlegen und das Gerät zuordnen | [x] |
| 4 | Im Web Horn 1 und Posaune 2 zuweisen, am Gerät erneut synchronisieren | Auswahl zeigt nur „Horn“ und „Posaune“, darunter nur die zugewiesene Stimme | [x] |
| 5 | Horn 1 wählen | Sync startet sofort, Fortschrittsbalken, Ergebnis „Synchronisiert“ mit Anzahl neu/unverändert/entfernt | [x] |
| 6 | Schließen | Bücher als Kacheln, Namen mit Umlauten korrekt, Märsche als Liste mit Nummer links (ohne Nummer „–“) | [x] |
| 7 | Discovery im Heim-WLAN | Server wird ohne eingetippte IP gefunden; Einstellungen zeigen Name und Adresse | [x] |
| 8 | Discovery über Handy-Hotspot (PC und Era im Hotspot) | Server wird gefunden; falls Hotspot Broadcasts blockiert, greift die gespeicherte Adresse | [ ] |
| 8a | Einstellungen › Server „Eingeben“: zuerst `1.2.3.4:abc`, dann die IP des PCs (z. B. `192.168.1.20`) | Ungültige Eingabe wird mit Beispiel abgelehnt; gültige Adresse steht danach in der Zeile „Server“ mit `:5000`; Synchronisieren klappt auch, wenn die Suche blockiert ist | [x] |
| 9 | Im Web Horn 1 entziehen, am Gerät synchronisieren | Stimmenauswahl erscheint (nur Posaune 2); Horn-Noten bleiben lesbar, bis neu gewählt wird | [x] |
| 10 | Gerät im Web löschen, am Gerät synchronisieren | Gerät meldet sich neu an: „Wartet auf Stimmen … Das Gerät wurde neu angemeldet“, erscheint wieder im Web; lokale Noten bleiben | [x] |
| 11 | Sync mit vielen Seiten starten, WLAN mittendrin ausschalten | Meldung „Server nicht erreichbar“ bzw. „Kein WLAN“, „Die bisherigen Noten bleiben erhalten“; alte Bibliothek weiter nutzbar | [ ] |
| 12 | WLAN an, erneut synchronisieren | Nur die fehlenden Seiten werden geladen, danach vollständig | [ ] |
| 12b | Web: eigene Stimme „Akkordeon“ anlegen, Besetzung „Kirche“ mit Horn 1 + Akkordeon, Buch auf „Kirche“ stellen, Akkordeon-Noten hochladen, Akkordeon dem Gerät zuweisen; am Gerät synchronisieren | Stimmenauswahl zeigt „Eigene Stimmen › Akkordeon“; Kopfzeile zeigt „Akkordeon“, auch nach Neustart ohne WLAN; nur das Kirchenbuch ist da | [ ] |
| 12c | Im Web Horn 2 hat Noten im Kirchenbuch, ist aber nicht in „Kirche“; Gerät mit Horn 2 synchronisieren | Kirchenbuch erscheint nicht; nimmt man Horn 2 in die Besetzung auf und synchronisiert erneut, ist es da | [ ] |
| 12a | Zwei Stimmen zuweisen, beide einmal synchronisieren; dann WLAN aus, Einstellungen › Stimme „Ändern“ | Auswahl erscheint mit Hinweis „Offline: Stand vom letzten Synchronisieren …“, nur Stimmen mit Noten auf dem Gerät; Wahl wechselt sofort zu deren Noten, ohne Sync | [ ] |
| 13 | Blättern per Taste (vor/zurück) über Marschgrenzen | Letzte Seite → erste Seite des nächsten Marsches; erste Seite → letzte des vorigen; an den Enden bleibt die Seite stehen | [x] |
| 14 | Blättern per Touch (rechte/linke Hälfte) | wie 13; Tipp auf die Fußzeile → Marschliste | [x] |
| 15 | Ziffernblock (`123`) mit `31a`, dann mit `2` | `31a` öffnet den Marsch mit dieser Anzeigenummer; `2` ohne Marsch mit dieser Nummer meldet „nicht gefunden“ (seit 2.8.8) | [ ] |
| 16 | Ziffernblock mit unbekannter Nummer | „„…“ nicht gefunden“, Block bleibt offen; Tipp daneben schließt ihn | [x] |
| 17 | Helligkeit − / + | Frontlicht ändert sich sofort in 10er-Schritten; Wert bleibt nach Neustart der App | [x] |
| 18 | Standby (Einschalttaste) während einer Notenseite, wieder aufwecken | Seite wird neu gezeichnet, kein weißer Bildschirm | [x] |
| 19 | App mit `X` schließen, erneut öffnen | Stimme, Server und Bibliothek sind noch da, Systempanel nach dem Schließen wieder sichtbar | [x] |

Geprüft am: 21.12.2026 · Firmware: ____________ · App-Version (Einstellungen → Gerät): 2.7.0

## Tablet (Android)

APK aus dem Release (`tutti-<version>-android.apk`) oder dem CI-Artefakt `android-apk` auf das Tablet laden und installieren („Installation aus unbekannten Quellen“ für Browser/Dateien erlauben).

| # | Schritt | Erwartung | ok |
|---|---|---|---|
| T1 | App starten (Tablet im selben WLAN wie der PC) | Sync startet von selbst: „Server wird gesucht …“ → „Gerät wird angemeldet …“ → „Wartet auf Stimmen“ mit Seriennummer | [ ] |
| T2 | Web › Musiker: Tablet unter „Neue Geräte“ dem Musiker zuordnen, der schon das PocketBook hat; am Tablet „Erneut synchronisieren“ | Dieselbe Stimme wie am PocketBook, Noten werden geladen, „Synchronisiert“ | [ ] |
| T3 | Web: Konzertmappe mit zwei Stücken anlegen, A4-PDF für die Stimme hochladen; Tablet und PocketBook synchronisieren | Tablet: Reiter „Marschbücher“ und „Konzertmappen“, Stücke mit Nummer; PocketBook: Konzertmappe erscheint nicht | [ ] |
| T4 | Stück öffnen, wischen, am rechten/linken Rand tippen, Bluetooth-Pedal oder Tastatur (Bild ↓, Pfeiltasten) | Blättert seitenweise, am Ende eines Stücks weiter zum nächsten; Kopfzeile zeigt Nummer, Name, Seite | [ ] |
| T5 | Konzertmappe auf Seite 3 hochkant öffnen, Tablet quer drehen, in der Mitte tippen, wieder hochkant drehen | Quer liegen die Seiten 3 und 4 nebeneinander; der Tipp in der Mitte blendet nur die Kopfzeile aus bzw. ein; hochkant wieder Seite 3 | [ ] |
| T6 | *Markieren*: Stift Rot (Strich breit), Textmarker, Zeichen „mf“ und Fermate antippen, Text „nur 1×“, Radierer über eine Linie, Rückgängig, Fertig; App schließen und neu öffnen | Die Leiste liegt unter der Seite, auch die letzte Notenzeile ist sichtbar; alles bleibt auf der Seite; Wischen ist beim Markieren gesperrt; Rückgängig holt die radierte Linie zurück | [ ] |
| T7 | WLAN aus, App öffnen | Noten bleiben lesbar; Sync meldet „Kein Tutti-Server im WLAN gefunden“ | [ ] |
| T8 | Einstellungen › Server-Adresse von Hand eingeben, synchronisieren | Verbindung über die eingegebene Adresse | [ ] |
| T9 | Ab der nächsten Version nach 2.4.4: neue APK über die vorhandene App installieren | Installation klappt ohne Deinstallieren; Noten und Markierungen sind noch da | [ ] |
| T10 | Zwei Finger auf einer Seite auseinanderziehen, mit einem Finger verschieben, „100 %“ | Seite wird vergrößert und bleibt scharf, nie über den Rand hinaus; Blättern erst wieder bei 100 % | [ ] |
| T11 | Seite markieren; zweites Tablet desselben Musikers synchronisieren; dann im Web genau diese Seite neu hochladen (ersetzen) und das erste Tablet synchronisieren | Zweites Tablet hat keine Markierungen. Erstes: Sync meldet „1 Seite mit Markierungen hat neue Noten“; auf der Seite steht „Markierungen prüfen“, die Markierungen sind noch da; *Erledigt* blendet den Hinweis aus | [ ] |
| T12 | Web: neue Seite für ein Stück hochladen; App schließen und nach 15 min wieder öffnen | Kopfzeile zeigt „Synchronisiert …“, dann „Stand hh:mm“; Karte und Stück tragen „neu“, nach dem Öffnen nicht mehr | [ ] |
| T13 | Einstellungen › Speicher; Web: eine Stimme vom Musiker entfernen, synchronisieren | Speicher zeigt Noten und Markierungen; Noten der entfernten Stimme sind vom Tablet gelöscht | [ ] |
| T13a | Tablet im Web löschen, App schließen und nach 15 min wieder öffnen; dann von Hand synchronisieren | Noten bleiben beide Male lesbar; erst das Synchronisieren von Hand meldet das Tablet neu an („Wartet auf Stimmen“) | [ ] |
| T14 | Noten offen lassen, nichts tun | Bildschirm bleibt an | [ ] |
| T15 | Mit *Zeichen* ein gesetztes „mf“ ziehen, antippen (Rahmen), *Groß* tippen; mit *Text* einen Text antippen, ändern, dann *Löschen*; zwischen allen Werkzeugen wechseln; Seite vergrößern | Zeichen an neuer Stelle und groß; Text geändert bzw. weg; Werkzeugleiste ändert ihre Größe nie; vergrößerte Seite bleibt unter der Kopfzeile | [ ] |
| T16 | Server 2.7.0 (oder neuer) starten, Tablet mit älterer App synchronisieren | Bibliothek: „Neue App-Version … auf dem Server“ → *Installieren* lädt und öffnet die Installation; danach im Web beim Gerät die neue App-Version | [ ] |

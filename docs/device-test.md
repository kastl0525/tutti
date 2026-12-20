# Gerätetest PocketBook Era (U700)

Manueller Abnahmetest der App auf einer echten Era (Firmware U700.6.8.x). Alles, was ohne Gerät prüfbar ist (Konfiguration, Manifest, Sync-Planung, Abbruch/Wiederaufnahme, Discovery-Protokoll, Ablauf, Navigation, Layout), deckt `make -C app test` ab; hier geht es um das, was nur am Gerät sichtbar wird.

## Vorbereitung

- [ ] Server läuft (`tutti-server.exe`), Passwort gesetzt, ein Buch mit mindestens drei Märschen, davon einer mit Anzeigenummer `31a`, einer mit zwei Seiten, Namen mit Umlauten/Apostroph/Schrägstrich (z. B. „Gruß aus Seeham“, „Kaiser's / Marsch“), Stimme Horn 1 und Posaune 2 befüllt.
- [ ] `tutti.app` (CI-Artefakt `app-cross` oder `make -C app`) nach `applications/` auf die Era kopieren. Alte Gerätedaten: `/mnt/ext1/tutti/` löschen.

## Ablauf

| # | Schritt | Erwartung | ok |
|---|---|---|---|
| 1 | App starten | Leeres Bücherraster „Noch kein Instrument gewählt.“, Querformat, kein Systempanel | [ ] |
| 1a | Era per USB an den Server-PC, Web › Geräte › „Tutti installieren“ (Bodenleiste angehakt), auswerfen, neu starten | Tutti in den Programmen und in der Bodenleiste, jeweils mit eigenem Symbol (i mit Achtelnote), nur einmal vorhanden | [ ] |
| 1b | Web › Geräte: Kapellen-Logo hochladen, Era anstecken, „Tutti aktualisieren“ mit „Kapellen-Logo als Ausschaltbild“, auswerfen, neu starten, dann einmal in den Standby und einmal ausschalten | Standby: Logo klein unten rechts über dem Bildschirminhalt (hoch und quer). Ausschalten: Logo groß in der Mitte; Einstellungen am Gerät unverändert (Sprache, Tasten, Licht) | [ ] |
| 2 | Einstellungen (`=`) → „Jetzt synchronisieren“ | Tutti-Logo oben; „Verbinde mit WLAN …“ → „Suche Server …“ → „Melde Gerät an …“ → „Warten auf Zuweisung“ mit Seriennummer | [ ] |
| 3 | Web → Geräte | Gerät erscheint als „wartet auf Zuweisung“, Seriennummer stimmt mit Schritt 2 überein | [ ] |
| 4 | Im Web Horn 1 und Posaune 2 zuweisen, am Gerät erneut synchronisieren | Auswahl zeigt nur „Horn“ und „Posaune“, darunter nur die zugewiesene Stimme | [ ] |
| 5 | Horn 1 wählen | Sync startet sofort, Fortschrittsbalken, Ergebnis „Synchronisierung erfolgreich“ mit Anzahl neu/unverändert/entfernt | [ ] |
| 6 | Schließen | Bücher als Kacheln, Namen mit Umlauten korrekt, Märsche als Liste mit Anzeigenummer links (sonst Position) | [ ] |
| 7 | Discovery im Heim-WLAN | Server wird ohne eingetippte IP gefunden; Einstellungen zeigen Name und Adresse | [ ] |
| 8 | Discovery über Handy-Hotspot (PC und Era im Hotspot) | Server wird gefunden; falls Hotspot Broadcasts blockiert, greift die gespeicherte Adresse | [ ] |
| 8a | Einstellungen › Server „Eingeben“: zuerst `1.2.3.4:abc`, dann die IP des PCs (z. B. `192.168.1.20`) | Ungültige Eingabe wird mit Beispiel abgelehnt; gültige Adresse steht danach in der Zeile „Server“ mit `:5000`; Synchronisieren klappt auch, wenn die Suche blockiert ist | [ ] |
| 9 | Im Web Horn 1 entziehen, am Gerät synchronisieren | Instrumentauswahl erscheint (nur Posaune 2); Horn-Noten bleiben lesbar, bis neu gewählt wird | [ ] |
| 10 | Gerät im Web löschen, am Gerät synchronisieren | Gerät meldet sich neu an: „Warten auf Zuweisung … Das Gerät wurde neu angemeldet“, erscheint wieder im Web; lokale Noten bleiben | [ ] |
| 11 | Sync mit vielen Seiten starten, WLAN mittendrin ausschalten | Meldung „Server nicht erreichbar“ bzw. „Kein WLAN“, „Die bisherigen Noten bleiben erhalten“; alte Bibliothek weiter nutzbar | [ ] |
| 12 | WLAN an, erneut synchronisieren | Nur die fehlenden Seiten werden geladen, danach vollständig | [ ] |
| 12b | Web: eigene Stimme „Akkordeon“ anlegen, Besetzung „Kirche“ mit Horn 1 + Akkordeon, Buch auf „Kirche“ stellen, Akkordeon-Noten hochladen, Akkordeon dem Gerät zuweisen; am Gerät synchronisieren | Instrumentauswahl zeigt „Eigene Stimmen › Akkordeon“; Kopfzeile zeigt „Akkordeon“, auch nach Neustart ohne WLAN; nur das Kirchenbuch ist da | [ ] |
| 12c | Im Web Horn 2 hat Noten im Kirchenbuch, ist aber nicht in „Kirche“; Gerät mit Horn 2 synchronisieren | Kirchenbuch erscheint nicht; nimmt man Horn 2 in die Besetzung auf und synchronisiert erneut, ist es da | [ ] |
| 12a | Zwei Instrumente zuweisen, beide einmal synchronisieren; dann WLAN aus, Einstellungen › Instrument „Ändern“ | Auswahl erscheint mit Hinweis „Offline: Stand vom letzten Sync …“, nur Instrumente mit Noten auf dem Gerät; Wahl wechselt sofort zu deren Noten, ohne Sync | [ ] |
| 13 | Blättern per Taste (vor/zurück) über Marschgrenzen | Letzte Seite → erste Seite des nächsten Marsches; erste Seite → letzte des vorigen; an den Enden bleibt die Seite stehen | [ ] |
| 14 | Blättern per Touch (rechte/linke Hälfte) | wie 13; Tipp auf die Fußzeile → Marschliste | [ ] |
| 15 | Ziffernblock (`123`) mit `31a`, dann mit `2` | `31a` öffnet den Marsch mit dieser Anzeigenummer; `2` ohne passendes Label öffnet den zweiten Marsch | [ ] |
| 16 | Ziffernblock mit unbekannter Nummer | „„…“ nicht gefunden“, Block bleibt offen; Tipp daneben schließt ihn | [ ] |
| 17 | Helligkeit − / + | Frontlicht ändert sich sofort in 10er-Schritten; Wert bleibt nach Neustart der App | [ ] |
| 18 | Standby (Einschalttaste) während einer Notenseite, wieder aufwecken | Seite wird neu gezeichnet, kein weißer Bildschirm | [ ] |
| 19 | App mit `X` schließen, erneut öffnen | Instrument, Server und Bibliothek sind noch da, Systempanel nach dem Schließen wieder sichtbar | [ ] |

Geprüft am: ____________ · Firmware: ____________ · App-Version (Einstellungen → Gerät): ____________

# Tutti — Notenserver für Blasmusik

> 🇬🇧 [English version](README.md)

Ein selbst gehostetes System zum Verteilen von Noten an die Musikerinnen und Musiker einer Blaskapelle. Der Kapellmeister verwaltet die Noten im Browser; jedes Mitglied synchronisiert seine Stimme auf einen PocketBook-E-Reader (getestet mit dem PocketBook Era) und/oder ein Android-Tablet.

![Tutti-Logo](docs/brand/tutti-logo.svg)

## Funktionen

- **Web-Oberfläche** für Marschbücher, Märsche, Reihenfolge (Ziehen oder Tastatur) und Anzeigenummern
- **Bildeditor**: Zuschneiden, Drehen, Helligkeit, Kontrast, Schärfen, Schwarz/Weiß; PDF-Import
- **PocketBook-App**: Bücher-Raster, Marschliste, Blättern, Direktwahl per Ziffernblock, Helligkeit
- **Sync per Manifest**: nur geänderte Seiten werden geladen und per SHA-256 geprüft; ein abgebrochener Sync lässt den alten Stand gültig
- **Besetzungen** je Marschbuch (z. B. „Kirche“, „Kleine Besetzung“) und **eigene Stimmen** zusätzlich zu den 30 Standardstimmen; ein Buch zeigt, nimmt und verteilt nur die Stimmen seiner Besetzung
- **Musiker** mit ihren Stimmen und Geräten: Geräte melden sich selbst an und werden im Web einem Musiker zugeordnet; seine Stimmen gelten für PocketBook und Tablet. Kacheln oder Liste mit Suche und Filtern
- **Konzertmappen** für Konzerte und Proben (Stücke im A4-Hochformat, nummeriert), nur auf dem Tablet
- **Tablet-App (Android)**: Marschbücher und Konzertmappen, Blättern per Wischen, Tippen oder Pedal, zwei Seiten quer, Vergrößern mit zwei Fingern, persönliche Markierungen, die auf dem Tablet bleiben (Stift, Textmarker, Radierer, Musikzeichen, Text) ([docs/android.md](docs/android.md))
- **PocketBook-Installation per USB** mit einem Klick im Web: App mit eigenem Symbol, Bodenleiste der Startseite, Kapellen-Logo als Standby- und Ausschaltbild
- **Automatische Server-Erkennung** im Heimnetz (UDP)
- Login mit Schutz gegen Durchprobieren, tägliche Backups, Dark Mode, WCAG 2.1 AA

## Installation

Aus dem [neuesten Release](https://github.com/kastl0525/tutti/releases) laden:

1. **Server (Windows)**: `tutti-server-<version>-windows.exe` in einen eigenen Ordner legen (z. B. `C:\tutti`). Die Daten landen daneben.
2. Die exe per Doppelklick starten. Beim ersten Start fragt das Tutti-Fenster nach einem Passwort für die Weboberfläche.
3. In der Windows-Firewall für **private Netzwerke** erlauben (TCP 5000, UDP 5001 und 47801). Das Fenster zeigt die Web-Adresse; geschlossen läuft Tutti als Symbol neben der Uhr weiter.
4. **PocketBook**: per USB an den Server-PC hängen und im Web unter *Musiker › Tutti auf ein PocketBook installieren* auf *Tutti installieren* klicken. Das installiert die App mit eigenem Symbol und legt sie in die Bodenleiste der Startseite. Danach PocketBook auswerfen, neu starten, Tutti öffnen und *Jetzt synchronisieren* wählen. (Von Hand geht es auch: `tutti.app` aus `tutti-<version>-pocketbook.zip` nach `applications/` kopieren.) Das Gerät erscheint dann im Web unter *Musiker › Neue Geräte*: einem Musiker zuordnen, ihm Stimmen zuweisen und erneut synchronisieren.
5. **Tablet (Android)**: `tutti-<version>-android.apk` aufs Tablet laden und installieren, Tutti öffnen; das Tablet erscheint im Web unter *Musiker › Neue Geräte*.

Details: [docs/release.md](docs/release.md).

**Sicherung und Autostart:** im Web unter *Einstellungen*; Wiederherstellen und Details in [docs/backup.md](docs/backup.md).

**Code signing policy:** [CODE_SIGNING.md](CODE_SIGNING.md) (Rollen, was signiert wird, Datenschutz). Der Windows-Server ist derzeit nicht signiert; Windows SmartScreen warnt deshalb vor einem „unbekannten Herausgeber“ – „Weitere Informationen → Trotzdem ausführen“.

## Repository

| Ordner | Inhalt |
|---|---|
| `server/` | Python-Paket `tutti_server` (Flask, SQLite), ausgeliefert als Windows-exe |
| `web/` | Web-Oberfläche mit Svelte + Vite |
| `app/` | PocketBook-App in C99 (PocketBook SDK 4.8.1) |
| `android/` | Tablet-App in Kotlin und Jetpack Compose |
| `shared/` | Instrument-Katalog für alle Teile |
| `docs/` | Architektur, API, Erkennungsprotokoll, Gerätetest, Release |

Befehle für die Entwicklung stehen in [CLAUDE.md](CLAUDE.md). Jeder Push startet die Tests in GitHub Actions; jeder Versions-Tag baut ein Release.

## Noten und Urheberrecht

Tutti ist nur ein Werkzeug, so wie ein Scanner. Welche Noten hochgeladen werden, verantwortet die Kapelle: nur Noten, die sie digital nutzen darf, zum Beispiel gemeinfreie Werke, eigene Arrangements, digital gekaufte oder lizenzierte Ausgaben oder Verlagsnoten mit Zustimmung des Verlags. Tutti läuft auf dem eigenen PC der Kapelle und sendet keine Daten an Dritte.

## Lizenz

MIT — siehe [LICENSE](LICENSE). Mitgelieferte fremde Bestandteile und ihre Lizenzen: [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).

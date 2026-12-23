# Architektur von Tutti v2

Tutti verteilt die Noten einer Blaskapelle auf die Geräte der Musiker. Der Kapellmeister pflegt Marschbücher, Konzertmappen und Notenseiten in einer Web-Oberfläche. Jeder Musiker hat ein PocketBook Era für die Marschmusik und/oder ein Android-Tablet für Konzert und Probe; die Geräte synchronisieren die Seiten seiner Stimmen.

## Teile

| Ordner | Inhalt | Läuft auf |
|---|---|---|
| `server/` | Python-Paket `tutti_server`: REST-API, SQLite, Seitenbilder, Discovery, Backup, Autostart | Windows-PC im Probelokal (als `.exe`) |
| `web/` | Svelte-SPA, von Vite gebaut und vom Server ausgeliefert | Browser |
| `app/` | PocketBook-App in C99 (`tutti.app`) | PocketBook Era (U700); weitere Modelle über Geräteprofile |
| `android/` | Tablet-App in Kotlin/Jetpack Compose (`docs/android.md`) | Android-Tablet ab Android 8 |
| `shared/` | `instruments.json`: der eine Stimmen-Katalog (30 Stimmen, 10 Register) | wird in alle Teile eingebaut |

Eine Version für alles (`VERSION`). Das Release baut Server-exe, PocketBook-App und Tablet-APK; die exe bringt PocketBook-App und APK mit, damit der Server beide verteilen kann (PocketBook per USB, Tablet als Update über das WLAN).

## Daten

- **SQLite** (`data/tutti.db`, Schema v7) ist die einzige Wahrheit:
  - Bücher mit Art (`marsch` = Marschbuch, `konzert` = Konzertmappe) und optionaler Besetzung
  - Märsche bzw. Stücke mit Position und Anzeigenummer
  - Seiten (Marsch/Stück, Stimme, Nummer, SHA-256)
  - eigene Stimmen der Kapelle (`Eigen_<n>`), Besetzungsvarianten
  - Musiker mit ihren Stimmen
  - Geräte mit Plattform (`pocketbook`/`android`), zugeordnetem Musiker und zuletzt gemeldeter App-Version
- **Seitenbilder** liegen als `data/pages/<page_id>.png`, Graustufen. Marschbuch 1680 × 1264 px (quer), Konzertmappe 1654 × 2339 px (A4 hoch). Seiten-IDs werden nie wiederverwendet. Namen von Büchern, Märschen oder Geräten erscheinen nie in Dateipfaden.
- **Markierungen** der Musiker sind persönlich und liegen nur auf dem Tablet; der Server kennt sie nicht.
- **Backups** (`backups/`) entstehen täglich als Zip aus Datenbank und Seitenbildern; die letzten sieben Tage bleiben. Optional geht jede Sicherung zusätzlich an einen zweiten Ort (USB-Stick, Netzlaufwerk), eingestellt im Web unter *Einstellungen* (`data/backup.json`). Zurückspielen mit `tutti-server.exe restore <zip>` (`docs/backup.md`).
- **Schema-Umstellungen** legen vorher einmalig `data/tutti.vor-v<N>.db` an.

## Datenfluss

```
Browser ──Session──▶ /api/books · marches · pages · editor · musicians · devices · lineups · backup · autostart ──▶ SQLite + data/pages
Gerät ──UDP──▶ Discovery (Anfrage an 5001/47801, Ankündigung an 5002) ──▶ Server-Adresse
Gerät ──Token, X-Tutti-Version──▶ /api/device/register · me · manifest/{stimme} · pages/{id} · app/android
Browser ──Session──▶ /api/pocketbook ──USB-Laufwerk──▶ applications/tutti.app + Startseiten-Konfiguration
```

1. Der Kapellmeister lädt PNG, JPG oder PDF hoch. Der Editor schneidet zu, dreht und optimiert im Format der Sammlung; beim Speichern entsteht eine Seite mit ID und Hash.
2. Ein neues Gerät findet den Server per UDP, meldet sich mit Seriennummer, Modell und Plattform an und bekommt ein Token. Im Web erscheint es unter *Musiker › Neue Geräte*.
3. Der Kapellmeister ordnet das Gerät einem Musiker zu und weist dem Musiker Stimmen zu; sie gelten für alle seine Geräte.
4. Das Gerät fragt `me` ab: Stimmen mit Anzeigenamen, Musiker, angebotene App-Version. Mit einer Stimme wird sie automatisch gewählt, sonst wählt der Musiker.
5. Beim Synchronisieren lädt das Gerät das Manifest seiner Stimme (PocketBook nur Marschbücher, Tablet auch Konzertmappen), vergleicht Seiten-IDs und Hashes mit dem lokalen Stand, lädt fehlende oder geänderte Seiten (`.part`, nach Prüfung umbenennen) und entfernt nicht mehr vorhandene. Das Manifest wird erst nach allen Downloads ersetzt; ein Abbruch lässt den alten Stand gültig.
6. Jede Geräteanfrage trägt `X-Tutti-Version`; das Web zeigt die App-Version je Gerät und weist auf veraltete hin. Das Tablet lädt ein Update vom Server (`/api/device/app/android`) und öffnet den Paket-Installer; das PocketBook zeigt einen Hinweis und wird per USB aktualisiert.

## Zugriffsgrenzen

| Bereich | Schutz |
|---|---|
| `/api/version`, `/api/licenses`, `/api/catalog`, `/api/auth/login`, `/api/device/register` | öffentlich |
| alle anderen `/api/*` außer `/api/device/*` | Web-Session (Login, gedrosselt) |
| `/api/device/*` | `Authorization: Bearer <token>` (nur der Hash ist gespeichert); Manifest und Seiten nur für Stimmen des zugeordneten Musikers |
| `/api/pocketbook*` | Web-Session; schreibt nur auf Laufwerke, die der Server selbst als PocketBook erkannt hat |
| `/api/autostart` | Web-Session; schreibt nur den eigenen Eintrag im Autostart-Ordner des angemeldeten Windows-Benutzers |

Kein TLS: Tutti läuft bewusst nur im lokalen Netz.

## Betrieb am PC

- Die exe öffnet ein kleines Fenster (Tk, `window.py`): Stand, Web-Adresse, Öffnen/Beenden, Passwort beim ersten Start, Autostart; geschlossen läuft sie als Symbol neben der Uhr (`pystray`). Befehle wie `restore` schreiben in die aufrufende Eingabeaufforderung; `--konsole` startet ohne Fenster.
- Daten liegen neben der exe (`data/`, `temp/`, `backups/`, `logs/`), optional `tutti.toml` (`server_name`).
- Autostart: im Web unter *Einstellungen* oder `tutti-server.exe autostart on|off`; legt `Tutti-Server.cmd` in den Autostart-Ordner des Benutzers (keine Administratorrechte nötig), Tutti startet nach der Windows-Anmeldung als Symbol neben der Uhr.
- Tägliches Backup läuft im Server; *Jetzt sichern* im Web.

## PocketBook-App

Logik ohne Geräteabhängigkeit (Konfiguration, Katalog, Manifest, Sync-Planung, Discovery-Protokoll, Ablauf, Navigation, Layout, Versionen) liegt in eigenen Dateien und wird mit `make test` auf dem Host getestet. Nur Views, Event-Loop, Bild-Cache, HTTP und Sockets hängen von `inkview`, libcurl und dem Betriebssystem ab. Bildschirmmaße und Tasten kommen aus einem Geräteprofil; das Layout skaliert mit der Auflösung.

## Tablet-App

`core/` enthält die Logik ohne Android-APIs (Protokoll, Manifest, Sync-Plan, Markierungen mit Radierer und Verschieben, Zoom, neue und ersetzte Seiten, Versionen) mit JVM-Tests. `data/` spricht mit dem Server und hält Noten und Markierungen im App-internen Speicher (nur Stimmen- und Seiten-IDs in Pfaden, kein Android-Backup). `ui/` ist Jetpack Compose nach dem Design System „Tutti“; Bildschirmfotos rendert `ScreenshotTest` (Robolectric) über den Workflow `android-screens.yml`.

# Architektur von Tutti v2

Tutti verteilt Notenblätter einer Blaskapelle auf PocketBook-E-Reader. Der Kapellmeister pflegt Bücher, Märsche und Notenseiten in einer Web-Oberfläche; jeder Musiker hat ein PocketBook, das die Seiten seines Instruments synchronisiert.

## Teile

| Ordner | Inhalt | Läuft auf |
|---|---|---|
| `server/` | Python-Paket `tutti_server`: REST-API, SQLite, Seitenbilder, Discovery, Backup | Windows-PC im Probelokal (als `.exe`) |
| `web/` | Svelte-SPA, von Vite gebaut und vom Server ausgeliefert | Browser |
| `app/` | PocketBook-App in C99 (`tutti.app`) | PocketBook Era (U700), weitere Modelle über Geräteprofile |
| `shared/` | `instruments.json`: der eine Instrument-Katalog (30 Instrumente, 10 Register) | wird in alle drei Teile eingebaut |

## Daten

- **SQLite** (`data/tutti.db`) ist die einzige Wahrheit: Bücher, Märsche (mit Position und Anzeigenummer), Seiten (Marsch, Instrument, Nummer, SHA-256), Geräte und ihre zugewiesenen Instrumente.
- **Seitenbilder** liegen als `data/pages/<page_id>.png`, immer 1680 × 1264 px. Namen von Büchern oder Märschen erscheinen nie in Dateipfaden.
- **Backups** (`backups/`) entstehen täglich als Zip aus Datenbank und Seitenbildern; die letzten sieben bleiben.

## Datenfluss

```
Browser ──Session──▶ /api/books, /api/marches, /api/pages, /api/editor, /api/devices ──▶ SQLite + data/pages
PocketBook ──UDP──▶ Discovery (5001/47801 Anfrage / 5002 Ankündigung) ──▶ Server-Adresse
PocketBook ──Token──▶ /api/device/register · me · manifest/{instrument} · pages/{id}
Browser ──Session──▶ /api/pocketbook ──USB-Laufwerk──▶ applications/tutti.app + Startseiten-Konfiguration
```

1. Der Kapellmeister lädt PNG, JPG oder PDF hoch. Der Editor schneidet zu, dreht und optimiert; beim Speichern entsteht eine Seite mit ID und Hash.
2. Ein neues PocketBook findet den Server per UDP, registriert sich mit Seriennummer und Modell und bekommt ein Token.
3. Im Web weist der Kapellmeister dem Gerät Instrumente zu.
4. Das Gerät fragt `me` ab, der Musiker wählt eines der zugewiesenen Instrumente.
5. Beim Sync lädt das Gerät das Manifest seines Instruments, vergleicht Seiten-IDs und Hashes mit dem lokalen Stand, lädt fehlende oder geänderte Seiten und entfernt nicht mehr vorhandene. Das Manifest wird erst nach allen Downloads gespeichert.

## Zugriffsgrenzen

| Bereich | Schutz |
|---|---|
| `/api/version`, `/api/catalog`, `/api/auth/login`, `/api/device/register` | öffentlich |
| alle anderen `/api/*` außer `/api/device/*` | Web-Session (Login, gedrosselt) |
| `/api/device/*` | `Authorization: Bearer <token>`; Manifest und Seiten nur für zugewiesene Instrumente |
| `/api/pocketbook*` | Web-Session; schreibt nur auf Laufwerke, die der Server selbst als PocketBook erkannt hat |

Kein TLS: Tutti läuft bewusst nur im lokalen Netz.

## PocketBook-App

Logik ohne Geräteabhängigkeit (Konfiguration, Katalog, Manifest, Sync-Planung, Discovery-Protokoll, Ablauf, Navigation, Layout) liegt in eigenen Dateien und wird mit `make test` auf dem Host getestet. Nur Views, Event-Loop, Bild-Cache, HTTP und Sockets hängen von `inkview`, libcurl und dem Betriebssystem ab. Bildschirmmaße und Tasten kommen aus einem Geräteprofil; das Layout skaliert mit der Auflösung.

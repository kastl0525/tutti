# Tutti API v2

Admin-Routen brauchen eine Web-Session (`POST /api/auth/login`), Geräte-Routen `Authorization: Bearer <token>`. Öffentlich sind nur `/api/version`, `/api/catalog`, `/api/auth/login` und `/api/device/register`.

Fehler immer als `{"error": {"code": str, "message": str}}`:

| Status | `code` | Bedeutung |
|---|---|---|
| 400 | `invalid`, `bad_request`, `unknown_instrument` | Eingabe ungültig |
| 401 | `unauthorized` (Web), `invalid_credentials` (Login), `device_unknown` (Gerät) | nicht angemeldet / Token ungültig oder Gerät gelöscht → neu registrieren |
| 403 | `instrument_not_assigned` | Instrument dem Gerät nicht (mehr) zugewiesen |
| 404 | `not_found`, `unknown_instrument` | gibt es nicht |
| 409 | `conflict` | Name doppelt (ohne Groß/Klein) oder Reihenfolge passt nicht zum aktuellen Stand |
| 429 | `too_many_attempts` | 5 Fehlversuche in 5 min je IP; Header `Retry-After` |
| 503 | `not_configured` | kein Passwort gesetzt → `tutti-server set-password` |

## Allgemein und Login

```
GET    /api/version                         → {version, api: 2}
GET    /api/catalog                         → {instruments: [...], groups: [...]}
POST   /api/auth/login {username,password}  → 204 | 401 | 429 | 503
POST   /api/auth/logout                     → 204
GET    /api/auth/me                         → {username}
```

## Bibliothek

```
GET    /api/books                           → [Book]                Book  = {id, name, march_count}
POST   /api/books {name}                    → 201 Book
GET    /api/books/{id}                      → Book
PATCH  /api/books/{id} {name}               → Book
DELETE /api/books/{id}                      → 204  (löscht Märsche und Seitenbilder)
GET    /api/books/{id}/marches              → [March]               March = {id, book_id, name, label, position, part_count, page_count}
POST   /api/books/{id}/marches {name}       → 201 March  (hinten angefügt)
PUT    /api/books/{id}/marches/order {march_ids}  → [March] neu sortiert; nicht exakt alle IDs des Buchs → 409
GET    /api/marches/{id}                    → March
PATCH  /api/marches/{id} {name?, label?}    → March  (label höchstens 16 Zeichen)
DELETE /api/marches/{id}                    → 204
GET    /api/marches/{id}/parts              → [{instrument, page_count}]  (Katalog-Reihenfolge)
GET    /api/marches/{id}/parts/{instrument} → [{id, number, hash, image_url}]
DELETE /api/marches/{id}/parts/{instrument} → 204
GET    /api/pages/{id}/image                → PNG, ETag = hash, Cache-Control: no-cache (304 bei If-None-Match)
DELETE /api/pages/{id}                      → 204  (Nummern der Stimme danach lückenlos 1..n)
```

Namen werden getrimmt, Mehrfach-Leerzeichen zusammengefasst, höchstens 120 Zeichen; beliebige Unicode-Zeichen inkl. `/`, `'`, `..` sind erlaubt (sie landen nie in Dateipfaden).

## Bildeditor

```
POST   /api/editor/sessions (multipart, Feld "file": PNG/JPG/TIFF/PDF)   → 201 {session_id, pages:[{index}]}
POST   /api/editor/sessions/from-page/{page_id}   → 201 {session_id, pages:[{index:0}], source:{march_id, instrument, number}}
GET    /api/editor/sessions/{sid}                 → {session_id, pages:[{index}], source | null}
GET    /api/editor/sessions/{sid}/pages/{i}/original   → PNG
GET    /api/editor/sessions/{sid}/pages/{i}/preview    → PNG der letzten Vorschau | 404
POST   /api/editor/sessions/{sid}/pages/{i}/preview {ops}  → PNG (1680×1264, direkt im Body)
POST   /api/editor/sessions/{sid}/pages/{i}/save {ops, march_id, instrument, number?}  → 201 {page_id, number, hash}
DELETE /api/editor/sessions/{sid}                 → 204
```

- `ops`: `rotate` 0/90/180/270 (im Uhrzeigersinn), `crop` `[links, oben, rechts, unten]` als Anteile 0..1 **des gedrehten** Bildes, `brightness`/`contrast` 0.2..3.0, `sharpen` bool, `bw` bool, `bw_threshold` 0..255. Unbekannte Schlüssel → 400. Gerendert wird immer vom Original.
- `save` ohne `number` hängt die Seite an; mit `number` wird die vorhandene Seite ersetzt (gibt es sie nicht, wird angehängt).
- Sitzungen älter als 24 h werden beim nächsten Upload entfernt. PDFs: 200 dpi, höchstens 200 Seiten.

## Geräteverwaltung (Web)

```
GET    /api/devices                         → [Device]   Device = {id, serial, model, name|null, instruments:[…], last_seen|null, created_at}
PATCH  /api/devices/{id} {name}             → Device   ("" oder null löscht den Namen)
PUT    /api/devices/{id}/instruments {instruments}  → Device   (unbekannte IDs → 400)
DELETE /api/devices/{id}                    → 204   (Gerät muss sich danach neu registrieren)
```

Zeitstempel sind UTC im Format `YYYY-MM-DD HH:MM:SS`.

PocketBook per USB installieren: `GET /api/pocketbook`, `POST /api/pocketbook/install` – siehe [pocketbook-install.md](pocketbook-install.md).

## Gerät (PocketBook)

```
POST   /api/device/register {serial, model}  → {device_id, token}
GET    /api/device/me                        → {name|null, instruments}
GET    /api/device/manifest/{instrument}     → {generated_at, books:[{id, name, marches:[{id, name, label, pages:[{id, hash}]}]}]}
GET    /api/device/pages/{id}                → PNG (Bytes exakt wie gespeichert, SHA-256 = hash; ETag = hash)
```

- `register`: Seriennummer 1–64 sichtbare ASCII-Zeichen, Modell höchstens 40 Zeichen. Bekannte Seriennummer bekommt ein neues Token, das alte wird ungültig, und die Instrument-Zuweisungen werden gelöscht (die Seriennummer ist kein Geheimnis) – der Admin weist im Web neu zu. Token = `secrets.token_urlsafe(32)` (43 Zeichen); gespeichert wird nur der SHA-256-Hash.
- Manifest: Bücher alphabetisch, Märsche nach Position, Seiten nach Nummer; nur Märsche mit mindestens einer Seite des Instruments; jede Seiten-ID kommt genau einmal vor.
- Beispiel: `server/tests/fixtures/manifest_horn1.json` (wird von den Server-Tests aktuell gehalten, die App testet ihren Parser dagegen).

# Tutti API v2

Admin-Routen brauchen eine Web-Session (`POST /api/auth/login`), Geräte-Routen `Authorization: Bearer <token>`. Öffentlich sind nur `/api/version`, `/api/licenses`, `/api/catalog`, `/api/auth/login` und `/api/device/register`.

Fehler immer als `{"error": {"code": str, "message": str}}`:

| Status | `code` | Bedeutung |
|---|---|---|
| 400 | `invalid`, `bad_request`, `unknown_instrument` | Eingabe ungültig |
| 401 | `unauthorized` (Web), `invalid_credentials` (Login), `device_unknown` (Gerät) | nicht angemeldet / Token ungültig oder Gerät gelöscht → neu registrieren |
| 403 | `instrument_not_assigned`, `not_in_lineup`, `wrong_platform` | Stimme dem Gerät nicht (mehr) zugewiesen; Seite außerhalb der Besetzung; Konzertmappe an ein PocketBook |
| 404 | `not_found`, `unknown_instrument` | gibt es nicht |
| 409 | `conflict`, `not_in_lineup`, `unsupported` | Name doppelt (ohne Groß/Klein), Reihenfolge passt nicht zum aktuellen Stand oder noch in Verwendung; Stimme nicht in der Besetzung; Autostart nur in der Windows-exe |
| 413 | `request_entity_too_large` | Datei größer als 200 MB |
| 429 | `too_many_attempts` | 5 Fehlversuche in 5 min je IP; Header `Retry-After` |
| 500 | `internal_server_error`, `backup_failed` | Fehler im Server; Backup nicht möglich (Grund in `message`) |
| 503 | `not_configured` | kein Passwort gesetzt oder `auth.json` beschädigt → im Tutti-Fenster am Server-PC festlegen (oder `tutti-server set-password`) |

## Allgemein und Login

```
GET    /api/version                         → {version, api: 2}
GET    /api/licenses                        → text/plain, Lizenzen aller mitgelieferten Bestandteile
GET    /api/catalog                         → {instruments: [...], groups: [...]}
POST   /api/auth/login {username,password}  → 204 | 401 | 429 | 503
POST   /api/auth/logout                     → 204
GET    /api/auth/me                         → {username}
```

## Bibliothek

```
GET    /api/books                           → [Book]                Book  = {id, name, march_count, lineup_id|null, lineup_name|null, kind}
POST   /api/books {name, lineup_id?, kind?} → 201 Book   (kind "marsch" Standard | "konzert" = Konzertmappe; 404 unbekannte Besetzung)
GET    /api/books/{id}                      → Book + {instruments}  (wirksame Besetzung; ohne Variante alle Stimmen)
PATCH  /api/books/{id} {name?, lineup_id?}  → Book   (lineup_id null = alle Stimmen)
DELETE /api/books/{id}                      → 204  (löscht Märsche und Seitenbilder)
GET    /api/books/{id}/marches              → [March]               March = {id, book_id, name, label, position, part_count, page_count, hidden_part_count}
POST   /api/books/{id}/marches {name}       → 201 March  (hinten angefügt)
PUT    /api/books/{id}/marches/order {march_ids}  → [March] neu sortiert; nicht exakt alle IDs des Buchs → 409
GET    /api/marches/{id}                    → March
PATCH  /api/marches/{id} {name?, label?}    → March  (label höchstens 16 Zeichen)
DELETE /api/marches/{id}                    → 204
GET    /api/marches/{id}/parts              → [{instrument, page_count}]  (Katalog-Reihenfolge, nur Stimmen der Besetzung)
GET    /api/marches/{id}/parts/{instrument} → [{id, number, hash, image_url}]
DELETE /api/marches/{id}/parts/{instrument} → 204
GET    /api/pages/{id}/image                → PNG, ETag = hash, Cache-Control: no-cache (304 bei If-None-Match)
DELETE /api/pages/{id}                      → 204  (Nummern der Stimme danach lückenlos 1..n)
```

Namen werden getrimmt, Mehrfach-Leerzeichen zusammengefasst, höchstens 120 Zeichen; beliebige Unicode-Zeichen inkl. `/`, `'`, `..` sind erlaubt (sie landen nie in Dateipfaden).

## Besetzungen und eigene Stimmen

```
GET    /api/catalog                         → {groups, instruments}  fester Katalog + eigene Stimmen ({…, custom:true}); Gruppe „sonstige“
GET    /api/instruments                     → [{id, name, group}]   eigene Stimmen, id = "Eigen_<n>" (vom Server, nie wiederverwendet)
POST   /api/instruments {name, group}       → 201                   group ∈ holz|blech|schlagwerk|sonstige; Name ≤ 40, eindeutig (409)
PATCH  /api/instruments/{id} {name?, group?} → …                    Katalog-Stimmen: 404
DELETE /api/instruments/{id}                → 204; 409, solange die Stimme Notenseiten hat (entfernt sie aus Besetzungen und Geräten)
GET    /api/lineups                         → [{id, name, instruments, book_count}]
POST   /api/lineups {name, instruments}     → 201  (mind. eine bekannte Stimme; Name ≤ 60, eindeutig)
PUT    /api/lineups/{id} {name?, instruments?} → Lineup  (wirkt auf alle Bücher der Variante)
DELETE /api/lineups/{id}                    → 204; 409, solange Bücher sie verwenden
```

Die Besetzung eines Buchs bestimmt: welche Stimmen das Raster zeigt und zählt, welche Stimmen sich hochladen lassen (sonst `409 not_in_lineup`) und welche Noten ein Gerät bekommt. Noten von Stimmen außerhalb der Besetzung bleiben gespeichert, werden aber ausgeblendet (`hidden_part_count`) und kommen zurück, sobald die Stimme wieder zur Besetzung gehört.

## Bildeditor

```
POST   /api/editor/sessions (multipart, Feld "file": PNG/JPG/TIFF/PDF)   → 201 {session_id, pages:[{index}]}
POST   /api/editor/sessions/from-page/{page_id}   → 201 {session_id, pages:[{index:0}], source:{march_id, instrument, number}}
GET    /api/editor/sessions/{sid}                 → {session_id, pages:[{index}], source | null}
GET    /api/editor/sessions/{sid}/pages/{i}/original   → PNG
GET    /api/editor/sessions/{sid}/pages/{i}/preview    → PNG der letzten Vorschau | 404
POST   /api/editor/sessions/{sid}/pages/{i}/preview {ops, format?}  → PNG direkt im Body (format "marsch": 1680×1264, "konzert": 1654×2339)
POST   /api/editor/sessions/{sid}/pages/{i}/save {ops, march_id, instrument, number?}  → 201 {page_id, number, hash}
DELETE /api/editor/sessions/{sid}                 → 204
```

- `ops`: `rotate` 0/90/180/270 (im Uhrzeigersinn), `crop` `[links, oben, rechts, unten]` als Anteile 0..1 **des gedrehten** Bildes, `brightness`/`contrast` 0.2..3.0, `sharpen` bool, `bw` bool, `bw_threshold` 0..255. Unbekannte Schlüssel → 400. Gerendert wird immer vom Original.
- `save` rendert im Format der Mappe des Ziel-Marsches (Marschbuch quer 1680×1264, Konzertmappe A4 hoch 1654×2339, beides Graustufen).
- `save` ohne `number` hängt die Seite an; mit `number` wird die vorhandene Seite ersetzt (gibt es sie nicht, wird angehängt).
- Sitzungen älter als 24 h werden beim nächsten Upload entfernt. PDFs: 200 dpi, höchstens 200 Seiten.

## Musiker und Geräte (Web)

Stimmen hängen am Musiker und gelten für alle seine Geräte (PocketBook und Tablet). Ein Gerät ohne Musiker hat keine Stimmen („Neue Geräte“).

```
GET    /api/musicians                       → [Musician]  Musician = {id, name, instruments:[…], devices:[Device]}
POST   /api/musicians {name}                → 201 Musician  (Name eindeutig, sonst 409)
PATCH  /api/musicians/{id} {name}           → Musician
PUT    /api/musicians/{id}/instruments {instruments}  → Musician   (unbekannte IDs → 400)
DELETE /api/musicians/{id}                  → 204   (seine Geräte werden wieder „neu“)
GET    /api/devices                         → [Device]   Device = {id, serial, model, name|null, instruments:[…], last_seen|null, created_at,
                                                                   musician_id|null, musician_name|null, platform: "pocketbook"|"android", app_version|null}
PATCH  /api/devices/{id} {name?, musician_id?}  → Device   (name "" oder null löscht den Namen; musician_id null löst die Zuordnung)
DELETE /api/devices/{id}                    → 204   (Gerät muss sich danach neu anmelden)
```

Zeitstempel sind UTC im Format `YYYY-MM-DD HH:MM:SS`.

PocketBook per USB installieren: `GET /api/pocketbook`, `POST /api/pocketbook/install` – siehe [pocketbook-install.md](pocketbook-install.md).

## Gerät (PocketBook und Tablet)

```
POST   /api/device/register {serial, model, platform?}  → {device_id, token}   (platform "pocketbook" Standard | "android")
GET    /api/device/me                        → {name|null, musician|null, platform, instruments, labels:{id: Anzeigename}}
GET    /api/device/manifest/{instrument}     → {generated_at, books:[{id, name, kind, marches:[{id, name, label, pages:[{id, hash}]}]}]}
GET    /api/device/pages/{id}                → PNG (Bytes exakt wie gespeichert, SHA-256 = hash; ETag = hash)
GET    /api/device/app/android               → Tablet-APK, die der Server mitbringt (404 ohne)
```

- `register`: Seriennummer 1–64 sichtbare ASCII-Zeichen, Modell höchstens 40 Zeichen. Bekannte Seriennummer bekommt ein neues Token, das alte wird ungültig, und das Gerät verliert seinen Musiker (die Seriennummer ist kein Geheimnis) – der Admin ordnet es im Web neu zu. Token = `secrets.token_urlsafe(32)` (43 Zeichen); gespeichert wird nur der SHA-256-Hash.
- Manifest: Bücher alphabetisch, Märsche nach Position, Seiten nach Nummer; nur Märsche mit mindestens einer Seite des Instruments und nur Bücher, zu deren Besetzung das Instrument gehört; jede Seiten-ID kommt genau einmal vor. Seiten außerhalb der Besetzung: `403 not_in_lineup`. Ein PocketBook bekommt nur Marschbücher (`kind` "marsch"), ein Tablet auch Konzertmappen; Seiten einer Konzertmappe an ein PocketBook: `403 wrong_platform`.
- `labels`: Anzeigenamen der zugewiesenen Stimmen; die App braucht sie für eigene Stimmen (`Eigen_<n>`), die nicht in ihrem eingebauten Katalog stehen.
- Jede Geräteanfrage darf `X-Tutti-Version: x.y.z` senden; der Server speichert sie am Gerät (`app_version` in `/api/devices`). Anderes Format wird ignoriert.
- `me` enthält `server_version` und `update`: Tablet `{version, url: "/api/device/app/android"}`, wenn die exe die APK mitbringt, sonst `null`; PocketBook `{version, url: null}` (Aktualisieren per USB).
- Markierungen (Tablet) sind persönlich und bleiben auf dem Gerät; der Server kennt sie nicht (bis 2.5.0 gab es `/api/device/annotations`, Schema v6 hat die dort gesicherten gelöscht).
- Beispiel: `server/tests/fixtures/manifest_horn1.json` (wird von den Server-Tests aktuell gehalten, die App testet ihren Parser dagegen).


## Einstellungen (Web-Session)

```
GET    /api/backup                → {last, last_size, count, keep, dir, copy_dir, copy: {at, ok, error}|null, failed: {at, error}|null}
PUT    /api/backup {copy_dir|null} → Status; 400 invalid (nicht absolut, gibt es nicht, nicht beschreibbar, = Backup-Ordner)
POST   /api/backup/run            → Status nach sofortigem Backup (mit Kopie an den zweiten Ort)
GET    /api/autostart             → {supported, enabled}
PUT    /api/autostart {enabled}   → {supported, enabled}; 409 unsupported (nicht die Windows-exe)
```

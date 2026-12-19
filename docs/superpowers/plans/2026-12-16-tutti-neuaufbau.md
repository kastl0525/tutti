# Tutti v2 Neuaufbau – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tutti (Windows-Server, Web-Oberfläche, PocketBook-App) als sauber strukturiertes Monorepo mit Tests neu bauen; GitHub Actions baut bei jedem Versions-Tag ein Release mit Windows-Server-`.exe` und PocketBook-App.

**Architecture:** Drei Teile in einem Repo. `server/` ist ein Python-Paket mit App-Factory, REST-API auf IDs, SQLite als einzige Wahrheit und Seitenbildern, die nach Seiten-ID abgelegt sind; ausgeliefert als `.exe`. `web/` ist eine Svelte-SPA, die Vite baut und der Server ausliefert. `app/` ist die PocketBook-App in C99, zerlegt in Module: alles ohne `inkview.h`, Sockets und libcurl (Config, Manifest, Sync-Planung, Discovery-Protokoll, Navigation, Layout) wird auf dem Host getestet; Geräteabhängiges sitzt hinter einem Geräteprofil, damit weitere PocketBooks nur ein Profil brauchen. Das Gerät registriert sich einmal, bekommt ein Token und lädt pro Sync ein Manifest seines Instruments.

**Tech Stack:** Python 3.12, Flask ≥ 3.1, cheroot, Pillow, pypdfium2, PyInstaller, pytest, ruff · Node 22, Vite, Svelte 5, TypeScript, Vitest, @testing-library/svelte, axe-core, sortablejs · C99, PocketBook SDK_481 (`arm-obreey-linux-gnueabi-gcc` 4.8.1), libcurl, cJSON (vendored), Unity (vendored) · GitHub Actions, Docker, GHCR

**Spec:** Abschnitt „Entscheidungen" unten (Chat vom 16.12.2026); `CLAUDE.md` im Repo-Root beschreibt den Funktionsumfang von v1 (Commit `fd13e18`), der erhalten bleibt.

## Entscheidungen

- Monorepo, eine Versionsnummer (SemVer) in `VERSION`, erste neue Version `2.0.0`. Arbeit auf Branch `rebuild/v2`, v1-Dateien werden am Ende entfernt (Historie bleibt in Git).
- Das System ist noch nicht im Einsatz: **keine Kompatibilität** zu v1-Schnittstellen, v1-Datenbank, v1-Gerätedateien oder v1-Discovery nötig. Wer Testdaten aus v1 behalten will, lädt sie neu hoch.
- Weitere PocketBooks: Architektur geräteunabhängig, gebaut und getestet wird vorerst nur die Era (U700).
- Server-Auslieferung als Windows-`.exe` im GitHub-Release.
- KI-Erkennung bleibt entfernt.
- Automatische Server-Erkennung per UDP bleibt, mit neuem versioniertem Protokoll.
- Web-Oberfläche: Svelte + Vite mit Build-Schritt; Bordeaux/Notenpapier-Theme bleibt.
- Funktionsumfang wie v1: Bücher, Märsche, Reihenfolge, Anzeigenummern, Bildeditor (Zuschneiden, Drehen, Helligkeit, Kontrast, Schärfen, S/W, PDF), Geräte mit Instrument-Zuweisung und Erstregistrierung, Session-Login, tägliches Backup, Hash-basierter Sync, Märsche weiterblättern, Bild-Cache, Ziffernblock-Direktwahl, Helligkeit, Dark Mode, WCAG AA.
- Neu: Gerät im Web löschen; Login gegen Durchprobieren gedrosselt; Geräte authentifizieren sich mit Token statt Seriennummer.

## Global Constraints

- HTTP-Port **5000**; Discovery: Anfrage an UDP **5001**, Server-Ankündigung an UDP **5002**.
- Kanonische Seitengröße **1680 × 1264 px**, PNG.
- Seiten-Hash: SHA-256, hex, Kleinbuchstaben, über die gespeicherten Dateibytes.
- Instrument-Katalog: genau 30 Instrumente in 10 Registern wie in `CLAUDE.md` (Klarinette Es/1/2/3, Floete 1/2/Pikolo, Fagott 1, Fluegelhorn 1/2/3, Trompete 1/2/3, Horn 1/2/3/4, Posaune 1/2/3, Bass 1/2, Tenorhorn 1/2/3/Bariton, Schlagwerk Grosse_Trommel/Kleine_Trommel/Becken); IDs `<Register>_<Stimme>`; einzige Quelle `shared/instruments.json`.
- Dateien auf dem Server liegen nur unter `<data_dir>/pages/<page_id>.png`; Nutzertexte (Buch-, Marsch-, Gerätenamen) erscheinen nie in Dateipfaden – weder auf dem Server noch auf dem Gerät.
- Gerätedaten liegen unter `/mnt/ext1/tutti/`; die App heißt `tutti.app`.
- App-Toolchain `arm-obreey-linux-gnueabi-gcc` 4.8.1 aus SDK_481, `-std=c99`; jede vendored Bibliothek muss damit kompilieren.
- Python 3.12 im CI, Node 22 LTS; keine Laufzeitskripte oder Schriften von CDNs.
- Kein TLS, nur lokales Netz.
- Oberfläche deutsch, WCAG 2.1 AA, Textkontrast mindestens 4.5:1.
- Keine base64-eingebetteten Bilder in Assets.
- Conventional Commits; nach jeder abgeschlossenen Aufgabe committen **und** pushen.

## Review Focus

- Namen mit Umlauten, Leerzeichen, Apostroph, Schrägstrich oder `..` („Gruß aus Seeham", „Kaiser's Marsch", „a/b") lassen sich anlegen, umbenennen, anzeigen und synchronisieren und erscheinen auf dem Gerät korrekt. → Tests in Task 5, Task 9 und Task 18.
- WLAN bricht mitten im Sync ab: die halbe Seite gilt nicht als vorhanden, der nächste Sync lädt sie neu, das alte Manifest bleibt bis zum Erfolg gültig. → Test in Task 19.
- Hotspot blockiert Broadcast oder der Windows-PC hat viele Interfaces (WLAN, Ethernet, WSL, WARP): Antwort und Ankündigung kommen trotzdem an, sonst fällt der Client auf die gespeicherte Adresse zurück. → Tests in Task 10 und Task 20.
- Admin entzieht das gewählte Instrument oder löscht das Gerät: das Gerät zeigt die Auswahl bzw. verlangt neue Registrierung, statt zu hängen oder alte Noten zu löschen, ohne dass es das erklärt. → Tests in Task 7 und Task 21.
- Zwei Browser-Tabs sortieren oder bearbeiten gleichzeitig: die zuletzt gespeicherte Reihenfolge gewinnt vollständig, keine Märsche gehen verloren. → Test in Task 6.

---

## Zielstruktur

```
tutti/
├── VERSION · README.md · README.de.md · LICENSE · CLAUDE.md · CHANGELOG.md
├── .github/workflows/ci.yml · release.yml
├── shared/instruments.json
├── server/
│   ├── pyproject.toml · tutti-server.spec
│   ├── tutti_server/
│   │   ├── __main__.py          # serve (Standard), set-password, selftest
│   │   ├── app.py · config.py · catalog.py
│   │   ├── db.py                # Schema, Verbindung, Repositories
│   │   ├── store.py             # Seitenbilder nach ID, SHA-256
│   │   ├── auth.py              # Web-Login, Drosselung, Geräte-Token
│   │   ├── images.py · editor.py · discovery.py · backup.py
│   │   └── api/ auth.py · library.py · pages.py · editor.py · devices.py · device.py · web.py
│   └── tests/
├── web/ (package.json, vite.config.ts, src/…)
├── app/
│   ├── Makefile · include/ · src/ · src/views/ · tests/ · vendor/cjson · vendor/unity
├── tools/ gen_catalog_c.py · pocketbook-toolchain/Dockerfile
└── docs/ architecture.md · api.md · discovery.md · device-test.md · release.md
```

## API (Server)

Admin-Routen brauchen eine Web-Session, Geräte-Routen `Authorization: Bearer <token>`, öffentlich sind nur `/api/version`, `/api/catalog`, `/api/auth/login` und `/api/device/register`. Fehler immer als `{"error": {"code": str, "message": str}}` mit passendem HTTP-Status.

```
GET    /api/version                         → {version, api: 2}
GET    /api/catalog                         → {instruments: [...], groups: [...]}
POST   /api/auth/login {username,password}  → 204 | 401 | 429
POST   /api/auth/logout · GET /api/auth/me
GET    /api/books                           → [{id,name,march_count}]
POST   /api/books {name} · PATCH /api/books/{id} {name} · DELETE /api/books/{id}
GET    /api/books/{id}/marches              → [{id,name,label,position,part_count,page_count}]
POST   /api/books/{id}/marches {name}
PUT    /api/books/{id}/marches/order {march_ids}   # vollständige Liste, sonst 409
PATCH  /api/marches/{id} {name?,label?} · DELETE /api/marches/{id}
GET    /api/marches/{id}/parts              → [{instrument,page_count}]
GET    /api/marches/{id}/parts/{instrument} → [{id,number,hash,image_url}]
DELETE /api/marches/{id}/parts/{instrument}
GET    /api/pages/{id}/image · DELETE /api/pages/{id}
POST   /api/editor/sessions (multipart file)     → {session_id, pages:[{index}]}
POST   /api/editor/sessions/from-page/{page_id}   → {session_id, pages, source:{march_id,instrument,number}}
GET    /api/editor/sessions/{sid}/pages/{i}/{original|preview}
POST   /api/editor/sessions/{sid}/pages/{i}/preview {ops}
POST   /api/editor/sessions/{sid}/pages/{i}/save {ops, march_id, instrument, number?}  → {page_id}
DELETE /api/editor/sessions/{sid}
GET    /api/devices · PATCH /api/devices/{id} {name} · DELETE /api/devices/{id}
PUT    /api/devices/{id}/instruments {instruments}
POST   /api/device/register {serial, model}  → {device_id, token}
GET    /api/device/me                        → {name, instruments}
GET    /api/device/manifest/{instrument}     → {generated_at, books:[{id,name,marches:[{id,name,label,pages:[{id,hash}]}]}]} | 403
GET    /api/device/pages/{id}                → PNG | 403
```

---

## Phase 0 – Fundament

### Task 1: Branch, Gerüst, CI, Katalog

**Files:**
- Create: `VERSION` (`2.0.0-dev`), `.editorconfig`, `CHANGELOG.md`, `shared/instruments.json`, `.github/workflows/ci.yml`, `docs/architecture.md`, `docs/api.md` (Abschnitt „API" aus diesem Plan)
- Modify: `.gitignore` (zusätzlich `node_modules/`, `web/dist/`, `app/build/`, `server/dist/`, `data/`)

**Interfaces:**
- Produces: `instruments.json` als Liste `{"id","register","stimme","short","group","color"}` in Katalog-Reihenfolge plus `groups` `[{"id":"holz","label":"Holzbläser"},{"id":"blech","label":"Blechbläser"},{"id":"schlagwerk","label":"Schlagwerk"}]`; Farben aus den v1-Variablen `--i-floete #4a7a8c`, `--i-klar #6a73a8`, `--i-trp #b07a3e`, `--i-horn #5f8a7a`, `--i-pos #9a5a6a`, `--i-bass #5a6470`, `--i-perc #7a6a8c` (Fagott wie Klarinette, Flügelhorn und Tenorhorn wie Trompete bzw. Horn – Zuordnung wie in v1 `instrColor`); `ci.yml` mit Jobs `catalog`, `server`, `web`, `app-host`, `app-cross`

- [ ] **Step 1:** Auf `rebuild/v2` die Dateien anlegen; `docs/architecture.md` beschreibt Datenfluss (Web → API → SQLite/Seitenbilder; Gerät → Discovery → Registrierung → Manifest → Seiten) und die Auth-Grenzen.
- [ ] **Step 2:** CI-Job `catalog`: kleines Python-Skript prüft `instruments.json` (30 Einträge, IDs eindeutig, jede `group` existiert, jedes `color` ist `#rrggbb`).
- [ ] **Step 3:** Push; Actions-Lauf grün.
- [ ] **Step 4:** Commit `chore: v2 scaffold, CI and shared instrument catalog`

---

## Phase 1 – Server

### Task 2: Paket, Einstellungen, CLI

**Files:**
- Create: `server/pyproject.toml`, `server/tutti_server/{__init__,__main__,app,config,catalog}.py`, `server/tests/{conftest,test_app}.py`
- Modify: `ci.yml` Job `server` (`pip install -e "server[dev]"`, `ruff check server`, `pytest server`)

**Interfaces:**
- Produces: `Settings(home: Path, data_dir: Path, db_path: Path, temp_dir: Path, backup_dir: Path, backup_keep: int = 7, http_port: int = 5000, discovery_port: int = 5001, announce_port: int = 5002, server_name: str = "Tutti")` (frozen); `load_settings(home: Path | None = None) -> Settings` (Standard: Ordner der `.exe`, sonst Arbeitsverzeichnis; `TUTTI_HOME` überschreibt; Unterordner `data/`, `data/tutti.db`, `temp/`, `backups/`; optional `tutti.toml` für `server_name`); `get_version() -> str`; `CATALOG` (geladen aus `shared/instruments.json`, im Paket mitgeliefert) mit `instrument_ids() -> list[str]`; `create_app(settings, *, background: bool = False) -> Flask`; Fixtures `settings`, `app`, `client`, `admin` (eingeloggter Client), `device` (registriertes Gerät mit Token)

- [ ] **Step 1: Failing tests**

```python
def test_version(client):
    assert client.get("/api/version").json == {"version": get_version(), "api": 2}
def test_catalog_endpoint(client):
    j = client.get("/api/catalog").json
    assert len(j["instruments"]) == 30 and j["instruments"][0]["id"] == "Klarinette_Es"
def test_layout(tmp_path):
    s = load_settings(tmp_path)
    assert s.db_path == tmp_path / "data" / "tutti.db" and s.temp_dir == tmp_path / "temp"
```

- [ ] **Step 2:** `pytest server -q` → FAIL.
- [ ] **Step 3:** Implementieren; `python -m tutti_server selftest` öffnet DB und Ordner und beendet mit 0.
- [ ] **Step 4:** → PASS, CI grün.
- [ ] **Step 5:** Commit `feat(server): package, settings, CLI and catalog endpoint`

### Task 3: Datenbankschema und Repositories

**Files:**
- Create: `server/tutti_server/db.py`, `server/tutti_server/schema.sql`, `server/tests/test_db.py`

**Interfaces:**
- Produces: Schema (`PRAGMA user_version = 1`, `foreign_keys = ON`, alle Löschungen `ON DELETE CASCADE`):
  `books(id INTEGER PK, name TEXT NOT NULL UNIQUE COLLATE NOCASE, created_at)`,
  `marches(id PK, book_id FK, name TEXT NOT NULL, label TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL, created_at, UNIQUE(book_id, name COLLATE NOCASE))`,
  `pages(id PK, march_id FK, instrument TEXT NOT NULL, number INTEGER NOT NULL, hash TEXT NOT NULL, updated_at, UNIQUE(march_id, instrument, number))`,
  `devices(id PK, serial TEXT NOT NULL UNIQUE, model TEXT, name TEXT, token_hash TEXT NOT NULL, created_at, last_seen)`,
  `device_instruments(device_id FK, instrument TEXT, PRIMARY KEY(device_id, instrument))`;
  `connect(path) -> sqlite3.Connection`; `init_db(conn)`; `transaction(conn)` (Context-Manager); Dataclasses `Book(id, name, march_count)`, `March(id, book_id, name, label, position, part_count, page_count)`, `Page(id, march_id, instrument, number, hash)`, `Device(id, serial, model, name, instruments: list[str], last_seen)`; `Books`, `Marches`, `Pages`, `Devices`-Repositories mit den Methoden, die die Routen in „API" brauchen; `Marches.create` hängt ans Ende (`position = max + 1`); `Marches.reorder(book_id, ids)` erwartet genau die Menge der Märsche des Buchs, sonst `ConflictError`; `Pages.next_number(march_id, instrument)`

- [ ] **Step 1: Failing tests**

```python
def test_new_march_goes_last(repos): assert [m.name for m in repos.marches.list(b)] == ["Arosa", "Gruss"]
def test_reorder_requires_complete_set(repos):
    with pytest.raises(ConflictError): repos.marches.reorder(b, [arosa.id])
def test_book_name_unique_case_insensitive(repos):
    with pytest.raises(ConflictError): repos.books.create("marschbuch")
def test_delete_book_cascades_to_pages(repos): ...
def test_names_are_stored_verbatim(repos):
    assert repos.books.create("Gruß aus Seeham / Kaiser's").name == "Gruß aus Seeham / Kaiser's"
```

- [ ] **Step 2–4:** FAIL → implementieren (alle Abfragen parametrisiert, Übersichten mit einem `JOIN`) → PASS.
- [ ] **Step 5:** Commit `feat(server): schema and repositories`

### Task 4: Seitenspeicher

**Files:**
- Create: `server/tutti_server/store.py`, `server/tests/test_store.py`

**Interfaces:**
- Produces: `class PageStore(root: Path)`: `path(page_id: int) -> Path` (`root/pages/<id>.png`; nur positive Ganzzahlen), `write(page_id, png: bytes) -> str` (atomar über `<id>.png.tmp` + `os.replace`, gibt SHA-256 zurück), `delete(page_id)`, `exists(page_id) -> bool`; `sha256_file(path) -> str`; `PageService(conn, store)`: `add(march_id, instrument, png, number: int | None) -> Page` (ohne `number` hinten anfügen; mit `number` ersetzen), `remove(page_id)` (danach Nummern des Teils lückenlos `1..n`), `remove_part(march_id, instrument)`; DB und Datei bleiben gemeinsam konsistent (erst Datei schreiben, dann DB in Transaktion; bei DB-Fehler Datei wieder löschen)

- [ ] **Step 1: Failing tests** – `path(0)`, `path(-1)` und Nicht-Ganzzahlen werfen `ValueError`; Abbruch zwischen Datei und DB hinterlässt keine verwaiste Datei; nach `remove` der zweiten von drei Seiten sind die Nummern `1, 2`; Hash in der DB entspricht `sha256_file`.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): id-based page store`

### Task 5: Web-Login und Drosselung

**Files:**
- Create: `server/tutti_server/auth.py`, `server/tutti_server/api/auth.py`, `server/tests/test_auth.py`

**Interfaces:**
- Produces: Zugangsdaten in `data/auth.json` (`username`, `password_hash`, `secret`); `set_password(settings, username, password)` (mindestens 8 Zeichen, neues Secret → alte Sessions ungültig); CLI `python -m tutti_server set-password` (fragt per `getpass`); `LoginThrottle(max_attempts=5, window_s=300)` pro Client-IP, bei Überschreitung `429` mit `Retry-After`; Hook `require_admin` (alle `/api/*` außer den öffentlichen und `/api/device/*` → 401 ohne Session); ohne `auth.json` antworten Admin-Routen `503` mit Hinweis auf `set-password`; Session 30 Tage

- [ ] **Step 1: Failing tests** – richtiges Passwort → 204 und `/api/books` 200; falsches → 401; sechster Fehlversuch in 5 min → 429; nach Passwortwechsel ist die alte Session 401; ohne `auth.json` → 503; `/api/version` und `/api/catalog` ohne Login 200; `/api/device/me` ohne Token 401 (nicht 503).
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): session login with throttling`

### Task 6: Bibliotheks- und Seiten-API

**Files:**
- Create: `server/tutti_server/api/{library,pages}.py`, `server/tests/test_api_library.py`, `server/tests/test_api_pages.py`

**Interfaces:**
- Consumes: Tasks 3–5
- Produces: alle Routen unter `/api/books`, `/api/marches`, `/api/pages` aus „API"; `GET /api/pages/{id}/image` mit `ETag` = Hash und `Cache-Control: no-cache` (Browser fragt nach, bekommt bei gleichem Hash `304`)

- [ ] **Step 1: Failing tests**

```python
def test_crud_with_unicode_names(admin):
    b = admin.post("/api/books", json={"name": "Gruß aus Seeham"}).json
    m = admin.post(f"/api/books/{b['id']}/marches", json={"name": "Kaiser's / Marsch"}).json
    assert admin.get(f"/api/books/{b['id']}/marches").json[0]["name"] == "Kaiser's / Marsch"
def test_reorder_conflict_on_incomplete_list(admin, book_with_3): assert put_order(admin, [ids[0]]).status_code == 409
def test_last_complete_reorder_wins(admin, book_with_3): ...   # Review Focus: zwei Tabs
def test_label_update(admin): ...
def test_image_etag_roundtrip(admin, page):
    r = admin.get(page.image_url); assert admin.get(page.image_url, headers={"If-None-Match": r.headers["ETag"]}).status_code == 304
def test_duplicate_book_is_409(admin): ...
```

- [ ] **Step 2–4:** FAIL → implementieren (Routen dünn: Eingabe prüfen, Repository/Service aufrufen, JSON) → PASS.
- [ ] **Step 5:** Commit `feat(server): library and pages API`

### Task 7: Geräte – Verwaltung, Registrierung, Manifest

**Files:**
- Create: `server/tutti_server/api/{devices,device}.py`, `server/tests/test_api_devices.py`, `server/tests/test_api_device.py`

**Interfaces:**
- Consumes: Tasks 3–6
- Produces: Admin-Routen `/api/devices…` (Instrumentliste wird gegen `CATALOG` geprüft, unbekannte → 400); Geräte-Routen `/api/device/…`: `register` legt das Gerät an oder erneuert bei bekannter Seriennummer das Token (altes ungültig), speichert nur `token_hash`; `me` aktualisiert `last_seen`; `manifest/{instrument}` → 403 `instrument_not_assigned`, wenn nicht zugewiesen, sonst Bücher alphabetisch, Märsche nach `position`, Seiten nach `number`, nur Märsche mit mindestens einer Seite dieses Instruments; `pages/{id}` → 403, wenn die Seite nicht zu einem zugewiesenen Instrument gehört; gelöschtes Gerät → 401 `device_unknown`

- [ ] **Step 1: Failing tests**

```python
def test_register_returns_token_once(client):
    a = register(client, "JZ4E0800667221W000U9"); b = register(client, "JZ4E0800667221W000U9")
    assert a["token"] != b["token"] and me(client, a["token"]).status_code == 401
def test_new_device_has_no_instruments(device_client): assert device_client.get("/api/device/me").json["instruments"] == []
def test_manifest_forbidden_until_assigned(device_client): assert manifest(device_client, "Horn_1").status_code == 403
def test_manifest_shape_and_order(device_client_with_horn1, library): ...
def test_page_of_other_instrument_forbidden(device_client_with_horn1, trumpet_page): ...
def test_deleted_device_gets_401(admin, device_client): ...
def test_assign_unknown_instrument_is_400(admin, device): ...
```

- [ ] **Step 2–4:** FAIL → implementieren (Token: `secrets.token_urlsafe(32)`, Vergleich über Hash mit `hmac.compare_digest`) → PASS.
- [ ] **Step 5:** Commit `feat(server): device registration, tokens and manifest`

### Task 8: Bildbearbeitung

**Files:**
- Create: `server/tutti_server/images.py`, `server/tests/test_images.py`

**Interfaces:**
- Produces: `CANONICAL_SIZE = (1680, 1264)`; `EditOps(rotate: int = 0, crop: tuple[float, float, float, float] | None = None, brightness: float = 1.0, contrast: float = 1.0, sharpen: bool = False, bw: bool = False, bw_threshold: int = 128)` mit `EditOps.from_json(d) -> EditOps` (Wertebereiche prüfen: `rotate ∈ {0,90,180,270}`, `crop` innerhalb 0..1 und `left < right`, `top < bottom`, `brightness`/`contrast` 0.2..3.0, Schwelle 0..255); `apply_ops(img, ops) -> Image` (Reihenfolge: Drehen, Zuschneiden, Helligkeit, Kontrast, Schärfen, S/W); `fit_canonical(img) -> Image` (Seitenverhältnis erhalten, weißer Rand, Graustufen); `to_png(img) -> bytes` (optimiert); `load_upload(filename, data) -> list[Image]` (PDF über pypdfium2 mit 200 dpi, sonst Pillow; maximal 200 Seiten, sonst `ValueError`)

- [ ] **Step 1: Failing tests** – Drehung um 90° vertauscht Breite und Höhe; Zuschnitt `(0,0,0.5,1)` halbiert die Breite; Ergebnis von `fit_canonical` ist immer 1680 × 1264; S/W-Ergebnis enthält nur 0 und 255; drei-seitiges PDF → drei Bilder; ungültige `EditOps` → `ValueError`.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): image operations and PDF import`

### Task 9: Editor-Sitzungen und -API

**Files:**
- Create: `server/tutti_server/editor.py`, `server/tutti_server/api/editor.py`, `server/tests/test_api_editor.py`

**Interfaces:**
- Consumes: Task 4 (`PageService`), Task 8
- Produces: `EditorSessions(temp_dir)`: `create(filename, data) -> (sid, n_pages)`, `from_page(page, store) -> sid`, `original_path(sid, i)`, `preview(sid, i, ops) -> Path`, `render(sid, i, ops) -> bytes` (immer vom Original, nie von einer Vorschau), `close(sid)`, `purge(older_than_h=24)`; Session-IDs sind UUID4 und werden vor jeder Dateioperation als solche geprüft; Routen `/api/editor/…` aus „API"; `save` legt über `PageService.add` an bzw. ersetzt mit `number`

- [ ] **Step 1: Failing tests**

```python
def test_preview_twice_gives_same_result(admin, session_1page): ...      # kein Doppel-Zuschnitt
def test_save_appends_page_and_returns_id(admin, session_1page, march): ...
def test_save_with_number_replaces_page_and_changes_hash(admin, ...): ...
def test_from_page_then_save_overwrites_source(admin, page): ...
def test_invalid_session_id_is_404(admin):
    assert admin.get("/api/editor/sessions/..%2F..%2Fdata/pages/0/original").status_code == 404
def test_upload_pdf_three_pages(admin, three_page_pdf): ...
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): editor sessions and API`

### Task 10: Discovery und Backup

**Files:**
- Create: `server/tutti_server/{discovery,backup}.py`, `server/tests/test_discovery.py`, `server/tests/test_backup.py`, `docs/discovery.md`

**Interfaces:**
- Produces: Protokoll (ASCII, ein Paket): Anfrage `TUTTI?2`; Antwort und Ankündigung `TUTTI!2 <http_port> <name>` (Name ohne Leer- und Steuerzeichen, höchstens 32 Byte); `parse_query(data: bytes) -> bool`; `build_reply(http_port, name) -> bytes`; `ipv4_interfaces() -> list[tuple[str, str]]` (Adresse, Broadcast; ohne Loopback); `QueryResponder(settings)` (bindet `0.0.0.0:5001`, antwortet per Unicast an den Absender); `Announcer(settings, interval_s=3)` (sendet auf **jedem** Interface einzeln an dessen Broadcast-Adresse, Port 5002); `run_backup(settings) -> Path` (Zip aus `tutti.db` per SQLite-Backup-API und `data/pages/`), `prune(dir, keep)`; `BackupScheduler(settings)` (beim Start und dann alle 24 h); alle mit `start()`/`stop()`, gestartet nur in `__main__`

- [ ] **Step 1: Failing tests**

```python
def test_responder_answers(free_udp_port, settings_with(port=free_udp_port)):
    assert udp_roundtrip(b"TUTTI?2", free_udp_port) == b"TUTTI!2 5000 Tutti"
@pytest.mark.parametrize("junk", [b"", b"TUTTI?1", b"TUTTI?2x", b"TUTTIFIND", b"A" * 512])
def test_query_rejects_garbage(junk): assert parse_query(junk) is False
def test_announcer_sends_once_per_interface(monkeypatch): ...   # drei gestubbte Interfaces → drei Sendungen
def test_backup_keeps_seven(tmp_path): ...
def test_backup_while_writing_is_consistent(tmp_path): ...
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): UDP discovery and daily backup`

### Task 11: SPA ausliefern und Windows-.exe

**Files:**
- Create: `server/tutti_server/api/web.py`, `server/tutti-server.spec`, `server/tests/test_web.py`, `docs/release.md` (Abschnitt Server)
- Modify: `ci.yml` (Job `server-exe` auf `windows-latest`)

**Interfaces:**
- Consumes: `web/dist/` (bis Task 12 fertig ist eine Platzhalter-`index.html`)
- Produces: `/` und alle Nicht-API-Pfade liefern `index.html`, Assets mit `Cache-Control: max-age=31536000, immutable`; `tutti-server.exe` (PyInstaller `--onefile`, mit `web/dist`, `schema.sql`, `instruments.json`), Konsolenfenster zeigt Version, Adressen und Hinweis bei fehlendem Passwort

- [ ] **Step 1: Failing tests** – `GET /` → 200 `text/html`; `GET /geraete` → `index.html`; `GET /api/gibtsnicht` → 404 JSON.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** CI-Job `server-exe`: Web bauen, PyInstaller, `tutti-server.exe selftest` muss 0 liefern. `docs/release.md`: Start per Doppelklick, einmalig `tutti-server.exe set-password`, Firewall-Freigaben 5000/TCP, 5001/UDP, 5002/UDP.
- [ ] **Step 6:** Commit `build(server): bundled SPA and Windows exe`

---

## Phase 2 – Web-Oberfläche

### Task 12: Projekt, API-Client, Katalog

**Files:**
- Create: `web/package.json`, `web/vite.config.ts` (Proxy `/api` → `http://localhost:5000`), `web/tsconfig.json`, `web/index.html`, `web/src/main.ts`, `web/src/lib/{api,catalog,format}.ts` mit Tests
- Modify: `ci.yml` Job `web` (`npm ci`, `npm run lint`, `npm run check`, `npm test`, `npm run build`)

**Interfaces:**
- Produces: `api.ts` mit je einer typisierten Funktion pro Admin-Route aus „API" (Typen `Book`, `March`, `Part`, `Page`, `Device`, `EditOps`); `ApiError(code, message, status)`; bei 401 Wechsel zu `#/login?next=…`; `catalog.ts` lädt `/api/catalog` einmal und bietet `instruments`, `groups`, `label(id)`, `color(id)`; `format.ts` mit `relativeTime(iso)` und `pageCount(n)` (Einzahl/Mehrzahl)

- [ ] **Step 1: Failing tests** – jede Funktion baut die URL nur aus IDs; 409 wird zu `ApiError` mit `code`; 401 löst die Weiterleitung aus; `groups` enthalten jede ID genau einmal.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): Svelte project, typed API client and catalog`

### Task 13: Shell, Login, Theme, Dialoge

**Files:**
- Create: `web/src/App.svelte`, `web/src/routes/Login.svelte`, `web/src/components/{Sidebar,Topbar,Toasts,ConfirmDialog,Breadcrumb,EmptyState}.svelte`, `web/src/lib/stores/{theme,toasts,dialog,session}.ts`, `web/src/styles/{tokens,base}.css`, selbst gehostete Schriften (Spectral, Public Sans, IBM Plex Mono) in `web/public/fonts/`, `web/public/logo.png`, Tests

**Interfaces:**
- Produces: Routen `#/login`, `#/buecher`, `#/buecher/:bookId`, `#/maersche/:marchId`, `#/hochladen`, `#/editor/:sid`, `#/geraete`; `confirm(title, text, confirmLabel = "Löschen"): Promise<boolean>`; `toast(msg, kind = "ok" | "error")`; `theme` (hell/dunkel, `localStorage` in try/catch); Seitentitel `"<Seite> — Tutti"`; Skip-Link; Tokens wie v1 (`--bg #ece9e2`, `--surface #f7f4ee`, `--accent #8a3a3a`, `--accent-ink #6f2a2a`) plus Dark-Mode-Werte

- [ ] **Step 1: Failing tests** – Login-Fehler setzt `aria-invalid` und eine Meldung mit `role="alert"`; 429 zeigt „Zu viele Versuche, bitte warten"; nach Login landet man auf `next` (nur interne Pfade); `ConfirmDialog` hält den Fokus, Esc → `false`, Fokus kehrt zurück; axe-core findet auf Login und Shell keine AA-Verstöße; ein Test rechnet aus den Tokens alle Text/Hintergrund-Paare ≥ 4.5:1 in hell und dunkel.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): shell, login, theme and accessible dialogs`

### Task 14: Bücher, Märsche, Stimmen, Viewer

**Files:**
- Create: `web/src/routes/{Books,Book,March}.svelte`, `web/src/components/{BookTile,MarchTable,PartList,PageViewer}.svelte`, `web/src/lib/marches.ts`, Tests

**Interfaces:**
- Consumes: Tasks 12–13
- Produces: `autoNumber(marches: March[]): Map<number, string>` (`"1"`, `"2"`, … in angezeigter Reihenfolge); `sortingEnabled(query: string): boolean`; Buchkacheln mit Buchrücken-Farben wie v1

- [ ] **Step 1: Failing tests** – Ziehen speichert die vollständige neue Reihenfolge; bei 409 wird neu geladen und ein Toast erklärt es; Suche schaltet Sortieren aus; Anzeigenummer speichert bei `change`; Umbenennen eines Buchs/Marsches inline; Löschen fragt nach; Breadcrumb `Marschbücher › <Buch> › <Marsch>`; Viewer blättert per Pfeiltasten und Klick, Seite löschen mit Rückfrage; „Im Editor öffnen" startet `from-page`; leere Zustände zeigen eine Handlungsaufforderung.
- [ ] **Step 2–4:** FAIL → implementieren (sortablejs) → PASS.
- [ ] **Step 5:** Commit `feat(web): library views`

### Task 15: Hochladen und Bildeditor

**Files:**
- Create: `web/src/routes/{Upload,Editor}.svelte`, `web/src/components/{DropZone,InstrumentPicker,CropCanvas,EditControls}.svelte`, `web/src/lib/editor.ts`, Tests

**Interfaces:**
- Consumes: Editor-Funktionen aus `api.ts`, `catalog`
- Produces: `canSave(marchId: number | null, instrument: string | null): boolean`; `toRelativeCrop(rect, w, h): [number, number, number, number] | null` (`null` bei vollem Bild); `normalizeRotation(deg): 0 | 90 | 180 | 270`; `CropCanvas` (Rahmen ziehen, Ecken greifen, zurücksetzen, Tastatur: Pfeile verschieben, Umschalt+Pfeile ändern Größe)

- [ ] **Step 1: Failing tests** – Upload braucht Buch und Marsch, dann öffnet der Editor mit allen Seiten als Vorschaubilder; Instrument wird pro Seite gewählt und für folgende Seiten übernommen; `canSave` erst mit Marsch und Instrument; Drehen und Regler aktualisieren die Vorschau entprellt (höchstens ein Aufruf pro 300 ms); Speichern zeigt danach den Haken an der Seite; Verlassen mit ungespeicherten Seiten fragt nach; Strg+S, ←/→ greifen nicht in Eingabefeldern.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): upload flow and image editor`

### Task 16: Geräte

**Files:**
- Create: `web/src/routes/Devices.svelte`, `web/src/components/{DeviceCard,InstrumentChip,InstrumentPopover}.svelte`, Tests

**Interfaces:**
- Consumes: Geräte-Funktionen aus `api.ts`, `catalog`

- [ ] **Step 1: Failing tests** – Karte zeigt Name (sonst Modell und gekürzte Seriennummer, voll im `title`), „zuletzt gesehen" und Instrument-Chips in Katalogfarbe; neues Gerät ohne Instrumente ist als „wartet auf Zuweisung" hervorgehoben; Popover zeigt nur nicht zugewiesene Instrumente gruppiert, schließt bei Klick außerhalb und Esc; Chip entfernen und hinzufügen senden die vollständige Liste per `PUT`; Gerät löschen mit Rückfrage; Seriennummern mit `<`, `"`, `'` erscheinen als Text; leere Liste erklärt die Erstregistrierung am Gerät; Server-Version im Fuß der Sidebar.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): device management`

---

## Phase 3 – PocketBook-App

### Task 17: Build-System, Toolchain-Image, Host-Tests, Geräteprofil

**Files:**
- Create: `app/Makefile`, `app/vendor/cjson/`, `app/vendor/unity/`, `app/include/{device,layout}.h`, `app/src/{device,layout}.c`, `app/tests/test_layout.c`, `tools/pocketbook-toolchain/Dockerfile`, `docs/release.md` (Abschnitt Toolchain)
- Modify: `ci.yml` Jobs `app-host` (Ubuntu: `make -C app test`) und `app-cross` (Container `ghcr.io/kastl0525/pocketbook-toolchain:sdk481`: `make -C app`)

**Interfaces:**
- Produces: `make` → `app/build/tutti.app` (`SDK ?= $(HOME)/pocketbook-sdk/SDK_481`, `CC ?= $(SDK)/bin/arm-obreey-linux-gnueabi-gcc`, `-std=c99 -Wall -Wextra -Werror`, `-DTUTTI_VERSION=…` aus `VERSION`); `make test` baut alle Dateien ohne Geräteabhängigkeit mit Host-gcc plus `tests/*.c` gegen Unity; `Layout { header_h, footer_h, row_h, btn_r, btn_gap, grid_cols, grid_rows, pad_btn_w, pad_btn_h, visible_rows }`, `Layout layout_for(int w, int h)` (1680 × 1264 → 150, 60, 95, 80, 14, 4, 2, Numpad 150 × 110; andere Größen mit `min(w/1680, h/1264)` skaliert, gerundet, Raster fest, mindestens eine sichtbare Zeile); `DeviceProfile { char model[32]; int width, height, key_prev, key_next, key_home; }`, `DeviceProfile device_detect(void)` (Modell über `GetDeviceModel()`, Größe nach `SetOrientation(2)`, Tasten der Era 24/25/`IV_KEY_HOME` als Standard für unbekannte Modelle)

- [ ] **Step 1: Failing tests** – Era-Layout entspricht den v1-Konstanten; kleinerer Bildschirm (1448 × 1072) hat kleinere `row_h`; 600 × 800 hat `visible_rows ≥ 1`.
- [ ] **Step 2:** `make -C app test` → FAIL; implementieren → PASS.
- [ ] **Step 3:** Dockerfile (kopiert ein lokales `SDK_481/` ins Image), Image in WSL bauen, als **privates** GHCR-Paket pushen; Workflow-Berechtigung `packages: read`; mit einem Minimal-`main.c` (leerer Bildschirm mit Versionsnummer) baut `app-cross` `tutti.app`.
- [ ] **Step 4:** Beide CI-Jobs grün.
- [ ] **Step 5:** Commit `build(app): toolchain image, host tests and device profile`

### Task 18: Konfiguration, Katalog, Manifest

**Files:**
- Create: `app/include/{config,catalog,manifest}.h`, `app/src/{config,catalog,manifest}.c`, `app/src/catalog_data.inc` (erzeugt), `tools/gen_catalog_c.py`, `app/tests/test_{config,catalog,manifest}.c`

**Interfaces:**
- Produces: Gerätedateien unter `TUTTI_DIR "/mnt/ext1/tutti"`: `config.ini`, `<instrument>/manifest.json`, `<instrument>/pages/<page_id>.png`; `AppConfig { char server[64]; int port; char token[64]; char instrument[64]; int brightness; }`, `config_defaults` (port 5000, brightness 50, übrige leer), `config_load(path, cfg)`, `config_save(path, cfg)` (atomar über `.tmp` + `rename`); `const Register *catalog_registers(int *n)`, `int catalog_filter(const char assigned[][64], int n, int *reg_idx_out)`, `int catalog_stimmen(int reg, const char assigned[][64], int n, int *out)`; `Manifest { Book books[MAX_BOOKS]; int n_books; }` mit `Book { int id; char name[128]; March marches[MAX_MARCHES]; int n_marches; }`, `March { int id; char name[128]; char label[32]; int page_ids[MAX_PAGES]; char hashes[MAX_PAGES][65]; int n_pages; }`; `int manifest_parse(const char *json, Manifest *m)` (−1 bei ungültigem JSON, zu lange Namen werden abgeschnitten, zu viele Einträge gekappt); `int manifest_load(path, m)`; `void page_path(const char *instr, int page_id, char *out, size_t n)`

- [ ] **Step 1: Failing tests** – Config-Rundreise; fehlende Datei → Standard; `catalog_filter` mit `{"Horn_1","Horn_3","Posaune_2"}` → Horn und Posaune; Manifest aus einer vom Server-Test erzeugten Datei (`server/tests/fixtures/manifest_horn1.json`, im CI von Task 7 geschrieben und eingecheckt) parst mit Umlauten korrekt; ungültiges JSON → −1; Namen erscheinen in keinem Pfad (`page_path("Horn_1", 42)` = `/mnt/ext1/tutti/Horn_1/pages/42.png`).
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(app): config, catalog and manifest`

### Task 19: Sync-Planung und Ausführung

**Files:**
- Create: `app/include/{sync_plan,api_client}.h`, `app/src/sync_plan.c`, `app/src/api_client.c` (libcurl), `app/tests/test_sync_plan.c`

**Interfaces:**
- Consumes: Task 18
- Produces: `SyncPlan { int *download; int n_download; int *remove; int n_remove; }`, `int sync_plan_build(const Manifest *remote, const char *pages_dir, SyncPlan *plan)` (lädt eine Seite, wenn Datei fehlt oder ihr SHA-256 nicht passt; entfernt Dateien, deren ID nicht im Manifest ist; ignoriert `*.part`, löscht sie aber), `void sync_plan_free(SyncPlan*)`, `int sha256_file_hex(const char *path, char out[65])`; `ApiResult api_register(AppConfig*)` (Seriennummer aus `GetSerialNumber()`, Modell aus `GetDeviceModel()`; speichert Token), `ApiResult api_me(const AppConfig*, DeviceInfo*)`, `ApiResult api_manifest(const AppConfig*, const char *instr, char **json)`, `ApiResult api_page(const AppConfig*, int id, const char *dest)` (schreibt nach `<dest>.part`, nach vollständigem Empfang `rename`); `ApiResult` unterscheidet `OK`, `NO_NETWORK`, `UNREACHABLE`, `UNAUTHORIZED`, `FORBIDDEN`, `SERVER_ERROR`; `int sync_run(AppConfig*, SyncProgressFn, SyncReport*)` (Manifest erst nach allen Downloads als `manifest.json` speichern)

- [ ] **Step 1: Failing tests**

```c
void test_matching_hash_is_skipped(void);
void test_wrong_hash_is_downloaded(void);
void test_missing_file_is_downloaded(void);
void test_unknown_page_file_is_removed(void);
void test_part_file_is_removed_and_page_redownloaded(void);   // Review Focus: Abbruch
void test_sha256_known_vector(void);                          // "abc" → ba7816bf…
```

- [ ] **Step 2–4:** FAIL → implementieren (SHA-256 als kleine eigene Implementierung in `src/sha256.c`, getestet) → PASS.
- [ ] **Step 5:** Commit `feat(app): manifest-based sync`

### Task 20: Discovery-Client

**Files:**
- Create: `app/include/discovery.h`, `app/src/discovery_proto.c`, `app/src/discovery_net.c`, `app/tests/test_discovery.c`

**Interfaces:**
- Produces: `int discovery_parse(const char *buf, size_t len, int *port, char *name, size_t name_n)` (`TUTTI!2 <1..65535> <name>`, sonst −1); `int discover(char *ip, size_t n, int *port, int timeout_ms)` (sendet `TUTTI?2` an 255.255.255.255:5001 und lauscht gleichzeitig auf 5002; erste gültige Nachricht gewinnt; Standard-Timeout 3000 ms); `int resolve_server(AppConfig*, DiscoverFn)` (sucht immer zuerst, speichert Treffer, sonst gespeicherte Adresse; 0, wenn ein Server bekannt ist). Aufruf erst nach `NetConnect` (aus v1 übernommen).

- [ ] **Step 1: Failing tests** – gültige Antwort liefert Port und Name; `TUTTI!1 5000 x`, `TUTTI!2 0 x`, `TUTTI!2 70000 x`, `TUTTI!2 5000`, überlanger Name → −1; `resolve_server` mit Stub ohne Treffer behält die gespeicherte Adresse, mit Treffer übernimmt die neue.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(app): UDP discovery client`

### Task 21: Ablauf, Navigation, Views, Event-Loop

**Files:**
- Create: `app/include/{flow,nav}.h`, `app/src/{flow,nav,image_cache,ui,main}.c`, `app/src/views/{books,marches,score,settings,numpad,instrument,sync}.c`, `app/tests/test_{flow,nav}.c`, `docs/device-test.md`

**Interfaces:**
- Consumes: Tasks 17–20
- Produces: `typedef enum { STEP_REGISTER, STEP_WAIT_ASSIGNMENT, STEP_PICK_INSTRUMENT, STEP_SYNC } SyncStep;` `SyncStep flow_next(const AppConfig*, const DeviceInfo *info, ApiResult me_result);` (kein Token oder `UNAUTHORIZED` → Registrieren; keine Instrumente → Warten mit Anzeige der Seriennummer; gewähltes Instrument fehlt oder ist nicht mehr zugewiesen → Auswahl, ohne lokale Noten zu löschen; sonst Sync); `NavPos { int march, page; }`, `nav_next`/`nav_prev` (über Marschgrenzen, leere Märsche übersprungen, Enden bleiben stehen), `int nav_by_label(const Book*, const char *input)` (Ziffernblock: zuerst exakter Treffer auf `label`, sonst Position 1-basiert); Bild-Cache mit drei Plätzen; Views mit `{ render, on_key, on_tap }`; `EVT_SHOW`, `EVT_FOREGROUND`, `EVT_REPAINT` rendern die aktive View; Bücher alphabetisch als Kachelraster, Märsche als Liste mit Anzeigenummer links (sonst Position)

- [ ] **Step 1: Failing tests** – alle vier Übergänge von `flow_next`; `nav_next` auf letzter Seite → erste Seite des nächsten Marsches; `nav_prev` auf erster Seite → letzte Seite des vorigen; Enden bleiben; `nav_by_label("31a")` findet den Marsch mit Label `31a`, `nav_by_label("2")` ohne passendes Label die zweite Position.
- [ ] **Step 2–4:** FAIL → implementieren → PASS; `make` im Toolchain-Container ohne Warnungen.
- [ ] **Step 5:** `docs/device-test.md` auf der Era abhaken: Erststart → Registrierung → Gerät erscheint im Web → Zuweisung → Auswahl zeigt nur Zugewiesenes → Sync; Discovery im Heim-WLAN und über Handy-Hotspot; Instrument im Web entziehen → Auswahl; Gerät im Web löschen → neue Registrierung; Sync mit Abbruch (WLAN aus) und Wiederholung; Blättern über Marschgrenzen per Taste und Touch; Standby ohne weißen Bildschirm; Ziffernblock mit `31a`; Helligkeit.
- [ ] **Step 6:** Commit `feat(app): flow, navigation and views`

---

## Phase 4 – Release

### Task 22: Release-Workflow

**Files:**
- Create: `.github/workflows/release.yml`, `docs/release.md` (Abschnitt Release)

**Interfaces:**
- Consumes: Builds aus Tasks 11 und 17
- Produces: Bei Tag `vX.Y.Z[-rcN]`: Abbruch, wenn Tag ≠ `v$(cat VERSION)`; Jobs `server-exe` (windows-latest) und `app` (Toolchain-Container) → `release` erstellt per `gh release create` ein Release mit `tutti-server-X.Y.Z-windows.exe`, `tutti-X.Y.Z.app`, `SHA256SUMS.txt` und Notizen aus den Conventional Commits seit dem letzten Tag; `-rc` als Pre-Release

- [ ] **Step 1:** Workflow schreiben.
- [ ] **Step 2:** `VERSION` = `2.0.0-rc1`, Tag `v2.0.0-rc1` pushen.
- [ ] **Step 3:** Prüfen: Pre-Release mit drei Dateien, `sha256sum -c SHA256SUMS.txt` stimmt; ein falscher Tag bricht ab.
- [ ] **Step 4:** Commit `ci: tagged releases with server exe and app`

### Task 23: v1 entfernen, Dokumentation, 2.0.0

**Files:**
- Delete: `server.py`, `database.py`, `config.py`, `requirements.txt`, `templates/`, `static/`, `pocketbook/`
- Modify: `README.md`, `README.de.md`, `CLAUDE.md`, `CHANGELOG.md`

- [ ] **Step 1:** v1-Dateien mit `git rm` entfernen; CI bleibt grün.
- [ ] **Step 2:** Abnahme: frische `.exe` auf dem Windows-PC, Passwort setzen, ein Buch mit drei Märschen über den Editor befüllen, Era nach `docs/device-test.md` komplett durchspielen.
- [ ] **Step 3:** `CLAUDE.md` neu (Struktur, Befehle je Teil, Global Constraints, Geräteablauf; höchstens 150 Zeilen); READMEs mit Installation aus dem Release (Server-`.exe` starten, `set-password`, Firewall, `tutti.app` nach `applications/` aufs PocketBook kopieren).
- [ ] **Step 4:** PR `rebuild/v2` → `main`, nach Merge `VERSION` = `2.0.0`, Tag `v2.0.0`, Release prüfen.
- [ ] **Step 5:** Commit `chore: remove v1, release 2.0.0`

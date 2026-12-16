# Tutti v2 Neuaufbau – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Das bestehende Repo `kastl0525/tutti` als sauber strukturiertes Monorepo mit Tests neu aufbauen; GitHub Actions baut bei jedem Versions-Tag ein Release mit Windows-Server-.exe und PocketBook-App. Funktionen und Protokolle bleiben gleich, damit Geräte im Feld weiterlaufen.

**Architecture:** Drei Teile in einem Repo. `server/` wird ein Python-Paket (App-Factory, Blueprints, Speicher-, DB-, Auth-, Editor-, Discovery- und Backup-Module) und als `.exe` ausgeliefert. `web/` ersetzt die 1880-Zeilen-`index.html` und `login.html` durch eine Svelte-SPA, die Vite baut und der Server ausliefert; CDN-Skripte entfallen, die Oberfläche läuft offline im Probelokal. `app/` wird in Module zerlegt: Logik ohne `inkview.h` (Config, Bibliothek, Sync-Planung, JSON, Discovery-Protokoll, Navigation, Layout) wird auf dem Host getestet; Geräteabhängiges sitzt hinter einem Geräteprofil, damit weitere PocketBooks nur ein Profil brauchen.

**Tech Stack:** Python 3.12, Flask ≥ 3.1, cheroot, Pillow, pypdfium2 (ersetzt pdf2image + poppler), PyInstaller, pytest, ruff · Node 22, Vite, Svelte 5, TypeScript, Vitest, @testing-library/svelte, axe-core, sortablejs, hotkeys-js · C99, PocketBook SDK_481 (`arm-obreey-linux-gnueabi-gcc` 4.8.1), libcurl, cJSON (vendored), Unity (vendored) · GitHub Actions, Docker, GHCR

**Spec:** Abschnitt „Entscheidungen" unten (Chat vom 16.12.2026) und `CLAUDE.md` im Repo-Root als Beschreibung des Ist-Stands (Commit `fd13e18`).

## Entscheidungen

- Monorepo, eine Versionsnummer (SemVer) in `VERSION`, erste neue Version `2.0.0`.
- Arbeit auf Branch `rebuild/v2` im bestehenden Repo; Dateien werden mit `git mv` verschoben, wo es geht, damit die Historie erhalten bleibt.
- Weitere PocketBooks: Architektur geräteunabhängig, gebaut und getestet wird vorerst nur die Era (U700).
- Server-Auslieferung als Windows-`.exe` im GitHub-Release.
- KI-Erkennung bleibt entfernt.
- Automatische Server-Erkennung bleibt und wird mit Tests abgesichert (gleiches Protokoll wie heute).
- Web-Oberfläche: Svelte + Vite mit Build-Schritt; Bordeaux/Notenpapier-Theme bleibt.
- Alle heutigen Funktionen bleiben: Bücher, Märsche, Reihenfolge, Anzeigenummern, Bildeditor (eigener Canvas-Cropper), Geräte mit Instrument-Zuweisung und Erstregistrierung, Session-Login, tägliches Backup, Hash-Sync, Märsche weiterblättern, Bild-Cache, Dark Mode, WCAG AA.

## Global Constraints

- Gerätedaten unverändert: `/mnt/ext1/marschmusik/[Instrument_Stimme]/[Buch]/[Marsch]/seite_NN.png` mit `seite_NN.png.hash`, je Buch `order.txt` und `labels.txt`, `.config` mit `register` (−1 = nicht konfiguriert, 0..9), `stimme`, `server`, `port`, `brightness`.
- Serverdaten unverändert: `marschmusik/…`, `noten.db` (Tabellen `marschbuecher`, `maersche` mit `reihenfolge` und `anzeigenummer`, `stimmen` inkl. vestigialer `ki_konfidenz`, `geraete`, `geraete_instrumente`), `web_auth.txt`, `backups/` (letzte `BACKUP_KEEP = 7`); ein vorhandenes `C:\tutti` startet mit der `.exe` ohne manuelle Schritte.
- PocketBook-Endpunkte bleiben in Pfad, Parametern und JSON-Form gleich und ohne Login: `GET /api/list/<instrument>?device=<serial>` und `GET /api/file/<instrument>/<buch>/<marsch>/<datei>?device=<serial>` (403 ohne Zuweisung in `geraete_instrumente`), `GET /api/order/<instrument>/<buch>`, `POST /api/sync_log` (leeres `instrument` erlaubt), `GET /api/geraete/<serial>/instrumente`.
- Discovery-Protokoll unverändert: Server sendet periodisch `TUTTI:<http_port>` als UDP-Broadcast an Port **5001**, auf jedem IPv4-Interface einzeln; Server antwortet auf `TUTTIFIND` an Port **5003** per Unicast mit `TUTTI:<http_port>`. HTTP-Port **5000**.
- Seiten-Hash ist MD5 (hex, Kleinbuchstaben) über die Dateibytes.
- `sanitize_name` ersetzt genau `ä ö ü ß Ä Ö Ü` und Leerzeichen (`ae oe ue ss Ae Oe Ue _`); jeder Dateipfad läuft durch eine Prüfung „liegt unter dem Basisordner" mit echter Verzeichnisgrenze.
- Kanonische Seitengröße 1680 × 1264 px PNG.
- Instrument-Katalog: genau die 30 IDs aus `config.INSTRUMENTS` in dieser Reihenfolge; Server und Web nutzen dieselbe Quelle.
- App-Toolchain `arm-obreey-linux-gnueabi-gcc` 4.8.1 aus SDK_481, `-std=c99`; jede vendored Bibliothek muss damit kompilieren.
- Python 3.12 im CI, Node 22 LTS; keine Laufzeitskripte von CDNs.
- Kein TLS, nur lokales Netz (bewusste Entscheidung bleibt).
- Oberfläche deutsch, WCAG 2.1 AA, Textkontrast mindestens 4.5:1.
- Keine base64-eingebetteten Bilder in Assets.
- Conventional Commits; nach jeder abgeschlossenen Aufgabe committen **und** pushen.

## Review Focus

- Namen mit Umlauten, Leerzeichen, Apostroph oder Schrägstrich („Gruß aus Seeham", „Kaiser's Marsch") überstehen Web → URL → Dateisystem → Sync, und `..` oder Pfadtrenner führen nie aus dem Datenordner – auch nicht in Server-Antworten, die der PocketBook-Client in lokale Pfade übernimmt. → Tests in Task 4, Task 12 und Task 21.
- WLAN bricht mitten im Sync ab: die halbe Datei gilt nicht als gültig, ihre `.hash` wird nicht geschrieben, der nächste Sync lädt sie neu. → Test in Task 21.
- Eine Era mit der heutigen App synct gegen den neuen Server, inklusive Discovery, Erstregistrierung und 403 bei entzogenem Instrument. → Vertragstests in Task 2, 7 und 9.
- Hotspot blockiert Broadcast: Client fällt auf `TUTTIFIND` und dann auf die gespeicherte IP zurück; Windows mit vielen Interfaces (WLAN, Ethernet, WSL, WARP) sendet auf jedem. → Tests in Task 9 und Task 22.
- Admin entzieht das aktuell gewählte Instrument: das Gerät setzt `register` auf −1 und zeigt die Auswahl statt zu syncen. → Test in Task 23.

---

## Zielstruktur

```
tutti/
├── VERSION · README.md · README.de.md · LICENSE · CLAUDE.md · CHANGELOG.md
├── .github/workflows/ci.yml · release.yml
├── shared/instruments.json        # einzige Quelle der 30 Instrumente (ID, Register, Stimme, Kurzlabel, Gruppe, Farbe)
├── server/
│   ├── pyproject.toml · tutti-server.spec
│   ├── tutti_server/
│   │   ├── __main__.py            # CLI: serve (Standard), --set-password, --selftest
│   │   ├── app.py                 # create_app(settings)
│   │   ├── config.py              # Settings, load_settings()
│   │   ├── instruments.py         # lädt shared/instruments.json
│   │   ├── storage.py             # sanitize_name, Library, file_hash
│   │   ├── db.py                  # connect, migrate, Repositories, sync_from_filesystem
│   │   ├── auth.py                # web_auth.txt, Login-Prüfung, before_request
│   │   ├── images.py · editor.py  # Bildbearbeitung, Editor-Sessions
│   │   ├── discovery.py · backup.py
│   │   └── api/ library.py · pocketbook.py · devices.py · editor.py · auth.py · web.py
│   └── tests/ (fixtures/, expected/)
├── web/  (package.json, vite.config.ts, src/…)
├── app/
│   ├── Makefile · include/ · src/ · src/views/ · tests/ · vendor/cjson · vendor/unity
├── tools/ record_contract.py · pocketbook-toolchain/Dockerfile
└── docs/ architecture.md · api-contract.md · discovery.md · device-test.md · release.md · migration.md
```

Grundregel für `app/`: Dateien ohne `#include <inkview.h>`, ohne Sockets und ohne libcurl werden auf dem Host getestet. Nur `main.c`, `ui.c`, `device.c`, `image_cache.c`, `views/*.c`, `sync_http.c` und `discovery_net.c` greifen darauf zu.

---

## Phase 0 – Fundament

### Task 1: Branch, Gerüst und CI

**Files:**
- Create: `VERSION` (`2.0.0-dev`), `.editorconfig`, `CHANGELOG.md`, `.github/workflows/ci.yml`, `docs/architecture.md`
- Modify: `.gitignore` (zusätzlich `node_modules/`, `web/dist/`, `app/build/`, `server/dist/`)

**Interfaces:**
- Produces: Branch `rebuild/v2`; `VERSION` als einzige Versionsquelle; `ci.yml` mit den Jobs `server`, `web`, `app-host`, `app-cross`, die spätere Tasks füllen

- [ ] **Step 1:** `git switch -c rebuild/v2`; Dateien anlegen; in `docs/architecture.md` den Ist-Stand aus `CLAUDE.md` (Datenfluss Web → Server → PocketBook, Discovery, Erstregistrierung, Auth-Grenze) als Ausgangslage festhalten.
- [ ] **Step 2:** `ci.yml`: Trigger `push` und `pull_request`; vier Jobs, die vorerst nur `echo ok` ausführen.
- [ ] **Step 3:** Push; prüfen, dass der Actions-Lauf auf `rebuild/v2` grün ist.
- [ ] **Step 4:** Commit `chore: start v2 rebuild with CI scaffold`

### Task 2: Testdaten und API-Vertrag aus dem heutigen Server

**Files:**
- Create: `server/tests/fixtures/library/` (Bilder), `server/tests/fixtures/legacy.db`, `server/tests/expected/*.json`, `tools/record_contract.py`, `docs/api-contract.md`

**Interfaces:**
- Produces: Fixture mit Instrumenten `Horn_1` und `Klarinette_Es`, Buch `Marschbuch`, Märschen `Arosa` (3 Seiten), `Gruss_aus_Seeham` (1 Seite, Anzeigenummer `31a`), `Spielmannsgruss` (1 Seite, `reihenfolge` 0), Gerät `JZ4E0800667221W000U9` mit Zuweisung `Horn_1`, Gerät `NEU0001` ohne Zuweisung; je aufgezeichneter Anfrage eine Datei `expected/<slug>.json` mit Statuscode und Body

- [ ] **Step 1:** `tools/record_contract.py`: kopiert das heutige `server.py`, `database.py`, `config.py` mit den Fixtures in ein Temp-Verzeichnis, setzt ein Testpasswort, und zeichnet mit Flasks Test-Client jede GET-Route aus `CLAUDE.md` auf – eingeloggt für Admin-Routen, ohne Login für PocketBook-Routen, plus `/api/list/Horn_1` ohne `device` (403) und mit `device=NEU0001` (403).
- [ ] **Step 2:** Ausführen; prüfen, dass für jede Route eine Datei entsteht.
- [ ] **Step 3:** `docs/api-contract.md` aus den Aufzeichnungen erzeugen (Route, Auth ja/nein, Parameter, Statuscodes, Antwortform).
- [ ] **Step 4:** Commit `test: record API contract of v1 server`

---

## Phase 1 – Server

### Task 3: Paket, Einstellungen, CLI, gemeinsamer Instrument-Katalog

**Files:**
- Create: `shared/instruments.json`, `server/pyproject.toml`, `server/tutti_server/{__init__,__main__,app,config,instruments}.py`, `server/tests/conftest.py`, `server/tests/test_app.py`
- Modify: `ci.yml` Job `server` (`pip install -e "server[dev]"`, `ruff check server`, `pytest server`)

**Interfaces:**
- Produces: `Settings(base_dir: Path, data_dir: Path, db_path: Path, temp_dir: Path, auth_file: Path, backup_dir: Path, backup_keep: int = 7, http_port: int = 5000, udp_broadcast_port: int = 5001, udp_find_port: int = 5003)` (frozen); `load_settings(base_dir: Path | None = None) -> Settings` (Standard: Ordner der `.exe` bzw. Arbeitsverzeichnis; `TUTTI_HOME` überschreibt; Unterordner wie heute); `get_version() -> str`; `INSTRUMENT_IDS: list[str]`; `create_app(settings, *, start_background=False) -> Flask`; `client`- und `authed_client`-Fixtures auf einer Kopie der Fixtures in `tmp_path`

- [ ] **Step 1: Failing test**

```python
def test_version_endpoint(authed_client):
    assert authed_client.get("/api/version").json == {"version": get_version(), "api": 1}

def test_default_layout(tmp_path):
    s = load_settings(tmp_path)
    assert (s.db_path, s.data_dir, s.auth_file) == (
        tmp_path / "noten.db", tmp_path / "marschmusik", tmp_path / "web_auth.txt")

def test_catalog_matches_v1():
    assert INSTRUMENT_IDS == V1_INSTRUMENTS   # Liste aus dem alten config.py in die Testdatei kopiert
```

- [ ] **Step 2:** `pytest server -q` → FAIL.
- [ ] **Step 3:** Implementieren. `instruments.json`-Einträge: `{"id","register","stimme","short","group","color"}`, Gruppen `Holz`, `Blech`, `Schlagwerk`, Farben aus den CSS-Variablen `--i-*`. `python -m tutti_server --selftest` öffnet DB und Datenordner, beendet mit 0.
- [ ] **Step 4:** → PASS, CI-Job grün.
- [ ] **Step 5:** Commit `feat(server): package, settings, CLI and shared instrument catalog`

### Task 4: Speicherschicht

**Files:**
- Create: `server/tutti_server/storage.py`, `server/tests/test_storage.py`

**Interfaces:**
- Produces: `sanitize_name(name: str) -> str`; `class UnsafePathError(ValueError)`; `class Library(root: Path)` mit `path(*parts: str) -> Path` (prüft Verzeichnisgrenze), `page_path(instrument, book, march, page: int) -> Path` (`seite_{page:02d}.png`), `list_pages(instrument, book, march) -> list[Path]`, `instrument_dirs() -> list[str]`, `delete_book(book)`, `delete_march(book, march)` (über alle Instrumente), `delete_part(instrument, book, march)`, `delete_page(instrument, book, march, filename)`; `file_hash(path: Path) -> str` (MD5, 64-KiB-Blöcke)

- [ ] **Step 1: Failing tests**

```python
@pytest.mark.parametrize("raw,expected", [
    ("Gruß aus Seeham", "Gruss_aus_Seeham"), ("Kaiser's Marsch", "Kaiser's_Marsch"),
    ("Öl Ära Übung", "Oel_Aera_Uebung")])
def test_sanitize_name_matches_v1(raw, expected): assert sanitize_name(raw) == expected

@pytest.mark.parametrize("bad", ["..", "../x", "a/b", "a\\b", "", "/abs"])
def test_unsafe_parts_rejected(lib, bad):
    with pytest.raises(UnsafePathError): lib.path("Horn_1", bad)

def test_sibling_prefix_is_not_inside(tmp_path):     # /data vs /data2
    with pytest.raises(UnsafePathError): Library(tmp_path / "data").path("..", "data2")

def test_hash_is_md5(fixture_page): assert file_hash(fixture_page) == hashlib.md5(fixture_page.read_bytes()).hexdigest()
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): storage layer with safe paths`

### Task 5: Datenbank, Migrationen, Repositories

**Files:**
- Create: `server/tutti_server/db.py`, `server/tutti_server/migrations/001_baseline.sql`, `server/tests/test_db.py`

**Interfaces:**
- Consumes: `Library`, `file_hash`
- Produces: `connect(path: Path) -> sqlite3.Connection` (`Row`-Factory, `foreign_keys = ON`); `migrate(conn) -> int` (über `PRAGMA user_version`; Baseline erkennt eine v1-DB an vorhandenen Tabellen, legt nur Fehlendes wie `geraete_instrumente` an und setzt die Version); Dataclasses `Book(id, name)`, `March(id, book_id, name, order: int, label: str)`, `Part(march_id, instrument, filename, page, hash)`, `Device(serial: str, name: str | None, instruments: list[str], last_sync: str | None)`; `BookRepo(conn)`: `list()`, `get_or_create(name)`, `delete(name)`; `MarchRepo(conn)`: `list(book_id) -> list[March]` (Reihenfolge wie `REIHENFOLGE_ORDER` in v1: `order` aufsteigend, `0` zuletzt, dann Name), `create(book_id, name)`, `set_order(book_id, names)`, `set_label(book_id, name, label)`, `overview(book_id)` (ein `LEFT JOIN`); `PartRepo(conn)`: `upsert(march_id, instrument, filename, page, hash)` (`INSERT … ON CONFLICT … DO UPDATE`, `id`/`erstellt_am` bleiben), `list_for_instrument(instrument)`, `pages(march_id, instrument)`; `DeviceRepo(conn)`: `register(serial, instrument)`, `list()`, `assigned(serial) -> list[str]`, `assign(serial, instrument)`, `unassign(serial, instrument)`, `rename(serial, name)`, `allowed(serial, instrument) -> bool`; `sync_from_filesystem(conn, lib)`

- [ ] **Step 1: Failing tests**

```python
def test_fresh_db_gets_schema(tmp_path): assert migrate(connect(tmp_path / "n.db")) == 1
def test_v1_db_migrates_without_data_loss(legacy_db_copy):
    conn = connect(legacy_db_copy); before = row_counts(conn); migrate(conn)
    assert row_counts(conn) == before
def test_order_zero_sorts_last(repos):
    assert [m.name for m in repos.marches.list(book_id)] == ["Arosa", "Gruss_aus_Seeham", "Spielmannsgruss"]
def test_upsert_keeps_id_and_updates_hash(repos): ...
def test_empty_serial_never_allowed(repos): assert repos.devices.allowed("", "Horn_1") is False
def test_registration_without_instrument(repos):
    repos.devices.register("NEU0001", ""); assert repos.devices.assigned("NEU0001") == []
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): database layer, migrations and repositories`

### Task 6: Login und Zugriffsgrenze

**Files:**
- Create: `server/tutti_server/auth.py`, `server/tutti_server/api/auth.py`, `server/tests/test_auth.py`

**Interfaces:**
- Produces: `load_auth(path) -> AuthConfig | None` (`username`, `password_hash`, `secret`; v1-Format von `web_auth.txt` lesbar); `save_auth(path, username, password) -> None` (neues Secret; Mindestlänge 8 Zeichen); `PUBLIC_ENDPOINTS` (Login, Logout, Version, alle PocketBook-Routen, statische SPA-Dateien); `before_request`-Hook: fehlt Login → `401` JSON für `/api/*`, sonst Auslieferung der SPA (die zeigt die Login-Seite); ohne `web_auth.txt` → `503` mit Hinweis auf `--set-password`; `POST /api/auth/login {username, password, next}` → setzt `session["authed"]`, 30 Tage; `POST /api/auth/logout`; `GET /api/auth/me`; CLI `--set-password` fragt per `getpass`

- [ ] **Step 1: Failing tests** – v1-`web_auth.txt` aus Fixture lädt; falsches Passwort → 401; richtiges → Session, `/api/buecher` danach 200; `/api/list/Horn_1?device=JZ4E…` ohne Login 200; `/api/buecher` ohne Login 401; ohne Auth-Datei 503; `next` mit externer URL (`//evil.example`, `https://evil.example`) wird auf `/` reduziert; Passwortwechsel macht alte Sessions ungültig.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): session login with public PocketBook endpoints`

### Task 7: Bibliotheks-, PocketBook- und Geräte-API

**Files:**
- Create: `server/tutti_server/api/{library,pocketbook,devices}.py`, `server/tests/test_api_{library,pocketbook,devices}.py`

**Interfaces:**
- Consumes: Tasks 4–6
- Produces: Blueprint `library` (`/api/buecher`, `/api/mkdir`, `/api/marsche/<buch>`, `/api/marsch_anzeigenummer`, `/api/marsche_reihenfolge`, `/api/overview/<buch>`, `/api/stimmen/<buch>/<marsch>`, `/api/seiten/<buch>/<marsch>/<instrument>`, `/api/noten_bild/…` mit `Cache-Control: no-cache, no-store, must-revalidate`, `/api/delete`, `/api/delete_seite`, `/api/db_sync`); Blueprint `pocketbook` (`/api/list`, `/api/file`, `/api/order`, `/api/sync_log`, `/api/geraete/<serial>/instrumente`); Blueprint `devices` (`/api/geraete`, `POST|DELETE /api/geraete/instrumente` mit Whitelist-Prüfung gegen `INSTRUMENT_IDS`, `/api/geraete/rename`); Fehler einheitlich `{"status": "error", "message": str}`

- [ ] **Step 1: Failing tests**

```python
@pytest.mark.parametrize("case", RECORDED_CASES)          # alle Dateien aus expected/
def test_contract_matches_v1(client_for(case), case):
    r = request_like(case)
    assert r.status_code == case.status and normalize(r.json) == normalize(case.body)  # normalize entfernt ?t=

def test_list_hash_matches_file(client, lib): ...
def test_file_forbidden_without_assignment(client):
    assert client.get("/api/file/Horn_1/Marschbuch/Arosa/seite_01.png?device=NEU0001").status_code == 403
def test_assign_rejects_unknown_instrument(authed_client):
    assert authed_client.post("/api/geraete/instrumente", json={"seriennummer": "X", "instrument": "Tuba_9"}).status_code == 400
def test_list_never_returns_traversal_names(client_with_bad_db_rows): ...
```

- [ ] **Step 2–4:** FAIL → implementieren (Routen dünn: Eingabe lesen, Repo/Storage aufrufen, JSON zurück) → PASS.
- [ ] **Step 5:** Commit `feat(server): library, PocketBook and device APIs`

### Task 8: Bildbearbeitung und Editor-API

**Files:**
- Create: `server/tutti_server/{images,editor}.py`, `server/tutti_server/api/editor.py`, `server/tests/test_images.py`, `server/tests/test_api_editor.py`

**Interfaces:**
- Produces: `CANONICAL_SIZE = (1680, 1264)`; `EditOps(rotate: int = 0, crop: tuple[float, float, float, float] | None = None, brightness: float = 1.0, contrast: float = 1.0, sharpen: bool = False, bw: bool = False, bw_threshold: int = 128)` mit `EditOps.from_json(d)` für die heutigen Feldnamen; `apply_ops(img, ops) -> Image`; `fit_canonical(img) -> Image` (weißer Rand, Seitenverhältnis erhalten); `pdf_to_images(data: bytes) -> list[Image]` (pypdfium2, 200 dpi); `EditorSessions(temp_dir)`: `create(filename, data) -> (sid, pages)`, `open_existing(lib, instrument, book, march, filename)`, `process(sid, filename, ops) -> preview_name`, `save(sid, filename, target, lib, parts) -> Path`, `cleanup(sid)`, `purge_older_than(hours: int)`; Routen `/api/editor/{upload,upload_existing,preview/<sid>/<file>,process,save,cleanup}` mit den heutigen Feldern

- [ ] **Step 1: Failing tests**

```python
def test_process_always_starts_from_original(sessions, sid, page):
    ops = EditOps(crop=(0.1, 0.1, 0.9, 0.9))
    assert png_bytes(sessions.process(sid, page, ops)) == png_bytes(sessions.process(sid, page, ops))
def test_saved_page_is_canonical(...): assert Image.open(saved).size == (1680, 1264)
def test_save_updates_hash_and_replaces_temp_original(...): ...
def test_three_page_pdf(three_page_pdf_bytes): assert len(pdf_to_images(three_page_pdf_bytes)) == 3
def test_session_id_cannot_escape_temp(authed_client):
    assert authed_client.get("/api/editor/preview/../../noten.db/x").status_code in (400, 404)
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): image service and editor API with pypdfium2`

### Task 9: Discovery und Backup als Hintergrunddienste

**Files:**
- Create: `server/tutti_server/{discovery,backup}.py`, `server/tests/test_discovery.py`, `server/tests/test_backup.py`, `docs/discovery.md`

**Interfaces:**
- Produces: `ANNOUNCE = b"TUTTI:%d"`, `FIND = b"TUTTIFIND"`; `parse_find(data: bytes) -> bool` (genau `TUTTIFIND`, Whitespace am Rand erlaubt); `announce_targets() -> list[tuple[str, str]]` (pro IPv4-Interface Absender- und Broadcast-Adresse, ohne Loopback); `class Broadcaster(port, http_port, interval_s=3)`, `class FindResponder(port, http_port)` – beide Threads mit `start()` / `stop()`; `run_backup(settings) -> Path` (Zip mit `noten.db` per SQLite-Backup-API, plus `marschmusik/`), `prune_backups(dir, keep)`; `class BackupScheduler(settings, every_s=86400)`; Start aller drei in `__main__`, nie in Tests

- [ ] **Step 1: Failing tests**

```python
def test_find_responder_replies(free_udp_port):
    r = FindResponder(free_udp_port, 5000); r.start()
    assert udp_roundtrip(b"TUTTIFIND", free_udp_port) == b"TUTTI:5000"; r.stop()
@pytest.mark.parametrize("junk", [b"", b"TUTTI", b"TUTTIFINDX", b"A" * 512])
def test_find_ignores_garbage(junk): assert parse_find(junk) is False
def test_broadcaster_sends_on_every_interface(monkeypatch): ...  # announce_targets() gestubbt mit 3 Interfaces
def test_backup_keeps_last_seven(tmp_path): ...
def test_backup_db_is_consistent_while_writing(tmp_path): ...
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(server): discovery and backup services`

### Task 10: SPA ausliefern und Windows-.exe bauen

**Files:**
- Create: `server/tutti_server/api/web.py`, `server/tutti-server.spec`, `server/tests/test_web.py`, `docs/release.md` (Abschnitt Server)
- Modify: `ci.yml` (Job `server-exe` auf `windows-latest`)
- Delete: `server.py`, `database.py`, `config.py`, `requirements.txt`, `templates/`, `static/` am Repo-Root (mit `git rm`; Inhalt lebt in `server/` und `web/`)

**Interfaces:**
- Consumes: `web/dist/` (bis Task 11 fertig ist, eine Platzhalter-`index.html` in `server/tutti_server/static_placeholder/`)
- Produces: Blueprint `web` liefert `/` und alle Nicht-API-Pfade als `index.html`, Assets mit Langzeit-Cache; `tutti-server.exe` (PyInstaller `--onefile`, enthält `web/dist`, `migrations/`, `shared/instruments.json`), Konsolenfenster mit Adressen wie heute

- [ ] **Step 1: Failing tests** – `GET /` ohne Login → 200 `text/html`; `GET /geraete` → `index.html`; `GET /api/gibtsnicht` → 404 JSON.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** CI-Job `server-exe`: Node baut `web/`, PyInstaller baut die `.exe`, `tutti-server.exe --selftest` muss 0 liefern. `docs/release.md`: Doppelklick-Start, einmalig `tutti-server.exe --set-password`, Firewall-Freigaben 5000/TCP, 5001/UDP, 5003/UDP.
- [ ] **Step 6:** Commit `build(server): bundled SPA and Windows exe`

---

## Phase 2 – Web-Oberfläche

### Task 11: Projekt, API-Client, Katalog, Hilfsfunktionen

**Files:**
- Create: `web/package.json`, `web/vite.config.ts` (Proxy `/api` → `http://localhost:5000`; Import von `../shared/instruments.json`), `web/tsconfig.json`, `web/index.html`, `web/src/main.ts`, `web/src/lib/{api,format,instruments}.ts` mit Tests
- Modify: `ci.yml` Job `web` (`npm ci`, `npm run lint`, `npm test`, `npm run build`)

**Interfaces:**
- Produces: `api.ts` mit je einer typisierten Funktion pro Route aus Tasks 6–8 (u. a. `login`, `logout`, `me`, `getBooks`, `createBook`, `getMarches(book) -> {marches: string[]; labels: Record<string, string>}`, `saveOrder`, `saveLabel`, `getOverview`, `getParts`, `getPages`, `deleteBook`, `deleteMarch`, `deletePart`, `deletePage`, `dbSync`, `getDevices`, `assignInstrument`, `unassignInstrument`, `renameDevice`, `editorUpload`, `editorOpenExisting`, `editorProcess`, `editorSave`, `editorCleanup`, `getVersion`); jedes Pfadsegment mit `encodeURIComponent`; `ApiError(message, status)`; bei 401 Wechsel zur Login-Route; `displayName(raw) -> string`; `INSTRUMENTS`, `INSTRUMENT_GROUPS`, `instrumentLabel(id)`, `instrumentColor(id)` – alle aus `instruments.json` abgeleitet

- [ ] **Step 1: Failing tests**

```ts
test("encodes each segment", () =>
  expect(pagesUrl("Kaiser's Marsch", "Gruß aus Seeham", "Horn_1"))
    .toBe("/api/seiten/Kaiser's%20Marsch/Gru%C3%9F%20aus%20Seeham/Horn_1"));
test("slash never splits a segment", () => expect(pagesUrl("a/b", "x", "Horn_1")).toContain("a%2Fb"));
test("displayName", () => expect(displayName("Alte_Kameraden")).toBe("Alte Kameraden"));
test("catalog has 30 ids, each in one group", () => expect(groupedIds().sort()).toEqual(INSTRUMENTS.map(i => i.id).sort()));
test("401 redirects to login", async () => { /* fetch-Stub liefert 401 */ });
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): Svelte project, typed API client and shared catalog`

### Task 12: Shell, Login, Theme, Dialoge, Barrierefreiheit

**Files:**
- Create: `web/src/App.svelte`, `web/src/routes/Login.svelte`, `web/src/components/{Sidebar,Topbar,Toasts,ConfirmDialog,Breadcrumb}.svelte`, `web/src/lib/stores/{theme,toasts,dialog,auth}.ts`, `web/src/styles/{tokens,base}.css`, Fonts unter `web/public/fonts/` (Spectral, Public Sans, IBM Plex Mono, selbst gehostet), `web/public/tutti_logo.png`, Tests

**Interfaces:**
- Produces: Routen `#/login`, `#/buecher`, `#/buecher/:buch`, `#/buecher/:buch/:marsch`, `#/hochladen`, `#/editor/:sid`, `#/geraete` (Start: `#/buecher` wie heute); `confirm(title, text, confirmLabel = "Löschen"): Promise<boolean>`; `toast(msg, isError = false)`; `theme` (hell/dunkel, `localStorage` mit try/catch); Seitentitel `"<Seite> — Tutti"`; Skip-Link; Tokens aus dem heutigen Theme (`--bg #ece9e2`, `--surface #f7f4ee`, `--accent #8a3a3a`, `--accent-ink #6f2a2a`, Instrumentfarben aus dem Katalog)

- [ ] **Step 1: Failing tests** – Login mit falschem Passwort zeigt Fehlermeldung mit `aria-invalid`; nach Login landet man auf `next`; `ConfirmDialog` hält den Fokus, Esc ergibt `false`, Fokus kehrt zum Auslöser zurück; Theme bleibt nach Neu-Rendern; axe-core meldet auf Shell und Login keine AA-Verstöße; Textfarben gegen Hintergründe ≥ 4.5:1 (Test rechnet aus den Tokens).
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): shell, login, theme and accessible dialogs`

### Task 13: Marschbücher, Märsche, Stimmen, Viewer

**Files:**
- Create: `web/src/routes/{Books,Marches,Parts}.svelte`, `web/src/components/{BookTile,SortableTable,PageViewer}.svelte`, `web/src/lib/marches.ts`, Tests

**Interfaces:**
- Consumes: `api.ts`, `confirm`, `toast`, `displayName`, `instrumentColor`
- Produces: `autoNumber(visibleNames: string[]): Record<string, string>` (`"1"`, `"2"`, …); `sortingEnabled(query: string): boolean`; Buchkacheln mit Buchrücken-Farben aus `BUCH_COLORS`

- [ ] **Step 1: Failing tests** – neue Reihenfolge wird nach dem Loslassen gespeichert; bei Suchtext ist Sortieren aus; `autoNumber` folgt der sichtbaren Reihenfolge; Nr.-Feld speichert bei `change`; Löschen fragt nach und meldet danach per Toast; Breadcrumb `Marschbücher › Marschbuch › Gruss aus Seeham`; Viewer per Tastatur bedienbar, Bild-URL mit Cache-Buster; leere Liste zeigt Hinweis.
- [ ] **Step 2–4:** FAIL → implementieren (sortablejs) → PASS.
- [ ] **Step 5:** Commit `feat(web): library views with ordering and labels`

### Task 14: Hochladen und Bildeditor

**Files:**
- Create: `web/src/routes/{Upload,Editor}.svelte`, `web/src/components/{DropZone,InstrumentPicker,CropCanvas}.svelte`, `web/src/lib/editor.ts`, Tests

**Interfaces:**
- Consumes: Editor-Funktionen aus `api.ts`, `INSTRUMENT_GROUPS`
- Produces: `canSave(book, march, instrument: string | null): boolean`; `toRelativeCrop(rect, naturalW, naturalH): [number, number, number, number] | null` (`null` bei vollem Bild); `normalizeRotation(deg): 0 | 90 | 180 | 270`; `CropCanvas` übernimmt das Verhalten des heutigen eigenen Canvas-Croppers (ziehen, Ecken, zurücksetzen)

- [ ] **Step 1: Failing tests** – `canSave` erst mit Buch, Marsch und Instrument; `toRelativeCrop` bei vollem Bild `null`; `normalizeRotation(-90) === 270`; Drehen ruft die API erst bei „Vorschau aktualisieren"; Verlassen mit ungespeicherten Seiten fragt nach; Strg+S, Strg+Z, ←/→ greifen nicht in Eingabefeldern; Upload öffnet den Editor mit Buch und Marsch vorbelegt.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): upload flow and canvas image editor`

### Task 15: Geräte

**Files:**
- Create: `web/src/routes/Devices.svelte`, `web/src/components/{DeviceCard,InstrumentChip,InstrumentPopover}.svelte`, Tests

**Interfaces:**
- Consumes: `getDevices`, `assignInstrument`, `unassignInstrument`, `renameDevice`, `instrumentLabel`, `instrumentColor`

- [ ] **Step 1: Failing tests** – Karte zeigt Name (sonst gekürzte Seriennummer, voll im `title`), letzten Sync und Instrument-Chips; neues Gerät ohne Zuweisung ist als „wartet auf Zuweisung" markiert; Popover listet nur noch nicht zugewiesene Instrumente und schließt bei Klick außerhalb und Esc; Entfernen eines Chips ruft `unassignInstrument`; Seriennummern mit `<`, `"` oder `'` erscheinen als Text, nie als HTML; leere Liste zeigt die Sync-Anleitung; Server-Version im Fuß der Sidebar.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(web): devices with instrument assignment`

---

## Phase 3 – PocketBook-App

### Task 16: Build-System, Toolchain-Image, Host-Tests

**Files:**
- Move: `pocketbook/` → `app/` (`git mv`)
- Create: `app/tests/test_smoke.c`, `app/vendor/cjson/`, `app/vendor/unity/`, `tools/pocketbook-toolchain/Dockerfile`, `docs/release.md` (Abschnitt Toolchain)
- Modify: `app/Makefile`, `ci.yml` Jobs `app-host` (Ubuntu: `make -C app test`) und `app-cross` (Container `ghcr.io/kastl0525/pocketbook-toolchain:sdk481`: `make -C app`)

**Interfaces:**
- Produces: `make` → `app/build/tutti.app` (cross; `CC ?= $(SDK)/bin/arm-obreey-linux-gnueabi-gcc`, `SDK ?= $(HOME)/pocketbook-sdk/SDK_481`, `-std=c99 -Wall -Wextra`, `-DTUTTI_VERSION=...` aus `VERSION`); `make test` → Host-gcc baut alle Dateien ohne Geräteabhängigkeit plus `tests/*.c` mit Unity und endet ≠ 0 bei Fehlern; `make WSL_COPY=…` entfällt, weil das Repo direkt in WSL gebaut wird (Klon unter `~/tutti` oder Container)

- [ ] **Step 1:** Smoke-Test (`TUTTI_VERSION` nicht leer); `make -C app test` → FAIL.
- [ ] **Step 2:** Makefile, Vendor-Bibliotheken; `make test` → PASS; heutiger Code baut weiter mit `make` (Ziel `tutti.app`).
- [ ] **Step 3:** Dockerfile (kopiert ein lokales `SDK_481/` hinein), Image in WSL bauen, `docker run … make -C app` erzeugt `tutti.app`; Image als **privates** GHCR-Paket pushen; Workflow-Berechtigung `packages: read`.
- [ ] **Step 4:** Beide CI-Jobs grün.
- [ ] **Step 5:** Commit `build(app): move to app/, toolchain image and host tests`

### Task 17: Geräteprofil und Layout

**Files:**
- Create: `app/include/{device,layout}.h`, `app/src/layout.c`, `app/src/device.c`, `app/tests/test_layout.c`

**Interfaces:**
- Produces: `typedef struct { int header_h, footer_h, row_h, btn_r, btn_gap, grid_cols, grid_rows, pad_btn_w, pad_btn_h, visible_rows; } Layout;` `Layout layout_for(int w, int h);` (1680 × 1264 → 150, 60, 95, 80, 14, 4, 2 und die heutigen Numpad-Werte; andere Größen mit `min(w/1680, h/1264)` skaliert, gerundet, Raster fest); `typedef struct { char model[32]; int width, height, key_prev, key_next, key_home; } DeviceProfile;` `DeviceProfile device_detect(void);` (Bildschirmgröße nach `SetOrientation(2)`, Modell über `GetDeviceModel()`, Tasten der Era 24/25/`IV_KEY_HOME` als Standard; unbekannte Modelle nutzen den Standard)

- [ ] **Step 1: Failing tests**

```c
void test_era_layout_matches_v1(void) {
  Layout l = layout_for(1680, 1264);
  TEST_ASSERT_EQUAL(150, l.header_h); TEST_ASSERT_EQUAL(60, l.footer_h);
  TEST_ASSERT_EQUAL(95, l.row_h);     TEST_ASSERT_EQUAL(80, l.btn_r);
}
void test_smaller_screen_scales_down(void) { TEST_ASSERT_LESS_THAN(95, layout_for(1448, 1072).row_h); }
void test_tiny_screen_keeps_one_row(void)  { TEST_ASSERT_GREATER_OR_EQUAL(1, layout_for(600, 800).visible_rows); }
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(app): device profile and scalable layout`

### Task 18: Einstellungen und Instrument-Katalog

**Files:**
- Create: `app/include/{config,instruments}.h`, `app/src/{config,instruments}.c`, `app/tests/test_config.c`, `app/tests/test_instruments.c`, `tools/gen_instruments_c.py` (erzeugt `app/src/instruments_data.inc` aus `shared/instruments.json`; Make-Regel, Ergebnis eingecheckt)

**Interfaces:**
- Produces: `typedef struct { int reg; int stimme; char server[64]; int port; int brightness; } AppConfig;` `void config_defaults(AppConfig*)` (reg −1, stimme 0, server "", port 5000, brightness 50); `int config_load(const char *path, AppConfig*)`; `int config_save(const char *path, const AppConfig*)` (Format `key=value`, unbekannte Schlüssel ignoriert, Werte außerhalb des Bereichs → Standard); `typedef struct { const char *name; const char *stimmen[8]; int count; } Register;` `const Register *registers(int *count);` `int instrument_folder(int reg, int stimme, char *out, size_t n);` (−1 bei `reg < 0`) `int filter_registers(const char assigned[][64], int n, int *out_regs);` `int filter_stimmen(int reg, const char assigned[][64], int n, int *out);`

- [ ] **Step 1: Failing tests** – v1-`.config` mit `register=-1` lädt als −1; Speichern und Laden ergibt dieselben Werte; fehlende Datei → Standard; `instrument_folder(0,0)` = `Klarinette_Es`, `(9,0)` = `Schlagwerk_Grosse_Trommel`; `filter_registers` mit `{"Horn_1","Horn_3","Posaune_2"}` liefert die Register Horn und Posaune, `filter_stimmen(Horn)` liefert die Stimmen 1 und 3.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(app): config and generated instrument catalog`

### Task 19: Bibliothek laden

**Files:**
- Move/Modify: `app/src/marsch.c` → `app/src/library.c`, `app/include/marsch.h` → `app/include/library.h`
- Create: `app/tests/test_library.c`, `app/tests/fixtures/` (Ordnerbaum wie auf dem Gerät)

**Interfaces:**
- Produces: `March { char name[128]; char label[128]; char pages[MAX_PAGES][512]; int page_count; }`, `MarchBook { char name[128]; char path[512]; March marches[MAX_MARCHES]; int march_count; }` (Limits wie heute); `int library_load(const char *instrument_dir, MarchBook *books, int max, int *count);` `int library_is_meta_file(const char *name);` (`*.hash`, `*.part`, `order.txt`, `labels.txt`)

- [ ] **Step 1: Failing tests** – `order.txt` bestimmt die Reihenfolge, nicht aufgeführte Märsche alphabetisch am Ende; `labels.txt` setzt `label` zeilenweise, leere Zeile lässt es leer; `.hash` und `.part` zählen nicht als Seite; ohne `order.txt` alphabetisch; Seiten numerisch sortiert (`seite_02` vor `seite_10`).
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `refactor(app): library loading as tested module`

### Task 20: JSON-Parsing mit cJSON

**Files:**
- Create: `app/include/sync_parse.h`, `app/src/sync_parse.c`, `app/tests/test_sync_parse.c`

**Interfaces:**
- Produces: `typedef struct { char book[128], march[128], file[64], hash[33]; int page; } RemoteFile;` `int parse_file_list(const char *json, RemoteFile *out, int max);` (Anzahl, −1 bei ungültigem JSON) `int parse_order(const char *json, char names[][128], char labels[][32], int max);` `int parse_instruments(const char *json, char out[][64], int max);` `int is_safe_component(const char *s);` (nicht leer, kein `/`, `\`, `..`, kein Steuerzeichen) – Einträge mit unsicheren Feldern werden verworfen

- [ ] **Step 1: Failing tests** – aufgezeichnete Antworten aus `server/tests/expected/` parsen korrekt (gleiche Dateien wie der Server-Vertrag); Umlaute und `\u00df` kommen als UTF-8 an; `"buch": "../etc"` wird verworfen; ungültiges JSON → −1; mehr Einträge als `max` → genau `max`.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(app): cJSON-based parsing with path-safe fields`

### Task 21: Sync-Planung und Ausführung

**Files:**
- Create: `app/include/{sync_plan,sync}.h`, `app/src/sync_plan.c`, `app/src/sync_http.c`, `app/tests/test_sync_plan.c`
- Delete: `app/src/sync.c`, `app/src/sync.h` (aufgeteilt)

**Interfaces:**
- Consumes: Tasks 18–20
- Produces: `typedef struct { RemoteFile *download; int n_download; char (*remove)[512]; int n_remove; } SyncPlan;` `int sync_plan_build(const RemoteFile *remote, int n, const char *instrument_dir, SyncPlan *plan);` `void sync_plan_free(SyncPlan*);` `void device_id(char *out, size_t n);` (Logik aus `build_device_id()`); `int register_device(const AppConfig*, const char *instrument);` `int fetch_assigned(const AppConfig*, char out[][64], int max);` `int sync_run(const AppConfig*, const char *instrument, SyncProgressFn, SyncResult*);` (jede Anfrage mit `?device=`; Download nach `<datei>.part`, nach vollständigem Empfang umbenennen, dann `.hash` schreiben; danach `order.txt` und `labels.txt` je Buch; 403 → `SYNC_FORBIDDEN`)

- [ ] **Step 1: Failing tests**

```c
void test_unchanged_hash_is_skipped(void);
void test_changed_hash_is_downloaded(void);
void test_missing_hash_file_is_downloaded(void);
void test_local_file_not_on_server_is_removed_with_its_hash(void);
void test_meta_files_are_never_removed(void);
void test_leftover_part_file_is_removed_and_redownloaded(void);
void test_empty_march_and_book_dirs_are_removed(void);
```

- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `feat(app): split sync into tested plan and http transport`

### Task 22: Discovery-Client

**Files:**
- Create: `app/include/discovery.h`, `app/src/discovery_proto.c`, `app/src/discovery_net.c`, `app/tests/test_discovery.c`

**Interfaces:**
- Produces: `int discovery_parse(const char *buf, size_t len, int *port);` (`TUTTI:<1..65535>`, sonst −1) `int discover_server(char *ip, size_t n, int *port);` (Reihenfolge wie heute: 2 s passiv auf 5001, dann `TUTTIFIND` an 255.255.255.255:5003 mit 2 s Wartezeit, dann 1 s passiv; erste gültige Antwort gewinnt) `int resolve_server(AppConfig *cfg, DiscoverFn find);` (sucht erst, übernimmt Treffer in `cfg` und speichert, sonst gespeicherte IP; 0 wenn ein Server bekannt ist)

- [ ] **Step 1: Failing tests** – `TUTTI:5000` → Port 5000; `TUTTI:`, `TUTTI:0`, `TUTTI:70000`, `TUTTI:5000x`, `HELLO` → −1; `resolve_server` mit Stub ohne Treffer behält die gespeicherte IP, mit Treffer übernimmt die neue.
- [ ] **Step 2–4:** FAIL → implementieren → PASS.
- [ ] **Step 5:** Commit `refactor(app): discovery client as tested module`

### Task 23: Navigation, Ablaufsteuerung, Bild-Cache, Views, Event-Loop

**Files:**
- Create: `app/include/{nav,flow}.h`, `app/src/{nav,flow,image_cache,ui}.c`, `app/src/views/{book_select,march_select,score,settings,numpad,instrument,sync}.c`, `app/tests/test_nav.c`, `app/tests/test_flow.c`, `docs/device-test.md`
- Modify: `app/src/main.c` (nur noch Event-Loop und View-Wechsel)

**Interfaces:**
- Consumes: alles aus Tasks 17–22
- Produces: `NavPos { int march, page; }`, `NavPos nav_next(const MarchBook*, NavPos)`, `NavPos nav_prev(const MarchBook*, NavPos)` (über Marschgrenzen, leere Märsche übersprungen, Enden bleiben stehen); `typedef enum { FLOW_SYNC, FLOW_PICK_INSTRUMENT, FLOW_NO_SERVER } FlowStep;` `FlowStep flow_after_fetch(const AppConfig*, const char assigned[][64], int n);` (−1 oder nicht mehr zugewiesen → `FLOW_PICK_INSTRUMENT`); Bild-Cache mit drei Plätzen; jede View `{ render, on_key, on_tap }`; `EVT_SHOW`, `EVT_FOREGROUND`, `EVT_REPAINT` rendern die aktive View

- [ ] **Step 1: Failing tests** – `nav_next` auf letzter Seite → Seite 0 des nächsten Marsches; `nav_prev` auf Seite 0 → letzte Seite des vorigen; Ende bleibt stehen; `flow_after_fetch` mit `reg = -1` → Auswahl; mit entzogenem Instrument → Auswahl; mit zugewiesenem → Sync.
- [ ] **Step 2–4:** FAIL → implementieren → PASS; `make` im Toolchain-Container ohne Warnungen.
- [ ] **Step 5:** `docs/device-test.md` auf der Era abhaken: Start, Erstregistrierung (Gerät erscheint im Web, Zuweisung, Auswahl zeigt nur Zugewiesenes), Sync über Broadcast, über `TUTTIFIND` (Hotspot) und über gespeicherte IP, Instrument im Web entziehen → Auswahl erscheint, Blättern über Marschgrenzen per Taste und Touch, Standby ohne weißen Bildschirm, Anzeigenummer `31a`, Ziffernblock, Helligkeit.
- [ ] **Step 6:** Commit `refactor(app): views, flow and navigation as modules`

---

## Phase 4 – Release und Umstieg

### Task 24: Release-Workflow

**Files:**
- Create: `.github/workflows/release.yml`, `docs/release.md` (Abschnitt Release)

**Interfaces:**
- Consumes: Builds aus Tasks 10 und 16
- Produces: Bei Tag `vX.Y.Z[-rcN]`: Abbruch, wenn Tag ≠ `v$(cat VERSION)`; Jobs `server-exe` (windows-latest) und `app` (Toolchain-Container) → `release` erstellt per `gh release create` ein Release mit `tutti-server-X.Y.Z-windows.exe`, `tutti-X.Y.Z.app`, `SHA256SUMS.txt` und Notizen aus den Conventional Commits seit dem letzten Tag; `-rc`-Tags als Pre-Release

- [ ] **Step 1:** Workflow schreiben.
- [ ] **Step 2:** `VERSION` = `2.0.0-rc1`, Tag `v2.0.0-rc1` pushen.
- [ ] **Step 3:** Prüfen: Pre-Release mit drei Dateien, `sha256sum -c SHA256SUMS.txt` stimmt; ein absichtlich falscher Tag bricht ab.
- [ ] **Step 4:** Commit `ci: tagged releases with server exe and app`

### Task 25: Migration, Abnahme, Merge

**Files:**
- Create: `docs/migration.md`
- Modify: `README.md`, `README.de.md`, `CLAUDE.md`, `CHANGELOG.md`

- [ ] **Step 1:** `docs/migration.md`: `tutti-server.exe` nach `C:\tutti` (nutzt vorhandene `noten.db`, `marschmusik/`, `web_auth.txt`, `backups/`), Firewall-Freigaben, `tutti.app` aufs PocketBook kopieren, alte `marschnoten.app` löschen, `.config` bleibt gültig.
- [ ] **Step 2:** Abnahme mit einer Kopie der echten Daten: `.exe` startet gegen die echte `noten.db`, Login mit bestehendem Passwort, Bücher, Reihenfolgen, Anzeigenummern und Zuweisungen stimmen; eine Era mit **alter** App synct einmal, danach mit neuer; `docs/device-test.md` vollständig.
- [ ] **Step 3:** `CLAUDE.md` auf Endstand bringen (Struktur, Befehle je Teil, Global Constraints, höchstens 150 Zeilen); READMEs mit Download-Links aufs Release.
- [ ] **Step 4:** PR `rebuild/v2` → `main`, nach Merge `VERSION` = `2.0.0`, Tag `v2.0.0`, Release prüfen.
- [ ] **Step 5:** Commit `chore: release 2.0.0`

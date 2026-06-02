# Tutti — Blasmusik Notenserver

## Projekt-Übersicht
PocketBook E-Reader App + Windows Flask-Server für Blasmusik-Notenverteilung.
Kapellmeister verwaltet Noten im Web, Musiker syncen auf PocketBook Era (U700).

## Dateistruktur

### Windows Server: `C:\tutti\`
```
server.py          # Flask API + Bildeditor
database.py        # SQLite Setup
noten.db           # SQLite DB
templates/index.html   # Web-Interface (Single Page App)
static/tutti_logo_small.svg
static/tutti_logo.png
marschmusik/       # Noten: [Instrument_Stimme]/[Buch]/[Marsch]/seite_01.png
temp/              # Editor temporär
```

### PocketBook: `/mnt/ext1/marschmusik/`
```
[Instrument_Stimme]/[Buch]/[Marsch]/seite_01.png
[Instrument_Stimme]/[Buch]/order.txt    # Marsch-Reihenfolge
[Instrument_Stimme]/[Buch]/labels.txt   # Anzeigenummern
.config                                  # register=0, stimme=0, server=IP, port=5000, brightness=50
```

### PocketBook App: `C:\tutti\pocketbook\` (Git) + `/home/flori/marschnoten/` (WSL)
```
src/main.c    # Haupt-App (C99, inkview.h)
src/marsch.c  # Buch/Marsch laden
src/sync.c    # HTTP Sync via libcurl
src/sync.h
src/loadimg.h # PNG/JPG laden
include/marsch.h
Makefile
```
Nach Änderungen: Dateien von `C:\tutti\pocketbook\` nach `\\wsl$\Ubuntu\home\flori\marschnoten\` kopieren.

## Kompilieren (WSL)
```powershell
# NICHT bash verwenden — Windows-PATH hat Klammern die bash-Parsing brechen
wsl -d Ubuntu -- /bin/sh -c 'cd /home/flori/marschnoten && make clean && make'
Copy-Item "\\wsl$\Ubuntu\home\flori\marschnoten\marschnoten.app" "$env:USERPROFILE\Desktop\marschnoten_neu.app"
```
Compiler: `arm-obreey-linux-gnueabi-gcc 4.8.1` (voller Pfad im Makefile: `$(HOME)/pocketbook-sdk/SDK_481/bin/...` — nicht im PATH)
SDK: `~/pocketbook-sdk/SDK_481/`

## PocketBook Hardware
- PocketBook Era U700, Firmware U700.6.8.4183
- Auflösung: 1680×1264px (Querformat, Orientation=2)
- Tasten: Hoch=24, Runter=25, Home=IV_KEY_HOME
- Touch: EVT_POINTERUP, param1=X, param2=Y
- Events: EVT_INIT, EVT_SHOW, EVT_FOREGROUND, EVT_REPAINT → render_current()

## UI-Konstanten (main.c)
```c
#define HEADER_H      150
#define FOOTER_H       60
#define ROW_H          95
#define BTN_R          80    // Runde Buttons
#define BTN_GAP        14
#define GRID_COLS       4
#define GRID_ROWS       2
#define CONFIG_FILE    "/mnt/ext1/marschmusik/.config"
#define LOCAL_BASE     "/mnt/ext1/marschmusik"
```

## App Views
`VIEW_BOOK_SELECT` (Grid) → `VIEW_MARCH_SELECT` (Liste) → `VIEW_SCORE` (Noten)
`VIEW_SETTINGS` → `VIEW_INSTR_REGISTER` → `VIEW_INSTR_STIMME`
`VIEW_NUMPAD`, `VIEW_SYNC`

## Instrument-Besetzung (10 Register)
```
Klarinette/Es,1,2,3 | Floete/1,2,Pikolo | Fagott/1
Fluegelhorn/1,2,3 | Trompete/1,2,3 | Horn/1,2,3,4
Posaune/1,2,3 | Bass/1,2 | Tenorhorn/1,2,3,Bariton
Schlagwerk/Grosse_Trommel,Kleine_Trommel,Becken
```
Ordnername: `{Register}_{Stimme}` z.B. `Horn_1`, `Klarinette_Es`

## DB-Schema (noten.db)
```sql
marschbuecher (id, name UNIQUE, erstellt_am)
maersche (id, buch_id, name, reihenfolge INTEGER DEFAULT 0,
          anzeigenummer TEXT DEFAULT '', erstellt_am, UNIQUE(buch_id,name))
stimmen (id, marsch_id, instrument, datei_name, datei_pfad,
         seite, hash, ki_konfidenz, erstellt_am)
geraete (id, seriennummer, instrument, name, letzter_sync, UNIQUE(seriennummer,instrument))
```

## Flask API-Routen (server.py)
```
GET  /api/buecher                          # Alle Bücher
GET  /api/marsche/<buch>                   # Märsche + anzeigenummern
POST /api/marsche_reihenfolge              # Drag&Drop Reihenfolge
POST /api/marsch_anzeigenummer             # Nr. speichern
GET  /api/overview/<buch>                  # LEFT JOIN Übersicht
GET  /api/order/<instrument>/<buch>        # Reihenfolge+Labels für PB
GET  /api/stimmen/<buch>/<marsch>          # Instrumente eines Marsches
GET  /api/seiten/<buch>/<marsch>/<instr>   # Seiten mit mtime-Cache-Buster
GET  /api/noten_bild/<instr>/<buch>/<marsch>/<datei>  # Cache-Control: no-cache
POST /api/delete                           # buch/marsch/stimme
POST /api/delete_seite                     # einzelne Seite
GET  /api/list/<instrument>                # PB Sync (mit hash)
GET  /api/file/<instr>/<buch>/<marsch>/<datei>
POST /api/sync_log
GET  /api/geraete
POST /api/geraete/rename
GET  /api/db_sync
POST /api/editor/upload                    # Datei → Session
GET  /api/editor/preview/<sid>/<filename>
POST /api/editor/process                   # Bearbeiten (immer auf Original)
POST /api/editor/save                      # Speichern (Preview→Original im Temp)
POST /api/editor/upload_existing           # Bestehende Noten bearbeiten
POST /api/editor/cleanup
POST /api/ki/analyze                       # Tesseract + llava:7b
POST /api/ki/save
```

## Wichtige Fixes / Entscheidungen
- **Whitescreen nach Standby**: EVT_FOREGROUND + EVT_SHOW + EVT_REPAINT → render_current()
- **Bild-Cache**: g_img_cache[3] — m->pages[] enthält vollständige Pfade
- **cache_preload()** NACH get_instrument_folder() definieren (Forward-Declaration nötig)
- **Editor**: process() arbeitet IMMER auf Original (nie auf Preview)
- **Browser-Cache**: noten_bild Route hat Cache-Control: no-cache
- **Hash-Sync**: .hash Dateien neben PNGs, NIE löschen im Sync-Loop
- **order.txt + labels.txt** im Lösch-Loop überspringen
- **Reihenfolge**: order.txt + labels.txt beim Sync herunterladen
- **Anzeigenummer**: in DB-Spalte anzeigenummer, via labels.txt ans PB
- **draw_row**: nimmt `const char *num` (String, nicht int)
- **Marschnamen** überall mit `.replace(/_/g,' ')` anzeigen
- **KI**: Tesseract + normalize_ocr_text() + llava:7b (http://localhost:11434)
- **SVG Logo**: referenziert PNG extern — NICHT base64 einbetten (231KB Problem!)
- **UDP Broadcast**: Server sendet auf ALLEN Interfaces (pro Interface binden + senden) — 255.255.255.255 mit einem Socket reicht nicht, da Windows mehrere Interfaces hat (WLAN, Ethernet, WSL, WARP)
- **UDP Discovery Reihenfolge**: In `do_sync()` zuerst WLAN verbinden (`GetNetState`/`NetConnect`), DANN `discover_server()` — ohne aktives WLAN kein UDP-Empfang möglich

## Web-Interface (index.html)
**Stack**: Vanilla JS, Notyf (Toasts), SortableJS (Drag&Drop), Cropper.js (Bildeditor), hotkeys-js

**Tabs**: Dashboard | Marschbücher | Noten hochladen | Geräte | Bildeditor

**Upload**: 2 Methoden — ⚡ Hochladen & Bearbeiten (→ Editor) | 🤖 KI-Upload

**Wichtige JS-Funktionen**:
- `showPage(id, btn)` → `_doShowPage(id, btn)` (getrennt wegen async-Problem)
- `loadMaersche(buch)` — lädt order+overview parallel
- `saveMaerscheOrder(buch)` — auto nach Drag&Drop
- `saveAnzeigenummer(buch, marsch, nr)` — onchange
- `autoNummerieren(buch)` — 1,2,3... vergeben
- `handleFiles(files)` — öffnet Editor statt direktem Upload
- `kiUpload(file)` — liest buch/marsch aus upload-Feldern
- `buildInstrPills()` / `buildEditorInstrPills()` — gruppiert (Holz/Blech/Schlagwerk)
- `updateSaveBtn()` — Editor Speichern-Button enable/disable
- `trapFocus(el)` — WCAG Focus-Trap in Modals
- `offerUndo(label, fn)` — Undo-Toast nach Löschen
- `switchUploadMethod(method)` — entfernt (nicht mehr verwendet)

**WCAG AA**: skip-link, aria-labels, focus-visible, text3=#767676 (4.54:1), role=dialog

## Server starten
```cmd
python C:\tutti\server.py
```
Läuft auf `http://0.0.0.0:5000`

## Installierte Tools (Windows)
- Python 3.14, Flask, Pillow, pytesseract
- Tesseract: `C:\Program Files\Tesseract-OCR\tesseract.exe` (Deutsch)
- Ollama: llava:7b + llama3.2:3b

## GitHub
Repository: `https://github.com/kastl0525/tutti` (privat, geplante Open-Source-Veröffentlichung)

## Offene Features (TODO)
(keine — alle Features implementiert)

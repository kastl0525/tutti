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
templates/index.html   # Web-Interface (Single Page App) — Bordeaux/Notenpapier Theme
templates/login.html   # Login-Seite (Session-Auth), gleiches Theme
templates/Tutti - Notenpapier final.html  # Design-Referenz (statisches Mockup, nicht live)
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
.config                                  # register=-1/0..9, stimme=0, server=IP, port=5000, brightness=50
```
**Wichtig**: `register=-1` bedeutet "noch nicht konfiguriert" (Erstregistrierung).

### PocketBook App: `C:\tutti\pocketbook\` (Git) + `/home/flori/marschnoten/` (WSL)
```
src/main.c    # Haupt-App (C99, inkview.h)
src/marsch.c  # Buch/Marsch laden
src/sync.c    # HTTP Sync via libcurl + register_device() + fetch_assigned_instruments()
src/sync.h
src/loadimg.h # PNG/JPG laden
include/marsch.h
Makefile
```
Nach Änderungen: Dateien von `C:\tutti\pocketbook\` nach `\\wsl$\Ubuntu\home\flori\marschnoten\` kopieren.

## Kompilieren (WSL)
```powershell
# NICHT bash verwenden — Windows-PATH hat Klammern die bash-Parsing brechen
# Korrekte Syntax (wsl -e statt wsl --):
wsl -d Ubuntu -e /bin/sh -c 'cd /home/flori/marschnoten && make clean && make'
# ODER einfacher:
wsl -d Ubuntu make -C /home/flori/marschnoten clean
wsl -d Ubuntu make -C /home/flori/marschnoten

# Dateien nach WSL kopieren (PowerShell):
Copy-Item "C:\tutti\pocketbook\src\main.c" "\\wsl$\Ubuntu\home\flori\marschnoten\src\main.c"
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

## Geräte-Workflow (neu)
**Erstregistrierung** (kein Instrument konfiguriert, `g_sel_register = -1`):
1. User drückt Sync → PocketBook ruft `POST /api/sync_log` mit leerem Instrument auf
2. Gerät erscheint im Web-Interface (Geräte-Tab)
3. Admin weist Instrumente zu (Chip-UI im Web)
4. Nächster Sync: PocketBook fragt `GET /api/geraete/<serial>/instrumente` ab
5. Zeigt nur zugewiesene Register/Stimmen zur Auswahl → Instrument wählen → Sync startet

**Normaler Sync** (Instrument bereits konfiguriert):
- Aktualisiert Instrumentenliste vom Server (falls Admin etwas geändert hat)
- Prüft, ob das aktuell konfigurierte Instrument noch in der frisch abgerufenen Zuweisungsliste steckt — falls nicht (Admin hat es entzogen), wird `g_sel_register` zurückgesetzt und derselbe Auswahl-Flow wie bei der Erstregistrierung angestoßen (`g_setup_sync_pending=1`, `VIEW_INSTR_REGISTER`), statt normal zu syncen
- Sonst: synchronisiert Noten für das konfigurierte Instrument

**Zugriffskontrolle (Server)**: `/api/list/<instrument>` und `/api/file/<instr>/<buch>/<marsch>/<datei>` verlangen einen `?device=<seriennummer>`-Query-Parameter und lehnen mit `403` ab, wenn das Instrument diesem Gerät nicht in `geraete_instrumente` zugewiesen ist (`device_allowed()` in server.py). So lässt sich einem Gerät ohne physischen Zugriff der Zugang entziehen — Zuweisung im Web entfernen (oder Geräte-Zeilen direkt in der DB löschen, es gibt aktuell keinen Lösch-Button im Web), nächster Sync-Versuch scheitert dann. `sync.c` schickt die Geräte-ID (`build_device_id()`) bei jeder Anfrage automatisch mit.

**Wichtige Globals in main.c**:
```c
static int  g_sel_register  = -1;   // -1 = nicht konfiguriert
static char g_assigned_instrs[32][64]; // Ordnernamen wie "Horn_1"
static int  g_assigned_count = 0;
static int  g_filtered_regs[10];    // Indizes in g_register[] (nur zugewiesene)
static int  g_filtered_reg_count = 0;
static int  g_filtered_stimmen[8]; // Stimmen-Indizes für aktuelles Register
static int  g_filtered_stimme_count = 0;
static int  g_setup_sync_pending = 0; // 1 = nach Instrument-Auswahl sofort syncen
```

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
         -- ki_konfidenz ist vestigial seit Entfernung des KI-Uploads (2026-09-16),
         -- Spalte bewusst nicht per Migration entfernt (kein Nutzen, Risiko für bestehende DB)
geraete (id, seriennummer, instrument TEXT NOT NULL DEFAULT '', name, letzter_sync,
         UNIQUE(seriennummer,instrument))
geraete_instrumente (id, seriennummer, instrument, UNIQUE(seriennummer,instrument))
```
**geraete.instrument** kann leer sein (Erstregistrierung ohne Instrument).
**geraete_instrumente** speichert die vom Admin zugewiesenen Instrumente.

## Flask API-Routen (server.py)
Alle Routen brauchen Web-Login (Basic Auth), außer den PocketBook-Sync-Routen — siehe Abschnitt "Web-Login" unten.
```
GET  /api/buecher                              # Alle Bücher
GET  /api/marsche/<buch>                       # Märsche + anzeigenummern
POST /api/marsche_reihenfolge                  # Drag&Drop Reihenfolge
POST /api/marsch_anzeigenummer                 # Nr. speichern
GET  /api/overview/<buch>                      # LEFT JOIN Übersicht
GET  /api/order/<instrument>/<buch>            # Reihenfolge+Labels für PB (selbe Handler-Funktion wie /api/marsche, instrument-Param wird nicht gefiltert)
GET  /api/stimmen/<buch>/<marsch>              # Instrumente eines Marsches
GET  /api/seiten/<buch>/<marsch>/<instr>       # Seiten mit mtime-Cache-Buster
GET  /api/noten_bild/<instr>/<buch>/<marsch>/<datei>  # Cache-Control: no-cache
POST /api/delete                               # buch/marsch/stimme
POST /api/delete_seite                         # einzelne Seite
GET  /api/list/<instrument>?device=<seriennummer>   # PB Sync (mit hash) — 403 wenn Instrument dem Gerät nicht zugewiesen
GET  /api/file/<instr>/<buch>/<marsch>/<datei>?device=<seriennummer>  # 403 wenn nicht zugewiesen
POST /api/sync_log                             # Gerät registrieren (instrument="" erlaubt)
GET  /api/geraete                              # Alle Geräte mit zugewiesenen Instrumenten
GET  /api/geraete/<serial>/instrumente         # Zugewiesene Instrumente eines Geräts
POST /api/geraete/instrumente                  # Instrument zuweisen {seriennummer, instrument}
DELETE /api/geraete/instrumente                # Instrument entfernen {seriennummer, instrument}
POST /api/geraete/rename                       # Gerät umbenennen
GET  /api/db_sync
POST /api/editor/upload                        # Datei → Session
GET  /api/editor/preview/<sid>/<filename>
POST /api/editor/process                       # Bearbeiten (immer auf Original)
POST /api/editor/save                          # Speichern (Preview→Original im Temp)
POST /api/editor/upload_existing               # Bestehende Noten bearbeiten
POST /api/editor/cleanup
```

## Web-Interface Design (Bordeaux/Notenpapier-Theme)
**Stack**: Vanilla JS, SortableJS (Drag&Drop), hotkeys-js (Notyf entfernt — eigene Toasts)
**Fonts**: Spectral (Display/Serif), Public Sans (UI), IBM Plex Mono (Mono) — Google Fonts CDN

**CSS-Variablen**:
```css
--bg:#ece9e2; --surface:#f7f4ee; --accent:#8a3a3a; --accent-ink:#6f2a2a;
--i-floete:#4a7a8c; --i-klar:#6a73a8; --i-trp:#b07a3e;
--i-horn:#5f8a7a; --i-pos:#9a5a6a; --i-bass:#5a6470; --i-perc:#7a6a8c;
/* Dark Mode via [data-dark] auf body */
```

**Tabs**: Marschbücher | Noten hochladen | Geräte | Bildeditor

**Wichtige JS-Funktionen**:
- `showPage(id, btn)` → `_doShowPage(id, btn)` (getrennt wegen async-Problem)
- `loadMaersche(buch)` — lädt order+overview parallel
- `instrColor(name)` — mappt Instrument-Ordnername auf CSS-Farbvariable
- `loadGeraetePage()` — Geräte-Karten-Grid mit Instrument-Chips
- `addInstr(sn, instrId, snId)` / `removeInstr(sn, instrId)` — Instrument zuweisen/entfernen
- `openInstrPop(btn, sn, snId)` — Dropdown zum Zuweisen (schließt bei Klick außerhalb)
- `ALL_INSTRUMENTS` — Array mit allen 30 Instrument-IDs und Farben
- `buildInstrPills()` / `buildEditorInstrPills()` — gruppiert (Holz/Blech/Schlagwerk)
- `_toast(msg, isErr)` — eigene Toast-Implementierung (Pill-Style, bottom-center), escaped `msg` selbst
- `trapFocus(el)` — WCAG Focus-Trap in Modals
- `offerUndo(label)` — Bestätigungs-Toast nach Löschen (kein echtes Undo mehr, siehe Fixes unten)
- `escapeHtml(s)` / `displayName(s)` — HTML-Escaping für Text-/Attribut-Kontexte (`displayName` macht zusätzlich `_`→Leerzeichen)
- `escJsAttr(s)` — Escaping für Werte in `onclick="fn('...')"` (schützt JS-String UND umgebendes HTML-Attribut)

**Buchkacheln**: `BUCH_COLORS` Array mit `{cv, spine}` für Buchrücken-Effekt via CSS `--cv`/`--spine`
**Geräte-Tab**: Karten-Grid `.devices-grid`, Karte `.device-card`, Chips `.ichip`, Popup `.instr-pop`

**WCAG AA**: skip-link, aria-labels, focus-visible, role=dialog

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
- **KI-Upload entfernt** (2026-09-16): OCR+LLM-gestützte automatische Instrumenterkennung (`/api/ki/analyze`, `/api/ki/save`, `pytesseract`, Ollama/LLaVA) wurde komplett ausgebaut. Übrig geblieben: der normale Editor-Upload-Weg (`/api/editor/*`), inkl. PDF-Support über `pdf2image`/poppler — das ist unabhängig von der KI-Funktion.
- **SVG Logo**: referenziert PNG extern — NICHT base64 einbetten (231KB Problem!)
- **UDP Broadcast**: Server sendet auf ALLEN Interfaces (pro Interface binden + senden) — 255.255.255.255 mit einem Socket reicht nicht, da Windows mehrere Interfaces hat (WLAN, Ethernet, WSL, WARP)
- **UDP Discovery Reihenfolge**: In `do_sync()` zuerst WLAN verbinden (`GetNetState`/`NetConnect`), DANN `discover_server()` — ohne aktives WLAN kein UDP-Empfang möglich
- **WSL kompilieren**: `wsl -d Ubuntu make -C /home/flori/marschnoten` statt `wsl -- /bin/sh` (PATH-Problem mit Klammern)
- **Notyf entfernt**: Eigene Toast-Implementierung mit `.toast`/`#toast-container`, Pill-Style, `_toast(msg, isErr)`
- **instrumente API**: `/api/geraete` gibt `instrumente` jetzt als Array zurück (nicht mehr als String)
- **g_sel_register = -1**: Erlaubter Wert in load_config() und save_config(); bedeutet "nicht konfiguriert"
- **Kein HTTPS**: Server läuft bewusst nur lokal per HTTP (cheroot, kein TLS) — ein DuckDNS/Let's-Encrypt-Versuch für externen Zugriff wurde wieder verworfen (halbfertig, kein echtes Zertifikat). Projekt bleibt im Heimnetz.
- **XSS-Fix (Web-Interface)**: Geräte-Seriennummer, Buch-/Marsch-/Instrumentnamen waren an mehreren Stellen unescaped im DOM (`onclick`-Attribute, `innerHTML`). Jetzt durchgängig `escapeHtml()`/`escJsAttr()`/`displayName()`, siehe oben. Serverseitig zusätzlich abgesichert: `/api/geraete/instrumente` (POST) validiert `instrument` gegen die `INSTRUMENTS`-Whitelist aus config.py.
- **safe_path() Traversal-Check**: prüft jetzt echte Verzeichnisgrenze (`path == base or path.startswith(base+sep)`) statt naivem String-Prefix-Match.
- **Stimmen-Upsert statt INSERT OR IGNORE/REPLACE**: `database.py` (`sync_from_filesystem`) und `server.py` (`save_stimme()`-Helper, genutzt von `editor_save`/`ki_save`) nutzen `INSERT ... ON CONFLICT(...) DO UPDATE`, damit überschriebene Dateien ihren Hash aktualisieren und `erstellt_am`/`id` nicht bei jedem Save zurückgesetzt werden.
- **api_marsche/api_order gemergt**: eine Handler-Funktion `api_marsche(buch, instrument=None)` mit zwei `@app.route`-Decorators — war 1:1 Code-Duplikat.
- **Toter Code entfernt**: Cropper.js (CDN-Includes + Stub-Wrapper, durch eigenen Canvas-Cropper ersetzt), kaputtes Undo-Feature (`executeUndo` rief `undoFn` nie auf, da beide Call-Sites `null` übergaben — `offerUndo` ist jetzt nur noch ein Toast ohne Undo-Anspruch), `loadKiBuecher()`/`setupDragSort()` (unreferenziert), alter Verzeichnis-Fallback in `/api/file`.

## Web-Login (Session, eigene Login-Seite)
Das Web-Interface (Admin-Routen) ist per Session-Login geschützt — eigene Login-Seite im Bordeaux-Theme (`templates/login.html`), kein Basic-Auth-Browser-Popup. Passwort setzen/ändern:
```cmd
python C:\tutti\server.py --set-password
```
Fragt Benutzername (Default `kapellmeister`) + Passwort interaktiv ab (im echten Terminal ausführen, nicht via Pipe — `getpass` braucht eine echte Konsole). Speichert Username, Passwort-Hash und ein neu generiertes Session-Secret in `web_auth.txt` (gitignored, `config.WEB_AUTH_FILE`) — ein Passwortwechsel invalidiert damit automatisch alle bestehenden Logins. Ohne gesetztes Passwort antworten Admin-Routen mit `503`.

**Ablauf**: `require_web_login()` (`@app.before_request`) prüft `session['authed']`; fehlt sie, redirect zu `/login?next=<pfad>` (bei `/api/*`-Routen stattdessen `401`-JSON statt Redirect, da das keine Seitennavigation ist). `/login` (GET zeigt Formular, POST prüft Zugangsdaten) und `/logout` (Session löschen) sind eigene Routen. Sessions halten `PERMANENT_SESSION_LIFETIME=30 Tage`. Logout-Link im Topbar von index.html.

**Offen ohne Login** (`PUBLIC_ENDPOINTS` in server.py): `/login`, `/logout`, `/api/list`, `/api/file`, `/api/order`, `/api/sync_log`, `/api/geraete/<serial>/instrumente` (GET) — das sind die PocketBook-Sync-Routen, das Gerät schickt keine Zugangsdaten. `/api/order` ist deshalb eine **eigene Route** (`api_order`), obwohl sie dieselbe Logik wie `api_marsche` nutzt (`_marsche_response()`-Helper) — nur getrennt wegen der Auth-Grenze.

## Backup
Automatischer Hintergrund-Thread (`_backup_loop()` in server.py, wie die UDP-Threads) sichert einmal täglich `noten.db` + `marschmusik/` als Zip nach `C:\tutti\backups\` (gitignored), behält die letzten `BACKUP_KEEP=7` (config.py). Läuft auch sofort beim Serverstart einmal durch.

## Server starten
```cmd
python C:\tutti\server.py
```
Läuft auf `http://0.0.0.0:5000`

## Installierte Tools (Windows)
- Python 3.14, Flask, Pillow (siehe `requirements.txt` für pip-Installation)
- poppler (für `pdf2image`, PDF-Uploads)

## GitHub
Repository: `https://github.com/kastl0525/tutti` (Stand 2026-09-16: für Open-Source-Veröffentlichung vorbereitet — LICENSE (MIT), README.md/README.de.md, requirements.txt vorhanden; Sichtbarkeit noch privat, Umstellung auf public erfolgt separat durch den Owner). Geplante Einreichung beim Juventus Music Award 2027.

**Git-Workflow**: Nach jeder abgeschlossenen Änderungsserie immer committen UND pushen:
```cmd
git add -p
git commit -m "..."
git push
```
Kein lokaler Commit ohne anschließenden Push — das Repo auf GitHub ist immer der aktuelle Stand.

## Security-Audit (2026-09-16)
Vollständiger Review über Server, Frontend und PocketBook-Client. Kernaussage: **kein Weg gefunden, aus Tutti heraus auf den Host-PC oder ins Netzwerk auszubrechen** — kein `eval`/`exec`/`pickle`, nur ein einziger `subprocess`-Aufruf im ganzen Server (`["ipconfig"]`, fest codiert, keine Nutzereingabe), keine Template-Injection, kein Pfad zu ausführbarem Code über Uploads.

**Bewusst akzeptierte Restrisiken** (Schaden bleibt auf Tutti bzw. das einzelne PocketBook-Gerät begrenzt, kein Ausbruch):
- **Kein Brute-Force-Schutz am `/login`**: unbegrenzte Versuche möglich. Einziges Finding mit Zugriff auf die *gesamten* Tutti-Daten (Noten löschen/überschreiben, Geräte umkonfigurieren) — aber kein Ausbruch aus der App. Bewusst nicht nachgerüstet (Entscheidung 2026-09-16), da Backup (siehe oben) den Schaden im Zweifel abfedert.
- **Path Traversal im PocketBook-Client** (`sync.c`, `buch`/`marsch`/`datei`-Felder aus der Server-Antwort ungeprüft in lokale Pfade übernommen): nur ausnutzbar durch einen kompromittierten Server oder WLAN-MITM, betrifft nur den einzelnen E-Reader (Dateien könnten dort überschrieben werden), nicht den PC.
- **Geräte-Seriennummer geht als Klartext-Query-Param übers WLAN** (kein TLS, bewusste Design-Entscheidung s.o.) — wer mithört, kann die Instrument-Zuweisungsprüfung (`device_allowed()`) umgehen und fremde Notenbilder abrufen. Kein sensibler Inhalt, kein Ausbruch.
- Kleinere Punkte ohne relevantes Schadenspotential: keine Subresource-Integrity-Hashes bei CDN-Scripts (SortableJS/hotkeys-js), unpräzise Open-Redirect-Prüfung beim Login (`next`-Parameter), keine Mindest-Passwortlänge bei `--set-password`.

## Offene Features (TODO)
- **Instrument-Metadaten konsolidieren** (index.html): `INSTRUMENTS`, `INSTRUMENT_GROUPS` und `ALL_INSTRUMENTS`/`INSTR_MAP` bilden denselben 30-Instrumente-Katalog dreifach in unterschiedlicher Form ab (u.a. leicht inkonsistente Kurzlabels, z.B. "Tromp. 1" vs. "Trp. 1"). Sollte auf eine kanonische Liste reduziert werden, aus der alle Ansichten abgeleitet werden — bewusst nicht im Zuge des Security-Cleanups gemacht, da mehrere Render-Stellen betroffen sind und ohne Live-Test im Browser ein Regressionsrisiko besteht.
- **Kein "Gerät löschen"-Button im Web**: Ein Gerät aus `geraete`/`geraete_instrumente` zu entfernen geht aktuell nur per direktem DB-Zugriff, nicht über die UI. Bewusst nicht umgesetzt (Entscheidung 2026-09-16).

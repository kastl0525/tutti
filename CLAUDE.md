# Tutti — Blasmusik-Notenserver (v2)

Der Kapellmeister verwaltet Noten im Browser; Musiker synchronisieren sie auf ein PocketBook Era (U700, Marschmusik) und/oder ein Android-Tablet (Konzert und Probe). Monorepo mit vier Teilen, eine Version in `VERSION` (SemVer), Releases per GitHub Actions.

## Struktur

```
VERSION · CHANGELOG.md · README.md · README.de.md · LICENSE
shared/instruments.json      # EINZIGE Quelle des Instrument-Katalogs (30 Instrumente, 10 Register)
server/                      # Python-Paket tutti_server (Flask, cheroot, Pillow, pypdfium2, psutil)
  tutti_server/
    __main__.py              # serve (Standard) | set-password | selftest
    app.py config.py catalog.py errors.py resources.py version.py
    db.py schema.sql         # SQLite (Schema v7), Repositories (Books, Marches, Pages, Devices, Musicians, Instruments, Lineups)
    store.py                 # Seitenbilder data/pages/<page_id>.png, SHA-256, PageService
    auth.py                  # Web-Login, Session-Secret in data/auth.json, LoginThrottle
    images.py editor.py      # EditOps, PDF-Import, Editor-Sitzungen in temp/editor/<uuid>/
    discovery.py backup.py   # UDP-Erkennung v2, tägliches Backup (+ zweiter Ort, restore; docs/backup.md)
    autostart.py             # Windows-Autostart (Autostart-Ordner des Benutzers)
    pocketbook.py            # Installation per USB (docs/pocketbook-install.md)
    api/                     # Blueprints: auth library lineups pages editor devices device pocketbook backup system meta web
  tests/                     # pytest; fixtures/manifest_horn1.json (von Tests aktuell gehalten)
  tutti-server.spec pyinstaller_entry.py   # Windows-exe
web/                         # Svelte 5 + Vite + TypeScript SPA, Vitest, axe-core
  src/styles/tokens.css      # Theme (Moos/Senf aus dem Logo, Instrument Sans, Dark Mode), Kontrast + Anti-Slop per Test geprüft
app/                         # PocketBook-App, C99
  src/*.c                    # Module; ohne inkview/Sockets/curl → auf dem Host getestet
  src/views/                 # books marches score numpad settings instrument sync
  tests/ vendor/{cjson,unity} scripts/fetch_sdk.sh
android/                     # Tablet-App: Kotlin + Jetpack Compose (docs/android.md); core/ ohne Android-APIs, JVM-Unit-Tests
licenses/                    # Fremde Bestandteile + Lizenztexte → tools/gen_licenses.py erzeugt THIRD_PARTY_LICENSES.txt (docs/release.md)
tools/check_catalog.py tools/gen_catalog_c.py   # Katalog prüfen / C-Tabelle erzeugen
tools/gen_logo_c.py tools/gen_pb_icons.py        # Logo für die App / PocketBook-Symbole (docs/brand/pocketbook)
docs/  architecture.md api.md backup.md discovery.md device-test.md release.md pocketbook-install.md brand/ (Logo, Farben, PocketBook-Symbole)
.github/workflows/ci.yml release.yml
```

## Befehle

```sh
# Server (Python 3.12)
pip install -e "server[dev]"
ruff check server && pytest server -q    # test_window.py braucht Tk und Bildschirm (xvfb-run), sonst übersprungen
python -m tutti_server set-password      # einmalig, echtes Terminal (getpass)
python -m tutti_server restore <zip>     # Backup zurückspielen (Server vorher beenden)
python -m tutti_server autostart on|off  # nur in der Windows-exe wirksam
python -m tutti_server                   # http://0.0.0.0:5000
TUTTI_UPDATE_FIXTURES=1 pytest server -q # Manifest-Fixture neu erzeugen

# Web (Node 22)
cd web && npm ci
npm run dev                              # Vite, Proxy /api → localhost:5000
npm run lint && npm run check && npm test && npm run build   # → web/dist (Server liefert es aus)

# App
python tools/gen_catalog_c.py            # nach Änderung an shared/instruments.json (--check in CI)
python tools/gen_logo_c.py               # nach Änderung an docs/brand/tutti-logo-mono-600.png
make -C app test                         # Host-Tests (gcc, Unity, ASan/UBSan)
app/scripts/fetch_sdk.sh && make -C app  # Cross-Build → app/build/tutti.app (SDK_481, gcc 4.8.1)

# Tablet-App (JDK 17, Android SDK 34, Gradle 8.9)
gradle -p android testDebugUnitTest assembleRelease   # → android/app/build/outputs/apk/release/

python tools/e2e_tablet.py gradle -p android testDebugUnitTest --tests "*RealServerTest*"   # ganze App gegen den echten Server

# Windows-exe (lokal)
cd web && npm run build && cd ../server && pyinstaller tutti-server.spec
python tools/e2e_exe.py server/dist/tutti-server.exe  # Notfall: Backup, leerer Ordner, restore, weiterarbeiten
python tools/gen_testdata.py <ordner>    # Testdaten für docs/device-test.md
```

Datenablage des Servers: `TUTTI_HOME` bzw. Ordner der exe bzw. aktuelles Verzeichnis → `data/tutti.db`, `data/pages/`, `data/auth.json`, `temp/`, `backups/`, optional `tutti.toml` (`server_name`).

## Global Constraints

- HTTP **5000**; Discovery: Anfrage `TUTTI?2` an UDP **5001** und **47801** (zweiter Port, falls 5001 belegt), Antwort/Ankündigung `TUTTI!2 <port> <name>`, Ankündigung an UDP **5002** auf jedem Interface einzeln (`docs/discovery.md`).
- Seitenformat nach Art der Sammlung (`books.kind`): Marschbuch **1680 × 1264 px** quer, Konzertmappe **1654 × 2339 px** (A4 hoch); PNG, Graustufen. Seiten-Hash: SHA-256 hex klein über die gespeicherten Bytes.
- Dateien auf dem Server nur unter `data/pages/<page_id>.png`. Nutzertexte (Buch-, Marsch-, Gerätenamen) erscheinen **nie** in Dateipfaden — weder auf dem Server noch auf dem Gerät.
- Instrument-IDs `<Register>_<Stimme>` (z. B. `Horn_1`, `Klarinette_Es`); fester Katalog nur aus `shared/instruments.json`. Dazu eigene Stimmen der Kapelle mit vom Server vergebener ID `Eigen_<n>` (Name in der DB, App bekommt ihn über `/api/device/me` `labels`). Nur diese beiden ID-Formen gelangen in URLs und Pfade (App: `instrument_id_valid`).
- Musiker (`musicians`): Stimmen hängen am Musiker und gelten für alle seine Geräte; Gerät ohne Musiker = „Neues Gerät“, ohne Stimmen. Ein PocketBook bekommt nur Marschbücher, ein Tablet (`platform` `android`) auch Konzertmappen.
- Besetzungsvarianten (`lineups`): ein Buch ist mit höchstens einer verknüpft (NULL = alle Stimmen); sie begrenzt Raster, Hochladen und Geräte-Sync. Noten außerhalb bleiben gespeichert, nur ausgeblendet.
- Gerätedaten unter `/mnt/ext1/tutti/`, App heißt `tutti.app`. Tablet: App-interner Speicher `files/tutti/<stimme>/…`, nur Stimmen- und Seiten-IDs in Pfaden.
- Seiten-IDs werden nie wiederverwendet (`AUTOINCREMENT`; `restore` setzt den Zähler weiter): Markierungen auf dem Tablet hängen an ihnen.
- Markierungen sind persönlich und bleiben **nur auf dem Tablet**; der Server speichert und überträgt keine.
- Tablet-APK im Release immer mit demselben Schlüssel (Secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`; `docs/release.md`), sonst lassen sich Updates nicht installieren.
- Schema-Umstellung legt vorher einmalig `data/tutti.vor-v<N>.db` an.
- App: `-std=c99`, muss mit SDK_481 gcc 4.8.1 bauen; das SDK kommt nie ins Repo.
- Keine CDNs, keine base64-eingebetteten Bilder. Oberfläche deutsch, WCAG 2.1 AA, Text ≥ 4.5:1.
- Texte in Web und App nach `docs/wording.md`: ohne Anrede, kurz, immer dieselben Begriffe (Stimme, Marschbuch, Gerät, synchronisieren).
- Geräte senden `X-Tutti-Version`; die Release-exe bringt PocketBook-App und Tablet-APK mit (`android-dist/` beim Bauen).
- Neue Bibliothek in exe, Web, PocketBook- oder Tablet-App: in `licenses/components.json` samt Originaltext eintragen und `python tools/gen_licenses.py` ausführen (CI prüft exe und APK).
- PDFium (`images.py`) verträgt keine gleichzeitigen Aufrufe: nur unter der Sperre `_pdfium` verwenden, auch zum Freigeben.
- Pakete der Windows-exe haben feste Versionen in `server/constraints.txt`.
- Kein TLS, nur Heimnetz (bewusst).
- Fehler der API immer `{"error": {"code", "message"}}` (`docs/api.md`).

## Auth

- **Web**: Session-Login (`POST /api/auth/login`), 30 Tage. Ohne `data/auth.json` antworten Admin-Routen `503 not_configured`. Passwortwechsel erzeugt neues Session-Secret → alle abgemeldet. Max. 5 Fehlversuche je IP in 5 min, dann `429` + `Retry-After`.
- **Gerät**: `POST /api/device/register {serial, model, platform?}` → Token (nur der Hash wird gespeichert); danach `Authorization: Bearer`. Erneute Registrierung derselben Seriennummer macht das alte Token ungültig und löst die Zuordnung zum Musiker (Seriennummer ist kein Geheimnis).

## Geräteablauf

1. Sync ohne Token → App sucht den Server (Discovery, sonst gespeicherte Adresse) und registriert sich; Gerät erscheint im Web unter „Musiker › Neue Geräte“.
2. Admin ordnet das Gerät einem Musiker zu und weist dem Musiker Stimmen zu (auch eigene). Nächster Sync: `GET /api/device/me` → Auswahl nur aus diesen Stimmen (eine → automatisch); eigene Stimmen stehen in der PocketBook-App unter „Eigene Stimmen“.
3. Sync: `GET /api/device/manifest/<instrument>` → fehlende/geänderte Seiten laden (`*.part`, nach Prüfung des Hashes umbenennen), Manifest atomar ersetzen, dann veraltete Seiten löschen. Abbruch mittendrin: altes Manifest bleibt gültig.
4. `403 instrument_not_assigned` → zurück zur Instrumentauswahl (lokale Noten bleiben lesbar). `401 device_unknown` (Gerät im Web gelöscht) → Token verwerfen, neu registrieren, „Wartet auf Stimmen“; das nur am gespeicherten Server – ein fremder Tutti im WLAN ersetzt die Anmeldung nie (lokale Noten bleiben lesbar; das Tablet registriert sich im Hintergrund nie neu).

## PocketBook Era (U700)

1680×1264 Querformat; Tasten hoch/runter/Home; Touch über `EVT_POINTERUP`. Nach Standby `EVT_FOREGROUND`/`EVT_SHOW`/`EVT_REPAINT` → neu zeichnen. Geräteabhängiges steckt im Geräteprofil (`device.c`), weitere Modelle brauchen nur ein Profil. Bildcache: 3 Slots (aktuelle, nächste, vorige Seite). Testablauf am Gerät: `docs/device-test.md`.

## Arbeitsweise

- Conventional Commits; nach jeder abgeschlossenen Änderung committen **und** pushen.
- Design System „Tutti“ (claude.ai-Artefakt https://claude.ai/artifact/1ceWpoBamutMgjZPTAqVRD) bei jeder Änderung an Tokens, Formen, Abständen, Schrift, Wortlaut-Regeln oder Komponenten-Mustern in derselben Arbeit mit aktualisieren (tokens.json, components/bundle.css, README, betroffene Komponenten).
- Neue Funktionen testgetrieben; CI (`ci.yml`) muss grün sein: catalog, server, server-exe, web, app-host, app-cross, android.
- Release: `VERSION` auf `main` ändern und pushen → `release.yml` baut das Release `v$VERSION` (oder Actions → Release → Run workflow; `docs/release.md`).
- Repo: https://github.com/kastl0525/tutti (MIT). Geplante Einreichung beim Juventus Music Award 2027.

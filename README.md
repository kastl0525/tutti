# Tutti — Brass Band Sheet Music Server

> 🇩🇪 [Deutsche Version](README.de.md)

A self-hosted system for distributing sheet music to brass band musicians. The conductor manages scores in the browser; musicians sync their own part to a PocketBook e-reader (tested on the PocketBook Era) and/or an Android tablet.

![Tutti logo](docs/brand/tutti-logo.svg)

## Features

- **Web interface** for books, marches, order (drag & drop or keyboard) and display numbers
- **Built-in image editor**: crop, rotate, brightness, contrast, sharpen, black & white; PDF import
- **PocketBook app**: book grid, march list, page turning, numpad quick select, brightness
- **Sync by manifest**: only changed pages are downloaded, checked by SHA-256; an interrupted sync keeps the old state
- **Lineups** per march book (e.g. "Church", "Small band") and the band's **own parts** beyond the 30 standard parts; a book shows, accepts and distributes only the parts of its lineup
- **Musicians** with their parts and devices: devices register themselves and are assigned to a musician in the web UI; the musician's parts apply to PocketBook and tablet alike. Tiles or list with search and filters
- **Concert folders** for concerts and rehearsals (pieces in A4 portrait, numbered), tablet only
- **Tablet app (Android)**: march books and concert folders, page turning by swipe, tap or pedal, two pages in landscape, pinch zoom, personal markings that stay on the tablet (pen, highlighter, eraser, musical symbols, text) ([docs/android.md](docs/android.md))
- **One-click PocketBook install** over USB from the web UI: app with its own icon, home-screen bottom bar, band logo as sleep and power-off image
- **Automatic server discovery** in the local network (UDP)
- Login with brute-force throttling, daily backups, dark mode, WCAG 2.1 AA

## Installation

Download from the [latest release](https://github.com/kastl0525/tutti/releases):

1. **Server (Windows)**: put `tutti-server-<version>-windows.exe` into a folder of its own (e.g. `C:\tutti`). Data is stored next to it.
2. Start the exe by double-click. On first start the Tutti window asks for a web password.
3. Allow it for **private networks** in the Windows firewall (TCP 5000, UDP 5001 and 47801). The window shows the web address; when closed, Tutti keeps running as an icon next to the clock.
4. **PocketBook**: connect it by USB to the server PC and click *Install Tutti* under *Musiker* in the web UI (installs the app with its own icon and puts it in the home screen's bottom bar). Eject, restart the e-reader, open Tutti and tap *Jetzt synchronisieren*. (Manual alternative: copy `tutti.app` from `tutti-<version>-pocketbook.zip` into `applications/`.) The device then appears under *Musiker › Neue Geräte* in the web UI: assign it to a musician, give the musician their parts and sync again.
5. **Tablet (Android)**: download `tutti-<version>-android.apk` to the tablet, install it and open Tutti; the tablet appears under *Musiker › Neue Geräte* as well.

Details: [docs/release.md](docs/release.md).

**Backup and autostart:** in the web UI under *Einstellungen*; restoring and details in [docs/backup.md](docs/backup.md) (German).

**Code signing policy:** [CODE_SIGNING.md](CODE_SIGNING.md) (team roles, what is signed, privacy). The Windows server is currently not signed, so Windows SmartScreen shows an "unknown publisher" warning — choose *More info → Run anyway*.

## Repository

| Folder | Content |
|---|---|
| `server/` | Python package `tutti_server` (Flask, SQLite), shipped as Windows exe |
| `web/` | Svelte + Vite web interface |
| `app/` | PocketBook app in C99 (PocketBook SDK 4.8.1) |
| `android/` | Tablet app in Kotlin and Jetpack Compose |
| `shared/` | Instrument catalogue used by all parts |
| `docs/` | Architecture, API, discovery protocol, device test, release |

Development commands are in [CLAUDE.md](CLAUDE.md). Every push runs the tests in GitHub Actions; every version tag builds a release.

## Sheet music and copyright

Tutti is only a tool, like a scanner. The band is responsible for what it uploads: only sheet music it may use digitally, e.g. public-domain works, its own arrangements, digitally purchased or licensed editions, or publisher's music with the publisher's permission. Tutti runs on the band's own PC and sends no data to third parties.

## License

MIT — see [LICENSE](LICENSE). Bundled third-party components and their licenses: [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).

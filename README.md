# Tutti — Brass Band Sheet Music Server

> 🇩🇪 [Deutsche Version](README.de.md)

A self-hosted system for distributing sheet music to brass band musicians. The conductor manages scores in the browser; musicians sync their own part to a PocketBook e-reader (tested on the PocketBook Era).

![Tutti logo](docs/brand/tutti-logo.svg)

## Features

- **Web interface** for books, marches, order (drag & drop or keyboard) and display numbers
- **Built-in image editor**: crop, rotate, brightness, contrast, sharpen, black & white; PDF import
- **PocketBook app**: book grid, march list, page turning, numpad quick select, brightness
- **Sync by manifest**: only changed pages are downloaded, checked by SHA-256; an interrupted sync keeps the old state
- **Lineups** per march book (e.g. "Church", "Small band") and the band's **own parts** beyond the 30 standard parts; a book shows, accepts and distributes only the parts of its lineup
- **Devices** register themselves, get instruments assigned in the web UI, and can be removed again
- **One-click PocketBook install** over USB from the web UI: app with its own icon, home-screen bottom bar, band logo as sleep and power-off image
- **Automatic server discovery** in the local network (UDP)
- Login with brute-force throttling, daily backups, dark mode, WCAG 2.1 AA

## Installation

Download from the [latest release](https://github.com/kastl0525/tutti/releases):

1. **Server (Windows)**: put `tutti-server-<version>-windows.exe` into a folder of its own (e.g. `C:\tutti`). Data is stored next to it.
2. Set the web password once: `tutti-server.exe set-password`
3. Start the exe by double-click and allow it for **private networks** in the Windows firewall (TCP 5000, UDP 5001 and 47801). The console shows the web address.
4. **PocketBook**: connect it by USB to the server PC and click *Install Tutti* under *Devices* in the web UI (installs the app with its own icon and puts it in the home screen's bottom bar). Eject, restart the e-reader, open Tutti and press *Sync*. (Manual alternative: copy `tutti.app` from `tutti-<version>-pocketbook.zip` into `applications/`.) The device then appears under *Devices* in the web UI — assign its instruments and sync again.

Details: [docs/release.md](docs/release.md).

**Code signing policy:** [CODE_SIGNING.md](CODE_SIGNING.md) (team roles, what is signed, privacy). Free code signing for the Windows server via the SignPath Foundation is applied for; until then Windows SmartScreen shows an "unknown publisher" warning — choose *More info → Run anyway*.

## Repository

| Folder | Content |
|---|---|
| `server/` | Python package `tutti_server` (Flask, SQLite), shipped as Windows exe |
| `web/` | Svelte + Vite web interface |
| `app/` | PocketBook app in C99 (PocketBook SDK 4.8.1) |
| `shared/` | Instrument catalogue used by all three parts |
| `docs/` | Architecture, API, discovery protocol, device test, release |

Development commands are in [CLAUDE.md](CLAUDE.md). Every push runs the tests in GitHub Actions; every version tag builds a release.

## License

MIT — see [LICENSE](LICENSE).

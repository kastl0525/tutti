# Code signing policy

> 🇩🇪 Deutsche Fassung weiter unten.

Status: **applied for** at the SignPath Foundation (not yet active). Until approval, the Windows server is published unsigned and Windows SmartScreen warns about an "unknown publisher".

Once approved:

> Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## What is signed

Only the Windows server `tutti-server-<version>-windows.exe` from the [GitHub releases](https://github.com/kastl0525/tutti/releases) of this repository. It is built exclusively by GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml)) from the public source code at the release commit; nothing is built or signed on a personal computer. The PocketBook app (`tutti.app`) runs on an e-reader and is not Authenticode-signed.

The executable carries product name `Tutti` and the version from [`VERSION`](VERSION) in its version information. Every release lists SHA-256 checksums in `SHA256SUMS.txt`.

## Team roles

Tutti is maintained by a single person:

| Role | Member |
|---|---|
| Author (committer) | [kastl0525](https://github.com/kastl0525) |
| Reviewer | [kastl0525](https://github.com/kastl0525) — reviews every change proposed by others (pull requests) |
| Approver | [kastl0525](https://github.com/kastl0525) — approves each signing request manually |

All members use multi-factor authentication for GitHub and SignPath.

## Privacy

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

Tutti runs only in the band's own local network: the server stores sheet music, device registrations and settings in its own folder (`data/`), and PocketBooks fetch notes from this server only. There is no telemetry, no update check and no connection to the internet. The server announces itself in the local network (UDP 5002) so that e-readers can find it.

## Changes to devices

The server changes nothing on the Windows system beyond its own folder. On a PocketBook connected by USB it writes files **only when the user clicks "Install" in the web interface**, after explaining what will be written: the app, its icons and the e-reader's home-screen configuration (and, if chosen, the band logo as sleep/power-off image). The previous configuration files are backed up as `*.vor-tutti` first ([docs/pocketbook-install.md](docs/pocketbook-install.md)). Deleting the app and restoring the backups undoes the installation.

---

## Deutsch

Status: bei der SignPath Foundation **beantragt** (noch nicht aktiv). Bis zur Freigabe erscheint der Windows-Server unsigniert, und Windows SmartScreen warnt vor einem „unbekannten Herausgeber“. Nach der Freigabe gilt: *Free code signing provided by SignPath.io, certificate by SignPath Foundation.*

- **Signiert wird** nur `tutti-server-<version>-windows.exe` aus den GitHub-Releases, ausschließlich von GitHub Actions aus dem öffentlichen Quellcode gebaut.
- **Rollen:** Autor, Prüfer und Freigeber ist [kastl0525](https://github.com/kastl0525); jede Signatur wird von Hand freigegeben. Alle nutzen Zwei-Faktor-Anmeldung bei GitHub und SignPath.
- **Datenschutz:** Das Programm überträgt keine Informationen an andere vernetzte Systeme, außer der Nutzer oder Betreiber verlangt es ausdrücklich. Tutti läuft nur im eigenen Heimnetz, ohne Telemetrie, ohne Update-Prüfung, ohne Internetverbindung.
- **Änderungen an Geräten:** Auf ein per USB angeschlossenes PocketBook schreibt der Server nur nach Klick auf „Installieren“ im Web, mit Sicherung der bisherigen Dateien (`*.vor-tutti`).

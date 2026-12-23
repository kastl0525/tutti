# Code signing policy

> 🇩🇪 Deutsche Fassung weiter unten.

Status: the Windows server is currently **not signed**. Windows SmartScreen therefore warns about an "unknown publisher" when it is started for the first time; choose *More info → Run anyway*, or tick *Unblock* in the file's properties before starting it. Compare the download with `SHA256SUMS.txt` from the release to make sure it is unchanged.

An application to the SignPath Foundation (free code signing for open source projects) was declined in December 2026 because the project is not yet widely used; it may be resubmitted later. This policy describes how signing will work then; with SignPath the attribution will read: "Free code signing provided by SignPath.io, certificate by SignPath Foundation".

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

Tutti runs only in the band's own local network: the server stores sheet music, device registrations and settings in its own folder (`data/`), and PocketBooks and tablets fetch notes from this server only. There is no telemetry, no update check and no connection to the internet. The server announces itself in the local network (UDP 5002) so that the devices can find it.

## Changes to devices

The server changes nothing on the Windows system beyond its own folder, with one exception: if the user switches on autostart, it puts `Tutti-Server.cmd` into that user's Startup folder; switching autostart off removes it. On a PocketBook connected by USB it writes files **only when the user clicks "Install" in the web interface**, after explaining what will be written: the app, its icons and the e-reader's home-screen configuration (and, if chosen, the band logo as sleep/power-off image). The previous configuration files are backed up as `*.vor-tutti` first ([docs/pocketbook-install.md](docs/pocketbook-install.md)). Deleting the app and restoring the backups undoes the installation.

---

## Deutsch

Status: Der Windows-Server ist derzeit **nicht signiert**. Windows SmartScreen warnt deshalb beim ersten Start vor einem „unbekannten Herausgeber“: „Weitere Informationen → Trotzdem ausführen“ wählen oder vorher in den Eigenschaften der Datei „Zulassen“ anhaken. Mit `SHA256SUMS.txt` aus dem Release lässt sich prüfen, dass die Datei unverändert ist. Eine Bewerbung bei der SignPath Foundation wurde im Dezember 2026 abgelehnt, weil das Projekt noch nicht weit verbreitet ist; sie kann später erneut eingereicht werden.

- **Signiert wird** nur `tutti-server-<version>-windows.exe` aus den GitHub-Releases, ausschließlich von GitHub Actions aus dem öffentlichen Quellcode gebaut.
- **Rollen:** Autor, Prüfer und Freigeber ist [kastl0525](https://github.com/kastl0525); jede Signatur wird von Hand freigegeben. Alle nutzen Zwei-Faktor-Anmeldung bei GitHub und SignPath.
- **Datenschutz:** Das Programm überträgt keine Informationen an andere vernetzte Systeme, außer der Nutzer oder Betreiber verlangt es ausdrücklich. Tutti läuft nur im eigenen Heimnetz, ohne Telemetrie, ohne Update-Prüfung, ohne Internetverbindung.
- **Änderungen am PC:** Außerhalb des eigenen Ordners legt Tutti nur `Tutti-Server.cmd` in den Autostart-Ordner des Benutzers, und nur, wenn er den Autostart einschaltet; Ausschalten entfernt die Datei.
- **Änderungen an Geräten:** Auf ein per USB angeschlossenes PocketBook schreibt der Server nur nach Klick auf „Installieren“ im Web, mit Sicherung der bisherigen Dateien (`*.vor-tutti`).

# Release und Installation

## Server (Windows)

Jedes Release auf GitHub enthält `tutti-server-<version>-windows.exe` – eine einzelne Datei, Python muss nicht installiert sein.

1. Einen Ordner anlegen, z. B. `C:\tutti`, und die `.exe` dorthin kopieren. Datenbank, Notenbilder (`data\`), Backups (`backups\`) und Temp-Dateien landen **neben der exe**.
2. Einmalig das Web-Passwort setzen – in einer Eingabeaufforderung im Ordner:
   ```cmd
   tutti-server.exe set-password
   ```
   Benutzername (Standard `kapellmeister`) und Passwort (mindestens 8 Zeichen) eingeben. Ein späterer Passwortwechsel meldet alle Browser ab.
3. Server per Doppelklick auf die exe starten. Das Konsolenfenster zeigt Version, Adressen der Web-Oberfläche und einen Hinweis, falls noch kein Passwort gesetzt ist. Beenden mit Strg+C oder Fenster schließen.
4. Beim ersten Start fragt die Windows-Firewall nach: **Private Netzwerke erlauben**. Benötigt werden eingehend:
   - TCP **5000** (Web-Oberfläche und Geräte-Sync)
   - UDP **5001** (Server-Erkennung: Anfrage der PocketBooks)
   - UDP **5002** wird nur ausgehend gesendet (Ankündigung) und braucht auf dem PC keine Freigabe.
5. Optional `tutti.toml` neben die exe legen, um den angezeigten Servernamen zu ändern:
   ```toml
   server_name = "MK Seeham"
   ```

Prüfen, ob alles gebündelt ist: `tutti-server.exe selftest` (Exit-Code 0).

Backups: täglich und bei jedem Start ein Zip in `backups\` (Datenbank + Notenbilder), die letzten 7 bleiben.

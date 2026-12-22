# Release und Installation

## Server (Windows)

Jedes Release auf GitHub enthält `tutti-server-<version>-windows.exe` – eine einzelne Datei, Python muss nicht installiert sein.

1. Einen Ordner anlegen, z. B. `C:\tutti`, und die `.exe` dorthin kopieren. Datenbank, Notenbilder (`data\`), Backups (`backups\`) und Temp-Dateien landen **neben der exe**.
2. Die exe per Doppelklick starten. Es öffnet sich das Tutti-Fenster; beim ersten Start fragt es nach Benutzername (Standard `kapellmeister`) und Passwort (mindestens 8 Zeichen) für die Weboberfläche. Später ändern: `tutti-server.exe set-password` öffnet dasselbe Feld (meldet alle Browser ab).
3. Das Fenster zeigt, ob Tutti läuft, die Web-Adresse, *Weboberfläche öffnen* und *Beenden*, dazu Autostart, Protokoll (`logs\tutti.log`) und Datenordner. Schließen versteckt es nur: Tutti läuft als Symbol neben der Uhr weiter (Doppelklick öffnet das Fenster, Rechtsklick › Beenden). Ein zweiter Doppelklick auf die exe öffnet nur die Weboberfläche. Für Fehlersuche: `tutti-server.exe --konsole` startet ohne Fenster mit Ausgaben in der Eingabeaufforderung.
4. Beim ersten Start fragt die Windows-Firewall nach: **Private Netzwerke erlauben**. Benötigt werden eingehend:
   - TCP **5000** (Web-Oberfläche und Geräte-Sync)
   - UDP **5001** und **47801** (Server-Erkennung: Anfrage der PocketBooks; einer der beiden genügt)
   - UDP **5002** wird nur ausgehend gesendet (Ankündigung) und braucht auf dem PC keine Freigabe.
5. Optional `tutti.toml` neben die exe legen, um den angezeigten Servernamen zu ändern:
   ```toml
   server_name = "MK Seeham"
   ```

Prüfen, ob alles gebündelt ist: `tutti-server.exe selftest` (Exit-Code 0).

Backups: täglich ein Zip in `backups\` (Datenbank + Notenbilder), die letzten 7 Tage bleiben (`docs/backup.md`).

## PocketBook-App installieren

1. PocketBook per USB an den Server-PC hängen und im Web unter *Musiker › Tutti auf ein PocketBook installieren* auf *Tutti installieren* klicken (App, Symbol, Bodenleiste; `docs/pocketbook-install.md`). Danach auswerfen und neu starten. Von Hand geht es auch: `tutti.app` aus `tutti-<version>-pocketbook.zip` nach `applications/` kopieren.
2. Am Gerät unter „Anwendungen" Tutti starten. Beim ersten Sync registriert sich das Gerät; im Web unter „Musiker“ das Gerät einem Musiker zuordnen und ihm Stimmen zuweisen, dann erneut synchronisieren.
3. Gerätedaten liegen unter `/mnt/ext1/tutti/`.

Testablauf am echten Gerät: `docs/device-test.md`.

## Release erstellen (für Entwickler)

1. `VERSION` auf die neue Version setzen (z. B. `2.1.0` oder `2.1.0-rc1`), `CHANGELOG.md` ergänzen, auf `main` committen und pushen.
2. Ändert sich `VERSION` auf `main` und gibt es den Tag `v$(cat VERSION)` noch nicht, baut `.github/workflows/release.yml` das Release automatisch. Alternativ in GitHub unter *Actions → Release → Run workflow* von Hand starten oder einen Tag `vX.Y.Z[-rcN]` pushen, der genau zu `VERSION` passt.
3. Das Release enthält
   - `tutti-server-<version>-windows.exe` (vorher per Selbsttest geprüft)
   - `tutti-<version>-pocketbook.zip` (enthält `tutti.app` und die Lizenzübersicht, vorher Host-Tests; dieselbe App steckt auch in der exe)
   - `tutti-<version>-android.apk` (Tablet-App; dieselbe steckt auch in der exe)
   - `THIRD_PARTY_LICENSES.txt` (Lizenzen der fremden Bestandteile)
   - `SHA256SUMS.txt` (prüfen mit `sha256sum -c SHA256SUMS.txt`)
   und Notizen aus den Conventional Commits seit dem letzten Tag. Versionen mit `-rcN` werden als Pre-Release markiert. Gibt es das Release schon, macht der Workflow nichts.

Die App-Toolchain (PocketBook SDK_481, `arm-obreey-linux-gnueabi-gcc` 4.8.1) lädt `app/scripts/fetch_sdk.sh` als Sparse-Clone von `github.com/blchinezu/pocketbook-sdk` (gepinnter Commit); lokal: `app/scripts/fetch_sdk.sh && make -C app`.

### Lizenzen fremder Bestandteile

`licenses/components.json` nennt jeden mitgelieferten fremden Bestandteil, die Texte liegen in `licenses/texts/`. `python tools/gen_licenses.py` erzeugt daraus die drei Übersichten (exe, PocketBook, Tablet). CI und Release brechen ab, wenn exe, APK oder Weboberfläche etwas enthalten, das dort fehlt (geprüft werden Python-Pakete und DLLs, alle Klassen der APK, alle gebündelten npm-Pakete und `app/vendor/`): dann Bestandteil und Originaltext ergänzen und neu erzeugen.

### Schlüssel der Tablet-App

Android installiert ein Update nur, wenn es mit demselben Schlüssel signiert ist wie die vorhandene App. Der Release-Workflow liest ihn aus zwei Secrets (GitHub › *Settings › Secrets and variables › Actions*) und bricht ohne sie ab:

- `ANDROID_KEYSTORE_BASE64`: die Schlüsseldatei als Base64
- `ANDROID_KEYSTORE_PASSWORD`: ihr Passwort

Einmalig erzeugen (JDK nötig, Alias muss `tutti` heißen):

```sh
keytool -genkeypair -keystore tutti.keystore -storetype PKCS12 -alias tutti -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=Tutti"
base64 -w0 tutti.keystore > tutti.keystore.base64
```

Datei und Passwort sicher aufbewahren und nie ins Repo legen. Geht der Schlüssel verloren, müssen alle Tablets die App einmal neu installieren.

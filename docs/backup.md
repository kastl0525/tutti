# Sicherung, Wiederherstellen, Autostart

## Tägliches Backup

Der Server sichert einmal am Tag (beim ersten Start des Tages, im Dauerbetrieb kurz nach Mitternacht) Datenbank und Notenseiten als Zip in `backups\tutti-<datum>-<zeit>.zip` neben der exe. Es bleiben die letzten sieben Tage mit Backup (je Tag das neueste) und zusätzlich die letzten sieben Backups. Anmeldung (`data\auth.json`) ist nicht im Backup.

Scheitert ein Backup (z. B. Festplatte voll), steht der Grund in der Übersicht und unter *Sicherung*; der Server versucht es stündlich erneut.

Im Web unter **Einstellungen › Sicherung** stehen das letzte Backup und die Anzahl; *Jetzt sichern* macht sofort eines (z. B. vor einem größeren Umbau).

## Zweiter Ort

Liegen die Backups nur auf der Festplatte des PCs, sind bei einem Plattenschaden Noten und Backups weg. Deshalb unter **Einstellungen › Sicherung › Zweiter Ort** einen Ordner auf einem USB-Stick oder Netzlaufwerk eintragen, z. B. `E:\Tutti-Backup` oder `\\NAS\tutti`. Der Ordner muss schon existieren und beschreibbar sein.

Nach jedem Backup kopiert der Server das Zip dorthin; dort bleiben ebenso viele. Ist der Ort gerade nicht erreichbar (Stick abgezogen), bleibt das Backup auf dem PC, und die Übersicht zeigt „Kopie fehlgeschlagen“. Sobald der Ort wieder da ist, holt der laufende Server die Kopie des neuesten Backups innerhalb von zehn Minuten nach; das gilt auch für einen neu eingetragenen Ort.

## Wiederherstellen

1. Tutti beenden: im Tutti-Fenster *Beenden* (oder Symbol neben der Uhr › Beenden).
2. Im Ordner von Tutti eine Eingabeaufforderung öffnen (Adressleiste im Explorer: `cmd` eintippen, Enter).
3. `tutti-server.exe restore backups\tutti-20261221-030000.zip` (bzw. den Pfad zur Kopie am zweiten Ort). Warten, bis „Backup … wiederhergestellt.“ erscheint; bei vielen Noten dauert das ein paar Sekunden, die Eingabezeile ist schon vorher wieder da.
4. Tutti wieder starten.

Auf einem neuen PC geht es genauso: `tutti-server.exe` und das Backup in den neuen Ordner legen, Schritt 2 bis 4 ausführen. Beim ersten Start fragt Tutti nach einem neuen Passwort.

Ist die Datenbank beschädigt, nennt das Tutti-Fenster diesen Befehl mit der letzten Sicherung.

Der Befehl prüft das Zip (nur `tutti.db`, Seitenbilder und Kapellen-Logo, Datenbank unbeschädigt) und verschiebt die bisherigen Daten nach `data.vor-wiederherstellung-<zeit>`; nichts wird gelöscht. Anmeldung und Einstellung des zweiten Orts bleiben wie sie waren. Läuft der Server noch, bricht der Befehl ab, ohne etwas zu ändern.

Nach dem Wiederherstellen synchronisieren die Geräte ganz normal; Seiten, die es im älteren Stand nicht gibt, verschwinden dort. Geräte, die erst nach dem Backup dazukamen, melden sich neu an und müssen im Web wieder zugeordnet werden; ihre Noten bleiben bis dahin lesbar. Seiten-IDs springen nach dem Wiederherstellen um 100 000 weiter, damit keine alte ID wiederkommt (daran hängen die Markierungen auf den Tablets).

## Autostart

Unter **Einstellungen › Autostart** „Nach der Windows-Anmeldung starten“ anhaken (oder `tutti-server.exe autostart on`, ausschalten mit `off`). Tutti legt dazu `Tutti-Server.cmd` in den Autostart-Ordner des angemeldeten Benutzers und startet nach der Anmeldung als Symbol neben der Uhr; Administratorrechte sind nicht nötig. Wird die exe verschoben, den Autostart einmal aus- und wieder einschalten.

Damit Tutti nach einem Stromausfall ohne Zutun läuft, zusätzlich in Windows die automatische Anmeldung des Benutzers einrichten (Windows-Einstellung, nicht Teil von Tutti).

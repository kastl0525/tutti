# Tutti per USB auf ein PocketBook installieren

Im Web unter **Geräte › Tutti auf ein PocketBook installieren**. Das PocketBook muss per USB an dem PC hängen, auf dem der Server läuft (am Gerät „PC-Verbindung“ wählen); der Browser kann auch ein anderes Gerät sein.

## Was der Server erkennt

Ein Laufwerk gilt als PocketBook, wenn es `system/config/desktop/view.json` enthält – das ist der Nutzerspeicher (`/mnt/ext1`), den das Gerät per USB freigibt. Installiert wird nur auf Laufwerke, die der Server selbst so erkannt hat; die Oberfläche kann keinen beliebigen Pfad angeben.

## Was „Installieren“ schreibt

| Datei auf dem PocketBook | Inhalt |
|---|---|
| `applications/tutti.app` | die App aus dem Release (in der exe enthalten) |
| `applications/icons/tutti.bmp`, `tutti_f.bmp` | Symbol normal und ausgewählt, 122 × 122 px, 8-Bit-BMP (`tools/gen_pb_icons.py`) |
| `system/config/desktop/view.json` | Eintrag `U_Tutti` mit Pfad `/mnt/ext1/applications/tutti.app` und den beiden Symbolen; einmal der ersten Programmgruppe hinzugefügt (hat der Nutzer Tutti in eine andere Gruppe verschoben, bleibt es dort). Profile unter `system/profiles/<name>/config/desktop/` werden genauso behandelt. |
| `system/config/desktop/apps.json` | Bodenleiste der Startseite (abwählbar): `U_Tutti` ersetzt einen automatischen Eintrag `UR_tutti` an dessen Platz, sonst kommt Tutti an die erste Stelle. Fehlt die Datei, wird sie mit Tutti, Bibliothek, Einstellungen und Programme angelegt. |

Vor der ersten Änderung werden `view.json` und `apps.json` als `*.vor-tutti` gesichert (spätere Installationen überschreiben die Sicherung nicht). Alle Dateien werden über eine temporäre Datei ersetzt. Ist eine der JSON-Dateien nicht lesbar, bricht die Installation ab, bevor irgendetwas geschrieben ist.

Die Firmware liest beide Dateien nur beim Start: danach das PocketBook **sicher auswerfen und neu starten**. Sie trägt dann den Prüfwert der neuen `view.json` in `hash.txt` ein und behandelt sie als Nutzeränderung.

Rückgängig machen: `view.json.vor-tutti` und `apps.json.vor-tutti` zurück auf `view.json` bzw. `apps.json` kopieren, neu starten.

## API

```
GET  /api/pocketbook                          → {bundled, devices:[{root, label, app:"missing"|"outdated"|"current", icon, in_bar}]}
POST /api/pocketbook/install {root, add_to_bar=true} → {device}
     404 not_found (nicht angeschlossen) · 409 app_not_bundled · 409 install_failed (z. B. view.json unlesbar)
```

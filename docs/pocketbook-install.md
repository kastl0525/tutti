# Tutti per USB auf ein PocketBook installieren

Im Web unter **Musiker › Tutti auf ein PocketBook installieren**. Das PocketBook muss per USB an dem PC hängen, auf dem der Server läuft (am Gerät „PC-Verbindung“ wählen); der Browser kann auch ein anderes Gerät sein.

## Was der Server erkennt

Ein Laufwerk gilt als PocketBook, wenn es `system/config/desktop/view.json` enthält – das ist der Nutzerspeicher (`/mnt/ext1`), den das Gerät per USB freigibt. Installiert wird nur auf Laufwerke, die der Server selbst so erkannt hat; die Oberfläche kann keinen beliebigen Pfad angeben.

## Was „Installieren“ schreibt

| Datei auf dem PocketBook | Inhalt |
|---|---|
| `applications/tutti.app` | die App aus dem Release (in der exe enthalten) |
| `applications/icons/tutti.bmp`, `tutti_f.bmp` | Symbol normal und ausgewählt, 122 × 122 px, 8-Bit-BMP (`tools/gen_pb_icons.py`) |
| `system/config/desktop/view.json` | Eintrag `U_Tutti` mit Pfad `/mnt/ext1/applications/tutti.app` und den beiden Symbolen; einmal der ersten Programmgruppe hinzugefügt (hat der Nutzer Tutti in eine andere Gruppe verschoben, bleibt es dort). Profile unter `system/profiles/<name>/config/desktop/` werden genauso behandelt. |
| `system/config/desktop/apps.json` | Bodenleiste der Startseite (abwählbar): `U_Tutti` ersetzt einen automatischen Eintrag `UR_tutti` an dessen Platz, sonst kommt Tutti an die erste Stelle. Fehlt die Datei, wird sie mit Tutti, Bibliothek, Einstellungen und Programme angelegt. |
| `system/logo/offlogo/tutti_kapelle.bmp` | nur mit Häkchen „Kapellen-Logo als Ausschaltbild“: 1680 × 1264 px, 24-Bit-BMP. Das Logo steht in Graustufen in der Mitte (höchstens 1260 × 1040 px), alles andere hat die Farbe **#808040** (RGB 128/128/64). Diese Farbe zeigt die Firmware im Aus- und Schlafbild durchsichtig. Kanten werden hart geschnitten, damit keine Mischfarben mit #808040 entstehen. |
| `system/resources/<Theme>/taskmgr_lock_background.bmp` und `…_landscape.bmp` | nur mit Logo: **Standby-Bild**, das die Firmware beim Einschlafen über den Bildschirm legt. Hochformat 1264 × 1680, Querformat 1680 × 1264, 24-Bit-BMP, Hintergrund #808040. Das Logo steht unten rechts, höchstens 512 bzw. 620 px groß, 86/88 bzw. 113/118 px vom Rand (wie die Vorlagen der Era). `<Theme>` ist der Wert `theme=` aus `global.cfg` (Standard `Line`). |
| `system/config/global.cfg` (+ `global.cfg.back`) | nur mit Logo: Zeile `offlogo=tutti_kapelle`. Die Datei endet mit `#` und einer CRC32 (hex) über alles davor; der Server prüft die alte und schreibt die neue Prüfsumme. Stimmt die alte nicht, bricht er ab, bevor etwas geschrieben ist. |

Das Logo der Kapelle wird einmal im Web hochgeladen, als PNG mit transparentem Hintergrund (ein fertiges PocketBook-BMP mit #808040-Hintergrund geht auch). Bilder ohne durchsichtige Fläche werden abgelehnt. Gespeichert wird es zugeschnitten in Graustufen mit Alpha als `data/kapellen-logo.png` und im täglichen Backup mitgesichert. Der Dateiname auf dem Gerät ist fest, Nutzertexte kommen nicht in Pfade.

Vor der ersten Änderung werden `view.json`, `apps.json`, `global.cfg` und die beiden Standby-Bilder als `*.vor-tutti` gesichert (spätere Installationen überschreiben die Sicherung nicht). Alle Dateien werden über eine temporäre Datei ersetzt. Ist eine der JSON-Dateien nicht lesbar, bricht die Installation ab, bevor irgendetwas geschrieben ist.

Die Firmware liest beide Dateien nur beim Start: danach das PocketBook **sicher auswerfen und neu starten**. Sie trägt dann den Prüfwert der neuen `view.json` in `hash.txt` ein und behandelt sie als Nutzeränderung.

Rückgängig machen: die `*.vor-tutti`-Dateien zurück auf `view.json`, `apps.json` bzw. `global.cfg` (und `global.cfg.back`) kopieren, neu starten.

## API

```
GET    /api/pocketbook                         → {bundled, band_logo, devices:[{root, label, app:"missing"|"outdated"|"current", icon, in_bar, logo}]}
POST   /api/pocketbook/install {root, add_to_bar=true, set_logo=false} → {device}
       404 not_found (nicht angeschlossen) · 409 app_not_bundled · 409 no_logo · 409 install_failed (z. B. Prüfsumme unbekannt)
GET    /api/pocketbook/logo                    → image/png (404 ohne Logo)
PUT    /api/pocketbook/logo  multipart file    → {band_logo:true}   400 invalid_image
DELETE /api/pocketbook/logo                    → 204
```

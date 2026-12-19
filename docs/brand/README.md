# Tutti – Logo und Farben

**Wortmarke:** „tutti“ in Literata Bold. Ein Legatobogen spannt sich vom ersten t bis zum i und landet auf einer Achtelnote, die den i-Punkt ersetzt: alle spielen in einem Atemzug zusammen.

| Datei | Verwendung |
|---|---|
| `tutti-logo.svg` | Standard auf hellem Grund (Web-Kopfleiste, Dokumente) |
| `tutti-logo-dark.svg` | auf dunklem Grund / Dunkelmodus |
| `tutti-logo-mono.svg`, `tutti-logo-mono-600.png` | Graustufen, z. B. PocketBook (E-Ink) |
| `tutti-icon.svg`, `tutti-icon-512.png` | App-Symbol (i mit Achtelnote auf Moos) |
| `tutti-icon.ico` | Symbol der Windows-exe (16–256 px, in `server/tutti-server.spec` eingebunden) |
| `favicon-32.png`, `apple-touch-icon.png` | Browser-Symbole (auch in `web/public/`) |
| `tutti-logo-1200.png` | Rastergrafik für Präsentationen, Einreichungen |

## Farben

| Name | Hex | Rolle |
|---|---|---|
| Moos | `#34502a` | Hauptfarbe, Schrift des Logos, Buttons |
| Senf | `#c8941b` | Bogen und Note im Logo auf hellem Grund |
| Senf hell | `#ecbd4c` | Bogen/Note auf dunklem Grund, Marsch-Nummernplaketten |
| Wiese | `#f2f4ee` | Seitenhintergrund |
| Papier | `#ffffff` | Flächen |

Die vollständigen Oberflächen-Tokens (hell und dunkel, Kontrast per Test geprüft) stehen in `web/src/styles/tokens.css`.

## Regeln

- Wortmarke nicht verzerren, nicht umfärben außer in die Varianten oben; Mindesthöhe 20 px.
- Um das Logo herum mindestens die Höhe des Notenkopfs frei lassen.
- Die Oberfläche selbst nutzt Instrument Sans; Literata steckt nur im Logo (als Umrisse, keine Schriftdatei nötig).

Schrift: Literata, © The Literata Project Authors, SIL Open Font License 1.1. Die Wortmarke wurde aus den Glyphen-Umrissen erzeugt und von Hand um Bogen und Note ergänzt.

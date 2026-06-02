# Tutti — Blasmusik Notenserver

> 🇬🇧 [English version](README.md)

Ein selbst gehostetes System zur Notenverteilung in Blasmusikkapellen. Ein Windows Flask-Server verwaltet die Noten über ein Web-Interface; Musiker synchronisieren ihre Stimmen direkt auf ihr PocketBook E-Reader.

![Tutti Logo](static/tutti_logo.png)

## Funktionen

- **Web-Interface** für den Kapellmeister zur Verwaltung von Noten, Büchern und Stimmen
- **Drag & Drop Reihenfolge** der Märsche mit automatischer Nummerierung
- **Integrierter Bildeditor** — Zuschneiden, Drehen und Helligkeit anpassen vor dem Speichern
- **KI-gestützter Upload** — OCR (Tesseract) + LLaVA erkennen Marschname und Instrument automatisch
- **PocketBook-Sync** — Musiker laden nur geänderte Seiten herunter (Hash-basiert)
- **Geräteverwaltung** — welches Gerät gehört welchem Musiker und welcher Stimme

## Aufbau

```
tutti/
├── server.py          # Flask API + Bildeditor
├── database.py        # SQLite Schema-Setup
├── templates/
│   └── index.html     # Single-Page Web-Interface
├── static/            # Logo-Dateien
└── pocketbook/        # PocketBook Era C-App (in WSL kompiliert)
    ├── src/
    │   ├── main.c     # Haupt-App, UI, Views
    │   ├── marsch.c   # Buch/Marsch laden
    │   └── sync.c     # HTTP-Sync via libcurl
    ├── include/
    └── Makefile
```

## Voraussetzungen

### Server (Windows)
- Python 3.10+
- `pip install flask pillow pytesseract`
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) mit deutschem Sprachpaket
- [Ollama](https://ollama.com) mit `llava:7b` Modell (für KI-Upload)

### PocketBook App
- PocketBook Era U700 (Firmware U700.6.8.4183)
- WSL mit `arm-obreey-linux-gnueabi-gcc` 4.8.1
- PocketBook SDK 481 unter `~/pocketbook-sdk/SDK_481/`

## Installation

```cmd
git clone https://github.com/kastl0525/tutti.git
cd tutti
pip install flask pillow pytesseract
python database.py
python server.py
```

Der Server startet auf `http://0.0.0.0:5000`.

## Notenstruktur

Noten werden unter `marschmusik/` als PNG-Bilder gespeichert:

```
marschmusik/
└── {Instrument}_{Stimme}/
    └── {Buch}/
        └── {Marsch}/
            ├── seite_01.png
            └── seite_02.png
```

Beispiel: `marschmusik/Horn_1/Marschbuch/Böhmischer_Traum/seite_01.png`

## PocketBook App

### Kompilieren (WSL)
```bash
cd ~/marschnoten
make clean && make
cp ~/marschnoten/marschnoten.app /mnt/c/Users/<user>/Desktop/
```

### Einrichten
`marschnoten.app` auf das PocketBook kopieren und starten. Beim ersten Start die Server-IP in den Einstellungen eintragen.

### Synchronisierung
Die App vergleicht lokale Datei-Hashes mit dem Server und lädt nur geänderte Seiten herunter. `order.txt` und `labels.txt` steuern Reihenfolge und Anzeigenummern pro Buch.

## Besetzung

30 Stimmen in 10 Registern: Klarinette, Flöte, Fagott, Flügelhorn, Trompete, Horn, Posaune, Bass, Tenorhorn, Schlagwerk.

## Lizenz

Wird noch bekanntgegeben — geplante Open-Source-Veröffentlichung.

# Tutti — Brass Band Sheet Music Server

> 🇩🇪 [Deutsche Version](README.de.md)

A self-hosted system for distributing sheet music to brass band musicians. A Windows Flask server manages the scores via a web interface; musicians sync their parts directly to their PocketBook e-reader.

![Tutti Logo](static/tutti_logo.png)

## Features

- **Web interface** for the conductor to manage scores, books, and instrument parts
- **Drag & drop ordering** of marches with automatic numbering
- **Image editor** built in — crop, rotate, and adjust brightness before saving
- **AI-assisted upload** — OCR (Tesseract) + LLaVA identify the march name and instrument automatically
- **PocketBook sync** — musicians download only what changed (hash-based)
- **Device management** — track which device belongs to which musician and instrument

## Components

```
tutti/
├── server.py          # Flask API + image editor
├── database.py        # SQLite schema setup
├── templates/
│   └── index.html     # Single-page web interface
├── static/            # Logo assets
└── pocketbook/        # PocketBook Era C app (compiled in WSL)
    ├── src/
    │   ├── main.c     # Main app, UI, views
    │   ├── marsch.c   # Book/march loading
    │   └── sync.c     # HTTP sync via libcurl
    ├── include/
    └── Makefile
```

## Requirements

### Server (Windows)
- Python 3.10+
- `pip install flask pillow pytesseract`
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) with German language pack
- [Ollama](https://ollama.com) with `llava:7b` model (for AI upload)

### PocketBook App
- PocketBook Era U700 (firmware U700.6.8.4183)
- WSL with `arm-obreey-linux-gnueabi-gcc` 4.8.1
- PocketBook SDK 481 at `~/pocketbook-sdk/SDK_481/`

## Installation

```cmd
git clone https://github.com/kastl0525/tutti.git
cd tutti
pip install flask pillow pytesseract
python database.py
python server.py
```

The server starts at `http://0.0.0.0:5000`.

## Sheet Music Structure

Scores are stored under `marschmusik/` as PNG images:

```
marschmusik/
└── {Instrument}_{Part}/
    └── {Book}/
        └── {March}/
            ├── seite_01.png
            └── seite_02.png
```

Example: `marschmusik/Horn_1/Marschbuch/Böhmischer_Traum/seite_01.png`

## PocketBook App

### Build (WSL)
```bash
cd ~/marschnoten
make clean && make
cp ~/marschnoten/marschnoten.app /mnt/c/Users/<user>/Desktop/
```

### Deploy
Copy `marschnoten.app` to the PocketBook and launch it. On first start, configure the server IP in Settings.

### Sync
The app compares local file hashes against the server and downloads only changed pages. `order.txt` and `labels.txt` control march order and display numbers per book.

## Instruments

30 parts across 10 sections: Clarinet, Flute, Bassoon, Flugelhorn, Trumpet, Horn, Trombone, Bass, Tenor Horn, Percussion.

## License

To be announced — planned open source release.

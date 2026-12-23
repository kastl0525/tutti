#!/usr/bin/env python3
"""Testdaten für den Gerätetest (docs/device-test.md) als Tutti-Backup.

    python tools/gen_testdata.py <ordner>

Legt an: `tutti-testdaten.zip` (mit `tutti-server.exe restore` einspielen) und zum Hochladen
`Marsch neu.png` und `Konzertstueck neu.pdf`. Alle Noten sind ausgedacht; auf jeder Seite steht groß,
welche es ist. Die Seiten-IDs beginnen bei 500 001, damit Markierungen aus dem Test auf dem Tablet
nie auf Seiten der echten Kapelle landen.
"""
from __future__ import annotations

import io
import shutil
import sys
import tempfile
from pathlib import Path
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

from tutti_server.backup import run_backup
from tutti_server.config import ensure_dirs, load_settings
from tutti_server.db import Repos, connect, init_db
from tutti_server.images import to_png
from tutti_server.store import PageService, PageStore

FIRST_PAGE_ID = 500_001
MARSCH, KONZERT = (1680, 1264), (1654, 2339)
FONT = str(ROOT / "server/tutti_server/assets/InstrumentSans-SemiBold.ttf")
PARTS = {"Horn_1": "Horn 1", "Horn_2": "Horn 2", "Posaune_2": "Posaune 2"}

MARCHES = [  # Name, Nummer, Seiten
    ("Gruß aus Seeham", "1", 1), ("Kaiser's / Marsch", "31a", 1), ("Zweiseitiger Marsch", "7", 2),
    ("Übungsmarsch ohne Nummer", "", 1), ("Florians Marsch", "12", 1),
]
PIECES = [("Festliche Eröffnung", 1), ("Böhmischer Abend", 4), ("Langes Stück", 3)]


def sheet(size: tuple[int, int], title: str, line: str, seed: int, scan: bool = False) -> bytes:
    """Ausgedachte Noten; unter der untersten Zeile steht „letzte Zeile“. [scan]: Papierkorn, so groß wie echte Scans."""
    w, h = size
    r = Random(seed)
    img = Image.new("L", size, 255)
    d = ImageDraw.Draw(img)
    d.text((70, 36), title, fill=0, font=ImageFont.truetype(FONT, 58))
    d.text((70, 108), line, fill=60, font=ImageFont.truetype(FONT, 38))
    gap, top = 13, 215
    rows = 6 if w > h else 11
    step = (h - 80 - 4 * gap - top) / (rows - 1)
    for row in range(rows):
        y = round(top + row * step)
        for k in range(5):
            d.line((70, y + k * gap, w - 70, y + k * gap), fill=0, width=2)
        x = 130
        while x < w - 110:
            if r.random() < 0.12:
                d.line((x, y, x, y + 4 * gap), fill=0, width=3)
                x += 34
                continue
            ny = y + r.randrange(-1, 9) * gap // 2
            d.ellipse((x, ny - 6, x + 18, ny + 7), fill=0)
            d.line((x + 17, ny, x + 17, ny - 44), fill=0, width=3)
            x += r.choice((34, 44, 58))
        d.line((w - 70, y, w - 70, y + 4 * gap), fill=0, width=5)
        if row == rows - 1:
            d.text((70, y + 4 * gap + 6), "letzte Zeile", fill=90, font=ImageFont.truetype(FONT, 26))
    if scan:
        grain = Image.frombytes("L", (w // 4, h // 4), bytes(r.randrange(8) for _ in range((w // 4) * (h // 4))))
        img = ImageChops.subtract(img, grain.resize(size, Image.Resampling.NEAREST))
    return to_png(img)


def fill(settings) -> None:
    conn = connect(settings.db_path)
    try:
        init_db(conn)
        conn.execute("DELETE FROM sqlite_sequence WHERE name = 'pages'")
        conn.execute("INSERT INTO sqlite_sequence(name, seq) VALUES ('pages', ?)", (FIRST_PAGE_ID - 1,))
        repos = Repos(conn)
        pages = PageService(repos, PageStore(settings.data_dir))
        seed = 0

        def part(march, instrument: str, name: str, count: int, size: tuple[int, int], scan: bool = False) -> None:
            nonlocal seed
            for n in range(1, count + 1):
                seed += 1
                number = f"Nr. {march.label} · " if march.label else ""
                line = f"{name} · {number}Seite {n} von {count}"
                pages.add(march.id, instrument, sheet(size, march.name, line, seed, scan))

        def march(book, name: str, label: str):
            m = repos.marches.create(book.id, name)
            return repos.marches.update(m.id, label=label)

        accordion = repos.instruments.create("Akkordeon", "sonstige")

        small = repos.books.create("Marschbuch Test")
        for name, label, count in MARCHES:
            m = march(small, name, label)
            for iid, pname in PARTS.items():
                part(m, iid, pname, count, MARSCH)

        big = repos.books.create("Großes Marschbuch (viele Seiten)")
        for i in range(1, 121):
            part(march(big, f"Marsch Nummer {i}", str(i)), "Posaune_2", "Posaune 2", 1, MARSCH, scan=True)

        # Erst alle Noten, dann die Besetzung: Horn 2 hat Noten, gehört aber nicht dazu
        church = repos.books.create("Kirche Test")
        for i, name in enumerate(("Prozessionsmarsch", "Andacht"), 1):
            m = march(church, name, str(i))
            for iid, pname in (("Horn_1", "Horn 1"), ("Horn_2", "Horn 2"), (accordion.id, "Akkordeon")):
                part(m, iid, pname, 1, MARSCH)
        lineup = repos.lineups.create("Kirche", ["Horn_1", accordion.id])
        repos.books.set_lineup(church.id, lineup.id)

        concert = repos.books.create("Konzert Test", kind="konzert")
        for i, (name, count) in enumerate(PIECES, 1):
            m = march(concert, name, str(i))
            for iid, pname in PARTS.items():
                part(m, iid, pname, count, KONZERT)

        for name, instruments in (
            ("Test A", ["Horn_1"]),
            ("Test B", ["Horn_1", "Posaune_2"]),
            ("Test C", ["Horn_2", accordion.id]),
        ):
            repos.musicians.set_instruments(repos.musicians.create(name).id, instruments)
    finally:
        conn.close()


def main(target: str) -> int:
    out = Path(target)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        settings = load_settings(Path(tmp))
        ensure_dirs(settings)
        fill(settings)
        shutil.copyfile(run_backup(settings), out / "tutti-testdaten.zip")
    (out / "Marsch neu.png").write_bytes(sheet(MARSCH, "NEUE FASSUNG", "zum Hochladen und Ersetzen", 9001))
    first, second = (
        Image.open(io.BytesIO(sheet(KONZERT, "NEUE FASSUNG", f"zum Hochladen · Seite {n} von 2", 9100 + n))) for n in (1, 2)
    )
    first.save(out / "Konzertstueck neu.pdf", save_all=True, append_images=[second], resolution=200)
    for f in sorted(out.iterdir()):
        print(f"{f.name}: {f.stat().st_size // 1000} kB")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))

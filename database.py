import sqlite3, os, hashlib
from config import DB_PATH, BASE

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS marschbuecher (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            erstellt_am TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS maersche (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            buch_id       INTEGER NOT NULL REFERENCES marschbuecher(id),
            name          TEXT NOT NULL,
            reihenfolge   INTEGER DEFAULT 0,
            anzeigenummer TEXT DEFAULT '',
            erstellt_am   TEXT DEFAULT (datetime('now')),
            UNIQUE(buch_id, name)
        );

        CREATE TABLE IF NOT EXISTS stimmen (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            marsch_id    INTEGER NOT NULL REFERENCES maersche(id),
            instrument   TEXT NOT NULL,
            datei_name   TEXT NOT NULL,
            datei_pfad   TEXT NOT NULL,
            seite        INTEGER DEFAULT 1,
            hash         TEXT,
            ki_konfidenz REAL DEFAULT 0.0,
            erstellt_am  TEXT DEFAULT (datetime('now')),
            UNIQUE(marsch_id, instrument, datei_name)
        );

        CREATE TABLE IF NOT EXISTS geraete (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            seriennummer TEXT NOT NULL,
            instrument   TEXT NOT NULL DEFAULT '',
            name         TEXT,
            letzter_sync TEXT,
            UNIQUE(seriennummer, instrument)
        );

        CREATE TABLE IF NOT EXISTS geraete_instrumente (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            seriennummer TEXT NOT NULL,
            instrument   TEXT NOT NULL,
            UNIQUE(seriennummer, instrument)
        );

        CREATE INDEX IF NOT EXISTS idx_maersche_buch    ON maersche(buch_id);
        CREATE INDEX IF NOT EXISTS idx_stimmen_marsch   ON stimmen(marsch_id, instrument);
        CREATE INDEX IF NOT EXISTS idx_geraete_serial   ON geraete(seriennummer);
        CREATE INDEX IF NOT EXISTS idx_geraete_instr    ON geraete_instrumente(seriennummer);
    """)
    conn.commit()
    conn.close()

# Shared ORDER BY expression — single source of truth
REIHENFOLGE_ORDER = "CASE WHEN reihenfolge=0 THEN 999999 ELSE reihenfolge END ASC, name ASC"

def sync_from_filesystem():
    """Sync filesystem → DB. New structure: BASE/instrument/buch/marsch/file"""
    conn = get_db()
    c = conn.cursor()
    if not os.path.isdir(BASE):
        conn.close()
        return
    for instr in sorted(os.listdir(BASE)):
        instr_path = os.path.join(BASE, instr)
        if not os.path.isdir(instr_path):
            continue
        for buch in sorted(os.listdir(instr_path)):
            buch_path = os.path.join(instr_path, buch)
            if not os.path.isdir(buch_path):
                continue
            c.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
            buch_id = c.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()[0]
            for marsch in sorted(os.listdir(buch_path)):
                marsch_path = os.path.join(buch_path, marsch)
                if not os.path.isdir(marsch_path):
                    continue
                c.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_id, marsch))
                marsch_id = c.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_id, marsch)).fetchone()[0]
                dateien = sorted(f for f in os.listdir(marsch_path) if f.lower().endswith(('.png','.jpg','.jpeg')))
                for i, datei in enumerate(dateien):
                    full = os.path.join(marsch_path, datei)
                    try:
                        with open(full, 'rb') as fh:
                            h = hashlib.md5(fh.read()).hexdigest()
                    except OSError:
                        h = ""
                    c.execute("""
                        INSERT INTO stimmen
                            (marsch_id, instrument, datei_name, datei_pfad, seite, hash)
                        VALUES (?,?,?,?,?,?)
                        ON CONFLICT(marsch_id, instrument, datei_name)
                        DO UPDATE SET datei_pfad=excluded.datei_pfad, seite=excluded.seite, hash=excluded.hash
                    """, (marsch_id, instr, datei, full, i+1, h))
    conn.commit()
    conn.close()

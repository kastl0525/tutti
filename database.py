import sqlite3
import os

DB_PATH = r"C:\tutti\noten.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS marschbuecher (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            erstellt_am TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS maersche (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            buch_id     INTEGER NOT NULL REFERENCES marschbuecher(id),
            name        TEXT NOT NULL,
            reihenfolge INTEGER DEFAULT 0,
            anzeigenummer TEXT DEFAULT '',
            erstellt_am TEXT DEFAULT (datetime('now')),
            UNIQUE(buch_id, name)
        );

        CREATE TABLE IF NOT EXISTS stimmen (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            marsch_id     INTEGER NOT NULL REFERENCES maersche(id),
            instrument    TEXT NOT NULL,
            datei_name    TEXT NOT NULL,
            datei_pfad    TEXT NOT NULL,
            seite         INTEGER DEFAULT 1,
            hash          TEXT,
            ki_konfidenz  REAL DEFAULT 0.0,
            erstellt_am   TEXT DEFAULT (datetime('now')),
            UNIQUE(marsch_id, instrument, datei_name)
        );

        CREATE TABLE IF NOT EXISTS geraete (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            seriennummer  TEXT NOT NULL,
            instrument    TEXT NOT NULL,
            name          TEXT,
            letzter_sync  TEXT,
            UNIQUE(seriennummer, instrument)
        );

        CREATE TABLE IF NOT EXISTS sync_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            geraet_id   INTEGER REFERENCES geraete(id),
            stimme_id   INTEGER REFERENCES stimmen(id),
            zeitpunkt   TEXT DEFAULT (datetime('now')),
            status      TEXT DEFAULT 'ok'
        );
    """)
    conn.commit()
    conn.close()
    print("Datenbank initialisiert!")

def sync_from_filesystem():
    """Bestehende Dateien ins DB einlesen - neue Struktur: BASE/instrument/buch/marsch/datei"""
    import hashlib
    BASE = r"C:\tutti\marschmusik"
    conn = get_db()
    c = conn.cursor()

    # Oberste Ebene = Instrument-Ordner
    for instr in sorted(os.listdir(BASE)):
        instr_path = os.path.join(BASE, instr)
        if not os.path.isdir(instr_path): continue

        # Zweite Ebene = Marschbuecher
        for buch in sorted(os.listdir(instr_path)):
            buch_path = os.path.join(instr_path, buch)
            if not os.path.isdir(buch_path): continue

            c.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
            c.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,))
            buch_id = c.fetchone()[0]

            # Dritte Ebene = Maersche
            for marsch in sorted(os.listdir(buch_path)):
                marsch_path = os.path.join(buch_path, marsch)
                if not os.path.isdir(marsch_path): continue

                c.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_id, marsch))
                c.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_id, marsch))
                marsch_id = c.fetchone()[0]

                # Vierte Ebene = Dateien
                dateien = sorted([f for f in os.listdir(marsch_path)
                                  if f.lower().endswith(('.png','.jpg','.jpeg'))])
                for i, datei in enumerate(dateien):
                    full_path = os.path.join(marsch_path, datei)
                    h = hashlib.md5(open(full_path,'rb').read()).hexdigest()
                    c.execute("""
                        INSERT OR IGNORE INTO stimmen
                        (marsch_id, instrument, datei_name, datei_pfad, seite, hash)
                        VALUES (?,?,?,?,?,?)
                    """, (marsch_id, instr, datei, full_path, i+1, h))

    conn.commit()
    conn.close()
    print("Dateisystem synchronisiert!")

if __name__ == "__main__":
    init_db()
    sync_from_filesystem()
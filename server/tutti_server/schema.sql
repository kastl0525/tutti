CREATE TABLE IF NOT EXISTS books (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    lineup_id   INTEGER REFERENCES lineups(id) ON DELETE RESTRICT,  -- NULL: alle Stimmen
    kind        TEXT NOT NULL DEFAULT 'marsch'                      -- 'marsch' | 'konzert' (Konzertmappe)
);

-- Eigene Stimmen der Kapelle zusätzlich zum festen Katalog; ID "Eigen_<num>" (nie wiederverwendet)
CREATE TABLE IF NOT EXISTS custom_instruments (
    num         INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    grp         TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Besetzungsvarianten: Bücher sind verknüpft, Änderungen wirken auf alle Bücher der Variante
CREATE TABLE IF NOT EXISTS lineups (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS lineup_instruments (
    lineup_id   INTEGER NOT NULL REFERENCES lineups(id) ON DELETE CASCADE,
    instrument  TEXT NOT NULL,
    PRIMARY KEY (lineup_id, instrument)
);

CREATE TABLE IF NOT EXISTS marches (
    id          INTEGER PRIMARY KEY,
    book_id     INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    label       TEXT NOT NULL DEFAULT '',
    position    INTEGER NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (book_id, name COLLATE NOCASE)
);

-- IDs nie wiederverwenden: Markierungen auf dem Tablet hängen an der Seiten-ID
CREATE TABLE IF NOT EXISTS pages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    march_id    INTEGER NOT NULL REFERENCES marches(id) ON DELETE CASCADE,
    instrument  TEXT NOT NULL,
    number      INTEGER NOT NULL,
    hash        TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (march_id, instrument, number)
);
CREATE INDEX IF NOT EXISTS pages_by_instrument ON pages(instrument);

-- Musiker: Stimmen gelten für alle Geräte des Musikers (PocketBook, Tablet)
CREATE TABLE IF NOT EXISTS musicians (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS musician_instruments (
    musician_id INTEGER NOT NULL REFERENCES musicians(id) ON DELETE CASCADE,
    instrument  TEXT NOT NULL,
    PRIMARY KEY (musician_id, instrument)
);

CREATE TABLE IF NOT EXISTS devices (
    id          INTEGER PRIMARY KEY,
    serial      TEXT NOT NULL UNIQUE,
    model       TEXT NOT NULL DEFAULT '',
    name        TEXT,
    token_hash  TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    last_seen   TEXT,
    musician_id INTEGER REFERENCES musicians(id) ON DELETE SET NULL,  -- NULL: neues Gerät, noch niemandem zugeordnet
    platform    TEXT NOT NULL DEFAULT 'pocketbook',                   -- 'pocketbook' | 'android'
    app_version TEXT                                                  -- zuletzt gemeldet (X-Tutti-Version)
);

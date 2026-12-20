CREATE TABLE IF NOT EXISTS books (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    lineup_id   INTEGER REFERENCES lineups(id) ON DELETE RESTRICT   -- NULL: alle Stimmen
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

CREATE TABLE IF NOT EXISTS pages (
    id          INTEGER PRIMARY KEY,
    march_id    INTEGER NOT NULL REFERENCES marches(id) ON DELETE CASCADE,
    instrument  TEXT NOT NULL,
    number      INTEGER NOT NULL,
    hash        TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (march_id, instrument, number)
);
CREATE INDEX IF NOT EXISTS pages_by_instrument ON pages(instrument);

CREATE TABLE IF NOT EXISTS devices (
    id          INTEGER PRIMARY KEY,
    serial      TEXT NOT NULL UNIQUE,
    model       TEXT NOT NULL DEFAULT '',
    name        TEXT,
    token_hash  TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    last_seen   TEXT
);

CREATE TABLE IF NOT EXISTS device_instruments (
    device_id   INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    instrument  TEXT NOT NULL,
    PRIMARY KEY (device_id, instrument)
);

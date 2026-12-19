"""SQLite schema, connection and repositories. The database is the single source of truth."""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .catalog import instrument_ids
from .resources import resource

SCHEMA_VERSION = 1
_ORDER = {iid: n for n, iid in enumerate(instrument_ids())}


class NotFoundError(LookupError):
    pass


class ConflictError(Exception):
    pass


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    if conn.execute("PRAGMA user_version").fetchone()[0] >= SCHEMA_VERSION:
        return
    conn.executescript(resource("schema.sql").read_text(encoding="utf-8"))
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def clean_name(name: object, max_len: int = 120) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Name darf nicht leer sein")
    name = " ".join(name.split())
    if len(name) > max_len:
        raise ValueError(f"Name ist zu lang (höchstens {max_len} Zeichen)")
    return name


def _unique(fn):
    """Translate UNIQUE violations into ConflictError."""
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except sqlite3.IntegrityError as e:
            if "UNIQUE" in str(e):
                raise ConflictError("Name ist bereits vergeben") from e
            raise
    return wrapper


@dataclass
class Book:
    id: int
    name: str
    march_count: int = 0


@dataclass
class March:
    id: int
    book_id: int
    name: str
    label: str
    position: int
    part_count: int = 0
    page_count: int = 0


@dataclass
class Page:
    id: int
    march_id: int
    instrument: str
    number: int
    hash: str


@dataclass
class Device:
    id: int
    serial: str
    model: str
    name: str | None
    instruments: list[str]
    last_seen: str | None
    created_at: str


class _Repo:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def _one(self, sql: str, args: tuple, what: str) -> sqlite3.Row:
        row = self.conn.execute(sql, args).fetchone()
        if row is None:
            raise NotFoundError(f"{what} nicht gefunden")
        return row


class Books(_Repo):
    _SELECT = """SELECT b.id, b.name, COUNT(m.id) AS march_count
                 FROM books b LEFT JOIN marches m ON m.book_id = b.id"""

    def list(self) -> list[Book]:
        rows = self.conn.execute(self._SELECT + " GROUP BY b.id ORDER BY b.name COLLATE NOCASE")
        return [Book(**r) for r in rows]

    def get(self, book_id: int) -> Book:
        return Book(**self._one(self._SELECT + " WHERE b.id = ? GROUP BY b.id", (book_id,), "Buch"))

    @_unique
    def create(self, name: str) -> Book:
        cur = self.conn.execute("INSERT INTO books(name) VALUES (?)", (clean_name(name),))
        return self.get(cur.lastrowid)

    @_unique
    def rename(self, book_id: int, name: str) -> Book:
        self.get(book_id)
        self.conn.execute("UPDATE books SET name = ? WHERE id = ?", (clean_name(name), book_id))
        return self.get(book_id)

    def delete(self, book_id: int) -> None:
        self.get(book_id)
        self.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))


class Marches(_Repo):
    _SELECT = """SELECT m.id, m.book_id, m.name, m.label, m.position,
                        COUNT(DISTINCT p.instrument) AS part_count, COUNT(p.id) AS page_count
                 FROM marches m LEFT JOIN pages p ON p.march_id = m.id"""

    def list(self, book_id: int) -> list[March]:
        rows = self.conn.execute(
            self._SELECT + " WHERE m.book_id = ? GROUP BY m.id ORDER BY m.position, m.id", (book_id,))
        return [March(**r) for r in rows]

    def get(self, march_id: int) -> March:
        return March(**self._one(self._SELECT + " WHERE m.id = ? GROUP BY m.id", (march_id,), "Marsch"))

    @_unique
    def create(self, book_id: int, name: str) -> March:
        Books(self.conn).get(book_id)
        name = clean_name(name)
        with transaction(self.conn):
            pos = self.conn.execute(
                "SELECT COALESCE(MAX(position), 0) + 1 FROM marches WHERE book_id = ?", (book_id,)
            ).fetchone()[0]
            cur = self.conn.execute(
                "INSERT INTO marches(book_id, name, position) VALUES (?, ?, ?)", (book_id, name, pos))
        return self.get(cur.lastrowid)

    @_unique
    def update(self, march_id: int, *, name: str | None = None, label: str | None = None) -> March:
        self.get(march_id)
        if name is not None:
            self.conn.execute("UPDATE marches SET name = ? WHERE id = ?", (clean_name(name), march_id))
        if label is not None:
            if not isinstance(label, str) or len(label.strip()) > 16:
                raise ValueError("Anzeigenummer: höchstens 16 Zeichen")
            self.conn.execute("UPDATE marches SET label = ? WHERE id = ?", (label.strip(), march_id))
        return self.get(march_id)

    def delete(self, march_id: int) -> None:
        self.get(march_id)
        self.conn.execute("DELETE FROM marches WHERE id = ?", (march_id,))

    def reorder(self, book_id: int, march_ids: list[int]) -> None:
        Books(self.conn).get(book_id)
        with transaction(self.conn):
            rows = self.conn.execute("SELECT id FROM marches WHERE book_id = ?", (book_id,))
            current = {r[0] for r in rows}
            if len(march_ids) != len(set(march_ids)) or set(march_ids) != current:
                raise ConflictError("Die Reihenfolge passt nicht mehr zum aktuellen Stand des Buchs")
            for pos, mid in enumerate(march_ids, start=1):
                self.conn.execute("UPDATE marches SET position = ? WHERE id = ?", (pos, mid))


class Pages(_Repo):
    _COLS = "id, march_id, instrument, number, hash"

    def get(self, page_id: int) -> Page:
        return Page(**self._one(f"SELECT {self._COLS} FROM pages WHERE id = ?", (page_id,), "Seite"))

    def find(self, march_id: int, instrument: str, number: int) -> Page | None:
        row = self.conn.execute(
            f"SELECT {self._COLS} FROM pages WHERE march_id = ? AND instrument = ? AND number = ?",
            (march_id, instrument, number)).fetchone()
        return Page(**row) if row else None

    def list(self, march_id: int, instrument: str) -> list[Page]:
        rows = self.conn.execute(
            f"SELECT {self._COLS} FROM pages WHERE march_id = ? AND instrument = ? ORDER BY number",
            (march_id, instrument))
        return [Page(**r) for r in rows]

    def parts(self, march_id: int) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            "SELECT instrument, COUNT(*) FROM pages WHERE march_id = ? GROUP BY instrument", (march_id,))
        return sorted(((r[0], r[1]) for r in rows), key=lambda t: _ORDER.get(t[0], 999))

    def next_number(self, march_id: int, instrument: str) -> int:
        return self.conn.execute(
            "SELECT COALESCE(MAX(number), 0) + 1 FROM pages WHERE march_id = ? AND instrument = ?",
            (march_id, instrument)).fetchone()[0]

    def insert(self, march_id: int, instrument: str, number: int, hash_: str) -> Page:
        cur = self.conn.execute(
            "INSERT INTO pages(march_id, instrument, number, hash) VALUES (?, ?, ?, ?)",
            (march_id, instrument, number, hash_))
        return self.get(cur.lastrowid)

    def set_hash(self, page_id: int, hash_: str) -> None:
        self.conn.execute(
            "UPDATE pages SET hash = ?, updated_at = datetime('now') WHERE id = ?", (hash_, page_id))

    def delete(self, page_id: int) -> None:
        self.conn.execute("DELETE FROM pages WHERE id = ?", (page_id,))

    def renumber(self, march_id: int, instrument: str) -> None:
        ids = [p.id for p in self.list(march_id, instrument)]
        # two passes avoid UNIQUE clashes while shifting numbers
        for n, pid in enumerate(ids, start=1):
            self.conn.execute("UPDATE pages SET number = ? WHERE id = ?", (-n, pid))
        self.conn.execute(
            "UPDATE pages SET number = -number WHERE march_id = ? AND instrument = ?", (march_id, instrument))


class Devices(_Repo):
    _COLS = "id, serial, model, name, last_seen, created_at"

    def _build(self, row: sqlite3.Row) -> Device:
        instr = [r[0] for r in self.conn.execute(
            "SELECT instrument FROM device_instruments WHERE device_id = ?", (row["id"],))]
        instr.sort(key=lambda i: _ORDER.get(i, 999))
        return Device(instruments=instr, **row)

    def list(self) -> list[Device]:
        rows = self.conn.execute(f"SELECT {self._COLS} FROM devices ORDER BY created_at, id").fetchall()
        return [self._build(r) for r in rows]

    def get(self, device_id: int) -> Device:
        return self._build(self._one(f"SELECT {self._COLS} FROM devices WHERE id = ?", (device_id,), "Gerät"))

    def by_serial(self, serial: str) -> Device | None:
        row = self.conn.execute(f"SELECT {self._COLS} FROM devices WHERE serial = ?", (serial,)).fetchone()
        return self._build(row) if row else None

    def by_token_hash(self, token_hash: str) -> Device | None:
        row = self.conn.execute(
            f"SELECT {self._COLS} FROM devices WHERE token_hash = ?", (token_hash,)).fetchone()
        return self._build(row) if row else None

    def create(self, serial: str, model: str, token_hash: str) -> Device:
        cur = self.conn.execute(
            "INSERT INTO devices(serial, model, token_hash) VALUES (?, ?, ?)", (serial, model, token_hash))
        return self.get(cur.lastrowid)

    def set_token(self, device_id: int, model: str, token_hash: str) -> None:
        self.conn.execute(
            "UPDATE devices SET token_hash = ?, model = ? WHERE id = ?", (token_hash, model, device_id))

    def touch(self, device_id: int) -> None:
        self.conn.execute("UPDATE devices SET last_seen = datetime('now') WHERE id = ?", (device_id,))

    def rename(self, device_id: int, name: str | None) -> Device:
        self.get(device_id)
        value = clean_name(name, 60) if name else None
        self.conn.execute("UPDATE devices SET name = ? WHERE id = ?", (value, device_id))
        return self.get(device_id)

    def set_instruments(self, device_id: int, instruments: list[str]) -> Device:
        self.get(device_id)
        with transaction(self.conn):
            self.conn.execute("DELETE FROM device_instruments WHERE device_id = ?", (device_id,))
            self.conn.executemany(
                "INSERT INTO device_instruments(device_id, instrument) VALUES (?, ?)",
                [(device_id, i) for i in dict.fromkeys(instruments)])
        return self.get(device_id)

    def allowed(self, device_id: int, instrument: str) -> bool:
        return self.conn.execute(
            "SELECT 1 FROM device_instruments WHERE device_id = ? AND instrument = ?",
            (device_id, instrument)).fetchone() is not None

    def delete(self, device_id: int) -> None:
        self.get(device_id)
        self.conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))


class Repos:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.books = Books(conn)
        self.marches = Marches(conn)
        self.pages = Pages(conn)
        self.devices = Devices(conn)

"""SQLite schema, connection and repositories. The database is the single source of truth."""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .catalog import instrument_ids
from .resources import resource

SCHEMA_VERSION = 5
BOOK_KINDS = ("marsch", "konzert")
PLATFORMS = ("pocketbook", "android")
CUSTOM_PREFIX = "Eigen_"
CUSTOM_GROUPS = ("holz", "blech", "schlagwerk", "sonstige")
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


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def _add_column(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    if column not in _columns(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def _musicians_from_devices(conn: sqlite3.Connection) -> None:
    """v2 → v3: Jedes Gerät mit Stimmen wird ein Musiker mit diesen Stimmen (Name = Gerätename)."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if "device_instruments" not in tables:
        return
    taken = {r[0].casefold() for r in conn.execute("SELECT name FROM musicians")}
    devices = conn.execute(
        "SELECT DISTINCT d.id, d.name FROM devices d JOIN device_instruments di ON di.device_id = d.id"
        " WHERE d.musician_id IS NULL ORDER BY d.id").fetchall()
    for dev_id, dev_name in devices:
        base = dev_name or f"Musiker {dev_id}"
        name, n = base, 2
        while name.casefold() in taken:
            name, n = f"{base} ({n})", n + 1
        taken.add(name.casefold())
        mid = conn.execute("INSERT INTO musicians(name) VALUES (?)", (name,)).lastrowid
        conn.execute(
            "INSERT INTO musician_instruments(musician_id, instrument)"
            " SELECT ?, instrument FROM device_instruments WHERE device_id = ?", (mid, dev_id))
        conn.execute("UPDATE devices SET musician_id = ? WHERE id = ?", (mid, dev_id))
    conn.execute("DROP TABLE device_instruments")


def _never_reuse_page_ids(conn: sqlite3.Connection) -> None:
    """v3 → v4: pages.id mit AUTOINCREMENT (geht in SQLite nur über eine neue Tabelle)."""
    ddl = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'pages'").fetchone()[0]
    if "AUTOINCREMENT" in ddl.upper():
        return
    cols = "id, march_id, instrument, number, hash, updated_at"
    conn.execute(
        """CREATE TABLE pages_new (
               id          INTEGER PRIMARY KEY AUTOINCREMENT,
               march_id    INTEGER NOT NULL REFERENCES marches(id) ON DELETE CASCADE,
               instrument  TEXT NOT NULL,
               number      INTEGER NOT NULL,
               hash        TEXT NOT NULL,
               updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
               UNIQUE (march_id, instrument, number))""")
    conn.execute(f"INSERT INTO pages_new({cols}) SELECT {cols} FROM pages")
    conn.execute("DROP TABLE pages")
    conn.execute("ALTER TABLE pages_new RENAME TO pages")
    conn.execute("CREATE INDEX pages_by_instrument ON pages(instrument)")


def _keep_copy(conn: sqlite3.Connection) -> None:
    """Vor einer Umstellung: Kopie der alten Datenbank neben der Datei (z. B. tutti.vor-v4.db), einmalig."""
    row = next((r for r in conn.execute("PRAGMA database_list") if r[1] == "main"), None)
    if not row or not row[2]:
        return
    path = Path(row[2])
    copy = path.with_name(f"{path.stem}.vor-v{SCHEMA_VERSION}{path.suffix}")
    if copy.exists():
        return
    dst = sqlite3.connect(copy)
    try:
        conn.backup(dst)
    finally:
        dst.close()


def init_db(conn: sqlite3.Connection) -> None:
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version >= SCHEMA_VERSION:
        return
    if version >= 1:
        _keep_copy(conn)
    if version >= 1:
        # v1 → v2: Bücher bekommen eine Besetzungsvariante (NULL = alle Stimmen)
        _add_column(conn, "books", "lineup_id", "INTEGER REFERENCES lineups(id) ON DELETE RESTRICT")
    conn.executescript(resource("schema.sql").read_text(encoding="utf-8"))
    # v2 → v3: Konzertmappen, Musiker, Geräteplattform
    with transaction(conn):
        _add_column(conn, "books", "kind", "TEXT NOT NULL DEFAULT 'marsch'")
        _add_column(conn, "devices", "musician_id", "INTEGER REFERENCES musicians(id) ON DELETE SET NULL")
        _add_column(conn, "devices", "platform", "TEXT NOT NULL DEFAULT 'pocketbook'")
        _musicians_from_devices(conn)
        _never_reuse_page_ids(conn)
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
    lineup_id: int | None = None
    lineup_name: str | None = None
    kind: str = "marsch"


@dataclass
class CustomInstrument:
    id: str
    name: str
    group: str


@dataclass
class Lineup:
    id: int
    name: str
    instruments: list[str]
    book_count: int = 0


@dataclass
class March:
    id: int
    book_id: int
    name: str
    label: str
    position: int
    part_count: int = 0
    page_count: int = 0
    hidden_part_count: int = 0  # Stimmen mit Noten, die nicht (mehr) in der Besetzung des Buchs sind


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
    instruments: list[str]  # die des Musikers; ohne Musiker keine
    last_seen: str | None
    created_at: str
    musician_id: int | None = None
    musician_name: str | None = None
    platform: str = "pocketbook"


@dataclass
class Musician:
    id: int
    name: str
    instruments: list[str]
    devices: list[Device]


class _Repo:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def _one(self, sql: str, args: tuple, what: str) -> sqlite3.Row:
        row = self.conn.execute(sql, args).fetchone()
        if row is None:
            raise NotFoundError(f"{what} nicht gefunden")
        return row


class Books(_Repo):
    _SELECT = """SELECT b.id, b.name, COUNT(m.id) AS march_count, b.lineup_id, l.name AS lineup_name, b.kind
                 FROM books b LEFT JOIN marches m ON m.book_id = b.id
                 LEFT JOIN lineups l ON l.id = b.lineup_id"""

    def list(self) -> list[Book]:
        rows = self.conn.execute(self._SELECT + " GROUP BY b.id ORDER BY b.name COLLATE NOCASE")
        return [Book(**r) for r in rows]

    def get(self, book_id: int) -> Book:
        return Book(**self._one(self._SELECT + " WHERE b.id = ? GROUP BY b.id", (book_id,), "Marschbuch"))

    def _check_lineup(self, lineup_id: int | None) -> None:
        if lineup_id is not None:
            self._one("SELECT id FROM lineups WHERE id = ?", (lineup_id,), "Besetzung")

    @_unique
    def create(self, name: str, lineup_id: int | None = None, kind: str = "marsch") -> Book:
        if kind not in BOOK_KINDS:
            raise ValueError("Unbekannte Art (erwartet: marsch oder konzert)")
        self._check_lineup(lineup_id)
        cur = self.conn.execute(
            "INSERT INTO books(name, lineup_id, kind) VALUES (?, ?, ?)", (clean_name(name), lineup_id, kind)
        )
        return self.get(cur.lastrowid)

    @_unique
    def rename(self, book_id: int, name: str) -> Book:
        self.get(book_id)
        self.conn.execute("UPDATE books SET name = ? WHERE id = ?", (clean_name(name), book_id))
        return self.get(book_id)

    def set_lineup(self, book_id: int, lineup_id: int | None) -> Book:
        self.get(book_id)
        self._check_lineup(lineup_id)
        self.conn.execute("UPDATE books SET lineup_id = ? WHERE id = ?", (lineup_id, book_id))
        return self.get(book_id)

    def instruments(self, book_id: int) -> list[str]:
        """Wirksame Besetzung: die der Variante, ohne Variante alle Stimmen (Katalog + eigene)."""
        book = self.get(book_id)
        if book.lineup_id is None:
            return Instruments(self.conn).all_ids()
        return Lineups(self.conn).get(book.lineup_id).instruments

    def delete(self, book_id: int) -> None:
        self.get(book_id)
        self.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))


# Seite gehört zur Besetzung ihres Buchs (ohne Variante: jede bekannte Stimme)
IN_LINEUP = """(b.lineup_id IS NULL OR p.instrument IN
                (SELECT li.instrument FROM lineup_instruments li WHERE li.lineup_id = b.lineup_id))"""


class Marches(_Repo):
    _SELECT = f"""SELECT m.id, m.book_id, m.name, m.label, m.position,
                        COUNT(DISTINCT CASE WHEN {IN_LINEUP} THEN p.instrument END) AS part_count,
                        COUNT(CASE WHEN {IN_LINEUP} THEN p.id END) AS page_count,
                        COUNT(DISTINCT CASE WHEN p.id IS NOT NULL AND NOT {IN_LINEUP}
                                            THEN p.instrument END) AS hidden_part_count
                 FROM marches m JOIN books b ON b.id = m.book_id
                 LEFT JOIN pages p ON p.march_id = m.id"""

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
                raise ValueError("Nummer: höchstens 16 Zeichen")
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
                raise ConflictError("Die Reihenfolge passt nicht mehr zum aktuellen Stand des Marschbuchs")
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
    _SELECT = """SELECT d.id, d.serial, d.model, d.name, d.last_seen, d.created_at, d.musician_id,
                        mu.name AS musician_name, d.platform
                 FROM devices d LEFT JOIN musicians mu ON mu.id = d.musician_id"""

    def _build(self, row: sqlite3.Row) -> Device:
        instr = Musicians(self.conn).instruments(row["musician_id"]) if row["musician_id"] else []
        return Device(instruments=instr, **row)

    def list(self, musician_id: int | None = None) -> list[Device]:
        if musician_id is None:
            rows = self.conn.execute(self._SELECT + " ORDER BY d.created_at, d.id").fetchall()
        else:
            rows = self.conn.execute(self._SELECT + " WHERE d.musician_id = ? ORDER BY d.created_at, d.id",
                                     (musician_id,)).fetchall()
        return [self._build(r) for r in rows]

    def get(self, device_id: int) -> Device:
        return self._build(self._one(self._SELECT + " WHERE d.id = ?", (device_id,), "Gerät"))

    def by_serial(self, serial: str) -> Device | None:
        row = self.conn.execute(self._SELECT + " WHERE d.serial = ?", (serial,)).fetchone()
        return self._build(row) if row else None

    def by_token_hash(self, token_hash: str) -> Device | None:
        row = self.conn.execute(self._SELECT + " WHERE d.token_hash = ?", (token_hash,)).fetchone()
        return self._build(row) if row else None

    def create(self, serial: str, model: str, token_hash: str, platform: str = "pocketbook") -> Device:
        if platform not in PLATFORMS:
            raise ValueError("Unbekannte Plattform")
        cur = self.conn.execute(
            "INSERT INTO devices(serial, model, token_hash, platform) VALUES (?, ?, ?, ?)",
            (serial, model, token_hash, platform))
        return self.get(cur.lastrowid)

    def set_token(self, device_id: int, model: str, token_hash: str, platform: str | None = None) -> None:
        """Neue Anmeldung: neues Token, Zuordnung zum Musiker fällt weg (Seriennummer ist kein Geheimnis)."""
        self.conn.execute(
            "UPDATE devices SET token_hash = ?, model = ?, musician_id = NULL,"
            " platform = COALESCE(?, platform) WHERE id = ?", (token_hash, model, platform, device_id))

    def touch(self, device_id: int) -> None:
        self.conn.execute("UPDATE devices SET last_seen = datetime('now') WHERE id = ?", (device_id,))

    def rename(self, device_id: int, name: str | None) -> Device:
        self.get(device_id)
        value = clean_name(name, 60) if name else None
        self.conn.execute("UPDATE devices SET name = ? WHERE id = ?", (value, device_id))
        return self.get(device_id)

    def assign(self, device_id: int, musician_id: int | None) -> Device:
        self.get(device_id)
        if musician_id is not None:
            Musicians(self.conn).get(musician_id)
        self.conn.execute("UPDATE devices SET musician_id = ? WHERE id = ?", (musician_id, device_id))
        return self.get(device_id)

    def allowed(self, device_id: int, instrument: str) -> bool:
        return instrument in self.get(device_id).instruments

    def delete(self, device_id: int) -> None:
        self.get(device_id)
        self.conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))


class Musicians(_Repo):
    def instruments(self, musician_id: int) -> list[str]:
        ids = [r[0] for r in self.conn.execute(
            "SELECT instrument FROM musician_instruments WHERE musician_id = ?", (musician_id,))]
        return sorted(ids, key=Instruments(self.conn).order_key)

    def _build(self, row: sqlite3.Row) -> Musician:
        return Musician(id=row["id"], name=row["name"], instruments=self.instruments(row["id"]),
                        devices=Devices(self.conn).list(row["id"]))

    def list(self) -> list[Musician]:
        rows = self.conn.execute("SELECT id, name FROM musicians ORDER BY name COLLATE NOCASE").fetchall()
        return [self._build(r) for r in rows]

    def get(self, musician_id: int) -> Musician:
        row = self._one("SELECT id, name FROM musicians WHERE id = ?", (musician_id,), "Musiker")
        return self._build(row)

    @_unique
    def create(self, name: str) -> Musician:
        cur = self.conn.execute("INSERT INTO musicians(name) VALUES (?)", (clean_name(name, 60),))
        return self.get(cur.lastrowid)

    @_unique
    def rename(self, musician_id: int, name: str) -> Musician:
        self.get(musician_id)
        self.conn.execute("UPDATE musicians SET name = ? WHERE id = ?", (clean_name(name, 60), musician_id))
        return self.get(musician_id)

    def set_instruments(self, musician_id: int, instruments: list[str]) -> Musician:
        self.get(musician_id)
        with transaction(self.conn):
            self.conn.execute("DELETE FROM musician_instruments WHERE musician_id = ?", (musician_id,))
            self.conn.executemany(
                "INSERT INTO musician_instruments(musician_id, instrument) VALUES (?, ?)",
                [(musician_id, i) for i in dict.fromkeys(instruments)])
        return self.get(musician_id)

    def delete(self, musician_id: int) -> None:
        self.get(musician_id)
        self.conn.execute("DELETE FROM musicians WHERE id = ?", (musician_id,))


class Instruments(_Repo):
    """Eigene Stimmen; zusammen mit dem Katalog die bekannten Stimmen."""

    def _build(self, row: sqlite3.Row) -> CustomInstrument:
        return CustomInstrument(id=f"{CUSTOM_PREFIX}{row['num']}", name=row["name"], group=row["grp"])

    @staticmethod
    def _num(instrument_id: str) -> int | None:
        if not instrument_id.startswith(CUSTOM_PREFIX):
            return None
        tail = instrument_id[len(CUSTOM_PREFIX):]
        return int(tail) if tail.isdigit() else None

    def list(self) -> list[CustomInstrument]:
        rows = self.conn.execute("SELECT num, name, grp FROM custom_instruments ORDER BY num")
        return [self._build(r) for r in rows]

    def get(self, instrument_id: str) -> CustomInstrument:
        num = self._num(instrument_id)
        return self._build(self._one("SELECT num, name, grp FROM custom_instruments WHERE num = ?",
                                     (num if num is not None else -1,), "Stimme"))

    def all_ids(self) -> list[str]:
        return list(instrument_ids()) + [i.id for i in self.list()]

    def known(self, instrument_id: str) -> bool:
        if instrument_id in _ORDER:
            return True
        num = self._num(instrument_id)
        return num is not None and self.conn.execute(
            "SELECT 1 FROM custom_instruments WHERE num = ?", (num,)).fetchone() is not None

    def order_key(self, instrument_id: str) -> tuple[int, int]:
        if instrument_id in _ORDER:
            return (0, _ORDER[instrument_id])
        return (1, self._num(instrument_id) or 0)

    @staticmethod
    def _group(group: object) -> str:
        if group not in CUSTOM_GROUPS:
            raise ValueError("Unbekanntes Register")
        return group  # type: ignore[return-value]

    @_unique
    def create(self, name: str, group: str) -> CustomInstrument:
        cur = self.conn.execute("INSERT INTO custom_instruments(name, grp) VALUES (?, ?)",
                                (clean_name(name, 40), self._group(group)))
        return self.get(f"{CUSTOM_PREFIX}{cur.lastrowid}")

    @_unique
    def update(
        self, instrument_id: str, *, name: str | None = None, group: str | None = None
    ) -> CustomInstrument:
        current = self.get(instrument_id)
        self.conn.execute("UPDATE custom_instruments SET name = ?, grp = ? WHERE num = ?",
                          (clean_name(name, 40) if name is not None else current.name,
                           self._group(group) if group is not None else current.group,
                           self._num(instrument_id)))
        return self.get(instrument_id)

    def delete(self, instrument_id: str) -> None:
        self.get(instrument_id)
        n = self.conn.execute(
            "SELECT COUNT(*) FROM pages WHERE instrument = ?", (instrument_id,)
        ).fetchone()[0]
        if n:
            raise ConflictError(f"Die Stimme hat noch {n} Notenseiten; zuerst die Noten löschen.")
        with transaction(self.conn):
            self.conn.execute("DELETE FROM lineup_instruments WHERE instrument = ?", (instrument_id,))
            self.conn.execute("DELETE FROM musician_instruments WHERE instrument = ?", (instrument_id,))
            self.conn.execute("DELETE FROM custom_instruments WHERE num = ?", (self._num(instrument_id),))


class Lineups(_Repo):
    def _instruments(self, lineup_id: int) -> list[str]:
        ids = [r[0] for r in self.conn.execute(
            "SELECT instrument FROM lineup_instruments WHERE lineup_id = ?", (lineup_id,))]
        return sorted(ids, key=Instruments(self.conn).order_key)

    def _build(self, row: sqlite3.Row) -> Lineup:
        return Lineup(id=row["id"], name=row["name"], instruments=self._instruments(row["id"]),
                      book_count=row["book_count"])

    _SELECT = """SELECT l.id, l.name, COUNT(b.id) AS book_count
                 FROM lineups l LEFT JOIN books b ON b.lineup_id = l.id"""

    def list(self) -> list[Lineup]:
        rows = self.conn.execute(self._SELECT + " GROUP BY l.id ORDER BY l.name COLLATE NOCASE")
        return [self._build(r) for r in rows]

    def get(self, lineup_id: int) -> Lineup:
        row = self._one(self._SELECT + " WHERE l.id = ? GROUP BY l.id", (lineup_id,), "Besetzung")
        return self._build(row)

    def _clean(self, instruments: object) -> list[str]:
        if not isinstance(instruments, list) or not all(isinstance(i, str) for i in instruments):
            raise ValueError("instruments muss eine Liste sein")
        if not instruments:
            raise ValueError("Eine Besetzung braucht mindestens eine Stimme")
        known = Instruments(self.conn)
        unknown = [i for i in instruments if not known.known(i)]
        if unknown:
            raise ValueError(f"Unbekannte Stimmen: {', '.join(unknown)}")
        return list(dict.fromkeys(instruments))

    def _set(self, lineup_id: int, instruments: list[str]) -> None:
        self.conn.execute("DELETE FROM lineup_instruments WHERE lineup_id = ?", (lineup_id,))
        self.conn.executemany("INSERT INTO lineup_instruments(lineup_id, instrument) VALUES (?, ?)",
                              [(lineup_id, i) for i in instruments])

    @_unique
    def create(self, name: str, instruments: list[str]) -> Lineup:
        name, ids = clean_name(name, 60), self._clean(instruments)
        with transaction(self.conn):
            cur = self.conn.execute("INSERT INTO lineups(name) VALUES (?)", (name,))
            self._set(cur.lastrowid, ids)
        return self.get(cur.lastrowid)

    @_unique
    def update(
        self, lineup_id: int, *, name: str | None = None, instruments: list[str] | None = None
    ) -> Lineup:
        self.get(lineup_id)
        new_name = clean_name(name, 60) if name is not None else None
        ids = self._clean(instruments) if instruments is not None else None
        with transaction(self.conn):
            if new_name is not None:
                self.conn.execute("UPDATE lineups SET name = ? WHERE id = ?", (new_name, lineup_id))
            if ids is not None:
                self._set(lineup_id, ids)
        return self.get(lineup_id)

    def delete(self, lineup_id: int) -> None:
        lu = self.get(lineup_id)
        if lu.book_count:
            books = "einem Marschbuch" if lu.book_count == 1 else f"{lu.book_count} Marschbüchern"
            raise ConflictError(f"Die Besetzung wird noch von {books} verwendet.")
        self.conn.execute("DELETE FROM lineups WHERE id = ?", (lineup_id,))


class Annotations(_Repo):
    """Markierungen je Musiker und Seite; rev ist eine laufende Nummer über alle Änderungen."""

    def save(self, musician_id: int, page_id: int, data: str | None) -> int:
        with transaction(self.conn):
            rev = self.conn.execute("SELECT COALESCE(MAX(rev), 0) + 1 FROM annotations").fetchone()[0]
            self.conn.execute(
                """INSERT INTO annotations(musician_id, page_id, rev, data) VALUES (?, ?, ?, ?)
                   ON CONFLICT (musician_id, page_id)
                   DO UPDATE SET rev = excluded.rev, data = excluded.data, updated_at = datetime('now')""",
                (musician_id, page_id, rev, data),
            )
        return rev

    def since(self, musician_id: int, rev: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT page_id, rev, data FROM annotations WHERE musician_id = ? AND rev > ? ORDER BY rev",
            (musician_id, rev),
        ).fetchall()

    def latest(self, musician_id: int) -> int:
        row = self.conn.execute("SELECT MAX(rev) FROM annotations WHERE musician_id = ?", (musician_id,))
        return row.fetchone()[0] or 0


class Repos:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.books = Books(conn)
        self.marches = Marches(conn)
        self.pages = Pages(conn)
        self.devices = Devices(conn)
        self.musicians = Musicians(conn)
        self.instruments = Instruments(conn)
        self.lineups = Lineups(conn)
        self.annotations = Annotations(conn)

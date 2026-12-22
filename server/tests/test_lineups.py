"""Eigene Stimmen und Besetzungsvarianten (Datenbank)."""

import sqlite3

import pytest
from conftest import assign

from tutti_server.catalog import instrument_ids
from tutti_server.db import SCHEMA_VERSION, ConflictError, NotFoundError, Repos, connect, init_db

CATALOG = instrument_ids()


@pytest.fixture
def repos(tmp_path):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    yield Repos(conn)
    conn.close()


# ---- Migration ----

def test_migrates_version_1_database(tmp_path):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.executescript(
        """CREATE TABLE books (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                               created_at TEXT NOT NULL DEFAULT (datetime('now')));
           INSERT INTO books(name) VALUES ('Marschbuch');
           PRAGMA user_version = 1;"""
    )
    old.close()
    conn = connect(path)
    # der Rest des alten Schemas wird wie bei v1 durch schema.sql angelegt
    init_db(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    book = Repos(conn).books.list()[0]
    assert book.name == "Marschbuch" and book.lineup_id is None
    conn.close()


# ---- eigene Stimmen ----

def test_custom_instrument_gets_safe_generated_id(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    b = repos.instruments.create("Horn 1+2", "blech")
    assert a.id == "Eigen_1" and b.id == "Eigen_2"
    assert a.name == "Akkordeon" and a.group == "sonstige"
    assert [i.id for i in repos.instruments.list()] == ["Eigen_1", "Eigen_2"]


def test_custom_instrument_validation(repos):
    with pytest.raises(ValueError):
        repos.instruments.create("  ", "blech")
    with pytest.raises(ValueError):
        repos.instruments.create("Alphorn", "streicher")
    repos.instruments.create("Alphorn", "blech")
    with pytest.raises(ConflictError):
        repos.instruments.create("alphorn", "blech")


def test_known_instruments_are_catalog_plus_custom(repos):
    c = repos.instruments.create("Akkordeon", "sonstige")
    assert repos.instruments.known("Horn_1") and repos.instruments.known(c.id)
    assert not repos.instruments.known("Eigen_99")
    assert repos.instruments.all_ids() == CATALOG + [c.id]


def test_ids_are_not_reused_after_delete(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    repos.instruments.delete(a.id)
    assert repos.instruments.create("Harfe", "sonstige").id == "Eigen_2"


def test_rename_custom_instrument(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    b = repos.instruments.update(a.id, name="Steirische", group="holz")
    assert (b.name, b.group) == ("Steirische", "holz")
    with pytest.raises(NotFoundError):
        repos.instruments.update("Horn_1", name="x")  # Katalog-Stimmen sind fest


def test_delete_custom_instrument_with_pages_is_refused(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    book = repos.books.create("Buch")
    march = repos.marches.create(book.id, "Marsch")
    repos.pages.insert(march.id, a.id, 1, "h")
    with pytest.raises(ConflictError):
        repos.instruments.delete(a.id)


def test_delete_custom_instrument_cleans_lineups_and_devices(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    lineup = repos.lineups.create("Klein", ["Horn_1", a.id])
    dev = repos.devices.create("SER", "Era", "hash")
    assign(repos, dev.id, [a.id, "Horn_1"])
    repos.instruments.delete(a.id)
    assert repos.lineups.get(lineup.id).instruments == ["Horn_1"]
    assert repos.devices.get(dev.id).instruments == ["Horn_1"]


# ---- Besetzungsvarianten ----

def test_create_lineup_keeps_catalog_order(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    lu = repos.lineups.create("Kirche", [a.id, "Tuba_1" if "Tuba_1" in CATALOG else CATALOG[-1], CATALOG[0]])
    assert lu.instruments[0] == CATALOG[0] and lu.instruments[-1] == a.id
    assert lu.name == "Kirche" and lu.book_count == 0


def test_lineup_validation(repos):
    with pytest.raises(ValueError):
        repos.lineups.create("Leer", [])
    with pytest.raises(ValueError):
        repos.lineups.create("Falsch", ["Gibtsnicht_1"])
    repos.lineups.create("Kirche", ["Horn_1"])
    with pytest.raises(ConflictError):
        repos.lineups.create("kirche", ["Horn_1"])


def test_update_lineup(repos):
    lu = repos.lineups.create("Kirche", ["Horn_1"])
    lu = repos.lineups.update(lu.id, name="Kirche groß", instruments=["Horn_1", "Horn_2"])
    assert lu.name == "Kirche groß" and lu.instruments == ["Horn_1", "Horn_2"]


def test_lineup_in_use_cannot_be_deleted(repos):
    lu = repos.lineups.create("Kirche", ["Horn_1"])
    repos.books.create("Kirchenbuch", lineup_id=lu.id)
    assert repos.lineups.get(lu.id).book_count == 1
    with pytest.raises(ConflictError):
        repos.lineups.delete(lu.id)


# ---- Bücher ----

def test_book_without_lineup_uses_all_instruments(repos):
    a = repos.instruments.create("Akkordeon", "sonstige")
    book = repos.books.create("Marschbuch")
    assert book.lineup_id is None and book.lineup_name is None
    assert repos.books.instruments(book.id) == CATALOG + [a.id]


def test_book_follows_its_lineup(repos):
    lu = repos.lineups.create("Kirche", ["Horn_1", "Horn_2"])
    book = repos.books.create("Kirchenbuch", lineup_id=lu.id)
    assert (book.lineup_id, book.lineup_name) == (lu.id, "Kirche")
    assert repos.books.instruments(book.id) == ["Horn_1", "Horn_2"]
    repos.lineups.update(lu.id, instruments=["Horn_1"])  # Änderung wirkt auf alle Bücher
    assert repos.books.instruments(book.id) == ["Horn_1"]


def test_change_book_lineup(repos):
    lu = repos.lineups.create("Kirche", ["Horn_1"])
    book = repos.books.create("Buch")
    assert repos.books.set_lineup(book.id, lu.id).lineup_id == lu.id
    assert repos.books.set_lineup(book.id, None).lineup_id is None
    with pytest.raises(NotFoundError):
        repos.books.set_lineup(book.id, 999)


def test_march_counts_only_parts_in_lineup(repos):
    lu = repos.lineups.create("Kirche", ["Horn_1"])
    book = repos.books.create("Buch", lineup_id=lu.id)
    march = repos.marches.create(book.id, "Marsch")
    repos.pages.insert(march.id, "Horn_1", 1, "a")
    repos.pages.insert(march.id, "Horn_2", 1, "b")  # außerhalb: bleibt, aber ausgeblendet
    m = repos.marches.get(march.id)
    assert (m.part_count, m.page_count, m.hidden_part_count) == (1, 1, 1)


@pytest.mark.parametrize("tail", ["01", "\u0661", "\u00b2", "9" * 30, "", "-1"])
def test_only_canonical_custom_ids_are_known(admin, tail):
    """„Eigen_01“ wäre sonst eine zweite Schreibweise derselben Stimme."""
    r = admin.post("/api/instruments", json={"name": "Akkordeon", "group": "sonstige"})
    assert r.json["id"] == "Eigen_1"
    mid = admin.post("/api/musicians", json={"name": "Anna"}).json["id"]
    r = admin.put(f"/api/musicians/{mid}/instruments", json={"instruments": [f"Eigen_{tail}"]})
    assert r.status_code == 400 and r.json["error"]["code"] == "unknown_instrument"

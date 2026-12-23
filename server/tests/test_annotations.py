"""Markierungen bleiben nur auf dem Tablet: der Server speichert keine (seit Schema v6)."""

import sqlite3

from conftest import bearer

from tutti_server.db import SCHEMA_VERSION, connect, init_db


def _tablet(client, serial="tutti-aaaa"):
    r = client.post(
        "/api/device/register", json={"serial": serial, "model": "SM-X200", "platform": "android"}
    )
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_schema_version_is_current():
    assert SCHEMA_VERSION == 7


def test_no_annotation_routes(client):
    t = _tablet(client)
    assert client.get("/api/device/annotations", headers=bearer(t["token"])).status_code == 404
    r = client.put("/api/device/annotations/1", json={"data": None}, headers=bearer(t["token"]))
    assert r.status_code in (404, 405)


def test_new_database_has_no_annotations(tmp_path):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "annotations" not in tables
    conn.close()


def test_migration_v5_deletes_stored_marks_and_keeps_copy(tmp_path):
    path = tmp_path / "tutti.db"
    conn = connect(path)
    init_db(conn)
    conn.executescript(
        """CREATE TABLE annotations (musician_id INTEGER, page_id INTEGER, rev INTEGER, data TEXT);
           INSERT INTO annotations VALUES (1, 1, 1, '{"v":2,"items":[]}');
           PRAGMA user_version = 5;"""
    )
    conn.close()
    conn = connect(path)
    init_db(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "annotations" not in tables
    conn.close()
    old = sqlite3.connect(tmp_path / "tutti.vor-v7.db")
    assert old.execute("PRAGMA user_version").fetchone()[0] == 5
    old.close()

"""Markierungen vom Tablet: auf dem Server je Musiker und Seite gesichert (Schema v5)."""

import sqlite3

import pytest
from conftest import bearer

from tutti_server.db import SCHEMA_VERSION, Repos, connect, init_db

MARK = {"v": 2, "items": [{"t": "stroke", "c": 4292030255, "w": 0.004, "p": [0.1, 0.2, 0.3, 0.4]}]}


def _tablet(client, serial):
    r = client.post(
        "/api/device/register", json={"serial": serial, "model": "SM-X200", "platform": "android"}
    )
    assert r.status_code == 200, r.get_json()
    return r.get_json()


@pytest.fixture
def band(client, services):
    """Florian mit Horn 1 und zwei Tablets; eine Seite Horn 1, eine Seite Trompete 1."""
    repos, svc = services
    book = repos.books.create("Frühjahrskonzert", kind="konzert")
    piece = repos.marches.create(book.id, "Arsenal")
    horn = svc.add(piece.id, "Horn_1", b"\x89PNG horn")
    trp = svc.add(piece.id, "Trompete_1", b"\x89PNG trp")
    florian = repos.musicians.create("Florian")
    repos.musicians.set_instruments(florian.id, ["Horn_1"])
    a = _tablet(client, "tutti-aaaa")
    b = _tablet(client, "tutti-bbbb")
    for t in (a, b):
        repos.devices.assign(t["device_id"], florian.id)
    return {
        "repos": repos,
        "horn": horn.id,
        "trp": trp.id,
        "a": bearer(a["token"]),
        "b": bearer(b["token"]),
        "musician": florian.id,
    }


def test_schema_version_is_5():
    assert SCHEMA_VERSION == 5


def test_saved_marks_reach_other_tablet_of_same_musician(client, band):
    r = client.put(f"/api/device/annotations/{band['horn']}", json={"data": MARK}, headers=band["a"])
    assert r.status_code == 200, r.get_json()
    rev = r.get_json()["rev"]
    assert rev > 0
    body = client.get("/api/device/annotations", headers=band["b"]).get_json()
    assert body["rev"] == rev
    assert body["annotations"] == [{"page_id": band["horn"], "rev": rev, "data": MARK}]


def test_since_returns_only_newer_changes(client, band):
    first = client.put(
        f"/api/device/annotations/{band['horn']}", json={"data": MARK}, headers=band["a"]
    ).get_json()
    body = client.get(f"/api/device/annotations?since={first['rev']}", headers=band["b"]).get_json()
    assert body == {"rev": first["rev"], "annotations": []}
    second = client.put(
        f"/api/device/annotations/{band['horn']}", json={"data": None}, headers=band["b"]
    ).get_json()
    assert second["rev"] > first["rev"]
    body = client.get(f"/api/device/annotations?since={first['rev']}", headers=band["a"]).get_json()
    assert body["annotations"] == [{"page_id": band["horn"], "rev": second["rev"], "data": None}]


def test_other_musician_does_not_see_marks(client, band):
    repos = band["repos"]
    client.put(f"/api/device/annotations/{band['horn']}", json={"data": MARK}, headers=band["a"])
    other = repos.musicians.create("Anna")
    repos.musicians.set_instruments(other.id, ["Horn_1"])
    t = _tablet(client, "tutti-cccc")
    repos.devices.assign(t["device_id"], other.id)
    body = client.get("/api/device/annotations", headers=bearer(t["token"])).get_json()
    assert body == {"rev": 0, "annotations": []}


def test_device_without_musician_is_refused(client, band):
    t = _tablet(client, "tutti-dddd")
    r = client.get("/api/device/annotations", headers=bearer(t["token"]))
    assert r.status_code == 403 and r.get_json()["error"]["code"] == "no_musician"
    r = client.put(f"/api/device/annotations/{band['horn']}", json={"data": MARK}, headers=bearer(t["token"]))
    assert r.status_code == 403 and r.get_json()["error"]["code"] == "no_musician"


def test_only_pages_of_assigned_parts(client, band):
    r = client.put(f"/api/device/annotations/{band['trp']}", json={"data": MARK}, headers=band["a"])
    assert r.status_code == 403 and r.get_json()["error"]["code"] == "instrument_not_assigned"
    r = client.put("/api/device/annotations/9999", json={"data": MARK}, headers=band["a"])
    assert r.status_code == 404


@pytest.mark.parametrize(
    "data",
    [[], "x", {"v": 2}, {"v": "2", "items": []}, {"v": 2, "items": {}}],
)
def test_rejects_malformed_marks(client, band, data):
    r = client.put(f"/api/device/annotations/{band['horn']}", json={"data": data}, headers=band["a"])
    assert r.status_code == 400 and r.get_json()["error"]["code"] == "invalid"


def test_rejects_huge_marks(client, band):
    big = {"v": 2, "items": [{"t": "stroke", "p": [0.5] * 80000}]}
    r = client.put(f"/api/device/annotations/{band['horn']}", json={"data": big}, headers=band["a"])
    assert r.status_code == 413 and r.get_json()["error"]["code"] == "too_large"


def test_bad_since_is_invalid(client, band):
    r = client.get("/api/device/annotations?since=abc", headers=band["a"])
    assert r.status_code == 400


def test_marks_go_with_deleted_page_and_musician(client, band):
    repos = band["repos"]
    client.put(f"/api/device/annotations/{band['horn']}", json={"data": MARK}, headers=band["a"])
    count = "SELECT COUNT(*) FROM annotations"
    repos.pages.delete(band["horn"])
    assert repos.conn.execute(count).fetchone()[0] == 0
    trp_musician = repos.musicians.create("Bert")
    repos.musicians.set_instruments(trp_musician.id, ["Trompete_1"])
    t = _tablet(client, "tutti-eeee")
    repos.devices.assign(t["device_id"], trp_musician.id)
    client.put(f"/api/device/annotations/{band['trp']}", json={"data": MARK}, headers=bearer(t["token"]))
    assert repos.conn.execute(count).fetchone()[0] == 1
    repos.musicians.delete(trp_musician.id)
    assert repos.conn.execute(count).fetchone()[0] == 0


def test_migration_v4_adds_annotations_and_keeps_copy(tmp_path):
    path = tmp_path / "tutti.db"
    conn = connect(path)
    init_db(conn)
    conn.execute("DROP TABLE annotations")
    conn.execute("PRAGMA user_version = 4")
    conn.close()
    conn = connect(path)
    init_db(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 5
    Repos(conn).conn.execute("SELECT musician_id, page_id, rev, data FROM annotations").fetchall()
    conn.close()
    old = sqlite3.connect(tmp_path / "tutti.vor-v5.db")
    assert old.execute("PRAGMA user_version").fetchone()[0] == 4
    old.close()

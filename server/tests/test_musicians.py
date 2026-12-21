"""Musiker (Stimmen gelten für alle ihre Geräte), Konzertmappen und Tablet-Geräte."""

import io
import sqlite3

import pytest
from conftest import bearer, register
from PIL import Image

from tutti_server.db import SCHEMA_VERSION, ConflictError, NotFoundError, Repos, connect, init_db


@pytest.fixture
def repos(tmp_path):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    yield Repos(conn)
    conn.close()


# ---- Datenbank ----


def test_musician_instruments_apply_to_all_devices(repos):
    m = repos.musicians.create("Florian")
    pb = repos.devices.create("PB-1", "PB700", "h1")
    tab = repos.devices.create("AND-1", "SM-X200", "h2", platform="android")
    repos.devices.assign(pb.id, m.id)
    repos.devices.assign(tab.id, m.id)
    repos.musicians.set_instruments(m.id, ["Horn_1", "Trompete_2"])
    assert repos.devices.get(pb.id).instruments == ["Trompete_2", "Horn_1"]
    assert repos.devices.get(tab.id).instruments == ["Trompete_2", "Horn_1"]
    assert repos.devices.get(tab.id).platform == "android"
    assert repos.devices.get(pb.id).musician_name == "Florian"
    got = repos.musicians.get(m.id)
    assert got.instruments == ["Trompete_2", "Horn_1"]
    assert [d.id for d in got.devices] == [pb.id, tab.id]


def test_unassigned_device_has_no_instruments(repos):
    d = repos.devices.create("PB-1", "PB700", "h1")
    assert repos.devices.get(d.id).instruments == []
    assert repos.devices.get(d.id).musician_id is None
    assert repos.devices.get(d.id).platform == "pocketbook"


def test_deleting_musician_keeps_devices_unassigned(repos):
    m = repos.musicians.create("Florian")
    d = repos.devices.create("PB-1", "PB700", "h1")
    repos.devices.assign(d.id, m.id)
    repos.musicians.set_instruments(m.id, ["Horn_1"])
    repos.musicians.delete(m.id)
    dev = repos.devices.get(d.id)
    assert dev.musician_id is None and dev.instruments == []
    with pytest.raises(NotFoundError):
        repos.musicians.get(m.id)


def test_musician_names_unique_and_renamable(repos):
    m = repos.musicians.create("Florian")
    with pytest.raises(ConflictError):
        repos.musicians.create("florian")
    assert repos.musicians.rename(m.id, "  Florian   Huber ").name == "Florian Huber"
    with pytest.raises(ValueError):
        repos.musicians.create("")


def test_assign_unknown_musician_is_not_found(repos):
    d = repos.devices.create("PB-1", "PB700", "h1")
    with pytest.raises(NotFoundError):
        repos.devices.assign(d.id, 999)


def test_deleting_custom_part_removes_it_from_musicians(repos):
    akk = repos.instruments.create("Akkordeon", "sonstige")
    m = repos.musicians.create("Anna")
    repos.musicians.set_instruments(m.id, [akk.id, "Horn_1"])
    repos.instruments.delete(akk.id)
    assert repos.musicians.get(m.id).instruments == ["Horn_1"]


def test_book_kind(repos):
    assert repos.books.create("Marschbuch 1").kind == "marsch"
    k = repos.books.create("Frühjahrskonzert", kind="konzert")
    assert k.kind == "konzert"
    assert {b.name: b.kind for b in repos.books.list()} == {
        "Marschbuch 1": "marsch",
        "Frühjahrskonzert": "konzert",
    }
    with pytest.raises(ValueError):
        repos.books.create("X", kind="oper")


# ---- Migration v2 → v3 ----


def _v2_db(path):
    old = sqlite3.connect(path)
    old.executescript(
        """CREATE TABLE books (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                               created_at TEXT NOT NULL DEFAULT (datetime('now')),
                               lineup_id INTEGER);
           CREATE TABLE devices (id INTEGER PRIMARY KEY, serial TEXT NOT NULL UNIQUE,
                                 model TEXT NOT NULL DEFAULT '', name TEXT, token_hash TEXT NOT NULL,
                                 created_at TEXT NOT NULL DEFAULT (datetime('now')), last_seen TEXT);
           CREATE TABLE device_instruments (device_id INTEGER NOT NULL, instrument TEXT NOT NULL,
                                            PRIMARY KEY (device_id, instrument));
           INSERT INTO books(name) VALUES ('Marschbuch');
           INSERT INTO devices(id, serial, model, name, token_hash)
             VALUES (1, 'A', 'PB700', 'Horn Florian', 'h1');
           INSERT INTO devices(id, serial, model, name, token_hash)
             VALUES (2, 'B', 'PB700', NULL, 'h2');
           INSERT INTO devices(id, serial, model, name, token_hash)
             VALUES (3, 'C', 'PB700', NULL, 'h3');
           INSERT INTO devices(id, serial, model, name, token_hash)
             VALUES (4, 'D', 'PB700', 'Horn Florian 2', 'h4');
           INSERT INTO device_instruments VALUES (1, 'Horn_1'), (2, 'Trompete_1'), (2, 'Posaune_1');
           INSERT INTO device_instruments VALUES (4, 'Horn_2');
           PRAGMA user_version = 2;"""
    )
    old.close()


def test_migrates_v2_device_assignments_to_musicians(tmp_path):
    path = tmp_path / "v2.db"
    _v2_db(path)
    conn = connect(path)
    init_db(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 6
    r = Repos(conn)
    assert r.books.list()[0].kind == "marsch"
    # Jedes Gerät mit Stimmen wird ein Musiker mit diesen Stimmen; ohne Stimmen bleibt es frei.
    devs = {d.serial: d for d in r.devices.list()}
    assert devs["A"].musician_name == "Horn Florian" and devs["A"].instruments == ["Horn_1"]
    assert devs["B"].musician_name == "Musiker 2" and devs["B"].instruments == ["Trompete_1", "Posaune_1"]
    assert devs["C"].musician_id is None and devs["C"].instruments == []
    assert devs["D"].musician_name == "Horn Florian 2"
    assert all(d.platform == "pocketbook" for d in devs.values())
    assert len(r.musicians.list()) == 3
    # vor der Umstellung bleibt eine Kopie der alten Datenbank liegen
    old = sqlite3.connect(tmp_path / "v2.vor-v6.db")
    assert old.execute("PRAGMA user_version").fetchone()[0] == 2
    assert old.execute("SELECT COUNT(*) FROM device_instruments").fetchone()[0] == 4
    old.close()
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "device_instruments" not in tables
    init_db(conn)  # idempotent
    conn.close()


# ---- Web-API ----


def test_musicians_api(admin):
    d = register(admin)
    r = admin.post("/api/musicians", json={"name": "Florian"})
    assert r.status_code == 201
    mid = r.get_json()["id"]
    assert admin.post("/api/musicians", json={"name": "florian"}).status_code == 409
    r = admin.put(f"/api/musicians/{mid}/instruments", json={"instruments": ["Horn_1", "Trompete_1"]})
    assert r.status_code == 200 and r.get_json()["instruments"] == ["Trompete_1", "Horn_1"]
    assert admin.put(f"/api/musicians/{mid}/instruments", json={"instruments": ["Tuba_9"]}).status_code == 400
    r = admin.patch(f"/api/devices/{d['device_id']}", json={"musician_id": mid})
    assert r.status_code == 200 and r.get_json()["musician_id"] == mid
    assert r.get_json()["instruments"] == ["Trompete_1", "Horn_1"]
    lst = admin.get("/api/musicians").get_json()
    assert lst[0]["name"] == "Florian" and lst[0]["devices"][0]["serial"] == "JZ4E0800667221W000U9"
    assert "token_hash" not in lst[0]["devices"][0]
    assert (
        admin.patch(f"/api/musicians/{mid}", json={"name": "Florian H."}).get_json()["name"] == "Florian H."
    )
    r = admin.patch(f"/api/devices/{d['device_id']}", json={"musician_id": None})
    assert r.get_json()["musician_id"] is None
    assert admin.patch(f"/api/devices/{d['device_id']}", json={"musician_id": 999}).status_code == 404
    assert admin.patch(f"/api/devices/{d['device_id']}", json={"musician_id": "x"}).status_code == 400
    assert admin.delete(f"/api/musicians/{mid}").status_code == 204
    assert admin.get("/api/musicians").get_json() == []
    assert admin.get("/api/devices").get_json()[0]["musician_id"] is None


def test_musicians_api_requires_login(client, settings):
    from tutti_server.auth import set_password

    set_password(settings, "k", "geheim123")
    assert client.get("/api/musicians").status_code == 401


def test_old_device_instrument_route_is_gone(admin):
    d = register(admin)
    r = admin.put(f"/api/devices/{d['device_id']}/instruments", json={"instruments": ["Horn_1"]})
    assert r.status_code in (404, 405)


def test_book_kind_via_api(admin):
    r = admin.post("/api/books", json={"name": "Frühjahrskonzert", "kind": "konzert"})
    assert r.status_code == 201 and r.get_json()["kind"] == "konzert"
    assert admin.post("/api/books", json={"name": "X", "kind": "oper"}).status_code == 400
    assert admin.post("/api/books", json={"name": "Marschbuch"}).get_json()["kind"] == "marsch"


# ---- Geräte ----


def _tablet(client, serial="tutti-0b1c2d3e"):
    r = client.post(
        "/api/device/register", json={"serial": serial, "model": "SM-X200", "platform": "android"}
    )
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_register_platform(client, services):
    repos, _ = services
    t = _tablet(client)
    p = register(client)
    assert repos.devices.get(t["device_id"]).platform == "android"
    assert repos.devices.get(p["device_id"]).platform == "pocketbook"
    r = client.post("/api/device/register", json={"serial": "Z1", "model": "x", "platform": "ios"})
    assert r.status_code == 400


def test_reregistration_unassigns_musician(client, services):
    repos, _ = services
    t = _tablet(client)
    m = repos.musicians.create("Florian")
    repos.devices.assign(t["device_id"], m.id)
    _tablet(client)
    assert repos.devices.get(t["device_id"]).musician_id is None


def test_me_reports_musician(client, services):
    repos, _ = services
    t = _tablet(client)
    m = repos.musicians.create("Florian")
    repos.devices.assign(t["device_id"], m.id)
    repos.musicians.set_instruments(m.id, ["Horn_1"])
    body = client.get("/api/device/me", headers=bearer(t["token"])).get_json()
    assert body["musician"] == "Florian" and body["instruments"] == ["Horn_1"]
    assert body["platform"] == "android"


@pytest.fixture
def both_kinds(services):
    repos, svc = services
    mb = repos.books.create("Marschbuch 1")
    kb = repos.books.create("Frühjahrskonzert", kind="konzert")
    m1 = repos.marches.create(mb.id, "Arosa")
    s1 = repos.marches.create(kb.id, "Arsenal")
    repos.marches.update(s1.id, label="3")
    svc.add(m1.id, "Horn_1", b"\x89PNG marsch")
    svc.add(s1.id, "Horn_1", b"\x89PNG konzert")
    return {"marsch": mb, "konzert": kb}


def _with_horn(repos, device_id):
    m = repos.musicians.create(f"M{device_id}")
    repos.devices.assign(device_id, m.id)
    repos.musicians.set_instruments(m.id, ["Horn_1"])


def test_pocketbook_manifest_has_only_march_books(client, services, both_kinds):
    repos, _ = services
    p = register(client)
    _with_horn(repos, p["device_id"])
    books = client.get("/api/device/manifest/Horn_1", headers=bearer(p["token"])).get_json()["books"]
    assert [b["name"] for b in books] == ["Marschbuch 1"]
    konzert_page = repos.pages.list(repos.marches.list(both_kinds["konzert"].id)[0].id, "Horn_1")[0]
    r = client.get(f"/api/device/pages/{konzert_page.id}", headers=bearer(p["token"]))
    assert r.status_code == 403


def test_tablet_manifest_has_both_kinds(client, services, both_kinds):
    repos, _ = services
    t = _tablet(client)
    _with_horn(repos, t["device_id"])
    books = client.get("/api/device/manifest/Horn_1", headers=bearer(t["token"])).get_json()["books"]
    assert [(b["name"], b["kind"]) for b in books] == [
        ("Frühjahrskonzert", "konzert"),
        ("Marschbuch 1", "marsch"),
    ]
    assert books[0]["marches"][0]["label"] == "3"


# ---- Seitenformat ----


def _upload(admin, size=(800, 1100)):
    buf = io.BytesIO()
    Image.new("L", size, 90).save(buf, format="PNG")
    r = admin.post(
        "/api/editor/sessions",
        data={"file": (io.BytesIO(buf.getvalue()), "s.png")},
        content_type="multipart/form-data",
    )
    return r.get_json()["session_id"]


def _png_size(data: bytes):
    return Image.open(io.BytesIO(data)).size


def test_konzert_pages_are_portrait(admin, services):
    repos, _ = services
    kb = repos.books.create("Frühjahrskonzert", kind="konzert")
    s = repos.marches.create(kb.id, "Arsenal")
    sid = _upload(admin)
    r = admin.post(
        f"/api/editor/sessions/{sid}/pages/0/save", json={"ops": {}, "march_id": s.id, "instrument": "Horn_1"}
    )
    assert r.status_code == 201
    img = admin.get(f"/api/pages/{r.get_json()['page_id']}/image").data
    assert _png_size(img) == (1654, 2339)
    preview = admin.post(
        f"/api/editor/sessions/{sid}/pages/0/preview", json={"ops": {}, "format": "konzert"}
    ).data
    assert _png_size(preview) == (1654, 2339)
    preview = admin.post(f"/api/editor/sessions/{sid}/pages/0/preview", json={"ops": {}}).data
    assert _png_size(preview) == (1680, 1264)
    bad = admin.post(f"/api/editor/sessions/{sid}/pages/0/preview", json={"ops": {}, "format": "x"})
    assert bad.status_code == 400

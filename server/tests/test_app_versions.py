"""Geräte melden ihre App-Version; Server bietet Updates an (Schema v7)."""

import sqlite3

from conftest import bearer

from tutti_server.db import SCHEMA_VERSION, connect, init_db
from tutti_server.version import get_version


def _tablet(client, serial="tutti-aaaa"):
    r = client.post(
        "/api/device/register", json={"serial": serial, "model": "SM-X200", "platform": "android"}
    )
    return r.get_json()


def test_schema_version_is_7():
    assert SCHEMA_VERSION == 7


def test_version_header_is_stored_and_shown(admin, client):
    t = _tablet(client)
    h = {**bearer(t["token"]), "X-Tutti-Version": "2.6.0"}
    assert client.get("/api/device/me", headers=h).status_code == 200
    dev = admin.get("/api/devices").get_json()[0]
    assert dev["app_version"] == "2.6.0"
    # andere Version → aktualisiert
    client.get("/api/device/me", headers={**bearer(t["token"]), "X-Tutti-Version": "2.7.0"})
    assert admin.get("/api/devices").get_json()[0]["app_version"] == "2.7.0"


def test_invalid_version_header_is_ignored(admin, client):
    t = _tablet(client)
    client.get("/api/device/me", headers={**bearer(t["token"]), "X-Tutti-Version": "<script>"})
    client.get("/api/device/me", headers={**bearer(t["token"]), "X-Tutti-Version": "9" * 40})
    assert admin.get("/api/devices").get_json()[0]["app_version"] is None


def test_me_offers_tablet_update_when_apk_bundled(client, app, tmp_path):
    apk = tmp_path / "tutti-9.9.9-android.apk"
    apk.write_bytes(b"PK\x03\x04apk")
    app.extensions["tutti_apk"] = apk
    t = _tablet(client)
    me = client.get("/api/device/me", headers=bearer(t["token"])).get_json()
    assert me["server_version"] == get_version()
    assert me["update"] == {"version": get_version(), "url": "/api/device/app/android"}
    r = client.get("/api/device/app/android", headers=bearer(t["token"]))
    assert r.status_code == 200 and r.data == b"PK\x03\x04apk"
    assert r.mimetype == "application/vnd.android.package-archive"


def test_no_tablet_update_without_apk(client, app):
    app.extensions["tutti_apk"] = None
    t = _tablet(client)
    me = client.get("/api/device/me", headers=bearer(t["token"])).get_json()
    assert me["update"] is None
    assert client.get("/api/device/app/android", headers=bearer(t["token"])).status_code == 404


def test_pocketbook_update_is_by_usb(client):
    r = client.post("/api/device/register", json={"serial": "PB1", "model": "PB700"})
    me = client.get("/api/device/me", headers=bearer(r.get_json()["token"])).get_json()
    assert me["update"] == {"version": get_version(), "url": None}


def test_apk_download_needs_token(client):
    assert client.get("/api/device/app/android").status_code == 401


def test_migration_v6_adds_app_version(tmp_path):
    path = tmp_path / "tutti.db"
    conn = connect(path)
    init_db(conn)
    conn.executescript(
        """CREATE TABLE d2 AS SELECT id, serial, model, name, token_hash, created_at, last_seen,
                  musician_id, platform FROM devices;
           DROP TABLE devices; ALTER TABLE d2 RENAME TO devices; PRAGMA user_version = 6;"""
    )
    conn.close()
    conn = connect(path)
    init_db(conn)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(devices)")}
    assert "app_version" in cols
    conn.close()
    assert sqlite3.connect(tmp_path / "tutti.vor-v7.db").execute("PRAGMA user_version").fetchone()[0] == 6

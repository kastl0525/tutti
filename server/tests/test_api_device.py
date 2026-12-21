import json
import os
from pathlib import Path

import pytest
from conftest import assign, bearer, register

FIXTURE = Path(__file__).parent / "fixtures" / "manifest_horn1.json"


class DeviceClient:
    def __init__(self, client, token, device_id):
        self.c, self.token, self.id = client, token, device_id

    def get(self, url):
        return self.c.get(url, headers=bearer(self.token))


def me(client, token):
    return client.get("/api/device/me", headers=bearer(token))


@pytest.fixture
def device_client(client):
    d = register(client)
    return DeviceClient(client, d["token"], d["device_id"])


@pytest.fixture
def device_client_with_horn1(services, device_client):
    repos, _ = services
    assign(repos, device_client.id, ["Horn_1"])
    return device_client


@pytest.fixture
def library(services):
    repos, svc = services
    zz = repos.books.create("Zapfenstreich")
    aa = repos.books.create("Gruß aus Seeham")
    m1 = repos.marches.create(aa.id, "Kaiser's / Marsch")
    m2 = repos.marches.create(aa.id, "Ohne Horn")
    m3 = repos.marches.create(aa.id, "..")
    repos.marches.update(m1.id, label="12a")
    m4 = repos.marches.create(zz.id, "Abendlied")
    svc.add(m1.id, "Horn_1", b"\x89PNG fixture page 1")
    svc.add(m1.id, "Horn_1", b"\x89PNG fixture page 2")
    svc.add(m2.id, "Trompete_1", b"\x89PNG fixture page 3")
    svc.add(m3.id, "Horn_1", b"\x89PNG fixture page 4")
    svc.add(m4.id, "Horn_1", b"\x89PNG fixture page 5")
    repos.marches.reorder(aa.id, [m3.id, m2.id, m1.id])
    return {"aa": aa, "zz": zz}


def manifest(dc, instrument):
    return dc.get(f"/api/device/manifest/{instrument}")


def test_register_requires_serial(client):
    assert client.post("/api/device/register", json={}).status_code == 400
    assert client.post("/api/device/register", json={"serial": "x" * 200}).status_code == 400


def test_register_returns_token_once(client):
    a = register(client)
    b = register(client)
    assert a["device_id"] == b["device_id"]
    assert a["token"] != b["token"]
    assert me(client, a["token"]).status_code == 401
    assert me(client, b["token"]).status_code == 200


def test_token_stored_hashed(client, services):
    a = register(client)
    row = services[0].conn.execute("SELECT token_hash FROM devices").fetchone()
    assert row[0] and a["token"] not in row[0]


def test_bad_token_401(client):
    r = me(client, "nope")
    assert r.status_code == 401 and r.get_json()["error"]["code"] == "device_unknown"


def test_new_device_has_no_instruments(device_client):
    r = device_client.get("/api/device/me")
    body = r.get_json()
    assert {k: body[k] for k in ("name", "musician", "platform", "instruments", "labels")} == {
        "name": None, "musician": None, "platform": "pocketbook", "instruments": [], "labels": {}
    }


def test_me_updates_last_seen(device_client, services):
    device_client.get("/api/device/me")
    assert services[0].devices.get(device_client.id).last_seen is not None


def test_manifest_forbidden_until_assigned(device_client):
    r = manifest(device_client, "Horn_1")
    assert r.status_code == 403 and r.get_json()["error"]["code"] == "instrument_not_assigned"


def test_manifest_shape_and_order(device_client_with_horn1, library):
    data = manifest(device_client_with_horn1, "Horn_1").get_json()
    assert set(data) == {"generated_at", "books"}
    assert [b["name"] for b in data["books"]] == ["Gruß aus Seeham", "Zapfenstreich"]
    marches = data["books"][0]["marches"]
    assert [m["name"] for m in marches] == ["..", "Kaiser's / Marsch"]  # Position, nur mit Horn-Seiten
    assert marches[1]["label"] == "12a"
    assert [len(p["hash"]) for p in marches[1]["pages"]] == [64, 64]
    assert set(marches[1]["pages"][0]) == {"id", "hash"}


def test_manifest_fixture_is_current(device_client_with_horn1, library):
    data = manifest(device_client_with_horn1, "Horn_1").get_json()
    data["generated_at"] = "2026-12-16T00:00:00Z"
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if os.environ.get("TUTTI_UPDATE_FIXTURES"):
        FIXTURE.parent.mkdir(exist_ok=True)
        FIXTURE.write_text(text, encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == text, "TUTTI_UPDATE_FIXTURES=1 pytest neu erzeugen"


def test_page_download(device_client_with_horn1, library, services):
    repos, _ = services
    page = repos.conn.execute("SELECT id, hash FROM pages WHERE instrument='Horn_1' LIMIT 1").fetchone()
    r = device_client_with_horn1.get(f"/api/device/pages/{page['id']}")
    assert r.status_code == 200 and r.mimetype == "image/png"
    assert r.headers["ETag"] == f'"{page["hash"]}"'


def test_page_of_other_instrument_forbidden(device_client_with_horn1, library, services):
    pid = services[0].conn.execute("SELECT id FROM pages WHERE instrument='Trompete_1'").fetchone()[0]
    assert device_client_with_horn1.get(f"/api/device/pages/{pid}").status_code == 403
    assert device_client_with_horn1.get("/api/device/pages/9999").status_code == 404


def test_revoked_instrument_forbidden(device_client_with_horn1, services):
    assign(services[0], device_client_with_horn1.id, [])
    assert manifest(device_client_with_horn1, "Horn_1").status_code == 403


def test_unknown_instrument_manifest_404(device_client_with_horn1):
    assert manifest(device_client_with_horn1, "Tuba_9").status_code == 404


def test_deleted_device_gets_401(admin, device_client):
    assert admin.delete(f"/api/devices/{device_client.id}").status_code == 204
    r = device_client.get("/api/device/me")
    assert r.status_code == 401 and r.get_json()["error"]["code"] == "device_unknown"


def test_device_token_does_not_open_admin_routes(device_client, settings):
    from tutti_server.auth import set_password

    set_password(settings, "k", "geheim123")
    assert device_client.get("/api/books").status_code == 401


def test_reregistration_clears_assignments(client, services):
    a = register(client)
    assign(services[0], a["device_id"], ["Horn_1"])
    b = register(client)  # z. B. jemand, der nur die Seriennummer kennt
    r = me(client, b["token"])
    assert r.get_json()["instruments"] == []
    assert services[0].devices.get(a["device_id"]).instruments == []

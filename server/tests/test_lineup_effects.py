"""Die Besetzung eines Buchs wirkt auf Hochladen, Stimmenliste und Geräte-Sync."""

import io

import pytest
from conftest import bearer, make_png, register

from tutti_server.store import NotInLineupError


@pytest.fixture
def church(services):
    """Kirchenbuch mit Besetzung Horn 1 + Akkordeon; Horn 2 hat schon alte Noten."""
    repos, svc = services
    akk = repos.instruments.create("Akkordeon", "sonstige")
    lu = repos.lineups.create("Kirche", ["Horn_1", akk.id])
    book = repos.books.create("Kirchenbuch")
    march = repos.marches.create(book.id, "Choral")
    svc.add(march.id, "Horn_1", b"\x89PNG horn1")
    svc.add(march.id, "Horn_2", b"\x89PNG horn2")  # vor der Besetzung hochgeladen
    svc.add(march.id, akk.id, b"\x89PNG akk")
    repos.books.set_lineup(book.id, lu.id)
    return {"book": book, "march": march, "akk": akk.id, "lineup": lu}


def test_service_refuses_parts_outside_lineup(services, church):
    _, svc = services
    with pytest.raises(NotInLineupError):
        svc.add(church["march"].id, "Horn_2", b"\x89PNG neu")


def test_editor_save_outside_lineup_is_409(admin, church):
    sid = admin.post("/api/editor/sessions", data={"file": (io.BytesIO(make_png()), "a.png")},
                     content_type="multipart/form-data").get_json()["session_id"]
    url = f"/api/editor/sessions/{sid}/pages/0/save"
    r = admin.post(url, json={"march_id": church["march"].id, "instrument": "Horn_2"})
    assert r.status_code == 409 and r.get_json()["error"]["code"] == "not_in_lineup"
    r = admin.post(url, json={"march_id": church["march"].id, "instrument": church["akk"]})
    assert r.status_code == 201  # eigene Stimme der Besetzung geht


def test_parts_list_hides_parts_outside_lineup(admin, church):
    parts = admin.get(f"/api/marches/{church['march'].id}/parts").get_json()
    assert [p["instrument"] for p in parts] == ["Horn_1", church["akk"]]
    m = admin.get(f"/api/marches/{church['march'].id}").get_json()
    assert (m["part_count"], m["hidden_part_count"]) == (2, 1)


def test_hidden_notes_come_back_when_part_returns(admin, church):
    lu = church["lineup"]
    admin.put(f"/api/lineups/{lu.id}", json={"instruments": ["Horn_1", "Horn_2", church["akk"]]})
    parts = admin.get(f"/api/marches/{church['march'].id}/parts").get_json()
    assert "Horn_2" in [p["instrument"] for p in parts]


def test_device_gets_book_only_for_parts_in_lineup(client, services, church):
    repos, _ = services
    d = register(client)
    repos.devices.set_instruments(d["device_id"], ["Horn_1", "Horn_2", church["akk"]])
    h = bearer(d["token"])
    books = lambda i: client.get(f"/api/device/manifest/{i}", headers=h).get_json()["books"]  # noqa: E731
    assert [b["name"] for b in books("Horn_1")] == ["Kirchenbuch"]
    assert books("Horn_2") == []  # Noten da, aber nicht in der Besetzung
    assert [b["name"] for b in books(church["akk"])] == ["Kirchenbuch"]


def test_device_me_sends_names_for_custom_instruments(client, services, church):
    repos, _ = services
    d = register(client)
    repos.devices.set_instruments(d["device_id"], ["Horn_1", church["akk"]])
    me = client.get("/api/device/me", headers=bearer(d["token"])).get_json()
    assert me["instruments"] == ["Horn_1", church["akk"]]
    assert me["labels"] == {"Horn_1": "Horn 1", church["akk"]: "Akkordeon"}


def test_assign_custom_instrument_to_device(admin, client, church):
    d = register(client)
    r = admin.put(f"/api/devices/{d['device_id']}/instruments", json={"instruments": [church["akk"]]})
    assert r.status_code == 200 and r.get_json()["instruments"] == [church["akk"]]
    r = admin.put(f"/api/devices/{d['device_id']}/instruments", json={"instruments": ["Eigen_99"]})
    assert r.status_code == 400


def test_page_of_hidden_part_is_not_served_to_device(client, services, church):
    repos, _ = services
    d = register(client)
    repos.devices.set_instruments(d["device_id"], ["Horn_2"])
    pid = repos.pages.list(church["march"].id, "Horn_2")[0].id
    r = client.get(f"/api/device/pages/{pid}", headers=bearer(d["token"]))
    assert r.status_code == 403

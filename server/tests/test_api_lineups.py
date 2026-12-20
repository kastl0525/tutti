"""API: eigene Stimmen, Besetzungsvarianten, Besetzung eines Buchs."""


def test_catalog_contains_custom_instruments(admin):
    admin.post("/api/instruments", json={"name": "Akkordeon", "group": "sonstige"})
    j = admin.get("/api/catalog").get_json()
    assert len(j["instruments"]) == 31
    akk = j["instruments"][-1]
    assert akk == {"id": "Eigen_1", "register": "Akkordeon", "stimme": "", "short": "Akkordeon",
                   "group": "sonstige", "color": "#6b645a", "custom": True}
    assert j["groups"][-1] == {"id": "sonstige", "label": "Sonstige"}


def test_custom_instrument_crud(admin):
    r = admin.post("/api/instruments", json={"name": "Horn 1+2", "group": "blech"})
    assert r.status_code == 201 and r.get_json() == {"id": "Eigen_1", "name": "Horn 1+2", "group": "blech"}
    assert admin.get("/api/instruments").get_json() == [r.get_json()]
    r = admin.patch("/api/instruments/Eigen_1", json={"name": "Horn 1 und 2"})
    assert r.get_json()["name"] == "Horn 1 und 2"
    assert admin.delete("/api/instruments/Eigen_1").status_code == 204
    assert admin.get("/api/instruments").get_json() == []


def test_custom_instrument_errors(admin):
    assert admin.post("/api/instruments", json={"name": "", "group": "blech"}).status_code == 400
    assert admin.post("/api/instruments", json={"name": "X", "group": "geige"}).status_code == 400
    admin.post("/api/instruments", json={"name": "Alphorn", "group": "blech"})
    assert admin.post("/api/instruments", json={"name": "alphorn", "group": "blech"}).status_code == 409
    assert admin.patch("/api/instruments/Horn_1", json={"name": "x"}).status_code == 404


def test_lineup_crud(admin):
    r = admin.post("/api/lineups", json={"name": "Kirche", "instruments": ["Horn_2", "Horn_1"]})
    assert r.status_code == 201
    lu = r.get_json()
    assert lu == {"id": lu["id"], "name": "Kirche", "instruments": ["Horn_1", "Horn_2"], "book_count": 0}
    assert admin.get("/api/lineups").get_json() == [lu]
    r = admin.put(f"/api/lineups/{lu['id']}", json={"name": "Kirche klein", "instruments": ["Horn_1"]})
    assert r.get_json()["instruments"] == ["Horn_1"] and r.get_json()["name"] == "Kirche klein"
    assert admin.delete(f"/api/lineups/{lu['id']}").status_code == 204


def test_lineup_errors(admin):
    assert admin.post("/api/lineups", json={"name": "Leer", "instruments": []}).status_code == 400
    assert admin.post("/api/lineups", json={"name": "X", "instruments": ["Nope_1"]}).status_code == 400
    lu = admin.post("/api/lineups", json={"name": "Kirche", "instruments": ["Horn_1"]}).get_json()
    admin.post("/api/books", json={"name": "Kirchenbuch", "lineup_id": lu["id"]})
    r = admin.delete(f"/api/lineups/{lu['id']}")
    assert r.status_code == 409 and r.get_json()["error"]["code"] == "conflict"


def test_book_with_lineup(admin):
    lu = admin.post("/api/lineups", json={"name": "Kirche", "instruments": ["Horn_1", "Horn_2"]}).get_json()
    b = admin.post("/api/books", json={"name": "Kirchenbuch", "lineup_id": lu["id"]}).get_json()
    assert b["lineup_id"] == lu["id"] and b["lineup_name"] == "Kirche"
    full = admin.get(f"/api/books/{b['id']}").get_json()
    assert full["instruments"] == ["Horn_1", "Horn_2"]
    plain = admin.post("/api/books", json={"name": "Marschbuch"}).get_json()
    assert len(admin.get(f"/api/books/{plain['id']}").get_json()["instruments"]) == 30


def test_change_book_lineup_and_name(admin):
    lu = admin.post("/api/lineups", json={"name": "Kirche", "instruments": ["Horn_1"]}).get_json()
    b = admin.post("/api/books", json={"name": "Buch"}).get_json()
    r = admin.patch(f"/api/books/{b['id']}", json={"lineup_id": lu["id"]})
    assert r.status_code == 200 and r.get_json()["lineup_id"] == lu["id"] and r.get_json()["name"] == "Buch"
    r = admin.patch(f"/api/books/{b['id']}", json={"lineup_id": None, "name": "Neu"})
    assert r.get_json()["lineup_id"] is None and r.get_json()["name"] == "Neu"
    assert admin.patch(f"/api/books/{b['id']}", json={"lineup_id": 999}).status_code == 404
    assert admin.patch(f"/api/books/{b['id']}", json={"lineup_id": "x"}).status_code == 400
    assert admin.post("/api/books", json={"name": "Y", "lineup_id": 999}).status_code == 404

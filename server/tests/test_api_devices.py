from conftest import register


def test_list_and_assign(admin):
    d = register(admin)
    lst = admin.get("/api/devices").get_json()
    assert len(lst) == 1 and lst[0]["serial"] == "JZ4E0800667221W000U9" and lst[0]["instruments"] == []
    assert lst[0]["model"] == "PB700" and "token_hash" not in lst[0]
    url = f"/api/devices/{d['device_id']}/instruments"
    r = admin.put(url, json={"instruments": ["Horn_1", "Trompete_1"]})
    assert r.status_code == 200 and r.get_json()["instruments"] == ["Trompete_1", "Horn_1"]


def test_assign_unknown_instrument_is_400(admin):
    d = register(admin)
    r = admin.put(f"/api/devices/{d['device_id']}/instruments", json={"instruments": ["Tuba_9"]})
    assert r.status_code == 400
    url = f"/api/devices/{d['device_id']}/instruments"
    assert admin.put(url, json={"instruments": "x"}).status_code == 400


def test_rename(admin):
    d = register(admin)
    r = admin.patch(f"/api/devices/{d['device_id']}", json={"name": "Horn Sepp"})
    assert r.get_json()["name"] == "Horn Sepp"
    assert admin.patch(f"/api/devices/{d['device_id']}", json={"name": ""}).get_json()["name"] is None


def test_delete_and_missing(admin):
    d = register(admin)
    assert admin.delete(f"/api/devices/{d['device_id']}").status_code == 204
    assert admin.delete(f"/api/devices/{d['device_id']}").status_code == 404
    assert admin.get("/api/devices").get_json() == []


def test_requires_login(client, settings):
    from tutti_server.auth import set_password

    set_password(settings, "k", "geheim123")
    assert client.get("/api/devices").status_code == 401

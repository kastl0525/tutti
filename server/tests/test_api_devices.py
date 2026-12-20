from conftest import register


def test_list_rename_and_assign(admin):
    d = register(admin)
    lst = admin.get("/api/devices").get_json()
    assert len(lst) == 1 and lst[0]["serial"] == "JZ4E0800667221W000U9" and lst[0]["instruments"] == []
    assert lst[0]["model"] == "PB700" and "token_hash" not in lst[0] and lst[0]["musician_id"] is None
    mid = admin.post("/api/musicians", json={"name": "Sepp"}).get_json()["id"]
    r = admin.patch(f"/api/devices/{d['device_id']}", json={"name": "Horn Sepp", "musician_id": mid})
    assert r.get_json()["name"] == "Horn Sepp" and r.get_json()["musician_name"] == "Sepp"
    assert admin.patch(f"/api/devices/{d['device_id']}", json={"name": ""}).get_json()["name"] is None
    assert admin.patch(f"/api/devices/{d['device_id']}", json={"name": 5}).status_code == 400


def test_delete_and_missing(admin):
    d = register(admin)
    assert admin.delete(f"/api/devices/{d['device_id']}").status_code == 204
    assert admin.delete(f"/api/devices/{d['device_id']}").status_code == 404
    assert admin.get("/api/devices").get_json() == []


def test_requires_login(client, settings):
    from tutti_server.auth import set_password

    set_password(settings, "k", "geheim123")
    assert client.get("/api/devices").status_code == 401

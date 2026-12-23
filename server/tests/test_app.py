from tutti_server.catalog import CATALOG, instrument_ids
from tutti_server.config import load_settings
from tutti_server.version import get_version


def test_version(client):
    assert client.get("/api/version").json == {"version": get_version(), "api": 2}


def test_catalog_endpoint(client):
    j = client.get("/api/catalog").json
    assert len(j["instruments"]) == 30
    assert j["instruments"][0]["id"] == "Klarinette_Es"
    assert [g["id"] for g in j["groups"]] == ["holz", "blech", "schlagwerk", "sonstige"]


def test_instrument_ids_in_catalog_order():
    assert instrument_ids()[:2] == ["Klarinette_Es", "Klarinette_1"]
    assert instrument_ids() == [i["id"] for i in CATALOG["instruments"]]


def test_layout(tmp_path):
    s = load_settings(tmp_path)
    assert s.db_path == tmp_path / "data" / "tutti.db"
    assert s.temp_dir == tmp_path / "temp"
    assert s.backup_dir == tmp_path / "backups"
    assert s.http_port == 5000 and s.discovery_port == 5001 and s.announce_port == 5002


def test_tutti_home_env_overrides(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTTI_HOME", str(tmp_path / "x"))
    assert load_settings().home == tmp_path / "x"


def test_server_name_from_toml(tmp_path):
    (tmp_path / "tutti.toml").write_text('server_name = "Probelokal"\n', encoding="utf-8")
    assert load_settings(tmp_path).server_name == "Probelokal"


def test_version_is_not_empty():
    assert get_version()


def test_toml_from_windows_editor_with_bom(tmp_path):
    (tmp_path / "tutti.toml").write_text('server_name = "Kapelle"\n', encoding="utf-8-sig")
    s = load_settings(tmp_path)
    assert s.server_name == "Kapelle" and s.config_problem is None


def test_broken_toml_does_not_stop_the_server(tmp_path):
    for raw in (b"server_name = Kapelle", "server_name = \"K\u00f6stl\"".encode("latin-1")):
        (tmp_path / "tutti.toml").write_bytes(raw)
        s = load_settings(tmp_path)
        assert s.server_name == "Tutti" and "tutti.toml" in s.config_problem


def test_absurd_id_is_not_found(admin):
    huge = 2**63
    assert admin.get(f"/api/books/{huge}").status_code == 404
    assert admin.delete(f"/api/pages/{huge}").status_code == 404


def test_http_errors_are_german(admin, app, monkeypatch):
    def broken():
        raise RuntimeError("x")

    monkeypatch.setitem(app.view_functions, "meta.version", broken)
    app.config["PROPAGATE_EXCEPTIONS"] = False
    app.config["TESTING"] = False
    r = admin.get("/api/version")
    assert r.status_code == 500
    assert r.get_json()["error"] == {
        "code": "internal_server_error", "message": "Fehler im Server. Details stehen im Protokoll."
    }
    assert admin.post("/api/version").get_json()["error"]["message"] == "Anfrage nicht möglich"
    assert admin.get("/api/gibtsnicht").get_json()["error"]["message"] == "Nicht gefunden"
    app.config["MAX_CONTENT_LENGTH"] = 10
    r = admin.post("/api/books", json={"name": "zu lang für zehn Bytes"})
    assert r.status_code == 413 and "zu groß" in r.get_json()["error"]["message"]

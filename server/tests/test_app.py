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

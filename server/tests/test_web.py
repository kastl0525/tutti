import dataclasses

import pytest

from tutti_server.app import create_app


@pytest.fixture
def web(settings, tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>Tutti</title>", encoding="utf-8")
    (dist / "assets" / "app-abc123.js").write_text("console.log(1)")
    (dist / "favicon.svg").write_text("<svg/>")
    app = create_app(dataclasses.replace(settings, web_dist=dist))
    return app.test_client()


def test_root_serves_index(web):
    r = web.get("/")
    assert r.status_code == 200 and r.mimetype == "text/html"
    assert b"<title>Tutti</title>" in r.data
    assert r.headers["Cache-Control"] == "no-cache"


def test_client_routes_fall_back_to_index(web):
    for path in ("/geraete", "/buecher/3/maersche", "/login"):
        r = web.get(path)
        assert r.status_code == 200 and b"<title>Tutti</title>" in r.data


def test_assets_are_immutable(web):
    r = web.get("/assets/app-abc123.js")
    assert r.status_code == 200 and r.headers["Cache-Control"] == "max-age=31536000, immutable"
    assert web.get("/favicon.svg").status_code == 200


def test_missing_asset_is_404(web):
    assert web.get("/assets/weg.js").status_code == 404


def test_unknown_api_is_json_404(web, settings):
    from tutti_server.auth import set_password

    set_password(settings, "k", "geheim123")
    web.post("/api/auth/login", json={"username": "k", "password": "geheim123"})
    r = web.get("/api/gibtsnicht")
    assert r.status_code == 404 and r.get_json()["error"]["code"] == "not_found"


def test_traversal_blocked(web):
    r = web.get("/assets/..%2f..%2fetc/passwd")
    assert r.status_code == 404


def test_without_build_shows_hint(settings, tmp_path):
    app = create_app(dataclasses.replace(settings, web_dist=tmp_path / "fehlt"))
    r = app.test_client().get("/")
    assert r.status_code == 200 and b"npm run build" in r.data


def test_selftest(settings, tmp_path, monkeypatch):
    from tutti_server import __main__ as cli

    missing = dataclasses.replace(settings, web_dist=tmp_path / "fehlt")
    assert cli.cmd_selftest(missing) == 1
    dist = tmp_path / "ok"
    dist.mkdir()
    (dist / "index.html").write_text("x")
    assert cli.cmd_selftest(dataclasses.replace(settings, web_dist=dist)) == 0

import pytest

from tutti_server.auth import LoginThrottle, set_password


@pytest.fixture
def admin(settings):
    set_password(settings, "kapellmeister", "geheim123")
    return settings


def login(client, pw="geheim123", user="kapellmeister", ip="10.0.0.1"):
    return client.post(
        "/api/auth/login", json={"username": user, "password": pw}, environ_base={"REMOTE_ADDR": ip}
    )


def test_public_routes_without_login(client):
    assert client.get("/api/version").status_code == 200
    assert client.get("/api/catalog").status_code == 200


def test_without_auth_file_admin_routes_503(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 503
    assert "set-password" in r.get_json()["error"]["message"]


def test_device_routes_need_token_not_password(client):
    r = client.get("/api/device/me")
    assert r.status_code == 401


def test_admin_route_without_session_401(admin, client):
    assert client.get("/api/auth/me").status_code == 401


def test_login_ok(admin, client):
    assert login(client).status_code == 204
    r = client.get("/api/auth/me")
    assert r.status_code == 200 and r.get_json() == {"username": "kapellmeister"}


def test_login_wrong_password(admin, client):
    assert login(client, pw="falsch").status_code == 401
    assert login(client, user="jemand").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_sixth_failure_is_throttled(admin, client):
    for _ in range(5):
        assert login(client, pw="falsch").status_code == 401
    r = login(client, pw="falsch")
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    assert login(client).status_code == 429  # auch das richtige Passwort wartet
    assert login(client, ip="10.0.0.2").status_code == 204  # andere IP unberührt


def test_logout(admin, client):
    login(client)
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_password_change_invalidates_sessions(admin, client):
    login(client)
    set_password(admin, "kapellmeister", "neuesPasswort")
    assert client.get("/api/auth/me").status_code == 401
    assert login(client, pw="neuesPasswort").status_code == 204


def test_short_password_rejected(settings):
    with pytest.raises(ValueError):
        set_password(settings, "k", "kurz")


def test_session_lasts_30_days(app):
    assert app.permanent_session_lifetime.days == 30


def test_throttle_window_expires():
    t = LoginThrottle(max_attempts=2, window_s=10)
    t.fail("a", now=0)
    t.fail("a", now=1)
    assert t.retry_after("a", now=2) > 0
    assert t.retry_after("a", now=11.5) == 0


def test_cli_set_password(settings, monkeypatch):
    from tutti_server import __main__ as cli

    answers = iter(["geheim123", "geheim123"])
    monkeypatch.setattr(cli, "getpass", lambda prompt="": next(answers))
    monkeypatch.setattr("builtins.input", lambda prompt="": "chef")
    monkeypatch.setattr(cli, "load_settings", lambda: settings)
    assert cli.main(["set-password"]) == 0
    assert settings.auth_file.exists()


def test_first_start_asks_for_password(settings, monkeypatch):
    from tutti_server import __main__ as cli

    answers = iter(["geheim123", "geheim123"])
    monkeypatch.setattr(cli, "getpass", lambda prompt="": next(answers))
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True, raising=False)
    assert cli.ensure_password(settings) is True
    assert settings.auth_file.exists()


def test_first_start_without_console_does_not_block(settings, monkeypatch):
    from tutti_server import __main__ as cli

    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False, raising=False)
    assert cli.ensure_password(settings) is False

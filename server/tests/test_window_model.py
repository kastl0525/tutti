"""Logik hinter dem Server-Fenster (ohne Tk): Adressen, Passwort, Zustand, Laufender Server."""

import dataclasses
import http.server
import json
import socket
import threading
import urllib.request

import pytest

from tutti_server.config import ensure_dirs, load_settings
from tutti_server.runner import ServerRunner, is_tutti
from tutti_server.window_model import password_problem, web_urls


def test_lan_addresses_first_and_virtual_last():
    ifaces = [("172.24.0.1", ""), ("192.168.1.20", ""), ("10.0.0.5", ""), ("169.254.3.4", "")]
    assert web_urls(ifaces, 5000) == [
        "http://192.168.1.20:5000",
        "http://10.0.0.5:5000",
        "http://172.24.0.1:5000",
    ]


def test_no_network_means_localhost():
    assert web_urls([], 5000) == ["http://localhost:5000"]


@pytest.mark.parametrize(
    ("user", "pw", "pw2", "problem"),
    [
        ("kapellmeister", "geheim12", "geheim12", None),
        ("", "geheim12", "geheim12", "Benutzername fehlt"),
        ("kapellmeister", "kurz", "kurz", "Passwort: mindestens 8 Zeichen"),
        ("kapellmeister", "geheim12", "geheim13", "Passwörter stimmen nicht überein"),
    ],
)
def test_password_problem(user, pw, pw2, problem):
    assert password_problem(user, pw, pw2) == problem


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_runner_starts_and_stops(tmp_path):
    s = dataclasses.replace(load_settings(tmp_path), http_port=_free_port())
    ensure_dirs(s)
    runner = ServerRunner(s, discovery=False, backups=False)
    runner.start()
    try:
        assert runner.running and runner.error is None
        with urllib.request.urlopen(f"http://127.0.0.1:{s.http_port}/api/version", timeout=5) as r:
            assert "version" in json.loads(r.read())
    finally:
        runner.stop()
    assert not runner.running


def test_runner_reports_busy_port(tmp_path):
    port = _free_port()
    s = dataclasses.replace(load_settings(tmp_path), http_port=port)
    ensure_dirs(s)
    with socket.socket() as blocker:
        blocker.bind(("0.0.0.0", port))
        blocker.listen()
        runner = ServerRunner(s, discovery=False, backups=False)
        runner.start()
        runner.stop()
        assert runner.error and str(port) in runner.error


def test_runner_can_retry_after_busy_port(tmp_path):
    port = _free_port()
    s = dataclasses.replace(load_settings(tmp_path), http_port=port)
    ensure_dirs(s)
    runner = ServerRunner(s, discovery=False, backups=False)
    with socket.socket() as blocker:
        blocker.bind(("0.0.0.0", port))
        blocker.listen()
        runner.start()
        runner.stop()
        assert runner.error
    runner.start()
    try:
        assert runner.running and runner.error is None
    finally:
        runner.stop()


def _runner(tmp_path):
    s = load_settings(tmp_path)
    ensure_dirs(s)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        s = dataclasses.replace(s, http_port=probe.getsockname()[1])
    return s, ServerRunner(s, discovery=False, backups=False)


def test_runner_explains_damaged_database(tmp_path):
    s, runner = _runner(tmp_path)
    s.db_path.write_bytes(b"kaputt" * 1000)
    (s.backup_dir / "tutti-2026-12-20.zip").write_bytes(b"")
    (s.backup_dir / "tutti-2026-12-21.zip").write_bytes(b"")
    runner.start()
    assert not runner.running
    assert "Datenbank ist beschädigt" in runner.error
    assert "restore" in runner.error and "tutti-2026-12-21.zip" in runner.error
    runner.stop()


def test_runner_notices_when_the_server_dies(tmp_path):
    _, runner = _runner(tmp_path)
    runner.start()
    runner._server.stop()
    runner._thread.join(5)
    assert not runner.running and "unerwartet beendet" in runner.error
    runner.stop()
    runner.start()
    assert runner.running and runner.error is None
    runner.stop()
    assert runner.error is None


def test_runner_warns_about_newer_database(tmp_path):
    import sqlite3

    s, runner = _runner(tmp_path)
    runner.start()
    runner.stop()
    assert runner.notice is None
    conn = sqlite3.connect(s.db_path)
    conn.execute("PRAGMA user_version = 99")
    conn.close()
    runner.start()
    try:
        assert runner.running and "neueren Tutti-Version" in runner.notice
    finally:
        runner.stop()


def test_runner_passes_on_config_problem(tmp_path):
    (tmp_path / "tutti.toml").write_text("server_name = Kapelle", encoding="utf-8")
    _, runner = _runner(tmp_path)
    runner.start()
    try:
        assert runner.running and "tutti.toml" in runner.notice
    finally:
        runner.stop()


def test_tutti_is_told_apart_from_other_programs(tmp_path):
    port = _free_port()
    assert not is_tutti(port)  # niemand da
    s = dataclasses.replace(load_settings(tmp_path), http_port=port)
    ensure_dirs(s)
    runner = ServerRunner(s, discovery=False, backups=False)
    runner.start()
    try:
        assert is_tutti(port)
    finally:
        runner.stop()

    class Other(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<html>Router</html>")

        def log_message(self, *_):
            pass

    with http.server.HTTPServer(("127.0.0.1", 0), Other) as other:
        threading.Thread(target=other.serve_forever, daemon=True).start()
        assert not is_tutti(other.server_port)
        other.shutdown()


def test_second_start_opens_the_browser_only_for_tutti(tmp_path, monkeypatch):
    import tutti_server.window as window

    opened, windows = [], []

    class FakeWindow:
        def __init__(self, settings, runner, *_a, **_k):
            windows.append(runner.error)

        def run(self):
            pass

    monkeypatch.setattr(window, "ServerWindow", FakeWindow)
    monkeypatch.setattr(window.webbrowser, "open", opened.append)
    with socket.socket() as blocker:
        blocker.bind(("0.0.0.0", 0))
        blocker.listen()
        s = dataclasses.replace(load_settings(tmp_path), http_port=blocker.getsockname()[1])
        monkeypatch.setattr(window, "is_tutti", lambda port: True)
        assert window.run_window(s) == 0 and len(opened) == 1 and windows == []
        monkeypatch.setattr(window, "is_tutti", lambda port: False)
        window.run_window(s)
    assert len(opened) == 1 and "belegt" in windows[0]

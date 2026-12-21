"""Logik hinter dem Server-Fenster (ohne Tk): Adressen, Passwort, Zustand, Laufender Server."""

import dataclasses
import json
import socket
import urllib.request

import pytest

from tutti_server.config import ensure_dirs, load_settings
from tutti_server.runner import ServerRunner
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

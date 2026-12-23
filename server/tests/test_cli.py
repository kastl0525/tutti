"""Befehle der exe: restore, autostart."""

import zipfile

import pytest

import tutti_server.__main__ as cli
from tutti_server.autostart import Autostart
from tutti_server.backup import run_backup
from tutti_server.config import ensure_dirs, load_settings
from tutti_server.db import Repos, connect, init_db


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTTI_HOME", str(tmp_path))
    s = load_settings(tmp_path)
    ensure_dirs(s)
    conn = connect(s.db_path)
    init_db(conn)
    Repos(conn).books.create("Marschbuch 1")
    conn.close()
    return s


def test_restore_command(home, monkeypatch, capsys):
    path = run_backup(home)
    monkeypatch.setattr(cli, "port_free", lambda port: True)
    assert cli.main(["restore", str(path)]) == 0
    out = capsys.readouterr().out
    assert "wiederhergestellt" in out and "data.vor-wiederherstellung-" in out


def test_restore_command_refuses_bad_file(home, monkeypatch, tmp_path, capsys):
    bad = tmp_path / "x.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("a.txt", "x")
    monkeypatch.setattr(cli, "port_free", lambda port: True)
    assert cli.main(["restore", str(bad)]) == 1
    assert "kein Tutti-Backup" in capsys.readouterr().err


def test_restore_needs_a_file(home, capsys):
    assert cli.main(["restore"]) == 1


def test_autostart_writes_and_removes_startup_entry(tmp_path):
    exe = tmp_path / "tutti" / "tutti-server.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"MZ")
    startup = tmp_path / "Startup"
    startup.mkdir()
    a = Autostart(startup, exe)
    assert a.supported and not a.enabled
    a.enable()
    cmd = (startup / "Tutti-Server.cmd").read_text(encoding="utf-8")
    assert str(exe) in cmd and "--tray" in cmd and str(exe.parent) in cmd
    assert a.enabled
    a.disable()
    assert not a.enabled and not (startup / "Tutti-Server.cmd").exists()


def test_autostart_entry_for_other_exe_counts_as_off(tmp_path):
    startup = tmp_path / "Startup"
    startup.mkdir()
    (startup / "Tutti-Server.cmd").write_text('start "" "D:\\alt\\tutti-server.exe"', encoding="utf-8")
    exe = tmp_path / "tutti-server.exe"
    exe.write_bytes(b"MZ")
    assert not Autostart(startup, exe).enabled


def test_autostart_unsupported_without_exe():
    a = Autostart(None, None)
    assert not a.supported and not a.enabled
    with pytest.raises(RuntimeError):
        a.enable()


def test_autostart_api(admin, app, tmp_path):
    exe = tmp_path / "tutti-server.exe"
    exe.write_bytes(b"MZ")
    startup = tmp_path / "Startup"
    startup.mkdir()
    app.extensions["tutti_autostart"] = Autostart(startup, exe)
    assert admin.get("/api/autostart").get_json() == {"supported": True, "enabled": False}
    r = admin.put("/api/autostart", json={"enabled": True})
    assert r.get_json() == {"supported": True, "enabled": True}
    assert (startup / "Tutti-Server.cmd").exists()
    admin.put("/api/autostart", json={"enabled": False})
    assert not (startup / "Tutti-Server.cmd").exists()


def test_autostart_api_unsupported(admin, app):
    app.extensions["tutti_autostart"] = Autostart(None, None)
    r = admin.put("/api/autostart", json={"enabled": True})
    assert r.status_code == 409 and r.get_json()["error"]["code"] == "unsupported"


def test_autostart_command(home, monkeypatch, tmp_path, capsys):
    exe = tmp_path / "tutti-server.exe"
    exe.write_bytes(b"MZ")
    startup = tmp_path / "Startup"
    startup.mkdir()
    monkeypatch.setattr(cli, "autostart_for", lambda settings: Autostart(startup, exe))
    assert cli.main(["autostart", "on"]) == 0
    assert (startup / "Tutti-Server.cmd").exists()
    assert cli.main(["autostart", "off"]) == 0
    assert not (startup / "Tutti-Server.cmd").exists()


def test_autostart_entry_is_utf8_with_codepage(tmp_path):
    """cmd.exe liest die Datei sonst in der OEM-Codepage: Umlaute im Pfad wären kaputt."""
    a = Autostart(tmp_path / "Startup", tmp_path / "Jürgen 100%" / "tutti-server.exe")
    a.enable()
    raw = (tmp_path / "Startup" / "Tutti-Server.cmd").read_bytes()
    lines = raw.split(b"\r\n")
    assert lines[:2] == [b"@echo off", b"chcp 65001 >nul"]
    assert "Jürgen 100%%".encode() in lines[2]  # % verdoppelt, sonst Variable
    assert b"\r\r" not in raw
    assert a.enabled


def test_autostart_refresh_repairs_old_entry(tmp_path):
    exe = tmp_path / "tutti-server.exe"
    a = Autostart(tmp_path, exe)
    entry = tmp_path / "Tutti-Server.cmd"
    a.refresh()
    assert not entry.exists()  # aus bleibt aus
    entry.write_text(f'@echo off\nstart "Tutti" /d "{tmp_path}" "{exe}" --tray\n', encoding="utf-8")
    a.refresh()
    assert b"chcp 65001" in entry.read_bytes()


def test_autostart_refresh_repairs_old_entry_with_percent(tmp_path):
    folder = tmp_path / "100% Blasmusik"
    a = Autostart(tmp_path, folder / "tutti-server.exe")
    entry = tmp_path / "Tutti-Server.cmd"
    entry.write_text(f'@echo off\nstart "Tutti" /d "{folder}" "{a.exe}" --tray\n', encoding="utf-8")
    assert a.enabled
    a.refresh()
    assert "100%% Blasmusik" in entry.read_text(encoding="utf-8")


def test_restore_command_on_new_pc(home, monkeypatch, tmp_path_factory, capsys):
    path = run_backup(home)
    monkeypatch.setenv("TUTTI_HOME", str(tmp_path_factory.mktemp("neu")))
    monkeypatch.setattr(cli, "port_free", lambda port: True)
    assert cli.main(["restore", str(path)]) == 0
    out = capsys.readouterr().out
    assert "wiederhergestellt" in out and "bisherigen Daten" not in out


def test_restore_command_explains_broken_zip(home, monkeypatch, tmp_path, capsys):
    bad = tmp_path / "x.zip"
    bad.write_bytes(b"PK kaputt")
    monkeypatch.setattr(cli, "port_free", lambda port: True)
    assert cli.main(["restore", str(bad)]) == 1
    assert "Nicht wiederhergestellt: x.zip ist beschädigt" in capsys.readouterr().err

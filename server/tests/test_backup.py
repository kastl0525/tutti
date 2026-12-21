import os
import sqlite3
import threading
import time
import zipfile

import pytest

from tutti_server.backup import BackupScheduler, prune, run_backup
from tutti_server.config import ensure_dirs
from tutti_server.db import Repos, connect, init_db


def setup_data(settings):
    ensure_dirs(settings)
    conn = connect(settings.db_path)
    init_db(conn)
    Repos(conn).books.create("Gruß aus Seeham")
    (settings.pages_dir / "1.png").write_bytes(b"png1")
    return conn


def test_backup_contains_db_and_pages(settings):
    setup_data(settings)
    path = run_backup(settings)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        assert {"tutti.db", "pages/1.png"} <= names
        z.extract("tutti.db", settings.temp_dir)
    rows = sqlite3.connect(settings.temp_dir / "tutti.db").execute("SELECT name FROM books").fetchall()
    assert rows == [("Gruß aus Seeham",)]


def test_backup_keeps_seven(tmp_path):
    for i in range(10):
        p = tmp_path / f"tutti-2026120{i}-000000.zip"
        p.write_bytes(b"x")
        os.utime(p, (i, i))
    (tmp_path / "fremd.txt").write_text("bleibt")
    prune(tmp_path, keep=7)
    left = sorted(p.name for p in tmp_path.glob("*.zip"))
    assert len(left) == 7 and left[0] == "tutti-20261203-000000.zip"
    assert (tmp_path / "fremd.txt").exists()


def test_backup_while_writing_is_consistent(settings):
    conn = setup_data(settings)
    repos = Repos(conn)
    stop = threading.Event()

    def writer():
        i = 0
        while not stop.is_set():
            repos.books.create(f"Buch {i}")
            i += 1

    t = threading.Thread(target=writer)
    t.start()
    try:
        time.sleep(0.05)
        path = run_backup(settings)
    finally:
        stop.set()
        t.join()
    with zipfile.ZipFile(path) as z:
        z.extract("tutti.db", settings.temp_dir)
    check = sqlite3.connect(settings.temp_dir / "tutti.db")
    assert check.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert check.execute("SELECT COUNT(*) FROM books").fetchone()[0] >= 1


def test_scheduler_runs_on_start(settings):
    setup_data(settings)
    s = BackupScheduler(settings, interval_s=3600)
    s.start()
    deadline = time.time() + 5
    while not list(settings.backup_dir.glob("*.zip")) and time.time() < deadline:
        time.sleep(0.02)
    s.stop()
    assert len(list(settings.backup_dir.glob("*.zip"))) == 1


def test_backup_includes_band_logo(settings):
    setup_data(settings).close()
    (settings.data_dir / "kapellen-logo.png").write_bytes(b"\x89PNG logo")
    z = zipfile.ZipFile(run_backup(settings))
    assert z.read("kapellen-logo.png") == b"\x89PNG logo"


# ---- Kopie an einen zweiten Ort, Status, Wiederherstellen ----

from tutti_server.backup import BackupConfig, restore  # noqa: E402


def test_copy_goes_to_second_place_and_is_pruned(settings, tmp_path):
    setup_data(settings)
    second = tmp_path / "usb"
    second.mkdir()
    BackupConfig(settings).set_copy_dir(str(second))
    for i in range(3):
        old = second / f"tutti-2020010{i}-000000.zip"
        old.write_bytes(b"x")
        os.utime(old, (i, i))
    path = run_backup(settings, keep=2)
    assert (second / path.name).read_bytes() == path.read_bytes()
    assert len(list(second.glob("tutti-*.zip"))) == 2
    status = BackupConfig(settings).status()
    assert status["copy"]["ok"] is True and status["copy_dir"] == str(second)


def test_missing_second_place_is_reported_not_fatal(settings, tmp_path):
    setup_data(settings)
    second = tmp_path / "usb"
    second.mkdir()
    BackupConfig(settings).set_copy_dir(str(second))
    second.rmdir()  # USB-Stick abgezogen
    path = run_backup(settings)
    assert path.exists()
    copy = BackupConfig(settings).status()["copy"]
    assert copy["ok"] is False and copy["error"]


def test_copy_dir_must_exist_and_be_absolute(settings, tmp_path):
    cfg = BackupConfig(settings)
    with pytest.raises(ValueError):
        cfg.set_copy_dir("relativ/pfad")
    with pytest.raises(ValueError):
        cfg.set_copy_dir(str(tmp_path / "gibtsnicht"))
    with pytest.raises(ValueError):
        cfg.set_copy_dir(str(settings.backup_dir))  # derselbe Ordner bringt nichts
    cfg.set_copy_dir(None)
    assert cfg.status()["copy_dir"] is None


def test_status_lists_last_backup(settings):
    setup_data(settings)
    assert BackupConfig(settings).status()["last"] is None
    run_backup(settings)
    st = BackupConfig(settings).status()
    assert st["last"] and st["count"] == 1 and st["keep"] == 7


def test_api_backup(admin, settings, tmp_path):
    second = tmp_path / "nas"
    second.mkdir()
    r = admin.put("/api/backup", json={"copy_dir": str(second)})
    assert r.status_code == 200 and r.get_json()["copy_dir"] == str(second)
    r = admin.put("/api/backup", json={"copy_dir": "nicht/absolut"})
    assert r.status_code == 400 and r.get_json()["error"]["code"] == "invalid"
    r = admin.post("/api/backup/run")
    assert r.status_code == 200
    body = r.get_json()
    assert body["count"] == 1 and body["copy"]["ok"] is True
    assert len(list(second.glob("tutti-*.zip"))) == 1
    assert admin.get("/api/backup").get_json()["last"] == body["last"]


def test_api_backup_needs_login(client):
    assert client.get("/api/backup").status_code in (401, 503)  # ohne Passwort 503, sonst 401


def test_restore_replaces_data_and_keeps_old(settings):
    conn = setup_data(settings)
    conn.close()
    path = run_backup(settings)
    conn = connect(settings.db_path)
    Repos(conn).books.create("Nach dem Backup")
    conn.close()
    (settings.pages_dir / "2.png").write_bytes(b"neu")
    kept = restore(settings, path, port_free=lambda: True)
    assert kept.is_dir() and (kept / "tutti.db").exists() and (kept / "pages" / "2.png").exists()
    names = [r[0] for r in sqlite3.connect(settings.db_path).execute("SELECT name FROM books")]
    assert names == ["Gruß aus Seeham"]
    assert (settings.pages_dir / "1.png").read_bytes() == b"png1"
    assert not (settings.pages_dir / "2.png").exists()


def test_restore_refuses_while_server_runs(settings):
    setup_data(settings).close()
    path = run_backup(settings)
    with pytest.raises(RuntimeError, match="läuft"):
        restore(settings, path, port_free=lambda: False)


def test_restore_refuses_foreign_zip(settings, tmp_path):
    setup_data(settings).close()
    bad = tmp_path / "fremd.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("readme.txt", "x")
        z.writestr("../böse.png", "x")
    with pytest.raises(ValueError):
        restore(settings, bad, port_free=lambda: True)
    assert (settings.pages_dir / "1.png").exists()  # nichts angefasst

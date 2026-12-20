import os
import sqlite3
import threading
import time
import zipfile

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

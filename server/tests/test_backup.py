import os
import sqlite3
import threading
import time
import zipfile

import pytest

import tutti_server.backup as backup_module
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


# ---- Seiten-IDs nach dem Wiederherstellen ----


def _pages(settings):
    from tutti_server.store import PageService, PageStore

    repos = Repos(connect(settings.db_path))
    return repos, PageService(repos, PageStore(settings.data_dir))


def _march(repos):
    return repos.marches.create(repos.books.create("Marschbuch").id, "Marsch").id


def test_restore_never_reuses_page_ids(settings):
    """Markierungen auf den Tablets hängen an der Seiten-ID, auch für Seiten nach dem Backup."""
    setup_data(settings).close()
    repos, svc = _pages(settings)
    march = _march(repos)
    svc.add(march, "Horn_1", b"a")
    path = run_backup(settings)
    later = [svc.add(march, "Horn_1", bytes([i])).id for i in range(3)]
    repos.conn.close()
    restore(settings, path, port_free=lambda: True)
    repos, svc = _pages(settings)
    assert svc.add(march, "Horn_1", b"neu").id > max(later)
    repos.conn.close()


def test_restore_on_new_pc_leaves_gap_in_page_ids(settings, tmp_path):
    """Neuer PC ohne alte Datenbank: Wie viele Seiten es nach dem Backup gab, ist unbekannt."""
    from tutti_server.config import load_settings

    setup_data(settings).close()
    repos, svc = _pages(settings)
    march = _march(repos)
    svc.add(march, "Horn_1", b"a")
    path = run_backup(settings)
    later = [svc.add(march, "Horn_1", bytes([i])).id for i in range(3)]
    repos.conn.close()
    new_pc = load_settings(tmp_path / "neu")
    ensure_dirs(new_pc)
    restore(new_pc, path, port_free=lambda: True)
    repos, svc = _pages(new_pc)
    assert svc.add(march, "Horn_1", b"neu").id > max(later)
    repos.conn.close()


def test_restore_never_reuses_custom_instrument_ids(settings):
    conn = setup_data(settings)
    path = run_backup(settings)
    later = Repos(conn).instruments.create("Akkordeon", "sonstige").id
    conn.close()
    restore(settings, path, port_free=lambda: True)
    conn = connect(settings.db_path)
    assert Repos(conn).instruments.create("Harfe", "sonstige").id != later
    conn.close()


# ---- Aufbewahrung: die letzten sieben Tage ----

DAY = 24 * 3600


def _zip(folder, name, when):
    p = folder / f"tutti-{name}.zip"
    p.write_bytes(b"x")
    os.utime(p, (when, when))
    return p


def test_many_backups_today_do_not_push_out_older_days(tmp_path):
    noon = time.mktime((2026, 12, 22, 12, 0, 0, 0, 0, -1))
    days = [_zip(tmp_path, f"tag{d}", noon - d * DAY) for d in range(1, 10)]
    today = [_zip(tmp_path, f"heute{i:02}", noon + i) for i in range(20)]
    prune(tmp_path, keep=7)
    assert [p.exists() for p in days] == [True] * 6 + [False] * 3  # heute + 6 Tage davor
    assert [p.exists() for p in today] == [False] * 13 + [True] * 7


def test_scheduler_makes_only_one_backup_a_day(settings):
    setup_data(settings).close()
    run_backup(settings)
    s = BackupScheduler(settings, interval_s=0.02)
    s.start()
    time.sleep(0.3)
    s.stop()
    assert len(list(settings.backup_dir.glob("*.zip"))) == 1


def test_scheduler_backs_up_when_last_is_from_yesterday(settings):
    setup_data(settings).close()
    old = run_backup(settings)
    os.utime(old, (time.time() - DAY,) * 2)
    assert BackupScheduler(settings).due()


# ---- Kopie nachholen, Reste aufräumen, Bearbeiten während des Backups ----


def _wait(cond, seconds=5):
    end = time.time() + seconds
    while not cond() and time.time() < end:
        time.sleep(0.02)
    return cond()


def test_copy_is_made_up_when_stick_comes_back(settings, tmp_path):
    setup_data(settings).close()
    second = tmp_path / "usb"
    second.mkdir()
    BackupConfig(settings).set_copy_dir(str(second))
    second.rmdir()
    path = run_backup(settings)  # erster Start des Tages, Stick fehlt
    s = BackupScheduler(settings, interval_s=0.02)
    s.start()
    try:
        time.sleep(0.1)
        second.mkdir()  # Stick eingesteckt
        assert _wait(lambda: (BackupConfig(settings).status()["copy"] or {}).get("ok"))
    finally:
        s.stop()
    assert (second / path.name).read_bytes() == path.read_bytes()
    assert len(list(settings.backup_dir.glob("*.zip"))) == 1


def test_copy_due_only_without_newest_backup(settings, tmp_path):
    setup_data(settings).close()
    path = run_backup(settings)
    s = BackupScheduler(settings)
    assert not s.copy_due()  # kein zweiter Ort
    second = tmp_path / "usb"
    second.mkdir()
    BackupConfig(settings).set_copy_dir(str(second))
    assert s.copy_due()  # neu eingetragen: nicht bis morgen warten
    (second / path.name).write_bytes(b"x")
    assert not s.copy_due()


def test_failed_backup_leaves_no_partial_file(settings, monkeypatch):
    setup_data(settings).close()
    old = settings.backup_dir / "tutti-20260101-000000.zip.part"
    settings.backup_dir.mkdir(exist_ok=True)
    old.write_bytes(b"rest")

    def full(*a, **kw):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(zipfile.ZipFile, "writestr", full)
    monkeypatch.setattr(zipfile.ZipFile, "write", full)
    with pytest.raises(OSError):
        run_backup(settings)
    assert list(settings.backup_dir.iterdir()) == []


def test_failed_copy_leaves_no_partial_file(settings, tmp_path, monkeypatch):
    import tutti_server.backup as backup

    setup_data(settings).close()
    second = tmp_path / "usb"
    second.mkdir()
    BackupConfig(settings).set_copy_dir(str(second))

    def full(src, dst):
        dst.write_bytes(b"halb")
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(backup.shutil, "copyfile", full)
    run_backup(settings)
    assert list(second.iterdir()) == []
    assert BackupConfig(settings).status()["copy"]["ok"] is False


def _during_backup(monkeypatch, action):
    """Führt [action] einmal aus, direkt nach dem Schnappschuss der Datenbank."""
    import tutti_server.backup as backup

    original = backup._snapshot

    def snapshot(*a):
        original(*a)
        action()

    monkeypatch.setattr(backup, "_snapshot", snapshot)


def test_page_replaced_during_backup_stays_consistent(settings, monkeypatch):
    from tutti_server.store import sha256_file

    setup_data(settings).close()
    repos, svc = _pages(settings)
    march = _march(repos)
    page = svc.add(march, "Horn_1", b"alt")
    _during_backup(monkeypatch, lambda: svc.add(march, "Horn_1", b"neu", number=1))
    path = run_backup(settings)
    repos.conn.close()
    restore(settings, path, port_free=lambda: True)
    repos, svc = _pages(settings)
    assert repos.pages.get(page.id).hash == sha256_file(svc.store.path(page.id))
    repos.conn.close()


def test_page_deleted_during_backup_is_left_out(settings, monkeypatch):
    setup_data(settings).close()
    repos, svc = _pages(settings)
    march = _march(repos)
    first = svc.add(march, "Horn_1", b"1")
    svc.add(march, "Horn_1", b"2")
    _during_backup(monkeypatch, lambda: svc.remove(first.id))
    path = run_backup(settings)
    repos.conn.close()
    restore(settings, path, port_free=lambda: True)
    repos, svc = _pages(settings)
    left = repos.pages.list(march, "Horn_1")
    assert [p.number for p in left] == [1]
    assert all(svc.store.exists(p.id) for p in left)
    repos.conn.close()


def _locked_moves(monkeypatch, settings, times):
    """Windows sperrt data/ (Virenscanner): die ersten [times] Versuche mit dem neuen data/ scheitern."""
    import tutti_server.backup as backup

    real, left = os.replace, [times]

    def replace(src, dst):
        new_data = str(dst) == str(settings.data_dir) and "data.wiederherstellung-" in str(src)
        if new_data and left[0]:
            left[0] -= 1
            raise PermissionError(13, "gesperrt")
        return real(src, dst)

    monkeypatch.setattr(backup.os, "replace", replace)


def test_restore_puts_old_data_back_when_swap_fails(settings, monkeypatch):
    import tutti_server.backup as backup

    setup_data(settings).close()
    path = run_backup(settings)
    (settings.data_dir / "jetzt.txt").write_text("da")
    monkeypatch.setattr(backup, "MOVE_WAIT_S", 0.1)
    _locked_moves(monkeypatch, settings, 10_000)
    with pytest.raises(OSError):
        restore(settings, path, port_free=lambda: True)
    assert (settings.data_dir / "jetzt.txt").exists()
    assert not list(settings.home.glob("data.*"))


def test_restore_waits_for_short_lock(settings, monkeypatch):
    setup_data(settings).close()
    path = run_backup(settings)
    _locked_moves(monkeypatch, settings, 2)
    restore(settings, path, port_free=lambda: True)
    assert settings.db_path.is_file()


def test_restore_works_when_the_current_database_is_damaged(tmp_path):
    from tutti_server.backup import restore
    from tutti_server.config import load_settings

    s = load_settings(tmp_path)
    ensure_dirs(s)
    conn = connect(s.db_path)
    init_db(conn)
    Repos(conn).books.create("Marschbuch")
    conn.close()
    archive = run_backup(s)
    s.db_path.write_bytes(b"kaputt" * 1000)
    restore(s, archive, port_free=lambda: True)
    conn = connect(s.db_path)
    assert [b.name for b in Repos(conn).books.list()] == ["Marschbuch"]
    conn.close()


# ---- Wiederherstellen auf einem neuen PC und mit kaputten Dateien ----


def test_restore_works_before_tutti_ever_started(settings, tmp_path):
    from tutti_server.config import load_settings

    setup_data(settings).close()
    path = run_backup(settings)
    new_pc = load_settings(tmp_path / "neu")
    new_pc.home.mkdir()
    assert restore(new_pc, path, port_free=lambda: True) is None  # nichts aufzuheben
    assert (new_pc.pages_dir / "1.png").read_bytes() == b"png1"
    assert [p.name for p in new_pc.home.iterdir()] == ["data"]


@pytest.mark.parametrize("kind", ["kein Zip", "halb", "Seite beschädigt", "Datenbank Müll", "Datenbank halb"])
def test_restore_explains_damaged_archive(settings, tmp_path, kind):
    setup_data(settings).close()
    good = run_backup(settings)
    bad = tmp_path / "kaputt.zip"
    data = good.read_bytes()
    if kind == "kein Zip":
        bad.write_bytes(b"kein zip")
    elif kind == "halb":
        bad.write_bytes(data[: len(data) // 2])
    elif kind == "Seite beschädigt":
        bad.write_bytes(data.replace(b"png1", b"pngX", 1))
    else:
        with zipfile.ZipFile(good) as src, zipfile.ZipFile(bad, "w") as z:
            db = src.read("tutti.db")
            z.writestr("tutti.db", b"muell" * 500 if kind == "Datenbank Müll" else db[:5000] + b"\xff" * 3000)
    with pytest.raises(ValueError, match="beschädigt"):
        restore(settings, bad, port_free=lambda: True)
    assert (settings.pages_dir / "1.png").read_bytes() == b"png1"
    assert not list(settings.home.glob("data.wiederherstellung-*"))


# ---- Fehlgeschlagenes Backup ----


def test_failed_backup_shows_in_status_until_one_works(settings, monkeypatch):
    setup_data(settings).close()
    real = backup_module._create

    def full(_settings):
        raise OSError(28, "Datenträger voll")

    monkeypatch.setattr(backup_module, "_create", full)
    with pytest.raises(OSError):
        run_backup(settings)
    failed = BackupConfig(settings).status()["failed"]
    assert failed["error"] == "Datenträger voll" and failed["at"]
    monkeypatch.setattr(backup_module, "_create", real)
    run_backup(settings)
    assert BackupConfig(settings).status()["failed"] is None


def test_backup_now_explains_failure(admin, settings, monkeypatch):
    def full(_settings):
        raise OSError(28, "Datenträger voll")

    monkeypatch.setattr(backup_module, "_create", full)
    r = admin.post("/api/backup/run")
    assert r.status_code == 500
    assert r.get_json()["error"] == {
        "code": "backup_failed", "message": "Backup fehlgeschlagen: Datenträger voll"
    }


def _locked(monkeypatch, path):
    """Windows: Ein altes Backup ist gerade geöffnet und lässt sich nicht löschen."""
    real = type(path).unlink

    def unlink(self, *a, **kw):
        if self == path:
            raise PermissionError(13, "Zugriff verweigert")
        return real(self, *a, **kw)

    monkeypatch.setattr(type(path), "unlink", unlink)


def test_old_backup_in_use_does_not_spoil_the_new_one(settings, tmp_path, monkeypatch):
    setup_data(settings).close()
    stick = tmp_path / "stick"
    stick.mkdir()
    BackupConfig(settings).set_copy_dir(str(stick))
    for folder in (settings.backup_dir, stick):
        _locked(monkeypatch, _zip(folder, "alt", time.time() - 30 * DAY))
    path = run_backup(settings, keep=1)
    status = BackupConfig(settings).status()
    assert (stick / path.name).exists() and status["copy"]["ok"] and status["failed"] is None


def test_restore_on_full_disk_does_not_blame_the_backup(settings, monkeypatch):
    setup_data(settings).close()
    path = run_backup(settings)

    def full(*_a):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(backup_module, "_skip_used_ids", full)
    with pytest.raises(OSError, match="disk is full"):
        restore(settings, path, port_free=lambda: True)
    assert (settings.pages_dir / "1.png").exists()

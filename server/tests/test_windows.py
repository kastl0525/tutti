"""Nur auf Windows (CI-Job server-exe): Verhalten, das sich anderswo nicht nachstellen lässt."""

import subprocess
import sys
import threading
import time

import pytest

from tutti_server.autostart import Autostart
from tutti_server.db import ConflictError, Repos, connect, init_db
from tutti_server.store import PageService, PageStore, sha256_file

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="nur Windows")


def test_autostart_starts_program_in_folder_with_umlaut(tmp_path):
    folder = tmp_path / "Jürgen 100% Köstl"
    folder.mkdir()
    marker = folder / "gestartet.txt"
    probe = folder / "probe.cmd"
    probe.write_bytes(b"@echo off\r\necho %1> gestartet.txt\r\nexit\r\n")
    a = Autostart(tmp_path / "Startup", probe)
    a.enable()
    subprocess.run(["cmd", "/c", str(tmp_path / "Startup" / "Tutti-Server.cmd")], timeout=30, check=True)
    deadline = time.time() + 15
    while not (marker.exists() and marker.read_text().strip()) and time.time() < deadline:
        time.sleep(0.1)
    assert marker.read_text().strip() == "--tray"


@pytest.fixture
def page(tmp_path):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    repos, store = Repos(conn), PageStore(tmp_path / "data")
    svc = PageService(repos, store)
    march = repos.marches.create(repos.books.create("B").id, "M")
    yield repos, store, svc, march, svc.add(march.id, "Horn_1", b"alt")
    conn.close()


def test_replace_while_page_is_open_keeps_it_valid(page, monkeypatch):
    repos, store, svc, march, old = page
    monkeypatch.setattr("tutti_server.store.SWAP_WAIT_S", 0.2)
    with open(store.path(old.id), "rb"), pytest.raises(ConflictError):
        svc.add(march.id, "Horn_1", b"neu", number=1)
    assert repos.pages.get(old.id).hash == sha256_file(store.path(old.id)) == old.hash


def test_replace_waits_until_download_is_done(page):
    repos, store, svc, march, old = page
    f = open(store.path(old.id), "rb")  # noqa: SIM115
    threading.Timer(0.3, f.close).start()
    svc.add(march.id, "Horn_1", b"neu", number=1)
    assert store.path(old.id).read_bytes() == b"neu"
    assert repos.pages.get(old.id).hash == sha256_file(store.path(old.id))


def test_delete_while_page_is_open(page):
    repos, store, svc, march, old = page
    other = svc.add(march.id, "Horn_1", b"zwei")
    with open(store.path(old.id), "rb"):
        svc.remove(old.id)
    svc.cleanup()
    assert store.ids() == {other.id}

import hashlib
import sqlite3

import pytest

from tutti_server.db import ConflictError, Repos, connect, init_db
from tutti_server.store import PageService, PageStore, sha256_file

PNG_A = b"\x89PNG-a"
PNG_B = b"\x89PNG-b"


@pytest.fixture
def store(tmp_path):
    return PageStore(tmp_path / "data")


@pytest.fixture
def env(tmp_path, store):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    repos = Repos(conn)
    book = repos.books.create("B")
    march = repos.marches.create(book.id, "M")
    return repos, PageService(repos, store), march


@pytest.mark.parametrize("bad", [0, -1, "5", 1.5, True])
def test_path_rejects_non_positive_ints(store, bad):
    with pytest.raises(ValueError):
        store.path(bad)


def test_path_layout(store, tmp_path):
    assert store.path(42) == tmp_path / "data" / "pages" / "42.png"


def test_write_is_atomic_and_returns_sha256(store):
    h = store.write(7, PNG_A)
    assert h == hashlib.sha256(PNG_A).hexdigest() == sha256_file(store.path(7))
    assert not list(store.path(7).parent.glob("*.tmp"))


def test_add_appends_and_hash_matches(env, store):
    repos, svc, m = env
    p1 = svc.add(m.id, "Horn_1", PNG_A)
    p2 = svc.add(m.id, "Horn_1", PNG_B)
    assert (p1.number, p2.number) == (1, 2)
    assert p2.hash == sha256_file(store.path(p2.id))


def test_add_with_number_replaces(env, store):
    repos, svc, m = env
    p1 = svc.add(m.id, "Horn_1", PNG_A)
    p1b = svc.add(m.id, "Horn_1", PNG_B, number=1)
    assert p1b.id == p1.id and p1b.hash == hashlib.sha256(PNG_B).hexdigest()
    assert store.path(p1.id).read_bytes() == PNG_B


def test_add_with_number_beyond_end_appends(env):
    _, svc, m = env
    assert svc.add(m.id, "Horn_1", PNG_A, number=5).number == 1


def test_remove_renumbers(env, store):
    repos, svc, m = env
    pages = [svc.add(m.id, "Horn_1", bytes([i])) for i in range(3)]
    svc.remove(pages[1].id)
    left = repos.pages.list(m.id, "Horn_1")
    assert [p.number for p in left] == [1, 2] and [p.id for p in left] == [pages[0].id, pages[2].id]
    assert not store.exists(pages[1].id)


def test_remove_part(env, store):
    repos, svc, m = env
    a = svc.add(m.id, "Horn_1", PNG_A)
    b = svc.add(m.id, "Trompete_1", PNG_B)
    svc.remove_part(m.id, "Horn_1")
    assert repos.pages.list(m.id, "Horn_1") == [] and not store.exists(a.id) and store.exists(b.id)


def test_db_failure_leaves_no_orphan_file(env, store, monkeypatch):
    repos, svc, m = env

    def boom(*a, **kw):
        raise RuntimeError("db down")

    monkeypatch.setattr(repos.pages, "set_hash", boom)
    with pytest.raises(RuntimeError):
        svc.add(m.id, "Horn_1", PNG_A)
    assert list((store.root / "pages").glob("*.png")) == []
    assert repos.pages.list(m.id, "Horn_1") == []


def test_cleanup_removes_files_without_page(env, store):
    repos, svc, m = env
    keep = svc.add(m.id, "Horn_1", PNG_A)
    store.write(999, PNG_B)
    assert svc.cleanup() == 1
    assert store.exists(keep.id) and not store.exists(999)


def test_unknown_instrument_rejected(env):
    _, svc, m = env
    with pytest.raises(ValueError):
        svc.add(m.id, "Tuba_9", PNG_A)


def test_concurrent_replace_keeps_hash_and_file_in_step(env, store):
    import threading

    repos, svc, m = env
    from tutti_server.db import Repos, connect

    first = svc.add(m.id, "Horn_1", PNG_A)
    db_path = repos.conn.execute("PRAGMA database_list").fetchone()[2]
    errors = []

    def worker(seed):
        own = Repos(connect(db_path))
        s = PageService(own, store)
        try:
            for i in range(40):
                s.add(m.id, "Horn_1", f"page-{seed}-{i}".encode(), number=1)
        except Exception as e:  # noqa: BLE001
            errors.append(e)
        finally:
            own.conn.close()

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert repos.pages.get(first.id).hash == sha256_file(store.path(first.id))
    assert not list(store.pages_dir.glob("*.tmp"))


def test_page_ids_are_never_reused(env):
    """Markierungen auf dem Tablet hängen an der Seiten-ID: eine gelöschte ID darf nie wiederkommen."""
    repos, svc, m = env
    old = svc.add(m.id, "Horn_1", PNG_A)
    svc.remove(old.id)
    assert svc.add(m.id, "Horn_1", PNG_B).id > old.id


def test_failed_file_swap_keeps_old_page_valid(env, store, monkeypatch):
    """Scheitert der Dateitausch, bleibt die alte Seite samt Hash gültig (sonst bricht der Sync ab)."""
    repos, svc, m = env
    page = svc.add(m.id, "Horn_1", PNG_A)

    def locked(*_a):
        raise PermissionError(13, "Zugriff verweigert")

    monkeypatch.setattr("tutti_server.store.os.replace", locked)
    monkeypatch.setattr("tutti_server.store.SWAP_WAIT_S", 0)
    with pytest.raises(ConflictError):
        svc.add(m.id, "Horn_1", PNG_B, number=1)
    assert repos.pages.get(page.id).hash == sha256_file(store.path(page.id)) == page.hash
    assert not list(store.pages_dir.glob("*.tmp"))


def test_file_swap_waits_for_short_lock(env, store, monkeypatch):
    """Windows: Datei wird gerade ausgeliefert – kurz warten statt scheitern."""
    import os

    repos, svc, m = env
    page = svc.add(m.id, "Horn_1", PNG_A)
    real, calls = os.replace, []

    def locked_twice(src, dst):
        calls.append(1)
        if len(calls) <= 2:
            raise PermissionError(13, "Zugriff verweigert")
        real(src, dst)

    monkeypatch.setattr("tutti_server.store.os.replace", locked_twice)
    svc.add(m.id, "Horn_1", PNG_B, number=1)
    assert store.path(page.id).read_bytes() == PNG_B
    assert repos.pages.get(page.id).hash == sha256_file(store.path(page.id))


class _FailingCommit:
    """Verbindung, bei der COMMIT einmal scheitert (Festplatte voll)."""

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, *a):
        if sql == "COMMIT":
            raise sqlite3.OperationalError("database or disk is full")
        return self._conn.execute(sql, *a)

    def __getattr__(self, name):
        return getattr(self._conn, name)


def test_failed_commit_puts_old_file_back(env, store, monkeypatch):
    repos, svc, m = env
    old = svc.add(m.id, "Horn_1", PNG_A)
    conn = repos.conn
    monkeypatch.setattr(repos, "conn", _FailingCommit(conn))
    with pytest.raises(sqlite3.OperationalError):
        svc.add(m.id, "Horn_1", PNG_B, number=1)
    monkeypatch.setattr(repos, "conn", conn)
    assert not conn.in_transaction
    assert store.path(old.id).read_bytes() == PNG_A
    assert repos.pages.get(old.id).hash == sha256_file(store.path(old.id))
    assert [p.name for p in store.pages_dir.iterdir()] == [f"{old.id}.png"]


def test_cleanup_repairs_replace_interrupted_by_crash(env, store):
    """Absturz zwischen Dateitausch und COMMIT: Der Hash gilt noch für die alte Datei."""
    _, svc, m = env
    page = svc.add(m.id, "Horn_1", PNG_A)
    store.path(page.id).with_name(f"{page.id}.png.abc.old").write_bytes(PNG_A)
    store.path(page.id).write_bytes(PNG_B)
    svc.cleanup()
    assert store.path(page.id).read_bytes() == PNG_A
    assert [p.name for p in store.pages_dir.iterdir()] == [f"{page.id}.png"]


def test_delete_of_open_file_is_made_up_later(env, store, monkeypatch):
    _, svc, m = env
    keep = svc.add(m.id, "Horn_1", PNG_A)
    page = svc.add(m.id, "Horn_1", PNG_B)

    def locked(self, missing_ok=False):
        raise PermissionError(13, "wird verwendet")

    with monkeypatch.context() as mp:
        mp.setattr("pathlib.Path.unlink", locked)
        svc.remove(page.id)
    assert store.exists(page.id)
    svc.cleanup()
    assert store.ids() == {keep.id}


def test_cleanup_keeps_files_when_database_is_empty(env, store):
    """Leere Datenbank (gelöscht, verwechselt): Notenbilder nie wegräumen."""
    _, svc, _ = env
    store.write(5, PNG_A)
    svc.cleanup()
    assert store.exists(5)

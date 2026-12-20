import pytest

from tutti_server.db import ConflictError, NotFoundError, Repos, connect, init_db


@pytest.fixture
def repos(tmp_path):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    yield Repos(conn)
    conn.close()


@pytest.fixture
def book(repos):
    return repos.books.create("Marschbuch")


def test_schema_version(tmp_path):
    conn = connect(tmp_path / "t.db")
    init_db(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
    init_db(conn)  # idempotent
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_new_march_goes_last(repos, book):
    repos.marches.create(book.id, "Arosa")
    repos.marches.create(book.id, "Gruss")
    assert [m.name for m in repos.marches.list(book.id)] == ["Arosa", "Gruss"]
    assert [m.position for m in repos.marches.list(book.id)] == [1, 2]


def test_reorder_requires_complete_set(repos, book):
    a = repos.marches.create(book.id, "Arosa")
    repos.marches.create(book.id, "Gruss")
    with pytest.raises(ConflictError):
        repos.marches.reorder(book.id, [a.id])
    with pytest.raises(ConflictError):
        repos.marches.reorder(book.id, [a.id, a.id])


def test_reorder_applies(repos, book):
    a = repos.marches.create(book.id, "Arosa")
    b = repos.marches.create(book.id, "Gruss")
    repos.marches.reorder(book.id, [b.id, a.id])
    assert [m.name for m in repos.marches.list(book.id)] == ["Gruss", "Arosa"]


def test_book_name_unique_case_insensitive(repos, book):
    with pytest.raises(ConflictError):
        repos.books.create("marschbuch")


def test_march_name_unique_per_book(repos, book):
    repos.marches.create(book.id, "Arosa")
    with pytest.raises(ConflictError):
        repos.marches.create(book.id, "AROSA")
    other = repos.books.create("Kirchenbuch")
    repos.marches.create(other.id, "Arosa")


def test_names_are_stored_verbatim(repos):
    assert repos.books.create("Gruß aus Seeham / Kaiser's").name == "Gruß aus Seeham / Kaiser's"


def test_blank_names_rejected(repos, book):
    with pytest.raises(ValueError):
        repos.books.create("   ")
    with pytest.raises(ValueError):
        repos.marches.create(book.id, "")


def test_names_are_trimmed(repos):
    assert repos.books.create("  Buch  ").name == "Buch"


def test_rename_and_label(repos, book):
    m = repos.marches.create(book.id, "Arosa")
    repos.marches.update(m.id, name="Arosa Marsch", label="31a")
    m2 = repos.marches.get(m.id)
    assert (m2.name, m2.label) == ("Arosa Marsch", "31a")
    repos.books.rename(book.id, "Neues Buch")
    assert repos.books.get(book.id).name == "Neues Buch"


def test_missing_raises_not_found(repos):
    with pytest.raises(NotFoundError):
        repos.marches.get(999)
    with pytest.raises(NotFoundError):
        repos.books.delete(999)


def test_delete_book_cascades_to_pages(repos, book):
    m = repos.marches.create(book.id, "Arosa")
    repos.pages.insert(m.id, "Horn_1", 1, "h")
    repos.books.delete(book.id)
    assert repos.conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0] == 0


def test_counts_in_listings(repos, book):
    m = repos.marches.create(book.id, "Arosa")
    repos.pages.insert(m.id, "Horn_1", 1, "a")
    repos.pages.insert(m.id, "Horn_1", 2, "b")
    repos.pages.insert(m.id, "Trompete_1", 1, "c")
    assert repos.books.list()[0].march_count == 1
    lm = repos.marches.list(book.id)[0]
    assert (lm.part_count, lm.page_count) == (2, 3)
    assert repos.pages.parts(m.id) == [("Trompete_1", 1), ("Horn_1", 2)]  # catalog order


def test_next_page_number(repos, book):
    m = repos.marches.create(book.id, "Arosa")
    assert repos.pages.next_number(m.id, "Horn_1") == 1
    repos.pages.insert(m.id, "Horn_1", 1, "a")
    assert repos.pages.next_number(m.id, "Horn_1") == 2


def test_devices(repos):
    d = repos.devices.create("JZ4E", "PB700", "tokhash")
    assert repos.devices.get(d.id).instruments == []
    m = repos.musicians.create("Florian")
    repos.devices.assign(d.id, m.id)
    repos.musicians.set_instruments(m.id, ["Horn_1", "Trompete_2"])
    assert repos.devices.get(d.id).instruments == ["Trompete_2", "Horn_1"]  # catalog order
    assert repos.devices.allowed(d.id, "Horn_1") is True
    assert repos.devices.allowed(d.id, "Posaune_1") is False
    assert repos.devices.by_serial("JZ4E").id == d.id
    assert repos.devices.by_token_hash("tokhash").id == d.id
    repos.devices.delete(d.id)
    assert repos.devices.list() == []

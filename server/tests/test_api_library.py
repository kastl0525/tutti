import threading

import pytest


def mk_book(c, name="Buch"):
    r = c.post("/api/books", json={"name": name})
    assert r.status_code == 201
    return r.get_json()


def mk_march(c, book_id, name):
    r = c.post(f"/api/books/{book_id}/marches", json={"name": name})
    assert r.status_code == 201
    return r.get_json()


@pytest.fixture
def book_with_3(admin):
    b = mk_book(admin)
    ids = [mk_march(admin, b["id"], n)["id"] for n in ("A", "B", "C")]
    return b["id"], ids


def put_order(c, book_id, ids):
    return c.put(f"/api/books/{book_id}/marches/order", json={"march_ids": ids})


def test_requires_login(client, settings):
    from tutti_server.auth import set_password

    set_password(settings, "k", "geheim123")
    assert client.get("/api/books").status_code == 401


def test_crud_with_unicode_names(admin):
    b = mk_book(admin, "Gruß aus Seeham")
    mk_march(admin, b["id"], "Kaiser's / Marsch")
    mk_march(admin, b["id"], "..")
    marches = admin.get(f"/api/books/{b['id']}/marches").get_json()
    assert [m["name"] for m in marches] == ["Kaiser's / Marsch", ".."]
    books = admin.get("/api/books").get_json()
    assert books == [
        {"id": b["id"], "name": "Gruß aus Seeham", "march_count": 2, "lineup_id": None, "lineup_name": None,
         "kind": "marsch"}
    ]
    r = admin.patch(f"/api/books/{b['id']}", json={"name": "Grüße  aus   Seeham "})
    assert r.get_json()["name"] == "Grüße aus Seeham"
    assert admin.delete(f"/api/books/{b['id']}").status_code == 204
    assert admin.get("/api/books").get_json() == []


def test_duplicate_book_is_409(admin):
    mk_book(admin, "Marschbuch")
    r = admin.post("/api/books", json={"name": "marschbuch"})
    assert r.status_code == 409 and r.get_json()["error"]["code"] == "conflict"


def test_empty_name_is_400(admin):
    assert admin.post("/api/books", json={"name": "  "}).status_code == 400
    assert admin.post("/api/books", data="x").status_code == 400


def test_missing_book_is_404(admin):
    assert admin.get("/api/books/99/marches").status_code == 404
    assert admin.post("/api/books/99/marches", json={"name": "x"}).status_code == 404


def test_reorder(admin, book_with_3):
    bid, ids = book_with_3
    r = put_order(admin, bid, [ids[2], ids[0], ids[1]])
    assert r.status_code == 200
    assert [m["name"] for m in r.get_json()] == ["C", "A", "B"]


def test_reorder_conflict_on_incomplete_list(admin, book_with_3):
    bid, ids = book_with_3
    assert put_order(admin, bid, [ids[0]]).status_code == 409
    assert put_order(admin, bid, "x").status_code == 400


def test_last_complete_reorder_wins(admin, app, book_with_3):
    bid, ids = book_with_3
    other = app.test_client()
    with admin.session_transaction() as s:
        cookie_user = s["user"]
    with other.session_transaction() as s:
        s["user"] = cookie_user
    orders = [[ids[1], ids[2], ids[0]], [ids[2], ids[1], ids[0]]]
    results = []

    def run(c, order):
        results.append(put_order(c, bid, order).status_code)

    threads = [threading.Thread(target=run, args=(c, o)) for c, o in zip((admin, other), orders, strict=True)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == [200, 200]
    final = [m["id"] for m in admin.get(f"/api/books/{bid}/marches").get_json()]
    assert final in orders and sorted(final) == sorted(ids)
    assert put_order(other, bid, orders[0]).status_code == 200
    assert [m["id"] for m in admin.get(f"/api/books/{bid}/marches").get_json()] == orders[0]


def test_label_update(admin, book_with_3):
    _, ids = book_with_3
    r = admin.patch(f"/api/marches/{ids[0]}", json={"label": "12a"})
    assert r.status_code == 200 and r.get_json()["label"] == "12a"
    assert admin.patch(f"/api/marches/{ids[0]}", json={"label": "x" * 17}).status_code == 400
    r = admin.patch(f"/api/marches/{ids[0]}", json={"name": "Neu"})
    assert r.get_json()["name"] == "Neu" and r.get_json()["label"] == "12a"


def test_rename_march_to_existing_is_409(admin, book_with_3):
    _, ids = book_with_3
    assert admin.patch(f"/api/marches/{ids[0]}", json={"name": "b"}).status_code == 409


def test_delete_march_removes_page_files(admin, services, book_with_3):
    from conftest import make_png

    repos, svc = services
    _, ids = book_with_3
    page = svc.add(ids[0], "Horn_1", make_png())
    assert svc.store.exists(page.id)
    assert admin.delete(f"/api/marches/{ids[0]}").status_code == 204
    assert not svc.store.exists(page.id)
    assert admin.delete(f"/api/marches/{ids[0]}").status_code == 404


def test_get_single_book_and_march(admin, book_with_3):
    bid, ids = book_with_3
    assert admin.get(f"/api/books/{bid}").get_json()["march_count"] == 3
    m = admin.get(f"/api/marches/{ids[1]}").get_json()
    assert m["name"] == "B" and m["book_id"] == bid
    assert admin.get("/api/marches/999").status_code == 404

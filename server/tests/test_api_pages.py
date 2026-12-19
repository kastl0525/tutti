import pytest
from conftest import make_png


@pytest.fixture
def march(admin):
    b = admin.post("/api/books", json={"name": "B"}).get_json()
    return admin.post(f"/api/books/{b['id']}/marches", json={"name": "M"}).get_json()


@pytest.fixture
def page(services, march):
    _, svc = services
    return svc.add(march["id"], "Horn_1", make_png(1))


def test_parts_and_pages(admin, services, march):
    _, svc = services
    for i in range(2):
        svc.add(march["id"], "Horn_1", make_png(i))
    svc.add(march["id"], "Trompete_1", make_png(9))
    parts = admin.get(f"/api/marches/{march['id']}/parts").get_json()
    assert parts == [{"instrument": "Trompete_1", "page_count": 1}, {"instrument": "Horn_1", "page_count": 2}]
    pages = admin.get(f"/api/marches/{march['id']}/parts/Horn_1").get_json()
    assert [p["number"] for p in pages] == [1, 2]
    assert pages[0]["image_url"] == f"/api/pages/{pages[0]['id']}/image"
    assert len(pages[0]["hash"]) == 64


def test_unknown_instrument_404(admin, march):
    assert admin.get(f"/api/marches/{march['id']}/parts/Tuba_9").status_code == 404


def test_image_etag_roundtrip(admin, page):
    url = f"/api/pages/{page.id}/image"
    r = admin.get(url)
    assert r.status_code == 200 and r.mimetype == "image/png"
    assert r.headers["Cache-Control"] == "no-cache"
    assert r.headers["ETag"] == f'"{page.hash}"'
    assert admin.get(url, headers={"If-None-Match": r.headers["ETag"]}).status_code == 304


def test_delete_page_renumbers(admin, services, march):
    _, svc = services
    ps = [svc.add(march["id"], "Horn_1", make_png(i)) for i in range(3)]
    assert admin.delete(f"/api/pages/{ps[0].id}").status_code == 204
    pages = admin.get(f"/api/marches/{march['id']}/parts/Horn_1").get_json()
    assert [(p["id"], p["number"]) for p in pages] == [(ps[1].id, 1), (ps[2].id, 2)]
    assert admin.get(f"/api/pages/{ps[0].id}/image").status_code == 404


def test_delete_part(admin, services, march, page):
    assert admin.delete(f"/api/marches/{march['id']}/parts/Horn_1").status_code == 204
    assert admin.get(f"/api/marches/{march['id']}/parts").get_json() == []
    assert not services[1].store.exists(page.id)

import io
import time

import pytest
from conftest import make_png
from PIL import Image

from tutti_server.editor import EditorSessions
from tutti_server.store import sha256_file


def pdf_bytes(pages):
    buf = io.BytesIO()
    first, *rest = [Image.new("RGB", (200, 280), "white") for _ in range(pages)]
    first.save(buf, "PDF", save_all=True, append_images=rest)
    return buf.getvalue()


def upload(c, data, name="scan.png"):
    return c.post("/api/editor/sessions", data={"file": (io.BytesIO(data), name)},
                  content_type="multipart/form-data")


@pytest.fixture
def march(admin):
    b = admin.post("/api/books", json={"name": "Gruß aus Seeham"}).get_json()
    return admin.post(f"/api/books/{b['id']}/marches", json={"name": "Kaiser's / Marsch"}).get_json()


@pytest.fixture
def session_1page(admin):
    r = upload(admin, make_png(50, size=(800, 600)))
    assert r.status_code == 201
    return r.get_json()["session_id"]


def base(sid):
    return f"/api/editor/sessions/{sid}/pages/0"


OPS = {"crop": [0, 0, 0.5, 1], "rotate": 90, "bw": True}


def test_upload_png(admin):
    r = upload(admin, make_png(size=(80, 60)))
    body = r.get_json()
    assert r.status_code == 201 and body["pages"] == [{"index": 0}]
    assert len(body["session_id"]) == 36
    orig = admin.get(base(body["session_id"]) + "/original")
    assert orig.status_code == 200 and Image.open(io.BytesIO(orig.data)).size == (80, 60)


def test_upload_pdf_three_pages(admin):
    r = upload(admin, pdf_bytes(3), "noten.pdf")
    assert [p["index"] for p in r.get_json()["pages"]] == [0, 1, 2]


def test_upload_garbage_is_400(admin):
    assert upload(admin, b"kein bild").status_code == 400
    assert admin.post("/api/editor/sessions").status_code == 400


def test_preview_twice_gives_same_result(admin, session_1page):
    a = admin.post(base(session_1page) + "/preview", json={"ops": OPS})
    b = admin.post(base(session_1page) + "/preview", json={"ops": OPS})
    assert a.status_code == 200 and a.mimetype == "image/png"
    assert a.data == b.data
    assert admin.get(base(session_1page) + "/preview").data == b.data
    assert Image.open(io.BytesIO(a.data)).size == (1680, 1264)


def test_preview_missing_is_404(admin, session_1page):
    assert admin.get(base(session_1page) + "/preview").status_code == 404


def test_invalid_ops_400(admin, session_1page):
    assert admin.post(base(session_1page) + "/preview", json={"ops": {"rotate": 45}}).status_code == 400


def test_page_index_out_of_range_404(admin, session_1page):
    assert admin.get(f"/api/editor/sessions/{session_1page}/pages/5/original").status_code == 404


def test_invalid_session_id_is_404(admin):
    assert admin.get("/api/editor/sessions/..%2F..%2Fdata/pages/0/original").status_code == 404
    assert admin.get("/api/editor/sessions/not-a-uuid/pages/0/original").status_code == 404
    unknown = "2b1c0b6e-3a43-4f0e-9a39-6f7c1d1a2b3c"
    assert admin.get(f"/api/editor/sessions/{unknown}/pages/0/original").status_code == 404


def test_save_appends_page_and_returns_id(admin, session_1page, march):
    r = admin.post(base(session_1page) + "/save",
                   json={"ops": OPS, "march_id": march["id"], "instrument": "Horn_1"})
    assert r.status_code == 201
    pid = r.get_json()["page_id"]
    pages = admin.get(f"/api/marches/{march['id']}/parts/Horn_1").get_json()
    assert [(p["id"], p["number"]) for p in pages] == [(pid, 1)]
    img = Image.open(io.BytesIO(admin.get(f"/api/pages/{pid}/image").data))
    assert img.size == (1680, 1264)


def test_save_validates(admin, session_1page, march):
    url = base(session_1page) + "/save"
    assert admin.post(url, json={"ops": {}, "march_id": march["id"], "instrument": "Tuba"}).status_code == 400
    assert admin.post(url, json={"ops": {}, "march_id": 999, "instrument": "Horn_1"}).status_code == 404
    bad_number = {"ops": {}, "march_id": march["id"], "instrument": "Horn_1", "number": 0}
    assert admin.post(url, json=bad_number).status_code == 400


def test_save_with_number_replaces_page_and_changes_hash(admin, session_1page, march):
    url = base(session_1page) + "/save"
    first = admin.post(url, json={"ops": {}, "march_id": march["id"], "instrument": "Horn_1"}).get_json()
    old = admin.get(f"/api/marches/{march['id']}/parts/Horn_1").get_json()[0]["hash"]
    again = admin.post(url, json={"ops": {"bw": True}, "march_id": march["id"], "instrument": "Horn_1",
                                  "number": 1}).get_json()
    pages = admin.get(f"/api/marches/{march['id']}/parts/Horn_1").get_json()
    assert again["page_id"] == first["page_id"] and len(pages) == 1 and pages[0]["hash"] != old


def test_from_page_then_save_overwrites_source(admin, services, march):
    _, svc = services
    page = svc.add(march["id"], "Trompete_1", make_png(10, size=(1680, 1264)))
    r = admin.post(f"/api/editor/sessions/from-page/{page.id}")
    assert r.status_code == 201
    body = r.get_json()
    assert body["source"] == {"march_id": march["id"], "instrument": "Trompete_1", "number": 1}
    sid = body["session_id"]
    save = admin.post(base(sid) + "/save", json={"ops": {"brightness": 2.0}, **body["source"]})
    assert save.get_json()["page_id"] == page.id
    assert services[0].pages.get(page.id).hash == sha256_file(svc.store.path(page.id)) != page.hash


def test_close_session(admin, session_1page):
    assert admin.delete(f"/api/editor/sessions/{session_1page}").status_code == 204
    assert admin.get(base(session_1page) + "/original").status_code == 404


def test_purge_old_sessions(tmp_path):
    es = EditorSessions(tmp_path)
    sid, n = es.create("a.png", make_png())
    assert n == 1
    assert es.purge(older_than_h=24) == 0
    assert es.purge(older_than_h=0, now=time.time() + 1) == 1
    with pytest.raises(KeyError):
        es.original_path(sid, 0)


def test_get_session_state(admin, services, march):
    r = upload(admin, pdf_bytes(2), "n.pdf").get_json()
    s = admin.get(f"/api/editor/sessions/{r['session_id']}").get_json()
    assert s == {"session_id": r["session_id"], "pages": [{"index": 0}, {"index": 1}], "source": None}
    assert admin.get("/api/editor/sessions/not-a-uuid").status_code == 404


def test_pages_are_written_one_by_one(tmp_path, monkeypatch):
    """Große PDFs: Jede Seite liegt auf der Platte, bevor die nächste gerendert wird."""
    from PIL import Image

    es = EditorSessions(tmp_path)

    def pages(_name, _data):
        for i in range(3):
            assert len(list(es.root.glob("*/original_*.png"))) == i
            yield Image.new("L", (10, 10))

    monkeypatch.setattr("tutti_server.editor.iter_upload", pages, raising=False)
    monkeypatch.setattr("tutti_server.editor.load_upload", lambda *a: list(pages(*a)), raising=False)
    assert es.create("a.pdf", b"")[1] == 3


@pytest.mark.parametrize("data", [b"kein bild", b"%PDF-kaputt"])
def test_broken_upload_leaves_no_session(tmp_path, data):
    es = EditorSessions(tmp_path)
    with pytest.raises(ValueError):
        es.create("a.pdf", data)
    assert list(es.root.iterdir()) == []


def test_parallel_previews_do_not_disturb_each_other(tmp_path, monkeypatch):
    """Zwei Vorschauen derselben Seite zugleich: keine scheitert, jede bekommt ihr eigenes Bild."""
    import threading

    sessions = EditorSessions(tmp_path)
    sid, _ = sessions.create("scan.png", make_png(size=(80, 60)))
    both = threading.Barrier(2)

    def render(sid, i, ops, kind="marsch"):
        both.wait(5)
        return ops

    monkeypatch.setattr(sessions, "render", render)
    failed = []

    def run(data):
        for _ in range(200):
            try:
                if sessions.preview(sid, 0, data) != data:
                    failed.append("fremdes Bild")
            except threading.BrokenBarrierError:
                return
            except Exception as e:
                failed.append(repr(e))
                both.abort()

    threads = [threading.Thread(target=run, args=(d,)) for d in (b"a" * 9000, b"b" * 9000)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert failed == []


def test_preview_of_a_session_closed_meanwhile_is_404(admin, session_1page, monkeypatch):
    real = EditorSessions.render

    def render(self, sid, i, ops, kind="marsch"):
        data = real(self, sid, i, ops, kind)
        self.close(sid)
        return data

    monkeypatch.setattr(EditorSessions, "render", render)
    assert admin.post(base(session_1page) + "/preview", json={"ops": {}}).status_code == 404


def test_from_page_without_image_file(admin, march, session_1page, settings):
    save = {"ops": {}, "march_id": march["id"], "instrument": "Horn_1"}
    page = admin.post(base(session_1page) + "/save", json=save).get_json()["page_id"]
    (settings.pages_dir / f"{page}.png").unlink()
    r = admin.post(f"/api/editor/sessions/from-page/{page}")
    assert r.status_code == 404 and "Seitenbild" in r.get_json()["error"]["message"]

import io
import subprocess
import sys

import pytest
from PIL import Image

from tutti_server.images import CANONICAL_SIZE, EditOps, apply_ops, fit_canonical, load_upload, to_png


def img(w=400, h=300, color=128):
    return Image.new("L", (w, h), color)


def test_rotate_90_swaps_dimensions():
    assert apply_ops(img(), EditOps(rotate=90)).size == (300, 400)
    assert apply_ops(img(), EditOps(rotate=180)).size == (400, 300)


def test_rotate_is_clockwise():
    src = Image.new("L", (2, 1))
    src.putpixel((0, 0), 255)  # links weiß
    out = apply_ops(src, EditOps(rotate=90))
    assert out.size == (1, 2) and out.getpixel((0, 0)) == 255  # oben nach Drehung im Uhrzeigersinn


def test_crop_half_width():
    assert apply_ops(img(), EditOps(crop=(0, 0, 0.5, 1))).size == (200, 300)


def test_crop_after_rotate():
    out = apply_ops(img(), EditOps(rotate=90, crop=(0, 0, 1, 0.5)))
    assert out.size == (300, 200)


@pytest.mark.parametrize("size", [(400, 300), (300, 400), (5000, 100), (10, 10)])
def test_fit_canonical_size(size):
    out = fit_canonical(Image.new("RGB", size, (10, 20, 30)))
    assert out.size == CANONICAL_SIZE and out.mode == "L"


def test_fit_canonical_white_border():
    out = fit_canonical(img(100, 400, 0))
    assert out.getpixel((0, 0)) == 255 and out.getpixel((840, 632)) == 0


def test_bw_only_black_and_white():
    gradient = Image.linear_gradient("L").resize((64, 64))
    out = apply_ops(gradient, EditOps(bw=True, bw_threshold=100))
    assert {v for v, _ in [(c[1], 0) for c in out.getcolors()]} == {0, 255}


def test_brightness_contrast_sharpen_keep_size():
    out = apply_ops(img(), EditOps(brightness=1.5, contrast=0.5, sharpen=True))
    assert out.size == (400, 300) and out.getpixel((10, 10)) != 128


def test_from_json_defaults_and_values():
    assert EditOps.from_json({}) == EditOps()
    ops = EditOps.from_json({"rotate": 270, "crop": [0.1, 0.2, 0.9, 0.8], "bw": True, "bw_threshold": 90})
    assert ops.rotate == 270 and ops.crop == (0.1, 0.2, 0.9, 0.8) and ops.bw


@pytest.mark.parametrize(
    "bad",
    [
        {"rotate": 45},
        {"crop": [0.5, 0, 0.4, 1]},
        {"crop": [0, 0, 1.2, 1]},
        {"crop": [0, 0, 1]},
        {"brightness": 5},
        {"contrast": 0.1},
        {"bw_threshold": 300},
        {"sharpen": "ja"},
        {"rotate": "90"},
        {"unbekannt": 1},
        [],
    ],
)
def test_invalid_ops(bad):
    with pytest.raises(ValueError):
        EditOps.from_json(bad)


def test_to_png_roundtrip():
    data = to_png(fit_canonical(img()))
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert Image.open(io.BytesIO(data)).size == CANONICAL_SIZE


def pdf_bytes(pages):
    buf = io.BytesIO()
    first, *rest = [Image.new("RGB", (200, 280), (255, 255, 255)) for _ in range(pages)]
    first.save(buf, "PDF", save_all=True, append_images=rest, resolution=72)
    return buf.getvalue()


def test_pdf_three_pages():
    images = load_upload("noten.PDF", pdf_bytes(3))
    assert len(images) == 3
    assert images[0].size[0] > 500  # mit 200 dpi gerendert (200 pt → ~556 px)


def test_png_upload():
    buf = io.BytesIO()
    img().save(buf, "PNG")
    assert [i.size for i in load_upload("a.png", buf.getvalue())] == [(400, 300)]


def test_garbage_upload_rejected():
    with pytest.raises(ValueError):
        load_upload("a.png", b"kein bild")
    with pytest.raises(ValueError):
        load_upload("a.pdf", b"%PDF-kaputt")


def test_too_many_pdf_pages(monkeypatch):
    import tutti_server.images as images

    monkeypatch.setattr(images, "MAX_PAGES", 2)
    with pytest.raises(ValueError):
        load_upload("a.pdf", pdf_bytes(3))


def _bytes(image, fmt="PNG", **kw):
    buf = io.BytesIO()
    image.save(buf, format=fmt, **kw)
    return buf.getvalue()


def _line(mode, background, ink):
    """Notenlinie auf [background], wie sie Notenprogramme exportieren."""
    image = Image.new(mode, (40, 30), background)
    if mode == "P":
        image.putpalette([0, 0, 0] * 2)  # zwei Farbplätze, beide schwarz
    for y in range(10, 14):
        for x in range(40):
            image.putpixel((x, y), ink)
    return image


@pytest.mark.parametrize(
    "image, kw",
    [
        (_line("RGBA", (0, 0, 0, 0), (0, 0, 0, 255)), {}),
        (_line("LA", (0, 0), (0, 255)), {}),
        (_line("P", 1, 0), {"transparency": 1}),
        (_line("L", 7, 0), {"transparency": 7}),
    ],
)
def test_transparent_background_becomes_white(image, kw):
    page = load_upload("noten.png", _bytes(image, **kw))[0]
    assert page.mode == "L"
    assert page.getpixel((5, 5)) == 255 and page.getpixel((5, 12)) == 0


def test_16_bit_scan_keeps_grey_levels():
    page = load_upload("scan.png", _bytes(_line("I;16", 65535, 30000)))[0]
    assert page.getpixel((5, 5)) == 255 and 110 <= page.getpixel((5, 12)) <= 125


def test_broken_second_tiff_page_is_rejected():
    data = _bytes(img(), "TIFF", save_all=True, append_images=[img(500, 300, 3)])
    with pytest.raises(ValueError):
        load_upload("x.tif", data[: len(data) - 200])


def _text_pdf(seed, pages=12):
    """PDF mit Schrift: Schriften teilt PDFium zwischen Dokumenten."""
    names = [b"Helvetica", b"Times-Roman", b"Courier", b"Helvetica-Bold", b"Symbol", b"Times-Italic"]
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b""]
    objs += [b"<</Type/Font/Subtype/Type1/BaseFont/%s>>" % n for n in names]
    fonts = b"".join(b"/F%d %d 0 R" % (i, i + 3) for i in range(6))
    kids = []
    for k in range(pages):
        text = "BT " + " ".join(
            f"/F{j % 6} {8 + (j * 7 + seed + k) % 30} Tf 1 0 0 1 20 {820 - j * 13} Tm (Marsch {seed} {j}) Tj"
            for j in range(60)
        ) + " ET"
        objs.append(b"<</Length %d>>stream\n%s\nendstream" % (len(text), text.encode()))
        objs.append(
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents %d 0 R/Resources<</Font<<%s>>>>>>"
            % (len(objs), fonts)
        )
        kids.append(b"%d 0 R" % len(objs))
    objs[1] = b"<</Type/Pages/Count %d/Kids[%s]>>" % (pages, b" ".join(kids))
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj%sendobj\n" % (i, body + b"\n")
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, xref)


_PARALLEL = """
import sys, threading
from pathlib import Path
from tutti_server.images import iter_upload
docs = [Path(p).read_bytes() for p in sys.argv[1:]]
def pages(d): return [i.tobytes() for i in iter_upload("x.pdf", d)]
want, bad = [pages(d) for d in docs], []
def run(k):
    try:
        for _ in range(4):
            if pages(docs[k]) != want[k]: bad.append(k)
    except BaseException as e: bad.append(e)
threads = [threading.Thread(target=run, args=(k,)) for k in range(len(docs))]
[t.start() for t in threads]; [t.join() for t in threads]
sys.exit(1 if bad else 0)
"""


def test_parallel_pdf_uploads_do_not_crash(tmp_path):
    """PDFium verträgt keine gleichzeitigen Aufrufe. Eigener Prozess, weil ein Fehler den ganzen beendet."""
    files = []
    for k in range(4):
        files.append(tmp_path / f"{k}.pdf")
        files[-1].write_bytes(_text_pdf(k))
    cmd = [sys.executable, "-c", _PARALLEL, *map(str, files)]
    done = subprocess.run(cmd, timeout=120, capture_output=True)
    assert done.returncode == 0, done.stderr.decode()[-500:]


def test_huge_pdf_page_is_scaled_down():
    data = _text_pdf(0, pages=1).replace(b"[0 0 595 842]", b"[0 0 14400 14400]")
    assert max(load_upload("plakat.pdf", data)[0].size) <= 6000


def test_damaged_tiff_is_reported_as_unreadable(monkeypatch):
    """Pillow wirft bei beschädigten TIFFs auch TypeError, erst beim Zählen der Seiten."""
    from PIL.TiffImagePlugin import TiffImageFile

    def broken(self):
        raise TypeError("Missing dimensions")

    buf = io.BytesIO()
    Image.new("L", (20, 20)).save(buf, "TIFF")
    monkeypatch.setattr(TiffImageFile, "n_frames", property(broken))
    with pytest.raises(ValueError, match="kein lesbares Bild"):
        load_upload("scan.tif", buf.getvalue())

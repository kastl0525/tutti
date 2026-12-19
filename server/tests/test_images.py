import io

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

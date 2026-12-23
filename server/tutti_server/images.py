"""Bildbearbeitung für Notenseiten und Import von PDF/Bilddateien."""

from __future__ import annotations

import io
import struct
import threading
from collections.abc import Iterator
from dataclasses import dataclass, fields

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

CANONICAL_SIZE = (1680, 1264)  # Marschbuch: PocketBook Era quer
KONZERT_SIZE = (1654, 2339)  # Konzertmappe: A4 hoch, 200 dpi
PAGE_SIZES = {"marsch": CANONICAL_SIZE, "konzert": KONZERT_SIZE}
MAX_PAGES = 200
PDF_DPI = 200
MAX_SIDE = 6000  # längste Seite beim PDF-Import in Pixeln (A3 hat bei 200 dpi 3308)
Image.MAX_IMAGE_PIXELS = 120_000_000  # schützt vor Dekompressionsbomben


@dataclass(frozen=True)
class EditOps:
    rotate: int = 0
    crop: tuple[float, float, float, float] | None = None
    brightness: float = 1.0
    contrast: float = 1.0
    sharpen: bool = False
    bw: bool = False
    bw_threshold: int = 128

    @classmethod
    def from_json(cls, d: object) -> EditOps:
        if not isinstance(d, dict):
            raise ValueError("Bearbeitungsschritte müssen ein Objekt sein")
        allowed = {f.name for f in fields(cls)}
        extra = set(d) - allowed
        if extra:
            raise ValueError(f"Unbekannte Bearbeitungsschritte: {', '.join(sorted(extra))}")

        def num(key, lo, hi, default):
            v = d.get(key, default)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                raise ValueError(f"{key} muss zwischen {lo} und {hi} liegen")
            return v

        def flag(key):
            v = d.get(key, False)
            if not isinstance(v, bool):
                raise ValueError(f"{key} muss true oder false sein")
            return v

        rotate = d.get("rotate", 0)
        if isinstance(rotate, bool) or rotate not in (0, 90, 180, 270):
            raise ValueError("rotate muss 0, 90, 180 oder 270 sein")
        crop = d.get("crop")
        if crop is not None:
            if (
                not isinstance(crop, (list, tuple))
                or len(crop) != 4
                or not all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in crop)
            ):
                raise ValueError("crop muss [links, oben, rechts, unten] sein")
            left, top, right, bottom = (float(c) for c in crop)
            if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
                raise ValueError("crop muss innerhalb 0..1 liegen, links < rechts, oben < unten")
            crop = (left, top, right, bottom)
        threshold = num("bw_threshold", 0, 255, 128)
        if not isinstance(threshold, int):
            raise ValueError("bw_threshold muss eine ganze Zahl sein")
        return cls(
            rotate=rotate,
            crop=crop,
            brightness=float(num("brightness", 0.2, 3.0, 1.0)),
            contrast=float(num("contrast", 0.2, 3.0, 1.0)),
            sharpen=flag("sharpen"),
            bw=flag("bw"),
            bw_threshold=threshold,
        )


_ROTATE = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}


def apply_ops(img: Image.Image, ops: EditOps) -> Image.Image:
    """Reihenfolge: Drehen (im Uhrzeigersinn), Zuschneiden, Helligkeit, Kontrast, Schärfen, S/W."""
    out = img.convert("L")
    if ops.rotate:
        out = out.transpose(_ROTATE[ops.rotate])
    if ops.crop:
        w, h = out.size
        left, top, right, bottom = ops.crop
        box = (round(left * w), round(top * h), round(right * w), round(bottom * h))
        box = (box[0], box[1], max(box[2], box[0] + 1), max(box[3], box[1] + 1))
        out = out.crop(box)
    if ops.brightness != 1.0:
        out = ImageEnhance.Brightness(out).enhance(ops.brightness)
    if ops.contrast != 1.0:
        out = ImageEnhance.Contrast(out).enhance(ops.contrast)
    if ops.sharpen:
        out = out.filter(ImageFilter.SHARPEN)
    if ops.bw:
        t = ops.bw_threshold
        out = out.point(lambda v: 255 if v >= t else 0)
    return out


def fit_canonical(img: Image.Image, size: tuple[int, int] = CANONICAL_SIZE) -> Image.Image:
    """Skaliert auf das Seitenformat (Seitenverhältnis bleibt), Rest weiß, Graustufen."""
    src = img.convert("L")
    tw, th = size
    scale = min(tw / src.width, th / src.height)
    fit = (max(1, round(src.width * scale)), max(1, round(src.height * scale)))
    resized = src.resize(fit, Image.Resampling.LANCZOS)
    canvas = Image.new("L", size, 255)
    canvas.paste(resized, ((tw - fit[0]) // 2, (th - fit[1]) // 2))
    return canvas


def to_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def to_grey(img: Image.Image) -> Image.Image:
    """Graustufen; Durchsichtiges wird weiß (sonst schwarz), 16-Bit-Scans behalten ihre Abstufungen."""
    if img.mode.startswith("I"):
        wide = img.convert("I")
        if wide.getextrema()[1] > 255:
            wide = wide.point(lambda v: v * (1 / 256) + 0)
        return wide.convert("L")
    if "transparency" in img.info or img.mode in ("RGBA", "LA", "PA", "RGBa", "La"):
        rgba = img.convert("RGBA")
        paper = Image.new("RGBA", rgba.size, "white")
        return Image.alpha_composite(paper, rgba).convert("L")
    return img.convert("L")


# PDFium verträgt keine gleichzeitigen Aufrufe, auch nicht für verschiedene Dokumente: Der Server stürzt sonst
# ab. Jeder Aufruf läuft einzeln; zwischen zwei Seiten kommen andere Uploads dran.
_pdfium = threading.Lock()


def _iter_pdf(data: bytes) -> Iterator[Image.Image]:
    import pypdfium2 as pdfium

    unreadable = "PDF kann nicht gelesen werden"
    with _pdfium:
        try:
            pdf = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as e:
            raise ValueError(unreadable) from e
        count = len(pdf)
    try:
        if count > MAX_PAGES:
            raise ValueError(f"PDF hat mehr als {MAX_PAGES} Seiten")
        for i in range(count):
            with _pdfium:
                try:
                    image = _render(pdf, i)
                except pdfium.PdfiumError as e:
                    raise ValueError(unreadable) from e
            yield image
    finally:
        with _pdfium:
            pdf.close()


def _render(pdf, index: int) -> Image.Image:
    """Eine Seite als eigenständiges Bild; nur mit _pdfium aufrufen (auch zum Freigeben)."""
    page = pdf[index]
    try:
        scale = min(PDF_DPI / 72, MAX_SIDE / max(page.get_size()))
        bitmap = page.render(scale=scale, grayscale=True)
        try:
            return bitmap.to_pil().convert("L").copy()
        finally:
            bitmap.close()
    finally:
        page.close()


# Was Pillow bei beschädigten Dateien wirft, je nach Format (UnidentifiedImageError ist ein OSError)
_DAMAGED = (
    OSError, EOFError, SyntaxError, TypeError, ValueError, LookupError, ArithmeticError, struct.error,
    Image.DecompressionBombError,
)


def iter_upload(filename: str, data: bytes) -> Iterator[Image.Image]:
    """Seiten einzeln, damit große PDFs nicht vollständig im Arbeitsspeicher liegen."""
    if filename.lower().endswith(".pdf") or data[:5] == b"%PDF-":
        yield from _iter_pdf(data)
        return
    unreadable = "Datei ist kein lesbares Bild oder PDF"
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        frames = getattr(img, "n_frames", 1)
    except _DAMAGED as e:
        raise ValueError(unreadable) from e
    if frames > MAX_PAGES:
        raise ValueError(f"Datei hat mehr als {MAX_PAGES} Seiten")
    for i in range(frames):  # mehrseitige TIFFs
        try:
            img.seek(i)
            page = to_grey(ImageOps.exif_transpose(img))
        except _DAMAGED as e:
            raise ValueError(unreadable) from e
        yield page


def load_upload(filename: str, data: bytes) -> list[Image.Image]:
    return list(iter_upload(filename, data))

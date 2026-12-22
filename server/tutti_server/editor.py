"""Editor-Sitzungen: hochgeladene Originale im Temp-Ordner, Vorschau und Rendern immer vom Original."""

from __future__ import annotations

import json
import shutil
import threading
import time
import uuid
from collections.abc import Iterable
from pathlib import Path

from PIL import Image

from .images import PAGE_SIZES, EditOps, apply_ops, fit_canonical, iter_upload, to_png


def _valid_sid(sid: str) -> str:
    try:
        if str(uuid.UUID(sid, version=4)) == sid:
            return sid
    except (ValueError, TypeError, AttributeError):
        pass
    raise KeyError("Bearbeitung nicht mehr verfügbar – Datei bitte neu hochladen")


class EditorSessions:
    def __init__(self, temp_dir: Path):
        self.root = Path(temp_dir) / "editor"
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _dir(self, sid: str) -> Path:
        d = self.root / _valid_sid(sid)
        if not d.is_dir():
            raise KeyError("Bearbeitung nicht mehr verfügbar – Datei bitte neu hochladen")
        return d

    def _meta(self, sid: str) -> dict:
        return json.loads((self._dir(sid) / "meta.json").read_text(encoding="utf-8"))

    def _new(self, images: Iterable[Image.Image], source: dict | None) -> tuple[str, int]:
        sid = str(uuid.uuid4())
        d = self.root / sid
        d.mkdir()
        try:
            n = 0
            for img in images:
                img.save(d / f"original_{n}.png", format="PNG")
                n += 1
            if not n:
                raise ValueError("Datei enthält keine Seiten")
            (d / "meta.json").write_text(json.dumps({"pages": n, "source": source}), encoding="utf-8")
        except BaseException:
            shutil.rmtree(d, ignore_errors=True)
            raise
        return sid, n

    def create(self, filename: str, data: bytes) -> tuple[str, int]:
        return self._new(iter_upload(filename, data), None)

    def from_page(self, page, store) -> str:
        with Image.open(store.path(page.id)) as img:
            img.load()
            copy = img.convert("L")
        source = {"march_id": page.march_id, "instrument": page.instrument, "number": page.number}
        return self._new([copy], source)[0]

    def source(self, sid: str) -> dict | None:
        return self._meta(sid)["source"]

    def page_count(self, sid: str) -> int:
        return self._meta(sid)["pages"]

    def original_path(self, sid: str, i: int) -> Path:
        if not isinstance(i, int) or not 0 <= i < self.page_count(sid):
            raise KeyError("Seite nicht gefunden")
        return self._dir(sid) / f"original_{i}.png"

    def last_preview(self, sid: str, i: int) -> bytes:
        self.original_path(sid, i)
        p = self._dir(sid) / f"preview_{i}.png"
        with self._lock:
            if not p.is_file():
                raise KeyError("Noch keine Vorschau")
            return p.read_bytes()

    def render(self, sid: str, i: int, ops: EditOps, kind: str = "marsch") -> bytes:
        with Image.open(self.original_path(sid, i)) as img:
            img.load()
            return to_png(fit_canonical(apply_ops(img, ops), PAGE_SIZES[kind]))

    def preview(self, sid: str, i: int, ops: EditOps, kind: str = "marsch") -> bytes:
        """Gerechnet wird gleichzeitig, abgelegt nacheinander; zurück kommt immer das eigene Bild."""
        data = self.render(sid, i, ops, kind)
        p = self._dir(sid) / f"preview_{i}.png"
        with self._lock:
            p.write_bytes(data)
        return data

    def close(self, sid: str) -> None:
        shutil.rmtree(self._dir(sid), ignore_errors=True)

    def purge(self, older_than_h: float = 24, now: float | None = None) -> int:
        now = time.time() if now is None else now
        removed = 0
        for d in self.root.iterdir():
            if d.is_dir() and now - d.stat().st_mtime > older_than_h * 3600:
                shutil.rmtree(d, ignore_errors=True)
                removed += 1
        return removed

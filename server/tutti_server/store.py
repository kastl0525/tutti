"""Seitenbilder nach Seiten-ID: <root>/pages/<id>.png, SHA-256 über die Dateibytes."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from .catalog import INSTRUMENT_SET
from .db import Page, Repos, transaction


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


class PageStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.pages_dir = self.root / "pages"
        self.pages_dir.mkdir(parents=True, exist_ok=True)

    def path(self, page_id: int) -> Path:
        if type(page_id) is not int or page_id <= 0:
            raise ValueError(f"Ungültige Seiten-ID: {page_id!r}")
        return self.pages_dir / f"{page_id}.png"

    def _tmp(self, page_id: int) -> Path:
        return self.path(page_id).with_name(f"{page_id}.png.tmp")

    def stage(self, page_id: int, png: bytes) -> Path:
        """Schreibt die Bytes in <id>.png.tmp; commit() macht sie sichtbar."""
        tmp = self._tmp(page_id)
        with open(tmp, "wb") as f:
            f.write(png)
            f.flush()
            os.fsync(f.fileno())
        return tmp

    def commit(self, page_id: int) -> None:
        os.replace(self._tmp(page_id), self.path(page_id))

    def discard(self, page_id: int) -> None:
        self._tmp(page_id).unlink(missing_ok=True)

    def write(self, page_id: int, png: bytes) -> str:
        self.stage(page_id, png)
        self.commit(page_id)
        return sha256_bytes(png)

    def delete(self, page_id: int) -> None:
        self.path(page_id).unlink(missing_ok=True)
        self.discard(page_id)

    def exists(self, page_id: int) -> bool:
        return self.path(page_id).is_file()

    def ids(self) -> set[int]:
        out = set()
        for p in self.pages_dir.glob("*.png"):
            if p.stem.isdigit():
                out.add(int(p.stem))
        return out


class PageService:
    """Hält Datenbank und Seitendateien gemeinsam konsistent."""

    def __init__(self, repos: Repos, store: PageStore):
        self.repos = repos
        self.store = store

    def add(self, march_id: int, instrument: str, png: bytes, number: int | None = None) -> Page:
        if instrument not in INSTRUMENT_SET:
            raise ValueError(f"Unbekanntes Instrument: {instrument!r}")
        hash_ = sha256_bytes(png)
        pages = self.repos.pages
        existing = pages.find(march_id, instrument, number) if number is not None else None
        if existing is not None:
            # Ersetzen: neue Bytes bereitstellen, DB aktualisieren, dann Datei tauschen.
            self.store.stage(existing.id, png)
            try:
                with transaction(self.repos.conn):
                    pages.set_hash(existing.id, hash_)
            except BaseException:
                self.store.discard(existing.id)
                raise
            self.store.commit(existing.id)
            return pages.get(existing.id)

        # Anfügen: Die ID entsteht erst beim INSERT, daher Datei innerhalb der Transaktion
        # schreiben; scheitert danach etwas, wird zurückgerollt und die Datei entfernt.
        page_id = None
        try:
            with transaction(self.repos.conn):
                page = pages.insert(march_id, instrument, pages.next_number(march_id, instrument), "")
                page_id = page.id
                self.store.write(page_id, png)
                pages.set_hash(page_id, hash_)
        except BaseException:
            if page_id is not None:
                self.store.delete(page_id)
            raise
        return pages.get(page_id)

    def remove(self, page_id: int) -> None:
        page = self.repos.pages.get(page_id)
        with transaction(self.repos.conn):
            self.repos.pages.delete(page_id)
            self.repos.pages.renumber(page.march_id, page.instrument)
        self.store.delete(page_id)

    def remove_part(self, march_id: int, instrument: str) -> None:
        ids = [p.id for p in self.repos.pages.list(march_id, instrument)]
        with transaction(self.repos.conn):
            for pid in ids:
                self.repos.pages.delete(pid)
        for pid in ids:
            self.store.delete(pid)

    def purge_orphans(self) -> int:
        """Entfernt Dateien ohne DB-Zeile (z. B. nach Absturz oder Löschen ganzer Märsche)."""
        known = {r[0] for r in self.repos.conn.execute("SELECT id FROM pages")}
        orphans = self.store.ids() - known
        for pid in orphans:
            self.store.delete(pid)
        for tmp in self.store.pages_dir.glob("*.png.tmp"):
            tmp.unlink(missing_ok=True)
        return len(orphans)

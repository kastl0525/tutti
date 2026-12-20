"""Tägliches Backup: Zip aus Datenbank-Schnappschuss und Seitenbildern."""

from __future__ import annotations

import logging
import sqlite3
import tempfile
import threading
import zipfile
from datetime import datetime
from pathlib import Path

log = logging.getLogger("tutti.backup")


def run_backup(settings) -> Path:
    settings.backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = settings.backup_dir / f"tutti-{stamp}.zip"
    n = 1
    while target.exists():
        target = settings.backup_dir / f"tutti-{stamp}-{n}.zip"
        n += 1
    with tempfile.TemporaryDirectory(dir=settings.temp_dir) as tmp:
        snap = Path(tmp) / "tutti.db"
        src = sqlite3.connect(settings.db_path, timeout=30)
        dst = sqlite3.connect(snap)
        try:
            src.backup(dst)  # konsistenter Schnappschuss, auch während geschrieben wird
        finally:
            dst.close()
            src.close()
        partial = target.with_suffix(".zip.part")
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(snap, "tutti.db")
            for p in sorted(settings.pages_dir.glob("*.png")):
                z.write(p, f"pages/{p.name}", compress_type=zipfile.ZIP_STORED)
            logo = settings.data_dir / "kapellen-logo.png"
            if logo.is_file():
                z.write(logo, logo.name, compress_type=zipfile.ZIP_STORED)
        partial.replace(target)
    prune(settings.backup_dir, settings.backup_keep)
    return target


def prune(directory: Path, keep: int) -> None:
    backups = sorted(Path(directory).glob("tutti-*.zip"), key=lambda p: (p.stat().st_mtime, p.name))
    for old in backups[: max(0, len(backups) - keep)]:
        old.unlink(missing_ok=True)


class BackupScheduler:
    def __init__(self, settings, interval_s: float = 24 * 3600):
        self.settings = settings
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="BackupScheduler", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=30)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                path = run_backup(self.settings)
                log.info("Backup erstellt: %s", path)
            except Exception:  # noqa: BLE001
                log.exception("Backup fehlgeschlagen")
            self._stop.wait(self.interval_s)

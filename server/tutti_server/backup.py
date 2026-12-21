"""Tägliches Backup: Zip aus Datenbank-Schnappschuss und Seitenbildern.

Optional zusätzlich eine Kopie an einem zweiten Ort (USB-Stick, Netzlaufwerk), eingestellt im Web
unter *Einstellungen* und gespeichert in data/backup.json. Wiederherstellen: `tutti-server restore <zip>`.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import zipfile
from datetime import datetime
from pathlib import Path

log = logging.getLogger("tutti.backup")


class BackupConfig:
    """Einstellungen und letzter Stand der Kopie an einem zweiten Ort (data/backup.json)."""

    def __init__(self, settings):
        self.settings = settings
        self.path = settings.data_dir / "backup.json"

    def _load(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    @property
    def copy_dir(self) -> Path | None:
        value = self._load().get("copy_dir")
        return Path(value) if isinstance(value, str) and value else None

    def set_copy_dir(self, value: str | None) -> None:
        data = self._load()
        if not value:
            data.pop("copy_dir", None)
            data.pop("copy", None)
            self._save(data)
            return
        path = Path(value)
        if not path.is_absolute():
            raise ValueError("Bitte einen vollständigen Pfad angeben, z. B. E:\\Tutti-Backup")
        if not path.is_dir():
            raise ValueError(f"Ordner {value} gibt es nicht (USB-Stick eingesteckt? Netzlaufwerk verbunden?)")
        if path.resolve() == self.settings.backup_dir.resolve():
            raise ValueError("Das ist der Backup-Ordner selbst; die Kopie braucht einen anderen Ort")
        probe = path / ".tutti-schreibtest"
        try:
            probe.write_bytes(b"ok")
            probe.unlink()
        except OSError as e:
            raise ValueError(f"In {value} kann nicht geschrieben werden: {e.strerror or e}") from None
        data["copy_dir"] = str(path)
        data.pop("copy", None)
        self._save(data)

    def record_copy(self, ok: bool, error: str = "") -> None:
        data = self._load()
        data["copy"] = {"at": datetime.now().isoformat(timespec="seconds"), "ok": ok, "error": error}
        self._save(data)

    def status(self) -> dict:
        backups = sorted(self.settings.backup_dir.glob("tutti-*.zip"), key=lambda p: p.stat().st_mtime)
        last = backups[-1] if backups else None
        data = self._load()
        when = datetime.fromtimestamp(last.stat().st_mtime) if last else None
        return {
            "last": when.isoformat(timespec="seconds") if when else None,
            "last_size": last.stat().st_size if last else 0,
            "count": len(backups),
            "keep": self.settings.backup_keep,
            "dir": str(self.settings.backup_dir),
            "copy_dir": data.get("copy_dir") or None,
            "copy": data.get("copy") if data.get("copy_dir") else None,
        }


def run_backup(settings, keep: int | None = None) -> Path:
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
    keep = keep or settings.backup_keep
    prune(settings.backup_dir, keep)
    _copy_to_second_place(settings, target, keep)
    return target


def _copy_to_second_place(settings, source: Path, keep: int) -> None:
    cfg = BackupConfig(settings)
    target_dir = cfg.copy_dir
    if target_dir is None:
        return
    try:
        if not target_dir.is_dir():
            raise OSError(f"Ordner {target_dir} nicht erreichbar")
        partial = target_dir / (source.name + ".part")
        shutil.copyfile(source, partial)
        partial.replace(target_dir / source.name)
        prune(target_dir, keep)
        cfg.record_copy(True)
    except OSError as e:
        log.warning("Backup-Kopie nach %s fehlgeschlagen: %s", target_dir, e)
        cfg.record_copy(False, str(e.strerror or e) if isinstance(e, OSError) and e.strerror else str(e))


_PAGE_NAME = re.compile(r"pages/[1-9][0-9]{0,9}\.png")


def restore(settings, archive: Path, port_free) -> Path:
    """
    Backup zurückspielen: prüft das Zip, verschiebt das jetzige data/ nach data.vor-wiederherstellung-<zeit>
    und entpackt Datenbank und Seiten. Gibt den Ordner mit den alten Daten zurück.
    [port_free]: False, solange der Server läuft (dann wird nichts angefasst).
    """
    if not port_free():
        raise RuntimeError(
            f"Der Tutti-Server läuft noch (Port {settings.http_port}). Erst beenden, dann wiederherstellen."
        )
    archive = Path(archive)
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if "tutti.db" not in names:
            raise ValueError(f"{archive.name} ist kein Tutti-Backup (tutti.db fehlt)")
        allowed = {"tutti.db", "kapellen-logo.png"}
        strange = [n for n in names if n not in allowed and not _PAGE_NAME.fullmatch(n)]
        if strange:
            raise ValueError(f"{archive.name} enthält unerwartete Dateien: {', '.join(strange[:3])}")
        staging = settings.home / f"data.wiederherstellung-{datetime.now():%Y%m%d-%H%M%S}"
        staging.mkdir(parents=True)
        try:
            for n in names:
                target = staging / n
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(n) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
            check = sqlite3.connect(staging / "tutti.db")
            try:
                if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("Die Datenbank im Backup ist beschädigt")
            finally:
                check.close()
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
    (staging / "pages").mkdir(exist_ok=True)
    kept = settings.home / f"data.vor-wiederherstellung-{datetime.now():%Y%m%d-%H%M%S}"
    os.replace(settings.data_dir, kept)
    os.replace(staging, settings.data_dir)
    # Anmeldung und Backup-Einstellungen gehören zum Rechner, nicht zum Backup-Stand
    for keep_file in ("auth.json", "backup.json"):
        if (kept / keep_file).exists():
            shutil.copy2(kept / keep_file, settings.data_dir / keep_file)
    return kept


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

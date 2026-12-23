"""Tägliches Backup: Zip aus Datenbank-Schnappschuss und Seitenbildern.

Aufbewahrt werden die letzten sieben Tage mit Backup (je Tag das neueste) und die letzten sieben Backups.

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
import time
import zipfile
import zlib
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from .config import write_text_safely
from .db import Repos, connect, init_db, transaction
from .store import sha256_bytes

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
        write_text_safely(self.path, json.dumps(data, ensure_ascii=False, indent=1))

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
            "failed": _failed.get(self.settings.backup_dir),
        }


# Nur ein Backup zugleich (täglich und „Jetzt sichern“): Reste gehören dann sicher zu einem abgebrochenen.
_running = threading.Lock()

# Letztes Backup gescheitert, je Backup-Ordner. Nur im Speicher: Auf eine volle Platte ließe es sich nicht
# schreiben, und nach einem Neustart versucht es der Server ohnehin sofort wieder.
_failed: dict[Path, dict] = {}


def reason(e: Exception) -> str:
    return str(getattr(e, "strerror", None) or e)


def run_backup(settings, keep: int | None = None) -> Path:
    keep = keep or settings.backup_keep
    with _running:
        try:
            target = _create(settings)
        except Exception as e:
            _failed[settings.backup_dir] = {
                "at": datetime.now().isoformat(timespec="seconds"), "error": reason(e)
            }
            raise
        _failed.pop(settings.backup_dir, None)
        prune(settings.backup_dir, keep)
        _copy_to_second_place(settings, target, keep)
    return target


def _create(settings) -> Path:
    settings.backup_dir.mkdir(parents=True, exist_ok=True)
    for rest in settings.backup_dir.glob("tutti-*.zip.part"):
        _discard(rest)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = settings.backup_dir / f"tutti-{stamp}.zip"
    n = 1
    while target.exists():
        target = settings.backup_dir / f"tutti-{stamp}-{n}.zip"
        n += 1
    partial = target.with_suffix(".zip.part")
    with tempfile.TemporaryDirectory(dir=settings.temp_dir) as tmp:
        snap = Path(tmp) / "tutti.db"
        _snapshot(settings.db_path, snap)
        try:
            with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as z:
                hashes = _add_pages(z, settings.pages_dir)
                _match_pages(snap, settings.db_path, hashes)
                z.write(snap, "tutti.db")
                logo = settings.data_dir / "kapellen-logo.png"
                if logo.is_file():
                    z.write(logo, logo.name, compress_type=zipfile.ZIP_STORED)
            partial.replace(target)
        except BaseException:
            _discard(partial)
            raise
    return target


def _snapshot(source: Path, target: Path) -> None:
    """Konsistenter Schnappschuss der Datenbank, auch während geschrieben wird."""
    with closing(sqlite3.connect(source, timeout=30)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def _add_pages(z: zipfile.ZipFile, pages_dir: Path) -> dict[int, str]:
    """Legt alle Seitenbilder ins Zip; gibt je Seite den Hash der gesicherten Bytes zurück."""
    hashes = {}
    for p in sorted(pages_dir.glob("*.png")):
        try:
            info = zipfile.ZipInfo.from_file(p, f"pages/{p.name}")
            data = p.read_bytes()
        except FileNotFoundError:
            continue  # während des Backups gelöscht
        info.compress_type = zipfile.ZIP_STORED
        z.writestr(info, data)
        if p.stem.isdigit():
            hashes[int(p.stem)] = sha256_bytes(data)
    return hashes


def _match_pages(snap: Path, live: Path, hashes: dict[int, str]) -> None:
    """Gleicht den Schnappschuss an, wenn während des Backups Seiten ersetzt oder gelöscht wurden."""
    with closing(connect(snap)) as conn:
        pages = Repos(conn).pages
        rows = conn.execute("SELECT id, hash FROM pages").fetchall()
        gone = [r["id"] for r in rows if r["id"] not in hashes]
        if gone:
            # Fehlt eine Datei aus anderem Grund, bleibt die Seite im Backup sichtbar.
            with closing(sqlite3.connect(live, timeout=30)) as now:
                still = {r[0] for r in now.execute("SELECT id FROM pages")}
            gone = [i for i in gone if i not in still]
        with transaction(conn):
            for r in rows:
                if r["id"] in hashes and hashes[r["id"]] != r["hash"]:
                    pages.set_hash(r["id"], hashes[r["id"]])
            for page_id in gone:
                page = pages.get(page_id)
                pages.delete(page_id)
                pages.renumber(page.march_id, page.instrument)
        conn.execute("PRAGMA journal_mode = DELETE")  # alles in einer Datei, ohne -wal


def _discard(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as e:
        log.warning("%s nicht gelöscht: %s", path, e)


def _copy_to_second_place(settings, source: Path, keep: int) -> bool:
    """Kopiert das Backup an den zweiten Ort; False, wenn es nicht klappte (Grund im Status)."""
    cfg = BackupConfig(settings)
    target_dir = cfg.copy_dir
    if target_dir is None:
        return True
    partial = target_dir / (source.name + ".part")
    try:
        if not target_dir.is_dir():
            raise OSError(f"Ordner {target_dir} nicht erreichbar")
        try:
            shutil.copyfile(source, partial)
            partial.replace(target_dir / source.name)
        except BaseException:
            _discard(partial)
            raise
        prune(target_dir, keep)
        cfg.record_copy(True)
        return True
    except OSError as e:
        log.warning("Backup-Kopie nach %s fehlgeschlagen: %s", target_dir, e)
        cfg.record_copy(False, str(e.strerror or e))
        return False


# Seiten- und Stimmen-IDs dürfen nie wiederkommen (Markierungen auf den Tablets hängen an der Seiten-ID).
# Zusätzlicher Abstand, weil die Datenbank vor dem Wiederherstellen fehlen kann (neuer PC).
_ID_GAP = {"pages": 100_000, "custom_instruments": 1_000}


def _last_ids(db: Path) -> dict[str, int]:
    """Höchste je vergebene IDs; leer, wenn die Datenbank fehlt oder unlesbar ist."""
    if not db.is_file():
        return {}
    try:
        with closing(sqlite3.connect(db, timeout=10)) as conn:
            return {name: seq for name, seq in conn.execute("SELECT name, seq FROM sqlite_sequence")}
    except sqlite3.Error as e:
        log.warning("Bisherige Datenbank nicht lesbar: %s", e)
        return {}


def _skip_used_ids(db: Path, used: dict[str, int]) -> None:
    with closing(connect(db)) as conn:
        init_db(conn)  # ältere Backups erst umstellen, sonst fehlt der Zähler
        for table, gap in _ID_GAP.items():
            row = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = ?", (table,)).fetchone()
            seq = max(row[0] if row else 0, used.get(table, 0)) + gap
            conn.execute("DELETE FROM sqlite_sequence WHERE name = ?", (table,))
            conn.execute("INSERT INTO sqlite_sequence(name, seq) VALUES (?, ?)", (table, seq))


# Windows verschiebt keinen Ordner, in dem gerade eine Datei offen ist (Virenscanner): so lange wird gewartet.
MOVE_WAIT_S = 5.0


def _move(src: Path, dst: Path) -> None:
    deadline = time.monotonic() + MOVE_WAIT_S
    while True:
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.05)


_PAGE_NAME = re.compile(r"pages/[1-9][0-9]{0,9}\.png")


def restore(settings, archive: Path, port_free) -> Path | None:
    """
    Backup zurückspielen: prüft das Zip, verschiebt das jetzige data/ nach data.vor-wiederherstellung-<zeit>
    und entpackt Datenbank und Seiten. Gibt den Ordner mit den alten Daten zurück (None: es gab noch keine).
    [port_free]: False, solange der Server läuft (dann wird nichts angefasst).
    """
    if not port_free():
        raise RuntimeError(
            f"Der Tutti-Server läuft noch (Port {settings.http_port}). Erst beenden, dann wiederherstellen."
        )
    archive = Path(archive)
    try:
        staging = _unpack(settings, archive)
    except sqlite3.OperationalError as e:  # Platte voll oder gesperrt: liegt nicht am Backup
        raise OSError(str(e)) from e
    except (zipfile.BadZipFile, zlib.error, EOFError, sqlite3.DatabaseError) as e:
        raise ValueError(f"{archive.name} ist beschädigt ({e})") from e
    kept = settings.home / f"data.vor-wiederherstellung-{datetime.now():%Y%m%d-%H%M%S}"
    try:
        if settings.data_dir.exists():
            _move(settings.data_dir, kept)
        else:
            kept = None  # neuer PC: Tutti lief hier noch nie
        try:
            _move(staging, settings.data_dir)
        except OSError:
            if kept is not None:
                _move(kept, settings.data_dir)  # nie ohne data/ zurücklassen
            raise
    except OSError:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    # Anmeldung und Backup-Einstellungen gehören zum Rechner, nicht zum Backup-Stand
    for keep_file in ("auth.json", "backup.json"):
        if kept is not None and (kept / keep_file).exists():
            shutil.copy2(kept / keep_file, settings.data_dir / keep_file)
    return kept


def _unpack(settings, archive: Path) -> Path:
    """Prüft das Zip und entpackt es in einen eigenen Ordner neben data/."""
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
            _skip_used_ids(staging / "tutti.db", _last_ids(settings.db_path))
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
    (staging / "pages").mkdir(exist_ok=True)
    return staging


def prune(directory: Path, keep: int) -> None:
    """Behält die letzten [keep] Backups und je Tag das neueste der letzten [keep] Tage mit Backup."""
    newest_first = sorted(
        Path(directory).glob("tutti-*.zip"), key=lambda p: (p.stat().st_mtime, p.name), reverse=True
    )
    per_day: dict[date, Path] = {}
    for p in newest_first:
        per_day.setdefault(_day(p), p)
    kept = {*newest_first[:keep], *list(per_day.values())[:keep]}
    for p in newest_first:
        if p not in kept:
            _discard(p)  # gerade geöffnet (Windows): bleibt bis zum nächsten Mal


def _day(backup: Path) -> date:
    return datetime.fromtimestamp(backup.stat().st_mtime).date()


def newest_backup(directory: Path) -> Path | None:
    return max(directory.glob("tutti-*.zip"), key=lambda p: (p.stat().st_mtime, p.name), default=None)


class BackupScheduler:
    """
    Ein Backup am Tag: beim ersten Start des Tages, im Dauerbetrieb kurz nach Mitternacht.
    Fehlt das neueste Backup am zweiten Ort (Stick war abgezogen, Ort neu eingetragen), wird es nachkopiert.
    """

    def __init__(self, settings, interval_s: float = 600, retry_s: float = 3600):
        self.settings = settings
        self.interval_s = interval_s
        self.retry_s = retry_s  # nach einem Fehler länger warten
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="BackupScheduler", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=30)

    def due(self) -> bool:
        today = date.today()
        return all(_day(p) != today for p in self.settings.backup_dir.glob("tutti-*.zip"))

    def copy_due(self) -> bool:
        target_dir = BackupConfig(self.settings).copy_dir
        if target_dir is None or not target_dir.is_dir():
            return False
        newest = newest_backup(self.settings.backup_dir)
        return newest is not None and not (target_dir / newest.name).exists()

    def _copy(self) -> bool:
        with _running:
            newest = newest_backup(self.settings.backup_dir)
            return newest is None or _copy_to_second_place(self.settings, newest, self.settings.backup_keep)

    def _run(self) -> None:
        while not self._stop.is_set():
            ok = True
            try:
                if self.due():
                    log.info("Backup erstellt: %s", run_backup(self.settings))
                elif self.copy_due():
                    ok = self._copy()
            except Exception:  # noqa: BLE001
                log.exception("Backup fehlgeschlagen")
                ok = False
            self._stop.wait(self.interval_s if ok else self.retry_s)

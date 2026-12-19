"""Tutti per USB auf ein angeschlossenes PocketBook installieren (siehe docs/pocketbook-install.md).

Hängt ein PocketBook am Server-PC, erscheint sein Nutzerspeicher (/mnt/ext1) als Laufwerk.
Dort liegen die Apps (applications/) und die Startseiten-Konfiguration der Firmware
(system/config/desktop/view.json für Programme und Symbole, apps.json für die Bodenleiste).
Die Firmware liest beide beim Neustart; Einträge mit "U_"-Kennung sind für Nutzer-Apps gedacht.
"""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from .resources import resource

APP_ID = "U_Tutti"
AUTO_IDS = ("UR_tutti",)  # Kennung, die die Firmware für eine Nutzer-App ohne Eintrag vergibt
APP_FILE = "tutti.app"
ICON_FILE = "tutti.bmp"
ICON_FOCUSED_FILE = "tutti_f.bmp"
DEVICE_APP_PATH = "/mnt/ext1/applications/" + APP_FILE
BACKUP_SUFFIX = ".vor-tutti"
DEFAULT_BAR = ["PB_Library", "PB_Settings", "SYS_Apps"]


class InstallError(Exception):
    """Installation nicht möglich; die Meldung ist für die Oberfläche gedacht."""


@dataclass(frozen=True)
class Bundle:
    app: bytes
    icon: bytes
    icon_focused: bytes


@dataclass(frozen=True)
class PocketBook:
    root: str
    label: str
    app: str  # "missing" | "outdated" | "current"
    icon: bool
    in_bar: bool


def load_bundle() -> Bundle | None:
    """App und Symbole aus der exe bzw. dem Repo; None, wenn die App nicht mitgeliefert ist."""
    try:
        return Bundle(
            app=resource("pocketbook/" + APP_FILE, "app/build/" + APP_FILE).read_bytes(),
            icon=resource("pocketbook/" + ICON_FILE, "docs/brand/pocketbook/" + ICON_FILE).read_bytes(),
            icon_focused=resource(
                "pocketbook/" + ICON_FOCUSED_FILE, "docs/brand/pocketbook/" + ICON_FOCUSED_FILE
            ).read_bytes(),
        )
    except FileNotFoundError:
        return None


def candidate_roots() -> list[Path]:
    """Wurzeln aller eingebundenen Laufwerke (Windows: F:\\ usw.)."""
    import psutil

    roots = []
    for part in psutil.disk_partitions(all=False):
        if "cdrom" in part.opts:
            continue
        roots.append(Path(part.mountpoint))
    return roots


def _desktop(root: Path) -> Path:
    return root / "system" / "config" / "desktop"


def is_pocketbook(root: Path) -> bool:
    try:
        return (_desktop(root) / "view.json").is_file()
    except OSError:
        return False


def _desktop_dirs(root: Path) -> list[Path]:
    """Hauptkonfiguration plus die von Nutzerprofilen (system/profiles/<name>/config/desktop)."""
    dirs = [_desktop(root)]
    profiles = root / "system" / "profiles"
    if profiles.is_dir():
        found = (p / "config" / "desktop" for p in profiles.iterdir())
        dirs += sorted(d for d in found if (d / "view.json").is_file())
    return dirs


def _read_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise InstallError(f"{path.name} auf dem PocketBook ist nicht lesbar ({e}); nichts geändert.") from e
    if not isinstance(data, dict):
        raise InstallError(f"{path.name} auf dem PocketBook hat ein unbekanntes Format; nichts geändert.")
    return data


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def _json_bytes(data: dict) -> bytes:
    return (json.dumps(data, indent=4, ensure_ascii=False) + "\n").encode("utf-8")


def _backup_once(path: Path) -> None:
    backup = path.with_name(path.name + BACKUP_SUFFIX)
    if path.is_file() and not backup.exists():
        _write_atomic(backup, path.read_bytes())


def patch_view(view: dict) -> dict:
    """Eintrag mit Symbol setzen; in eine Gruppe nur, wenn Tutti noch in keiner steht."""
    apps = view.get("applications")
    if not isinstance(apps, dict):
        apps = {}
    apps = dict(apps)
    apps[APP_ID] = {
        "path": DEVICE_APP_PATH,
        "title": "Tutti",
        "icon": {"path": "applications/icons/" + ICON_FILE},
        "focused_icon": {"path": "applications/icons/" + ICON_FOCUSED_FILE},
    }
    out = dict(view, applications=apps)
    groups = (out.get("view") or {}).get("groups")
    if isinstance(groups, list) and groups:
        if not any(isinstance(g, dict) and APP_ID in (g.get("apps") or []) for g in groups):
            first = dict(groups[0])
            first["apps"] = list(first.get("apps") or []) + [APP_ID]
            out["view"] = dict(out["view"], groups=[first] + groups[1:])
    return out


def patch_bar(bar: dict | None) -> dict:
    """Tutti in die Bodenleiste: automatischen Eintrag ersetzen, sonst vorne einfügen."""
    if bar is None:
        bar = {"applications": [{"id": i} for i in DEFAULT_BAR], "partner": "pocketbook", "version": 1}
    entries = [e for e in bar.get("applications") or [] if isinstance(e, dict)]
    ids = [e.get("id") for e in entries]
    if APP_ID not in ids:
        auto = next((i for i, x in enumerate(ids) if x in AUTO_IDS), None)
        if auto is None:
            entries.insert(0, {"id": APP_ID})
        else:
            entries[auto] = {"id": APP_ID}
    seen, clean = set(), []
    for e in entries:
        if e.get("id") in AUTO_IDS or e.get("id") in seen:
            continue
        seen.add(e.get("id"))
        clean.append(e)
    return dict(bar, applications=clean)


def _state(root: Path, bundle: Bundle | None) -> PocketBook:
    app_path = root / "applications" / APP_FILE
    if not app_path.is_file():
        app = "missing"
    elif bundle and hashlib.sha256(app_path.read_bytes()).digest() == hashlib.sha256(bundle.app).digest():
        app = "current"
    else:
        app = "outdated"
    desk = _desktop(root)
    try:
        view = _read_json(desk / "view.json") or {}
        bar = _read_json(desk / "apps.json") or {}
    except InstallError:
        view, bar = {}, {}
    icon_file = root / "applications" / "icons" / ICON_FILE
    icon = APP_ID in (view.get("applications") or {}) and icon_file.is_file()
    in_bar = any(isinstance(e, dict) and e.get("id") == APP_ID for e in bar.get("applications") or [])
    return PocketBook(root=str(root), label=str(root), app=app, icon=bool(icon), in_bar=in_bar)


def find(roots: list[Path], bundle: Bundle | None) -> list[PocketBook]:
    return [_state(r, bundle) for r in roots if is_pocketbook(r)]


def install(root: Path, bundle: Bundle, add_to_bar: bool = True) -> PocketBook:
    root = Path(root)
    if not is_pocketbook(root):
        raise InstallError("Kein PocketBook gefunden. Ist es per USB verbunden und als Laufwerk sichtbar?")
    dirs = _desktop_dirs(root)
    # Erst alles lesen und prüfen, dann schreiben: eine kaputte Datei bricht ab, bevor etwas geändert ist.
    views = {d: _read_json(d / "view.json") for d in dirs}
    bar = _read_json(dirs[0] / "apps.json") if add_to_bar else None

    apps_dir = root / "applications"
    _write_atomic(apps_dir / APP_FILE, bundle.app)
    _write_atomic(apps_dir / "icons" / ICON_FILE, bundle.icon)
    _write_atomic(apps_dir / "icons" / ICON_FOCUSED_FILE, bundle.icon_focused)
    for d, view in views.items():
        _backup_once(d / "view.json")
        _write_atomic(d / "view.json", _json_bytes(patch_view(view or {})))
    if add_to_bar:
        _backup_once(dirs[0] / "apps.json")
        compact = json.dumps(patch_bar(bar), separators=(",", ":"))
        _write_atomic(dirs[0] / "apps.json", compact.encode("utf-8"))
    return _state(root, bundle)

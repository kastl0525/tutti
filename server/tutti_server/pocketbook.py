"""Tutti per USB auf ein angeschlossenes PocketBook installieren (siehe docs/pocketbook-install.md).

Hängt ein PocketBook am Server-PC, erscheint sein Nutzerspeicher (/mnt/ext1) als Laufwerk.
Dort liegen die Apps (applications/) und die Startseiten-Konfiguration der Firmware
(system/config/desktop/view.json für Programme und Symbole, apps.json für die Bodenleiste).
Die Firmware liest beide beim Neustart; Einträge mit "U_"-Kennung sind für Nutzer-Apps gedacht.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import uuid
import zlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageOps, UnidentifiedImageError

from .resources import resource

APP_ID = "U_Tutti"
AUTO_IDS = ("UR_tutti",)  # Kennung, die die Firmware für eine Nutzer-App ohne Eintrag vergibt
APP_FILE = "tutti.app"
ICON_FILE = "tutti.bmp"
ICON_FOCUSED_FILE = "tutti_f.bmp"
DEVICE_APP_PATH = "/mnt/ext1/applications/" + APP_FILE
BACKUP_SUFFIX = ".vor-tutti"
DEFAULT_BAR = ["PB_Library", "PB_Settings", "SYS_Apps"]
OFFLOGO_NAME = "tutti_kapelle"  # fester Dateiname: Nutzertexte kommen nie in Pfade
SCREEN = (1680, 1264)
TRANSPARENT = (128, 128, 64)  # #808040: diese Farbe zeigt die Firmware im Aus-/Schlafbild durchsichtig
LOGO_BOX = (1260, 1040)  # Logo höchstens so groß, mittig (wie bei mitgelieferten Bildern)
# Standby-Overlay im Theme-Ordner: Bildgröße, größtes Logo-Feld, Abstand rechts/unten (wie Era-Vorlagen)
SLEEP_FILES = {
    "taskmgr_lock_background.bmp": ((1264, 1680), (512, 512), (86, 88)),
    "taskmgr_lock_background_landscape.bmp": ((1680, 1264), (620, 620), (113, 118)),
}
DEFAULT_THEME = "Line"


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
    logo: bool = False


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


# ---- global.cfg: "key=value"-Zeilen, Leerzeile, "#" + CRC32 (hex) über alles davor ----

def parse_global(raw: bytes) -> list[str]:
    body, sep, tail = raw.rpartition(b"\n#")
    want = tail.strip().decode("ascii", "replace")
    if not sep or format(zlib.crc32(body) & 0xFFFFFFFF, "08x") != want:
        raise InstallError("global.cfg auf dem PocketBook hat eine unbekannte Prüfsumme; nichts geändert.")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as e:
        raise InstallError("global.cfg auf dem PocketBook ist nicht lesbar; nichts geändert.") from e
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def render_global(lines: list[str]) -> bytes:
    body = "".join(line + "\n" for line in lines).encode("utf-8")
    return body + b"\n#" + format(zlib.crc32(body) & 0xFFFFFFFF, "08x").encode("ascii") + b"\n"


def set_key(lines: list[str], key: str, value: str) -> list[str]:
    new = f"{key}={value}"
    out = list(lines)
    for i, line in enumerate(out):
        if line.split("=", 1)[0] == key:
            out[i] = new
            return out
    pos = next((i for i, line in enumerate(out) if "=" in line and line > new), len(out))
    out.insert(pos, new)
    return out


def _get_key(lines: list[str], key: str) -> str | None:
    for line in lines:
        k, _, v = line.partition("=")
        if k == key:
            return v
    return None


# ---- Kapellen-Logo ----

def normalize_logo(data: bytes) -> bytes:
    """Logo mit transparentem Hintergrund → Graustufen-PNG mit Alpha ("LA"), auf LOGO_BOX eingepasst.

    Ein schon fertiges PocketBook-Bild, dessen Hintergrund die Transparenzfarbe #808040 hat,
    wird ebenfalls angenommen (diese Farbe gilt dann als durchsichtig).
    """
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise ValueError("Kein lesbares Bild. Bitte ein Logo als PNG mit transparentem Hintergrund.") from e
    img = ImageOps.exif_transpose(img)
    rgba = img.convert("RGBA")
    if rgba.getchannel("A").getextrema()[0] == 255:  # nichts durchsichtig
        rgb = img.convert("RGB")
        key = Image.new("RGB", rgb.size, TRANSPARENT)
        diff = ImageChops.difference(rgb, key).convert("L")
        alpha = diff.point(lambda v: 0 if v == 0 else 255)
        if alpha.getextrema()[0] == 255:
            raise ValueError(
                "Das Logo braucht einen transparenten Hintergrund (PNG). "
                "Sonst würde der ganze Bildschirm vom Hintergrund verdeckt."
            )
        rgba.putalpha(alpha)
    bbox = rgba.getchannel("A").getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    grey = rgba.convert("LA")
    grey = ImageOps.contain(grey, LOGO_BOX, Image.LANCZOS)
    buf = io.BytesIO()
    grey.save(buf, "PNG")
    return buf.getvalue()


def _prepared(data: bytes) -> Image.Image:
    """Schon aufbereitetes Logo (Graustufen + Alpha, passt in LOGO_BOX) direkt, sonst aufbereiten."""
    try:
        img = Image.open(io.BytesIO(data))
        if img.mode == "LA" and img.width <= LOGO_BOX[0] and img.height <= LOGO_BOX[1]:
            img.load()
            return img
    except (UnidentifiedImageError, OSError):
        pass
    return Image.open(io.BytesIO(normalize_logo(data))).convert("LA")


def _compose(logo: Image.Image, size: tuple[int, int], pos: tuple[int, int]) -> bytes:
    grey, alpha = logo.split()
    mask = alpha.point(lambda v: 255 if v >= 128 else 0)  # harte Kante: keine Mischfarben mit #808040
    canvas = Image.new("RGB", size, TRANSPARENT)
    canvas.paste(Image.merge("RGB", (grey, grey, grey)), pos, mask)
    buf = io.BytesIO()
    canvas.save(buf, "BMP")
    return buf.getvalue()


def offlogo_bmp(data: bytes) -> bytes:
    """Ausschaltbild: bildschirmgroß, Logo in Grau mittig, alles andere in der Transparenzfarbe."""
    logo = _prepared(data)
    return _compose(logo, SCREEN, ((SCREEN[0] - logo.width) // 2, (SCREEN[1] - logo.height) // 2))


def sleep_bmps(data: bytes) -> dict[str, bytes]:
    """Standby-Overlays (hoch und quer): Logo klein unten rechts, Rest durchsichtig."""
    full = _prepared(data)
    out = {}
    for name, (size, box, (mr, mb)) in SLEEP_FILES.items():
        logo = ImageOps.contain(full, box, Image.LANCZOS)
        bbox = logo.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox() or (0, 0, *logo.size)
        logo = logo.crop(bbox)  # damit der Abstand zur sichtbaren Kante gemessen wird
        out[name] = _compose(logo, size, (size[0] - mr - logo.width, size[1] - mb - logo.height))
    return out


def _theme(lines: list[str]) -> str:
    theme = _get_key(lines, "theme") or DEFAULT_THEME
    ok = theme and all(c.isalnum() or c in "_-" for c in theme)
    return theme if ok else DEFAULT_THEME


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
    logo = False
    try:
        lines = parse_global((root / "system" / "config" / "global.cfg").read_bytes())
        sleep = root / "system" / "resources" / _theme(lines)
        logo = (
            _get_key(lines, "offlogo") == OFFLOGO_NAME
            and (root / "system" / "logo" / "offlogo" / (OFFLOGO_NAME + ".bmp")).is_file()
            and all((sleep / name).is_file() for name in SLEEP_FILES)
        )
    except (OSError, InstallError):
        pass
    return PocketBook(root=str(root), label=str(root), app=app, icon=bool(icon), in_bar=in_bar, logo=logo)


def find(roots: list[Path], bundle: Bundle | None) -> list[PocketBook]:
    return [_state(r, bundle) for r in roots if is_pocketbook(r)]


def install(root: Path, bundle: Bundle, add_to_bar: bool = True, logo: bytes | None = None) -> PocketBook:
    root = Path(root)
    if not is_pocketbook(root):
        raise InstallError("Kein PocketBook gefunden. Ist es per USB verbunden und als Laufwerk sichtbar?")
    dirs = _desktop_dirs(root)
    # Erst alles lesen und prüfen, dann schreiben: eine kaputte Datei bricht ab, bevor etwas geändert ist.
    views = {d: _read_json(d / "view.json") for d in dirs}
    bar = _read_json(dirs[0] / "apps.json") if add_to_bar else None
    cfg_path = root / "system" / "config" / "global.cfg"
    global_lines = None
    offlogo = None
    sleep: dict[str, bytes] = {}
    if logo is not None:
        if not cfg_path.is_file():
            raise InstallError("global.cfg fehlt auf dem PocketBook; Logo nicht gesetzt, nichts geändert.")
        global_lines = parse_global(cfg_path.read_bytes())
        try:
            offlogo = offlogo_bmp(logo)
            sleep = sleep_bmps(logo)
        except ValueError as e:
            raise InstallError(str(e)) from e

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
    if offlogo is not None and global_lines is not None:
        _write_atomic(root / "system" / "logo" / "offlogo" / (OFFLOGO_NAME + ".bmp"), offlogo)
        _backup_once(cfg_path)
        new_cfg = render_global(set_key(global_lines, "offlogo", OFFLOGO_NAME))
        _write_atomic(cfg_path, new_cfg)
        _write_atomic(cfg_path.with_name("global.cfg.back"), new_cfg)
        sleep_dir = root / "system" / "resources" / _theme(global_lines)
        for name, bmp in sleep.items():
            _backup_once(sleep_dir / name)
            _write_atomic(sleep_dir / name, bmp)
    return _state(root, bundle)

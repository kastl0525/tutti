"""Settings: where Tutti keeps its data and which ports it uses."""
from __future__ import annotations

import logging
import os
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("tutti")


@dataclass(frozen=True)
class Settings:
    home: Path
    data_dir: Path
    db_path: Path
    temp_dir: Path
    backup_dir: Path
    backup_keep: int = 7
    http_port: int = 5000
    discovery_port: int = 5001
    discovery_port_alt: int = 47801  # zweiter Anfrage-Port, falls 5001 belegt ist
    announce_port: int = 5002
    server_name: str = "Tutti"
    web_dist: Path | None = None  # None: gebündelte bzw. Repo-Version von web/dist
    config_problem: str | None = None  # tutti.toml unlesbar: Hinweis im Fenster, Server läuft trotzdem

    @property
    def pages_dir(self) -> Path:
        return self.data_dir / "pages"

    @property
    def auth_file(self) -> Path:
        return self.data_dir / "auth.json"


def write_text_safely(path: Path, text: str) -> None:
    """Datei ganz oder gar nicht ersetzen, auch wenn dabei der Strom ausfällt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _default_home() -> Path:
    env = os.environ.get("TUTTI_HOME")
    if env:
        return Path(env)
    if getattr(sys, "frozen", False):  # PyInstaller exe: keep data next to the exe
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def load_settings(home: Path | None = None) -> Settings:
    home = Path(home) if home is not None else _default_home()
    extra: dict = {}
    toml = home / "tutti.toml"
    if toml.exists():
        raw: dict = {}
        try:
            # utf-8-sig: Windows-Editoren setzen gern eine Markierung an den Anfang
            raw = tomllib.loads(toml.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:  # auch falsche Kodierung und TOML-Fehler
            log.warning("tutti.toml nicht lesbar: %s", e)
            extra["config_problem"] = (
                'tutti.toml ist nicht lesbar, der Servername gilt nicht. Richtig: server_name = "Name"'
            )
        if isinstance(raw.get("server_name"), str):
            extra["server_name"] = raw["server_name"]
    data = home / "data"
    return Settings(
        home=home,
        data_dir=data,
        db_path=data / "tutti.db",
        temp_dir=home / "temp",
        backup_dir=home / "backups",
        **extra,
    )


def ensure_dirs(s: Settings) -> None:
    for d in (s.data_dir, s.pages_dir, s.temp_dir, s.backup_dir):
        d.mkdir(parents=True, exist_ok=True)

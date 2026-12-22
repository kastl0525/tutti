"""Autostart unter Windows: Eintrag im Autostart-Ordner des Benutzers (ohne Administratorrechte).

Startet Tutti nach der Anmeldung als Symbol neben der Uhr. Nur für die gebaute exe;
beim Start aus Python gibt es keinen Autostart.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ENTRY = "Tutti-Server.cmd"


class Autostart:
    def __init__(self, startup_dir: Path | None, exe: Path | None):
        self.startup_dir = startup_dir
        self.exe = exe

    @property
    def supported(self) -> bool:
        return self.startup_dir is not None and self.exe is not None

    @property
    def _entry(self) -> Path | None:
        return self.startup_dir / ENTRY if self.startup_dir else None

    @property
    def enabled(self) -> bool:
        entry = self._entry
        if not self.supported or entry is None or not entry.is_file():
            return False
        try:
            text = entry.read_text(encoding="utf-8")
            # bis 2.8.1 stand ein % im Pfad einfach da; refresh() erneuert solche Einträge
            return any(f'"{p}"' in text for p in (self._quoted(self.exe), str(self.exe)))
        except (OSError, ValueError):
            return False

    @staticmethod
    def _quoted(path: Path) -> str:
        return str(path).replace("%", "%%")  # sonst Variable in der Batch-Datei

    def _content(self) -> bytes:
        folder, exe = self._quoted(self.exe.parent), self._quoted(self.exe)
        # chcp 65001: cmd.exe liest die Datei als UTF-8 (Umlaute im Pfad);
        # --tray: nur Symbol neben der Uhr; /d: Arbeitsordner = Ordner der exe (dort liegen die Daten)
        lines = ("@echo off", "chcp 65001 >nul", f'start "Tutti" /d "{folder}" "{exe}" --tray', "")
        return "\r\n".join(lines).encode("utf-8")

    def refresh(self) -> None:
        """Eintrag einer älteren Version erneuern; ausgeschaltet bleibt ausgeschaltet."""
        if self.enabled and self._entry.read_bytes() != self._content():
            self.enable()

    def enable(self) -> None:
        if not self.supported:
            raise RuntimeError("Autostart gibt es nur für tutti-server.exe unter Windows")
        self.startup_dir.mkdir(parents=True, exist_ok=True)
        tmp = self._entry.with_suffix(".tmp")
        tmp.write_bytes(self._content())
        tmp.replace(self._entry)

    def disable(self) -> None:
        if self._entry is not None:
            self._entry.unlink(missing_ok=True)

    def state(self) -> dict:
        return {"supported": self.supported, "enabled": self.enabled}


def default_autostart() -> Autostart:
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return Autostart(None, None)
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return Autostart(None, None)
    startup = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    return Autostart(startup, Path(sys.executable).resolve())

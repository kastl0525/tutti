"""Locate files that ship with Tutti (works from the repo and from the PyInstaller exe)."""
from __future__ import annotations

import sys
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_DIR = PACKAGE_DIR.parent.parent


def resource(name: str, repo_fallback: str | None = None) -> Path:
    """Bundled copy (exe or installed package) first, then the repo path."""
    candidates = []
    if hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / name)
    candidates.append(PACKAGE_DIR / name)
    if repo_fallback:
        candidates.append(REPO_DIR / repo_fallback)
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError(f"resource not found: {name}")

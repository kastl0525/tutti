from __future__ import annotations

from functools import cache

from .resources import resource


@cache
def get_version() -> str:
    return resource("VERSION", "VERSION").read_text(encoding="utf-8").strip()

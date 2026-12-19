"""The shared instrument catalog (shared/instruments.json)."""
from __future__ import annotations

import json

from .resources import resource

_CATALOG_FILE = resource("instruments.json", "shared/instruments.json")
CATALOG: dict = json.loads(_CATALOG_FILE.read_text(encoding="utf-8"))


def instrument_ids() -> list[str]:
    return [i["id"] for i in CATALOG["instruments"]]


INSTRUMENT_SET = frozenset(instrument_ids())

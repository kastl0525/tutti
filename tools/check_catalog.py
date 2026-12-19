"""Validates shared/instruments.json (run in CI)."""
import json
import re
import sys
from pathlib import Path

data = json.loads((Path(__file__).resolve().parent.parent / "shared" / "instruments.json").read_text("utf-8"))
groups = {g["id"] for g in data["groups"]}
ids = [i["id"] for i in data["instruments"]]
errors = []
if len(ids) != 30: errors.append(f"expected 30 instruments, got {len(ids)}")
if len(set(ids)) != len(ids): errors.append("duplicate ids")
for i in data["instruments"]:
    if i["id"] != f'{i["register"]}_{i["stimme"]}': errors.append(f'id mismatch {i["id"]}')
    if i["group"] not in groups: errors.append(f'unknown group {i["group"]}')
    if not re.fullmatch(r"#[0-9a-f]{6}", i["color"]): errors.append(f'bad color {i["color"]}')
if errors:
    print("\n".join(errors)); sys.exit(1)
print(f"catalog ok: {len(ids)} instruments")

"""Erzeugt die Lizenzübersicht fremder Bestandteile aus licenses/components.json.

  python tools/gen_licenses.py                    Dateien neu schreiben
  python tools/gen_licenses.py --check            nur prüfen, ob sie aktuell sind (CI)
  python tools/gen_licenses.py --exe <datei>      prüft: jeder Bestandteil der exe ist aufgeführt (braucht PyInstaller)
  python tools/gen_licenses.py --apk <datei>      dasselbe für die Tablet-App
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENTS = json.loads((ROOT / "licenses" / "components.json").read_text("utf-8"))["components"]
# Die exe bringt PocketBook- und Tablet-App mit, ihre Übersicht enthält deshalb alles.
PARTS = {
    "server": (ROOT / "THIRD_PARTY_LICENSES.txt", {"server", "pocketbook", "android"}),
    "pocketbook": (ROOT / "app" / "THIRD_PARTY_LICENSES.txt", {"pocketbook"}),
    "android": (ROOT / "android" / "app" / "src" / "main" / "assets" / "licenses.txt", {"android"}),
}
RULE = "=" * 72


def _text(path: str) -> str:
    raw = (ROOT / path).read_text("utf-8")
    return "\n".join(line.rstrip() for line in raw.splitlines()).strip("\n")


def render(part: str) -> str:
    used = [c for c in COMPONENTS if PARTS[part][1] & set(c["parts"])]
    out = [
        "Tutti – Lizenzen",
        "",
        "Tutti steht unter der MIT-Lizenz. Quelltext: https://github.com/kastl0525/tutti",
        "Darin stecken fremde Bestandteile unter eigenen Lizenzen:",
        "",
        *(f"- {c['name']}: {c['license']}" for c in used),
        "",
        RULE,
        "Tutti (MIT)",
        RULE,
        "",
        _text("LICENSE"),
    ]
    for c in used:
        out += ["", RULE, f"{c['name']} ({c['license']})", c["url"], RULE, ""]
        if c.get("note"):
            out += [c["note"], ""]
        out.append(_text(c["text"]))
    return "\n".join(out) + "\n"


def outputs() -> dict[Path, str]:
    return {path: render(part) for part, (path, _) in PARTS.items()}


def missing(names, kind: str) -> list[str]:
    """Namen, die zu keinem Bestandteil gehören. kind: modules, binaries, npm oder apk (Präfixe)."""
    known = [k for c in COMPONENTS for k in c.get(kind, [])]

    def covered(name: str) -> bool:
        if kind == "apk":
            return any(name.startswith(k) for k in known)
        if kind == "binaries":
            return any(fnmatch.fnmatchcase(name.lower(), k) for k in known)
        return name in known

    return sorted(n for n in names if not covered(n))


def check_exe(path: str) -> list[str]:
    from PyInstaller.archive.readers import CArchiveReader

    exe = CArchiveReader(path)
    files = [n.replace("\\", "/") for n in exe.toc]
    if "THIRD_PARTY_LICENSES.txt" not in files:
        return ["THIRD_PARTY_LICENSES.txt fehlt in der exe"]
    modules = {m.split(".")[0] for n in exe.toc if n.lower().endswith(".pyz") for m in exe.open_embedded_archive(n).toc}
    modules -= set(sys.stdlib_module_names) | {"tutti_server"}
    # DLLs in Paketordnern gehören zum jeweiligen Paket (PIL, pypdfium2_raw …)
    dlls = {n for n in files if n.lower().endswith(".dll") and "/" not in n}
    return missing(modules, "modules") + missing(dlls, "binaries")


def check_apk(path: str) -> list[str]:
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
    if "assets/licenses.txt" not in names:
        return ["assets/licenses.txt fehlt in der APK"]
    libs = {Path(n).stem for n in names if n.startswith("META-INF/") and n.endswith(".version")}
    return missing(libs, "apk")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--exe")
    ap.add_argument("--apk")
    args = ap.parse_args()
    if args.exe or args.apk:
        gaps = check_exe(args.exe) if args.exe else check_apk(args.apk)
        for g in gaps:
            print(f"Ohne Lizenz in licenses/components.json: {g}")
        if not gaps:
            print("Lizenzen vollständig")
        return 1 if gaps else 0
    stale = [p for p, text in outputs().items() if not p.is_file() or p.read_text("utf-8") != text]
    if args.check:
        for p in stale:
            print(f"veraltet: {p.relative_to(ROOT)} – python tools/gen_licenses.py ausführen")
        return 1 if stale else 0
    for p in stale:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(outputs()[p], encoding="utf-8", newline="\n")
        print(p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

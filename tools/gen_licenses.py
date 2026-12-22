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
import struct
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
    """Namen, die zu keinem Bestandteil gehören. kind: modules, binaries, npm, vendor oder apk (Präfixe)."""
    known = [k for c in COMPONENTS for k in c.get(kind, [])]

    def covered(name: str) -> bool:
        if kind == "apk":
            return any(name.startswith(k) for k in known)
        if kind == "binaries":
            return any(fnmatch.fnmatchcase(name.lower(), k) for k in known)
        return name in known

    return sorted(n for n in names if not covered(n))


def exe_parts(files, modules) -> tuple[set[str], set[str]]:
    """Fremde Python-Pakete und DLLs aus den Dateien und PYZ-Modulen einer exe."""
    found = {m.split(".")[0] for m in modules}
    dlls = set()
    for f in files:
        folder, _, name = f.rpartition("/")
        if not f.lower().endswith((".dll", ".pyd")):
            continue
        if folder:
            found.add(folder.split("/")[0])  # gehört zum Paket, z. B. PIL/_imaging.pyd
        elif f.lower().endswith(".pyd"):
            found.add(name.split(".")[0])
        else:
            dlls.add(name)
    return found - set(sys.stdlib_module_names) - {"tutti_server"}, dlls


def check_exe(path: str) -> list[str]:
    from PyInstaller.archive.readers import CArchiveReader

    exe = CArchiveReader(path)
    files = [n.replace("\\", "/") for n in exe.toc]
    if "THIRD_PARTY_LICENSES.txt" not in files:
        return ["THIRD_PARTY_LICENSES.txt fehlt in der exe"]
    modules = [m for n in exe.toc if n.lower().endswith(".pyz") for m in exe.open_embedded_archive(n).toc]
    packages, dlls = exe_parts(files, modules)
    return missing(packages, "modules") + missing(dlls, "binaries")


def dex_classes(dex: bytes) -> list[str]:
    """Namen aller in einer dex-Datei enthaltenen Klassen, z. B. androidx/core/app/ActivityCompat."""
    strings, _, types = struct.unpack_from("<3I", dex, 0x3C)
    count, defs = struct.unpack_from("<2I", dex, 0x60)
    names = []
    for i in range(count):
        (type_idx,) = struct.unpack_from("<I", dex, defs + 32 * i)
        (string_idx,) = struct.unpack_from("<I", dex, types + 4 * type_idx)
        (pos,) = struct.unpack_from("<I", dex, strings + 4 * string_idx)
        while dex[pos] & 0x80:  # Länge (uleb128) überspringen
            pos += 1
        names.append(dex[pos + 1 : dex.index(0, pos + 1)].decode("utf-8", "replace")[1:-1])
    return names


def check_apk(path: str) -> list[str]:
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        classes = [c for n in names if n.endswith(".dex") for c in dex_classes(z.read(n))]
    if "assets/licenses.txt" not in names:
        return ["assets/licenses.txt fehlt in der APK"]
    if not classes:
        return ["keine Klassen in der APK gefunden"]
    unknown = missing({c for c in classes if not c.startswith("io/github/kastl0525/tutti/")}, "apk")
    return sorted({"/".join(c.split("/")[:3]) for c in unknown})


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

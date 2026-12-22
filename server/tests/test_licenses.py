"""Lizenzübersicht: vollständig, aktuell und in jedem Download enthalten (tools/gen_licenses.py)."""
import importlib.util
import json
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gen_licenses", ROOT / "tools" / "gen_licenses.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def test_generated_files_are_up_to_date():
    for path, text in gen.outputs().items():
        assert path.read_text("utf-8") == text, f"{path.name}: python tools/gen_licenses.py ausführen"


def test_each_download_lists_only_its_parts():
    server, pocketbook, android = (gen.render(p) for p in ("server", "pocketbook", "android"))
    assert "cJSON" in pocketbook and "Flask" not in pocketbook
    assert "Jetpack Compose" in android and "Flask" not in android
    # Die exe bringt beide Apps mit
    for name in ("Flask", "pystray", "cJSON", "Jetpack Compose"):
        assert name in server
    assert all("Florian Kastenauer" in t for t in (server, pocketbook, android))


def test_lgpl_component_names_source_and_replacement():
    text = gen.render("server")
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in text
    assert "https://github.com/moses-palmer/pystray" in text


def test_every_web_dependency_is_covered():
    deps = json.loads((ROOT / "web" / "package.json").read_text("utf-8"))["dependencies"]
    assert gen.missing(set(deps) | {"svelte"}, "npm") == []


def test_unknown_parts_are_reported():
    assert gen.missing({"flask", "neuepaket"}, "modules") == ["neuepaket"]
    assert gen.missing({"libssl-3.dll", "VCRUNTIME140.dll", "fremd.dll"}, "binaries") == ["fremd.dll"]
    assert gen.missing({"androidx/core/A", "okhttp3/Call"}, "apk") == ["okhttp3/Call"]


def test_exe_extension_modules_and_package_dlls_are_seen():
    files = ["_ssl.pyd", "fremd.cp312-win_amd64.pyd", "paket/kern.dll", "PIL/_imaging.pyd", "sqlite3.dll"]
    packages, dlls = gen.exe_parts(files, ["flask.app", "json.decoder", "tutti_server.app"])
    assert packages == {"fremd", "paket", "PIL", "flask"} and dlls == {"sqlite3.dll"}


def _dex(*classes: str) -> bytes:
    """Kleinste dex-Datei mit diesen Klassen (nur, was dex_classes liest)."""
    n = len(classes)
    types, strings, defs = 112, 112 + 4 * n, 112 + 8 * n
    data, offsets = b"", []
    for c in classes:
        offsets.append(defs + 32 * n + len(data))
        name = f"L{c};".encode()
        data += bytes([len(name)]) + name + b"\0"
    head = bytearray(112)
    struct.pack_into("<4I", head, 0x38, n, strings, n, types)
    struct.pack_into("<2I", head, 0x60, n, defs)
    ids = b"".join(struct.pack("<I", i) for i in range(n)) + b"".join(struct.pack("<I", o) for o in offsets)
    return bytes(head) + ids + b"".join(struct.pack("<8I", i, *[0] * 7) for i in range(n)) + data


def test_apk_with_unlisted_library_is_reported(tmp_path):
    apk = tmp_path / "app.apk"
    own = ("io/github/kastl0525/tutti/MainActivity", "androidx/core/A", "kotlin/Unit")
    for extra, expected in (((), []), (("okhttp3/internal/http/Call",), ["okhttp3/internal/http"])):
        with zipfile.ZipFile(apk, "w") as z:
            z.writestr("assets/licenses.txt", "x")
            z.writestr("classes.dex", _dex(*own))
            z.writestr("classes2.dex", _dex("androidx/core/B", *extra))
        assert gen.check_apk(str(apk)) == expected


def test_vendored_c_libraries_are_covered():
    # unity ist nur das Testgerüst und steckt nicht in tutti.app
    vendored = {p.name for p in (ROOT / "app" / "vendor").iterdir() if p.is_dir()} - {"unity"}
    assert gen.missing(vendored, "vendor") == []


def test_server_delivers_licenses_without_login(client):
    r = client.get("/api/licenses")
    assert r.status_code == 200
    assert r.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert "Flask" in r.get_data(as_text=True)

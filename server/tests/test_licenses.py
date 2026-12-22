"""Lizenzübersicht: vollständig, aktuell und in jedem Download enthalten (tools/gen_licenses.py)."""
import importlib.util
import json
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
    assert gen.missing({"androidx.core_core", "com.example_x"}, "apk") == ["com.example_x"]


def test_server_delivers_licenses_without_login(client):
    r = client.get("/api/licenses")
    assert r.status_code == 200
    assert r.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert "Flask" in r.get_data(as_text=True)

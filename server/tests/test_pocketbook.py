import json
from pathlib import Path

import pytest

from tutti_server import pocketbook as pb

ORIGINAL_VIEW = {
    "version": "7",
    "applications": {"_comment": ["Fields ..."]},
    "view": {"groups": [{"title": "@General", "sort": "title", "apps": ["PB_Library", "PB_Settings"]},
                        {"title": "@Games", "apps": ["PB_Chess"]}]},
}
ORIGINAL_BAR = {"applications": [{"id": "PB_Library"}, {"id": "PB_Settings"}, {"id": "SYS_Apps"}],
                "partner": "pocketbook", "version": 1}


def make_device(root: Path, bar: dict | None = ORIGINAL_BAR, profiles=()) -> Path:
    desk = root / "system" / "config" / "desktop"
    desk.mkdir(parents=True)
    (desk / "view.json").write_text(json.dumps(ORIGINAL_VIEW), encoding="utf-8")
    if bar is not None:
        (desk / "apps.json").write_text(json.dumps(bar), encoding="utf-8")
    (root / "applications").mkdir()
    for name in profiles:
        p = root / "system" / "profiles" / name / "config" / "desktop"
        p.mkdir(parents=True)
        (p / "view.json").write_text(json.dumps(ORIGINAL_VIEW), encoding="utf-8")
    return root


BUNDLE = pb.Bundle(app=b"\x7fELF tutti 2", icon=b"BM icon", icon_focused=b"BM icon f")


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


# ---- erkennen ----

def test_is_pocketbook(tmp_path):
    assert pb.is_pocketbook(make_device(tmp_path / "f"))
    (tmp_path / "usb").mkdir()
    assert not pb.is_pocketbook(tmp_path / "usb")


def test_find_reports_state(tmp_path):
    dev = make_device(tmp_path / "f")
    (tmp_path / "other").mkdir()
    found = pb.find([dev, tmp_path / "other", tmp_path / "missing"], BUNDLE)
    assert len(found) == 1
    d = found[0]
    assert d.root == str(dev) and d.app == "missing" and not d.icon and not d.in_bar

    pb.install(dev, BUNDLE)
    d = pb.find([dev], BUNDLE)[0]
    assert d.app == "current" and d.icon and d.in_bar

    d = pb.find([dev], pb.Bundle(app=b"newer", icon=b"i", icon_focused=b"f"))[0]
    assert d.app == "outdated"


# ---- installieren ----

def test_install_copies_app_icons_and_registers_icon(tmp_path):
    dev = make_device(tmp_path / "f")
    pb.install(dev, BUNDLE)
    assert (dev / "applications" / "tutti.app").read_bytes() == BUNDLE.app
    assert (dev / "applications" / "icons" / "tutti.bmp").read_bytes() == BUNDLE.icon
    assert (dev / "applications" / "icons" / "tutti_f.bmp").read_bytes() == BUNDLE.icon_focused
    view = read(dev / "system/config/desktop/view.json")
    entry = view["applications"]["U_Tutti"]
    assert entry["path"] == "/mnt/ext1/applications/tutti.app"
    assert entry["icon"] == {"path": "applications/icons/tutti.bmp"}
    assert entry["focused_icon"] == {"path": "applications/icons/tutti_f.bmp"}
    assert view["applications"]["_comment"] == ["Fields ..."]
    assert view["view"]["groups"][0]["apps"][-1] == "U_Tutti"
    assert view["version"] == "7"


def test_install_puts_tutti_first_in_bottom_bar(tmp_path):
    dev = make_device(tmp_path / "f")
    pb.install(dev, BUNDLE)
    bar = read(dev / "system/config/desktop/apps.json")
    assert [a["id"] for a in bar["applications"]] == ["U_Tutti", "PB_Library", "PB_Settings", "SYS_Apps"]
    assert bar["partner"] == "pocketbook"


def test_bottom_bar_replaces_automatic_entry(tmp_path):
    bar = {"applications": [{"id": "PB_Library"}, {"id": "UR_tutti"}], "partner": "pocketbook", "version": 1}
    dev = make_device(tmp_path / "f", bar=bar)
    pb.install(dev, BUNDLE)
    ids = [a["id"] for a in read(dev / "system/config/desktop/apps.json")["applications"]]
    assert ids == ["PB_Library", "U_Tutti"]  # Platz bleibt, wo der Nutzer ihn hatte


def test_bottom_bar_created_with_defaults_when_missing(tmp_path):
    dev = make_device(tmp_path / "f", bar=None)
    pb.install(dev, BUNDLE)
    ids = [a["id"] for a in read(dev / "system/config/desktop/apps.json")["applications"]]
    assert ids[0] == "U_Tutti" and "PB_Library" in ids and "SYS_Apps" in ids


def test_bottom_bar_optional(tmp_path):
    dev = make_device(tmp_path / "f")
    pb.install(dev, BUNDLE, add_to_bar=False)
    assert read(dev / "system/config/desktop/apps.json") == ORIGINAL_BAR


def test_install_is_idempotent_and_keeps_first_backup(tmp_path):
    dev = make_device(tmp_path / "f")
    pb.install(dev, BUNDLE)
    pb.install(dev, BUNDLE)
    desk = dev / "system/config/desktop"
    view = read(desk / "view.json")
    assert view["view"]["groups"][0]["apps"].count("U_Tutti") == 1
    assert [a["id"] for a in read(desk / "apps.json")["applications"]].count("U_Tutti") == 1
    assert read(desk / "view.json.vor-tutti") == ORIGINAL_VIEW
    assert read(desk / "apps.json.vor-tutti") == ORIGINAL_BAR


def test_install_respects_user_moving_tutti_to_another_group(tmp_path):
    dev = make_device(tmp_path / "f")
    pb.install(dev, BUNDLE)
    desk = dev / "system/config/desktop"
    view = read(desk / "view.json")
    view["view"]["groups"][0]["apps"].remove("U_Tutti")
    view["view"]["groups"][1]["apps"].append("U_Tutti")
    (desk / "view.json").write_text(json.dumps(view), encoding="utf-8")
    pb.install(dev, BUNDLE)
    groups = read(desk / "view.json")["view"]["groups"]
    assert "U_Tutti" not in groups[0]["apps"] and "U_Tutti" in groups[1]["apps"]


def test_install_patches_profiles_too(tmp_path):
    dev = make_device(tmp_path / "f", profiles=("anna",))
    pb.install(dev, BUNDLE)
    view = read(dev / "system/profiles/anna/config/desktop/view.json")
    assert "U_Tutti" in view["applications"]


def test_install_leaves_broken_view_json_alone(tmp_path):
    dev = make_device(tmp_path / "f")
    desk = dev / "system/config/desktop"
    (desk / "view.json").write_text("{kaputt", encoding="utf-8")
    with pytest.raises(pb.InstallError):
        pb.install(dev, BUNDLE)
    assert (desk / "view.json").read_text(encoding="utf-8") == "{kaputt"


def test_install_refuses_non_pocketbook(tmp_path):
    (tmp_path / "usb").mkdir()
    with pytest.raises(pb.InstallError):
        pb.install(tmp_path / "usb", BUNDLE)


def test_no_temp_files_left(tmp_path):
    dev = make_device(tmp_path / "f")
    pb.install(dev, BUNDLE)
    assert not [p for p in dev.rglob("*.tmp")]


# ---- API ----

@pytest.fixture
def fake_device(tmp_path, monkeypatch):
    dev = make_device(tmp_path / "pb")
    monkeypatch.setattr(pb, "candidate_roots", lambda: [dev, tmp_path / "nothing"])
    monkeypatch.setattr(pb, "load_bundle", lambda: BUNDLE)
    return dev


def test_api_lists_devices(admin, fake_device):
    r = admin.get("/api/pocketbook")
    assert r.status_code == 200
    body = r.get_json()
    assert body["bundled"] is True
    assert body["devices"] == [{"root": str(fake_device), "label": str(fake_device), "app": "missing",
                                "icon": False, "in_bar": False}]


def test_api_install(admin, fake_device):
    r = admin.post("/api/pocketbook/install", json={"root": str(fake_device), "add_to_bar": True})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["device"]["app"] == "current"
    assert (fake_device / "applications" / "tutti.app").exists()


def test_api_install_only_on_detected_devices(admin, fake_device, tmp_path):
    other = make_device(tmp_path / "elsewhere")
    r = admin.post("/api/pocketbook/install", json={"root": str(other)})
    assert r.status_code == 404
    assert r.get_json()["error"]["code"] == "not_found"
    assert not (other / "applications" / "tutti.app").exists()


def test_api_without_bundled_app(admin, fake_device, monkeypatch):
    monkeypatch.setattr(pb, "load_bundle", lambda: None)
    assert admin.get("/api/pocketbook").get_json()["bundled"] is False
    r = admin.post("/api/pocketbook/install", json={"root": str(fake_device)})
    assert r.status_code == 409
    assert r.get_json()["error"]["code"] == "app_not_bundled"


def test_api_requires_login(client, fake_device):
    assert client.get("/api/pocketbook").status_code in (401, 503)

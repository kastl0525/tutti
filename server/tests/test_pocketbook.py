import json
import struct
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
    assert body["band_logo"] is False
    assert body["devices"] == [{"root": str(fake_device), "label": str(fake_device), "app": "missing",
                                "icon": False, "in_bar": False, "logo": False}]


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


# ---- Kapellen-Logo (Ausschaltbild) ----

import io  # noqa: E402
import zlib  # noqa: E402

from PIL import Image, ImageChops  # noqa: E402


def cfg_bytes(lines: list[str]) -> bytes:
    body = "".join(line + "\n" for line in lines).encode("utf-8")
    return body + b"\n#" + format(zlib.crc32(body) & 0xFFFFFFFF, "08x").encode() + b"\n"


GLOBAL = ["antialiasing=1", "language=de", "offlogo=@default_off_logo", "theme=Line"]


def with_global(dev: Path, lines=GLOBAL) -> Path:
    cfg = dev / "system" / "config"
    (cfg / "global.cfg").write_bytes(cfg_bytes(lines))
    (cfg / "global.cfg.back").write_bytes(cfg_bytes(lines))
    return dev


def png(w=800, h=400, color=(200, 30, 30), transparent=True) -> bytes:
    """Logo: farbiges Rechteck mittig auf transparentem Grund."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0) if transparent else (255, 255, 255, 255))
    Image.Image.paste(img, (*color, 255), (w // 4, h // 4, 3 * w // 4, 3 * h // 4))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


TRANSPARENT = (128, 128, 64)  # #808040: PocketBook zeigt diese Farbe durchsichtig


def test_offlogo_uses_pocketbook_transparency_colour_and_greys_only():
    bmp = pb.offlogo_bmp(png())
    im = Image.open(io.BytesIO(bmp))
    assert im.format == "BMP" and im.size == (1680, 1264) and im.mode == "RGB"
    assert im.getpixel((0, 0)) == TRANSPARENT
    assert im.getpixel((840, 632)) != TRANSPARENT  # Logo in der Mitte
    colours = {c for _, c in im.getcolors(maxcolors=1 << 16)}
    assert all(c == TRANSPARENT or c[0] == c[1] == c[2] for c in colours)  # nur Grau + Transparenzfarbe


def test_offlogo_keeps_logo_inside_a_margin():
    im = Image.open(io.BytesIO(pb.offlogo_bmp(png(800, 400))))
    # Logo-Fläche (nicht transparent) endet vor dem Rand
    xs = [x for x in range(1680) if im.getpixel((x, 632)) != TRANSPARENT]
    assert xs and min(xs) > 100 and max(xs) < 1580


def test_band_logo_needs_transparency():
    with pytest.raises(ValueError, match="transparent"):
        pb.normalize_logo(png(transparent=False))


def test_existing_pocketbook_logo_with_transparency_colour_is_accepted():
    img = Image.new("RGB", (1680, 1264), TRANSPARENT)
    img.paste((56, 56, 56), (600, 300, 1000, 900))
    buf = io.BytesIO()
    img.save(buf, "BMP")
    out = Image.open(io.BytesIO(pb.offlogo_bmp(buf.getvalue())))
    assert out.getpixel((0, 0)) == TRANSPARENT and out.getpixel((800, 600)) == (56, 56, 56)


def test_band_logo_rejects_non_images():
    with pytest.raises(ValueError):
        pb.normalize_logo(b"kein bild")


def test_stored_logo_is_grey_with_alpha():
    im = Image.open(io.BytesIO(pb.normalize_logo(png())))
    assert im.mode == "LA"


def test_install_sets_band_logo_with_backup(tmp_path):
    dev = with_global(make_device(tmp_path / "f"))
    bundle = pb.Bundle(app=BUNDLE.app, icon=BUNDLE.icon, icon_focused=BUNDLE.icon_focused)
    pb.install(dev, bundle, logo=png())
    cfg = dev / "system" / "config"
    lines = pb.parse_global((cfg / "global.cfg").read_bytes())
    assert "offlogo=tutti_kapelle" in lines and "theme=Line" in lines
    assert (cfg / "global.cfg.back").read_bytes() == (cfg / "global.cfg").read_bytes()
    assert (cfg / "global.cfg.vor-tutti").read_bytes() == cfg_bytes(GLOBAL)
    im = Image.open(dev / "system" / "logo" / "offlogo" / "tutti_kapelle.bmp")
    assert im.size == (1680, 1264)
    assert pb.find([dev], bundle)[0].logo is True


def test_install_without_logo_leaves_global_cfg_alone(tmp_path):
    dev = with_global(make_device(tmp_path / "f"))
    pb.install(dev, BUNDLE)
    assert (dev / "system/config/global.cfg").read_bytes() == cfg_bytes(GLOBAL)
    assert pb.find([dev], BUNDLE)[0].logo is False


def test_install_with_broken_global_cfg_changes_nothing(tmp_path):
    dev = make_device(tmp_path / "f")
    (dev / "system/config/global.cfg").write_bytes(b"language=de\n\n#00000000\n")
    with pytest.raises(pb.InstallError):
        pb.install(dev, BUNDLE, logo=png())
    assert not (dev / "applications" / "tutti.app").exists()


def test_api_band_logo_upload_preview_install_delete(admin, fake_device):
    with_global(fake_device)
    assert admin.get("/api/pocketbook").get_json()["band_logo"] is False
    r = admin.put("/api/pocketbook/logo", data={"file": (io.BytesIO(png()), "kapelle.png")},
                  content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    assert admin.get("/api/pocketbook").get_json()["band_logo"] is True
    prev = admin.get("/api/pocketbook/logo")
    assert prev.status_code == 200 and prev.mimetype == "image/png"
    r = admin.post("/api/pocketbook/install", json={"root": str(fake_device), "set_logo": True})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["device"]["logo"] is True
    assert admin.delete("/api/pocketbook/logo").status_code == 204
    assert admin.get("/api/pocketbook/logo").status_code == 404


def test_api_band_logo_rejects_garbage(admin, fake_device):
    r = admin.put("/api/pocketbook/logo", data={"file": (io.BytesIO(b"nope"), "x.png")},
                  content_type="multipart/form-data")
    assert r.status_code == 400


# ---- Standby-Bild (Schlafmodus) ----

def sleep_dir(dev: Path, theme="Line") -> Path:
    return dev / "system" / "resources" / theme


def test_install_writes_standby_overlays_bottom_right(tmp_path):
    dev = with_global(make_device(tmp_path / "f"))
    pb.install(dev, BUNDLE, logo=png())
    portrait = Image.open(sleep_dir(dev) / "taskmgr_lock_background.bmp")
    landscape = Image.open(sleep_dir(dev) / "taskmgr_lock_background_landscape.bmp")
    assert portrait.size == (1264, 1680) and landscape.size == (1680, 1264)
    for im, (mr, mb) in ((portrait, (86, 88)), (landscape, (113, 118))):
        im = im.convert("RGB")
        key = Image.new("RGB", im.size, TRANSPARENT)
        bbox = ImageChops.difference(im, key).convert("L").point(lambda v: 255 if v else 0).getbbox()
        assert bbox is not None
        assert im.width - bbox[2] == mr and im.height - bbox[3] == mb  # unten rechts wie bei der Firmware
        assert im.getpixel((im.width // 4, im.height // 4)) == TRANSPARENT  # Rest bleibt durchsichtig
    assert pb.find([dev], BUNDLE)[0].logo is True


def test_standby_overlays_are_backed_up_once(tmp_path):
    dev = with_global(make_device(tmp_path / "f"))
    d = sleep_dir(dev)
    d.mkdir(parents=True)
    (d / "taskmgr_lock_background.bmp").write_bytes(b"alt hoch")
    (d / "taskmgr_lock_background_landscape.bmp").write_bytes(b"alt quer")
    pb.install(dev, BUNDLE, logo=png())
    pb.install(dev, BUNDLE, logo=png())
    assert (d / "taskmgr_lock_background.bmp.vor-tutti").read_bytes() == b"alt hoch"
    assert (d / "taskmgr_lock_background_landscape.bmp.vor-tutti").read_bytes() == b"alt quer"


def test_standby_follows_the_theme_in_global_cfg(tmp_path):
    lines = [x if not x.startswith("theme=") else "theme=Classic" for x in GLOBAL]
    dev = with_global(make_device(tmp_path / "f"), lines)
    pb.install(dev, BUNDLE, logo=png())
    assert (sleep_dir(dev, "Classic") / "taskmgr_lock_background.bmp").is_file()


def test_unsafe_theme_name_falls_back_to_line(tmp_path):
    lines = [x if not x.startswith("theme=") else "theme=../../x" for x in GLOBAL]
    dev = with_global(make_device(tmp_path / "f"), lines)
    pb.install(dev, BUNDLE, logo=png())
    assert (sleep_dir(dev) / "taskmgr_lock_background.bmp").is_file()
    assert not (tmp_path / "x").exists()


def test_damaged_logo_is_reported_as_unreadable(monkeypatch):
    """Je nach Schaden wirft Pillow auch SyntaxError, struct.error und andere."""
    for error in (SyntaxError("broken PNG file"), struct.error("x"), TypeError("x")):
        def broken(*_a, error=error, **_k):
            raise error

        monkeypatch.setattr(pb.Image, "open", broken)
        with pytest.raises(ValueError, match="Kein lesbares Bild"):
            pb.normalize_logo(b"x")

# PyInstaller-Spezifikation: pyinstaller tutti-server.spec (im Ordner server/, nach `npm run build` in web/)
import os
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent  # noqa: F821 - von PyInstaller gesetzt
PKG = ROOT / "server" / "tutti_server"
WEB_DIST = ROOT / "web" / "dist"
if not (WEB_DIST / "index.html").is_file():
    raise SystemExit("web/dist fehlt – zuerst im Ordner web/ 'npm ci && npm run build' ausführen")

datas = [
    (str(PKG / "schema.sql"), "."),
    (str(ROOT / "shared" / "instruments.json"), "."),
    (str(ROOT / "VERSION"), "."),
    (str(ROOT / "THIRD_PARTY_LICENSES.txt"), "."),
    (str(PKG / "assets"), "tutti_server/assets"),
    (str(WEB_DIST), "web_dist"),
    (str(ROOT / "docs" / "brand" / "pocketbook" / "tutti.bmp"), "pocketbook"),
    (str(ROOT / "docs" / "brand" / "pocketbook" / "tutti_f.bmp"), "pocketbook"),
]
# PocketBook-App für „Auf PocketBook installieren“ (im Release vorher gebaut; lokal optional)
APP_BIN = ROOT / "app" / "build" / "tutti.app"
if APP_BIN.is_file():
    datas.append((str(APP_BIN), "pocketbook"))
elif os.environ.get("TUTTI_REQUIRE_APP") == "1":
    raise SystemExit("app/build/tutti.app fehlt – zuerst die PocketBook-App bauen")

# Tablet-App: der Server bietet sie den Tablets als Update an (im Release vorher gebaut; lokal optional)
APKS = sorted((ROOT / "android-dist").glob("*.apk"))
if APKS:
    datas.append((str(APKS[-1]), "android"))
elif os.environ.get("TUTTI_REQUIRE_APK") == "1":
    raise SystemExit("android-dist/*.apk fehlt – zuerst die Tablet-App bauen")

# Produktname/-version in der exe (Explorer › Eigenschaften › Details; für Code-Signing nötig)
import sys  # noqa: E402

sys.path.insert(0, str(ROOT / "server"))
from tutti_server.winversion import version_info_text  # noqa: E402

VERSION_FILE = Path(SPECPATH) / "build" / "version_info.txt"  # noqa: F821
VERSION_FILE.parent.mkdir(parents=True, exist_ok=True)
VERSION_FILE.write_text(version_info_text((ROOT / "VERSION").read_text(encoding="utf-8").strip()), encoding="utf-8")

a = Analysis(  # noqa: F821
    [str(ROOT / "server" / "pyinstaller_entry.py")],
    pathex=[str(ROOT / "server")],
    datas=datas,
    hiddenimports=["cheroot.wsgi", "pypdfium2_raw", "psutil", "pystray._win32"],
    excludes=["pytest"],
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="tutti-server",
    console=False,  # Fenster statt Konsole (tutti_server/window.py); Befehle schreiben in die aufrufende Konsole
    icon=str(ROOT / "docs" / "brand" / "tutti-icon.ico"),
    version=str(VERSION_FILE),
    upx=False,
)

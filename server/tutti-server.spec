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

a = Analysis(  # noqa: F821
    [str(ROOT / "server" / "pyinstaller_entry.py")],
    pathex=[str(ROOT / "server")],
    datas=datas,
    hiddenimports=["cheroot.wsgi", "pypdfium2_raw", "psutil"],
    excludes=["tkinter", "pytest"],
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="tutti-server",
    console=True,
    icon=str(ROOT / "docs" / "brand" / "tutti-icon.ico"),
    upx=False,
)

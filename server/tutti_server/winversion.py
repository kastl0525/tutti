"""Versionsangaben (VERSIONINFO) für die Windows-exe.

PyInstaller liest eine Textdatei mit einem ``VSVersionInfo(...)``-Ausdruck. Code-Signing über
die SignPath Foundation verlangt, dass Produktname und -version in der signierten Datei stehen.
Wird nur beim Bauen der exe gebraucht (tutti-server.spec), nicht zur Laufzeit.
"""

from __future__ import annotations

import re

PRODUCT = "Tutti"
DESCRIPTION = "Tutti Notenserver für Blaskapellen"
ORIGINAL = "tutti-server.exe"


def file_version(version: str) -> tuple[int, int, int, int]:
    """'2.3.0-rc1' -> (2, 3, 0, 0): nur die Zahlen vor einem Vorabversions-Zusatz."""
    nums = [int(n) for n in re.findall(r"\d+", version.split("-", 1)[0])][:4]
    return tuple(nums + [0] * (4 - len(nums)))  # type: ignore[return-value]


def version_info_text(version: str) -> str:
    v = file_version(version)
    strings = {
        "CompanyName": "Tutti-Projekt (github.com/kastl0525/tutti)",
        "FileDescription": DESCRIPTION,
        "FileVersion": version,
        "InternalName": "tutti-server",
        "LegalCopyright": "MIT-Lizenz",
        "OriginalFilename": ORIGINAL,
        "ProductName": PRODUCT,
        "ProductVersion": version,
    }
    items = ",\n            ".join(f"StringStruct({k!r}, {val!r})" for k, val in strings.items())
    return f"""VSVersionInfo(
    ffi=FixedFileInfo(filevers={v}, prodvers={v}, mask=0x3F, flags=0x0, OS=0x40004,
                      fileType=0x1, subtype=0x0, date=(0, 0)),
    kids=[
        StringFileInfo([StringTable('040704B0', [
            {items}
        ])]),
        VarFileInfo([VarStruct('Translation', [0x0407, 1200])]),
    ],
)
"""

"""Versionsangaben der Windows-exe (Produktname/-version, von SignPath verlangt)."""

from tutti_server.winversion import file_version, version_info_text


def test_file_version_from_semver():
    assert file_version("2.3.0") == (2, 3, 0, 0)
    assert file_version("2.0.0-rc5") == (2, 0, 0, 0)
    assert file_version("10.2") == (10, 2, 0, 0)


def test_version_info_names_product_and_version():
    text = version_info_text("2.3.0")
    assert "filevers=(2, 3, 0, 0)" in text and "prodvers=(2, 3, 0, 0)" in text
    assert "StringStruct('ProductName', 'Tutti')" in text
    assert "StringStruct('ProductVersion', '2.3.0')" in text
    assert "StringStruct('FileVersion', '2.3.0')" in text
    assert "StringStruct('OriginalFilename', 'tutti-server.exe')" in text
    compile(text, "version.txt", "eval")  # PyInstaller liest die Datei per eval()

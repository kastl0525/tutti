"""Einstiegspunkt für PyInstaller (relative Imports in __main__ brauchen ein Paket)."""

import sys

from tutti_server.__main__ import main

if __name__ == "__main__":
    sys.exit(main())

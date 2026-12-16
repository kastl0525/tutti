"""Command line: `python -m tutti_server [serve|set-password|selftest]`."""
from __future__ import annotations

import argparse
import logging
import sys

from .config import ensure_dirs, load_settings
from .version import get_version

log = logging.getLogger("tutti")


def cmd_selftest(settings) -> int:
    from .app import create_app

    create_app(settings)
    ensure_dirs(settings)
    print(f"Tutti {get_version()} ok – Daten in {settings.data_dir}")
    return 0


def cmd_serve(settings) -> int:
    from cheroot import wsgi

    from .app import create_app

    app = create_app(settings)
    print(f"Tutti-Server {get_version()} – http://0.0.0.0:{settings.http_port}")
    server = wsgi.Server(("0.0.0.0", settings.http_port), app, numthreads=8)
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tutti-server", description="Tutti Notenserver")
    parser.add_argument("command", nargs="?", default="serve", choices=["serve", "selftest"])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()
    return {"serve": cmd_serve, "selftest": cmd_selftest}[args.command](settings)


if __name__ == "__main__":
    sys.exit(main())

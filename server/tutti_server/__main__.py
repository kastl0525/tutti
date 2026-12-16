"""Command line: `python -m tutti_server [serve|set-password|selftest]`."""
from __future__ import annotations

import argparse
import logging
import sys
from getpass import getpass

from .config import ensure_dirs, load_settings
from .version import get_version

log = logging.getLogger("tutti")


def cmd_selftest(settings) -> int:
    from .app import create_app

    create_app(settings)
    ensure_dirs(settings)
    print(f"Tutti {get_version()} ok – Daten in {settings.data_dir}")
    return 0


def cmd_set_password(settings) -> int:
    from .auth import set_password

    username = input("Benutzername [kapellmeister]: ").strip() or "kapellmeister"
    pw = getpass("Neues Passwort (mind. 8 Zeichen): ")
    if pw != getpass("Passwort wiederholen: "):
        print("Passwörter stimmen nicht überein.", file=sys.stderr)
        return 1
    ensure_dirs(settings)
    try:
        set_password(settings, username, pw)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    print(f"Passwort für '{username}' gesetzt. Bestehende Anmeldungen sind abgemeldet.")
    return 0


def cmd_serve(settings) -> int:
    from cheroot import wsgi

    from .app import create_app
    from .backup import BackupScheduler
    from .discovery import Announcer, QueryResponder

    app = create_app(settings)
    workers = [BackupScheduler(settings), Announcer(settings)]
    try:
        workers.append(QueryResponder(settings))
    except OSError as e:
        log.warning("UDP-Port %s belegt, Server-Erkennung per Anfrage aus: %s", settings.discovery_port, e)
    for w in workers:
        w.start()
    print(f"Tutti-Server {get_version()} – http://0.0.0.0:{settings.http_port}")
    server = wsgi.Server(("0.0.0.0", settings.http_port), app, numthreads=8)
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()
    finally:
        for w in workers:
            w.stop()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tutti-server", description="Tutti Notenserver")
    parser.add_argument("command", nargs="?", default="serve", choices=["serve", "set-password", "selftest"])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()
    commands = {"serve": cmd_serve, "set-password": cmd_set_password, "selftest": cmd_selftest}
    return commands[args.command](settings)


if __name__ == "__main__":
    sys.exit(main())

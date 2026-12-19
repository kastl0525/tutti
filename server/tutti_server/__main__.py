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
    import pypdfium2  # noqa: F401 - prüft, dass die PDF-Bibliothek gebündelt ist

    from .api.web import dist_dir
    from .app import create_app
    from .catalog import instrument_ids

    app = create_app(settings)
    ensure_dirs(settings)
    with app.app_context():
        web_ok = (dist_dir() / "index.html").is_file()
    if len(instrument_ids()) != 30 or not web_ok:
        print(f"Selbsttest fehlgeschlagen: Katalog={len(instrument_ids())}, Web-Oberfläche={web_ok}")
        return 1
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


def ensure_password(settings) -> bool:
    """Beim ersten Start (Doppelklick) das Passwort direkt im Konsolenfenster abfragen."""
    if settings.auth_file.exists():
        return True
    if not sys.stdin or not sys.stdin.isatty():
        return False
    print("Willkommen bei Tutti! Zuerst ein Passwort für die Web-Oberfläche festlegen.")
    while cmd_set_password(settings) != 0:
        print("Bitte nochmal.")
    print()
    return True


def print_banner(settings) -> None:
    from .discovery import ipv4_interfaces

    print(f"Tutti-Server {get_version()}")
    print(f"Daten: {settings.data_dir}")
    try:
        addrs = [a for a, _ in ipv4_interfaces()]
    except Exception:  # noqa: BLE001 - nur Anzeige
        addrs = []
    for a in addrs or ["localhost"]:
        print(f"  Web-Oberfläche: http://{a}:{settings.http_port}/")
    if not settings.auth_file.exists():
        print()
        print("ACHTUNG: Noch kein Passwort gesetzt. Einmalig ausführen:")
        print("  tutti-server.exe set-password   (bzw. python -m tutti_server set-password)")
    print("Beenden mit Strg+C.")


def cmd_serve(settings) -> int:
    from cheroot import wsgi

    from .app import create_app
    from .backup import BackupScheduler
    from .discovery import Announcer, open_responders

    ensure_password(settings)
    app = create_app(settings)
    workers = [BackupScheduler(settings), Announcer(settings)]
    responders, failed = open_responders(settings)
    workers.extend(responders)
    for port, e in failed:
        if responders:
            log.info("UDP-Port %s belegt, Geräte-Suche läuft über Port %s: %s", port, responders[0].port, e)
        else:
            log.warning(
                "UDP-Port %s nicht verfügbar (anderes Programm oder von Windows reserviert); "
                "Geräte finden den Server nur über die Ankündigung oder eine eingegebene Adresse: %s",
                port,
                e,
            )
    for w in workers:
        w.start()
    print_banner(settings)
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

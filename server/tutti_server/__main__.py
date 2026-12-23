"""Command line: `python -m tutti_server [serve|set-password|selftest|restore <zip>|autostart on|off]`."""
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
    if getattr(sys, "frozen", False) and sys.platform == "win32":
        # Fenster-Teile müssen in der exe stecken
        import tkinter  # noqa: F401

        import pystray  # noqa: F401

        from .window import _assets_dir

        web_ok = web_ok and (_assets_dir() / "tutti-logo.png").is_file()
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
    from .auth import has_password

    if has_password(settings):
        return True
    if not sys.stdin or not sys.stdin.isatty():
        return False
    print("Willkommen bei Tutti! Zuerst ein Passwort für die Web-Oberfläche festlegen.")
    while cmd_set_password(settings) != 0:
        print("Bitte nochmal.")
    print()
    return True


def print_banner(settings) -> None:
    from .auth import has_password
    from .discovery import ipv4_interfaces

    print(f"Tutti-Server {get_version()}")
    print(f"Daten: {settings.data_dir}")
    try:
        addrs = [a for a, _ in ipv4_interfaces()]
    except Exception:  # noqa: BLE001 - nur Anzeige
        addrs = []
    for a in addrs or ["localhost"]:
        print(f"  Web-Oberfläche: http://{a}:{settings.http_port}/")
    if not has_password(settings):
        print()
        print("ACHTUNG: Noch kein Passwort gesetzt. Einmalig ausführen:")
        print("  tutti-server.exe set-password   (bzw. python -m tutti_server set-password)")
    print("Beenden mit Strg+C.")


def cmd_serve(settings) -> int:
    """Konsolenbetrieb (Entwicklung, `--konsole`): Server bis Strg+C."""
    from .runner import ServerRunner

    ensure_password(settings)
    runner = ServerRunner(settings)
    runner.start()
    if runner.error:
        print(runner.error, file=sys.stderr)
        runner.stop()
        return 1
    print_banner(settings)
    if runner.notice:
        print(f"Hinweis: {runner.notice}")
    try:
        runner.wait()
    finally:
        runner.stop()
    return 0


def attach_console() -> None:
    """Fenster-exe aus cmd/PowerShell aufgerufen: Ausgaben in dieses Konsolenfenster schreiben."""
    if sys.platform != "win32" or (sys.stdout is not None and sys.stderr is not None):
        return
    try:
        import ctypes

        if ctypes.windll.kernel32.AttachConsole(-1):  # Konsole des Aufrufers
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
            sys.stderr = sys.stdout
            sys.stdin = open("CONIN$", encoding="utf-8", errors="replace")  # noqa: SIM115
            print()
    except Exception:  # noqa: BLE001
        pass
    if sys.stdout is None:
        import io

        sys.stdout = sys.stderr = io.StringIO()


def port_free(port: int) -> bool:
    """True, wenn kein Tutti-Server (oder anderes Programm) den HTTP-Port belegt."""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("0.0.0.0", port))
        except OSError:
            return False
    return True


def cmd_restore(settings, file: str | None) -> int:
    from pathlib import Path

    from .backup import restore

    if not file:
        print("Aufruf: tutti-server.exe restore <backup.zip>  (Backups liegen in backups\\)", file=sys.stderr)
        return 1
    try:
        kept = restore(settings, Path(file), port_free=lambda: port_free(settings.http_port))
    except (OSError, ValueError, RuntimeError) as e:
        print(f"Nicht wiederhergestellt: {e}", file=sys.stderr)
        return 1
    print(f"Backup {Path(file).name} wiederhergestellt.")
    if kept is not None:
        print(f"Die bisherigen Daten liegen in {kept} (kann gelöscht werden, wenn alles passt).")
    return 0


def autostart_for(settings):
    from .autostart import default_autostart

    return default_autostart()


def cmd_autostart(settings, value: str | None) -> int:
    a = autostart_for(settings)
    if value not in ("on", "off"):
        state = "an" if a.enabled else "aus"
        print(f"Autostart ist {state}. Ändern: tutti-server.exe autostart on|off")
        return 0
    try:
        a.enable() if value == "on" else a.disable()
    except (OSError, RuntimeError) as e:
        print(f"Autostart nicht geändert: {e}", file=sys.stderr)
        return 1
    print("Autostart an: Tutti startet nach der Windows-Anmeldung." if value == "on" else "Autostart aus.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tutti-server", description="Tutti Notenserver")
    parser.add_argument(
        "command",
        nargs="?",
        default="serve",
        choices=["serve", "set-password", "selftest", "restore", "autostart"],
    )
    parser.add_argument("arg", nargs="?", help="restore: Backup-Datei; autostart: on oder off")
    parser.add_argument("--tray", action="store_true", help="nur als Symbol neben der Uhr (Autostart)")
    parser.add_argument("--konsole", action="store_true", help="ohne Fenster, Ausgaben in der Konsole")
    args = parser.parse_args(argv)
    settings = load_settings()
    windowed = getattr(sys, "frozen", False) and sys.platform == "win32"
    if args.command == "serve" and windowed and not args.konsole:
        from .window import run_window

        return run_window(settings, start_hidden=args.tray)
    if args.command == "set-password" and windowed:
        from .window import run_password_window

        return run_password_window(settings)
    if windowed:
        attach_console()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "restore":
        return cmd_restore(settings, args.arg)
    if args.command == "autostart":
        return cmd_autostart(settings, args.arg)
    commands = {"serve": cmd_serve, "set-password": cmd_set_password, "selftest": cmd_selftest}
    return commands[args.command](settings)


if __name__ == "__main__":
    sys.exit(main())

"""Server im Hintergrund starten und sauber beenden (für Konsole und Fenster)."""

from __future__ import annotations

import http.client
import json
import logging
import sqlite3
import threading
from contextlib import closing

log = logging.getLogger("tutti")


def is_tutti(port: int, timeout: float = 3) -> bool:
    """True, wenn auf diesem PC unter [port] ein Tutti-Server antwortet (und nicht ein anderes Programm)."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request("GET", "/api/version")
        body = json.loads(conn.getresponse().read(1000))
        return isinstance(body, dict) and "version" in body and "api" in body
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def start_problem(e: Exception, settings) -> str:
    """Warum Tutti nicht startet und was hilft, für Fenster und Konsole."""
    if isinstance(e, sqlite3.DatabaseError) and not isinstance(e, sqlite3.OperationalError):
        from .backup import newest_backup

        backup = newest_backup(settings.backup_dir)
        if backup is None:
            return "Die Datenbank ist beschädigt und es gibt keine Sicherung in „backups“."
        return (
            "Die Datenbank ist beschädigt. Tutti beenden und in der Eingabeaufforderung die letzte Sicherung "
            f"zurückspielen:\ntutti-server.exe restore backups\\{backup.name}"
        )
    if isinstance(e, (OSError, sqlite3.OperationalError)):
        return f"Kein Zugriff auf den Datenordner {settings.data_dir} ({e})."
    return f"Tutti startet nicht: {e}"


class ServerRunner:
    """HTTP-Server (cheroot) samt Backup und Geräte-Suche in eigenen Threads."""

    def __init__(self, settings, discovery: bool = True, backups: bool = True):
        self.settings = settings
        self.discovery = discovery
        self.backups = backups
        self.error: str | None = None  # Server läuft nicht
        self.notice: str | None = None  # Server läuft, aber etwas ist zu beachten
        self._stopping = False
        self._server = None
        self._thread: threading.Thread | None = None
        self._workers: list = []
        self._ready = threading.Event()

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and self.error is None

    def start(self, timeout: float = 10) -> None:
        from cheroot import wsgi

        from .app import create_app
        from .db import is_newer

        self.error = None
        self.notice = self.settings.config_problem
        self._stopping = False
        try:
            app = create_app(self.settings)
            if is_newer(self.settings.db_path):
                self.notice = "Noten stammen von einer neueren Tutti-Version. Neueste Version installieren."
                log.warning(self.notice)
        except Exception as e:  # noqa: BLE001 - im Fenster erklären statt abstürzen
            self.error = start_problem(e, self.settings)
            log.exception("Tutti startet nicht")
            return
        self._cleanup(app.extensions["tutti_store"])
        if self.backups:
            from .backup import BackupScheduler

            self._workers.append(BackupScheduler(self.settings))
        if self.discovery:
            from .discovery import Announcer, open_responders

            responders, failed = open_responders(self.settings)
            self._workers.append(Announcer(self.settings))
            self._workers.extend(responders)
            for port, e in failed:
                log.warning("UDP-Port %s nicht verfügbar: %s", port, e)
        for w in self._workers:
            w.start()
        self._server = wsgi.Server(("0.0.0.0", self.settings.http_port), app, numthreads=8)
        self._thread = threading.Thread(target=self._serve, name="tutti-http", daemon=True)
        self._thread.start()
        # warten, bis der Port offen ist oder der Start scheiterte
        for _ in range(int(timeout * 20)):
            if self.error or self._server.ready:
                break
            self._ready.wait(0.05)

    def _cleanup(self, store) -> None:
        from .db import Repos, connect
        from .store import PageService

        try:
            with closing(connect(self.settings.db_path)) as conn:
                PageService(Repos(conn), store).cleanup()
        except Exception:  # noqa: BLE001 - Aufräumen darf den Start nicht verhindern
            log.exception("Aufräumen der Notenseiten fehlgeschlagen")

    def _serve(self) -> None:
        try:
            self._server.start()
            if not self._stopping:
                self.error = "Server wurde unerwartet beendet."
                log.error(self.error)
        except OSError as e:
            self.error = f"Port {self.settings.http_port} ist belegt oder gesperrt ({e.strerror or e})."
            log.error("HTTP-Server startet nicht: %s", e)
        except Exception as e:  # noqa: BLE001 - im Fenster anzeigen statt abstürzen
            self.error = f"Server-Fehler: {e}"
            log.exception("HTTP-Server abgebrochen")

    def stop(self) -> None:
        self._stopping = True
        if self._server is not None:
            try:
                self._server.stop()
            except Exception:  # noqa: BLE001
                log.exception("Server-Stopp")
        for w in self._workers:
            w.stop()
        self._workers.clear()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None
        self._server = None

    def wait(self) -> None:
        """Für die Konsole: blockiert, bis Strg+C oder der Server endet."""
        try:
            while self._thread is not None and self._thread.is_alive():
                self._thread.join(timeout=0.5)
        except KeyboardInterrupt:
            pass

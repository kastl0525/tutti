"""Server im Hintergrund starten und sauber beenden (für Konsole und Fenster)."""

from __future__ import annotations

import logging
import threading
from contextlib import closing

log = logging.getLogger("tutti")


class ServerRunner:
    """HTTP-Server (cheroot) samt Backup und Geräte-Suche in eigenen Threads."""

    def __init__(self, settings, discovery: bool = True, backups: bool = True):
        self.settings = settings
        self.discovery = discovery
        self.backups = backups
        self.error: str | None = None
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

        self.error = None
        app = create_app(self.settings)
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
        except OSError as e:
            self.error = f"Port {self.settings.http_port} ist belegt oder gesperrt ({e.strerror or e})."
            log.error("HTTP-Server startet nicht: %s", e)
        except Exception as e:  # noqa: BLE001 - im Fenster anzeigen statt abstürzen
            self.error = f"Server-Fehler: {e}"
            log.exception("HTTP-Server abgebrochen")

    def stop(self) -> None:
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

    def wait(self) -> None:
        """Für die Konsole: blockiert, bis Strg+C oder der Server endet."""
        try:
            while self._thread is not None and self._thread.is_alive():
                self._thread.join(timeout=0.5)
        except KeyboardInterrupt:
            pass

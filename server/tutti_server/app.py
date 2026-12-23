"""Flask application factory."""
from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace

from flask import Flask, request
from werkzeug.exceptions import HTTPException

from .auth import AuthSessionInterface, CredentialStore, LoginThrottle
from .config import Settings, ensure_dirs
from .db import ConflictError, NotFoundError, connect, init_db
from .editor import EditorSessions
from .errors import ApiError, error_response
from .store import NotInLineupError, PageStore

# Fehler, die Flask selbst meldet (dort englisch)
HTTP_MESSAGES = {
    404: "Nicht gefunden",
    413: "Datei ist zu groß (höchstens 200 MB)",
    500: "Fehler im Server. Details stehen im Protokoll.",
}


def create_app(settings: Settings) -> Flask:
    ensure_dirs(settings)
    app = Flask(__name__, static_folder=None)
    app.config["TUTTI"] = settings
    app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024

    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_NAME"] = "tutti_session"

    store = CredentialStore(settings.auth_file)
    app.session_interface = AuthSessionInterface(store)
    app.extensions["tutti_auth"] = SimpleNamespace(store=store, throttle=LoginThrottle())

    conn = connect(settings.db_path)
    init_db(conn)
    conn.close()
    app.extensions["tutti_store"] = PageStore(settings.data_dir)
    app.extensions["tutti_editor"] = EditorSessions(settings.temp_dir)
    from .autostart import default_autostart

    app.extensions["tutti_autostart"] = default_autostart()
    from .resources import bundled_apk

    app.extensions["tutti_apk"] = bundled_apk()

    from .api import (
        auth,
        backup,
        deps,
        device,
        devices,
        editor,
        library,
        lineups,
        meta,
        pages,
        pocketbook,
        system,
        web,
    )

    app.before_request(auth.require_admin)
    app.register_blueprint(meta.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(library.bp)
    app.register_blueprint(pages.bp)
    app.register_blueprint(devices.bp)
    app.register_blueprint(device.bp)
    app.register_blueprint(editor.bp)
    app.register_blueprint(pocketbook.bp)
    app.register_blueprint(lineups.bp)
    app.register_blueprint(backup.bp)
    app.register_blueprint(system.bp)
    app.register_blueprint(web.bp)  # zuletzt: Catch-all für die SPA
    app.teardown_appcontext(deps.close)

    @app.errorhandler(NotFoundError)
    def _not_found(e):
        return error_response(404, "not_found", str(e))

    @app.errorhandler(ConflictError)
    def _conflict(e):
        return error_response(409, "conflict", str(e))

    @app.errorhandler(NotInLineupError)
    def _not_in_lineup(e):
        return error_response(409, "not_in_lineup", str(e))

    @app.errorhandler(ValueError)
    def _invalid(e):
        return error_response(400, "invalid", str(e))

    @app.errorhandler(OverflowError)
    def _too_large(e):  # Nummer größer als SQLite speichern kann: gibt es sicher nicht
        return error_response(404, "not_found", "Nicht gefunden")

    @app.errorhandler(ApiError)
    def _api_error(e: ApiError):
        return error_response(e.status, e.code, e.message)

    @app.errorhandler(HTTPException)
    def _http_error(e: HTTPException):
        if request.path.startswith("/api/"):
            code = (e.name or "error").lower().replace(" ", "_")
            return error_response(e.code or 500, code, HTTP_MESSAGES.get(e.code, "Anfrage nicht möglich"))
        return e

    return app

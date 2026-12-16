"""Flask application factory."""
from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace

from flask import Flask, request
from werkzeug.exceptions import HTTPException

from .auth import AuthSessionInterface, CredentialStore, LoginThrottle
from .config import Settings, ensure_dirs
from .errors import ApiError, error_response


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

    from .api import auth, meta

    app.before_request(auth.require_admin)
    app.register_blueprint(meta.bp)
    app.register_blueprint(auth.bp)

    @app.errorhandler(ApiError)
    def _api_error(e: ApiError):
        return error_response(e.status, e.code, e.message)

    @app.errorhandler(HTTPException)
    def _http_error(e: HTTPException):
        if request.path.startswith("/api/"):
            code = (e.name or "error").lower().replace(" ", "_")
            return error_response(e.code or 500, code, e.description or e.name)
        return e

    return app

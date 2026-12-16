"""Flask application factory."""
from __future__ import annotations

from flask import Flask, request
from werkzeug.exceptions import HTTPException

from .config import Settings, ensure_dirs
from .errors import ApiError, error_response


def create_app(settings: Settings) -> Flask:
    ensure_dirs(settings)
    app = Flask(__name__, static_folder=None)
    app.config["TUTTI"] = settings
    app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024

    from .api import meta

    app.register_blueprint(meta.bp)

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

"""Login-Routen und der Zugriffsschutz für alle /api/-Routen."""

from __future__ import annotations

from flask import Blueprint, current_app, request, session

from ..errors import ApiError, error_response

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

NOT_CONFIGURED = "Kein Passwort gesetzt. Bitte 'tutti-server set-password' ausführen."

PUBLIC = {"/api/version", "/api/catalog", "/api/auth/login", "/api/device/register"}


def _ext():
    return current_app.extensions["tutti_auth"]


def require_admin():
    path = request.path
    if not path.startswith("/api/") or path in PUBLIC or request.method == "OPTIONS":
        return None
    if path.startswith("/api/device/"):
        # Geräte-Routen prüfen ihr Token selbst; ohne Bearer-Header sofort 401.
        if not request.headers.get("Authorization", "").startswith("Bearer "):
            return error_response(401, "unauthorized", "Geräte-Token fehlt")
        return None
    if _ext().store.get() is None:
        return error_response(503, "not_configured", NOT_CONFIGURED)
    if not session.get("user"):
        return error_response(401, "unauthorized", "Bitte anmelden")
    return None


@bp.post("/login")
def login():
    ext = _ext()
    creds = ext.store.get()
    if creds is None:
        raise ApiError(503, "not_configured", NOT_CONFIGURED)
    ip = request.remote_addr or "?"
    wait = ext.throttle.retry_after(ip)
    if wait:
        resp = error_response(429, "too_many_attempts", f"Zu viele Fehlversuche. Bitte {wait} s warten.")
        resp[0].headers["Retry-After"] = str(wait)
        return resp
    body = request.get_json(silent=True) or {}
    username, password = body.get("username"), body.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or not creds.check(username, password):
        ext.throttle.fail(ip)
        raise ApiError(401, "invalid_credentials", "Benutzername oder Passwort falsch")
    ext.throttle.reset(ip)
    session.clear()
    session.permanent = True
    session["user"] = creds.username
    return "", 204


@bp.post("/logout")
def logout():
    session.clear()
    return "", 204


@bp.get("/me")
def me():
    return {"username": session["user"]}

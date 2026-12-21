"""Rechner-Einstellungen im Web: Autostart."""

from flask import Blueprint, current_app

from ..errors import ApiError
from .deps import json_body

bp = Blueprint("system", __name__, url_prefix="/api")


def _autostart():
    return current_app.extensions["tutti_autostart"]


@bp.get("/autostart")
def autostart():
    return _autostart().state()


@bp.put("/autostart")
def set_autostart():
    enabled = json_body().get("enabled")
    if not isinstance(enabled, bool):
        raise ApiError(400, "invalid", "enabled muss true oder false sein")
    a = _autostart()
    if not a.supported:
        raise ApiError(409, "unsupported", "Autostart gibt es nur für tutti-server.exe unter Windows")
    try:
        a.enable() if enabled else a.disable()
    except OSError as e:
        raise ApiError(500, "autostart_failed", f"Autostart konnte nicht geändert werden: {e}") from None
    return a.state()

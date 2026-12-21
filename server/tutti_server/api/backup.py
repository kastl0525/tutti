"""Sicherung: Stand, zweiter Ort, jetzt sichern (nur Web, angemeldet)."""

from flask import Blueprint, current_app

from ..backup import BackupConfig, run_backup
from ..errors import ApiError
from .deps import json_body

bp = Blueprint("backup", __name__, url_prefix="/api/backup")


def _cfg() -> BackupConfig:
    return BackupConfig(current_app.config["TUTTI"])


@bp.get("")
def status():
    return _cfg().status()


@bp.put("")
def update():
    body = json_body()
    value = body.get("copy_dir")
    if value is not None and not isinstance(value, str):
        raise ApiError(400, "invalid", "copy_dir muss Text oder null sein")
    try:
        _cfg().set_copy_dir(value.strip() if value else None)
    except ValueError as e:
        raise ApiError(400, "invalid", str(e)) from None
    return _cfg().status()


@bp.post("/run")
def run_now():
    run_backup(current_app.config["TUTTI"])
    return _cfg().status()

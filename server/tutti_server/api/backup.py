"""Sicherung: Stand, zweiter Ort, jetzt sichern (nur Web, angemeldet)."""

import logging
import sqlite3

from flask import Blueprint, current_app

from ..backup import BackupConfig, reason, run_backup
from ..errors import ApiError
from .deps import json_body

log = logging.getLogger("tutti.backup")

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
    try:
        run_backup(current_app.config["TUTTI"])
    except (OSError, sqlite3.Error) as e:
        log.exception("Backup fehlgeschlagen")
        raise ApiError(500, "backup_failed", f"Backup fehlgeschlagen: {reason(e)}") from e
    return _cfg().status()

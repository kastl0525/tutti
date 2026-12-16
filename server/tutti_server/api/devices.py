"""Geräteverwaltung im Web."""

from __future__ import annotations

from dataclasses import asdict

from flask import Blueprint

from ..catalog import INSTRUMENT_SET
from ..errors import ApiError
from .deps import json_body, repos

bp = Blueprint("devices", __name__, url_prefix="/api/devices")


@bp.get("")
def list_devices():
    return [asdict(d) for d in repos().devices.list()]


@bp.patch("/<int:device_id>")
def rename(device_id: int):
    name = json_body().get("name")
    if name is not None and not isinstance(name, str):
        raise ApiError(400, "invalid", "Name muss Text sein")
    return asdict(repos().devices.rename(device_id, name))


@bp.put("/<int:device_id>/instruments")
def set_instruments(device_id: int):
    instruments = json_body().get("instruments")
    if not isinstance(instruments, list) or not all(isinstance(i, str) for i in instruments):
        raise ApiError(400, "invalid", "instruments muss eine Liste sein")
    unknown = [i for i in instruments if i not in INSTRUMENT_SET]
    if unknown:
        raise ApiError(400, "unknown_instrument", f"Unbekannte Instrumente: {', '.join(unknown)}")
    return asdict(repos().devices.set_instruments(device_id, instruments))


@bp.delete("/<int:device_id>")
def delete(device_id: int):
    repos().devices.delete(device_id)
    return "", 204

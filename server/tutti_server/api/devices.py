"""Musiker und ihre Geräte im Web. Stimmen hängen am Musiker und gelten für alle seine Geräte."""

from __future__ import annotations

from dataclasses import asdict

from flask import Blueprint

from ..errors import ApiError
from .deps import json_body, repos

bp = Blueprint("devices", __name__, url_prefix="/api")


@bp.get("/devices")
def list_devices():
    return [asdict(d) for d in repos().devices.list()]


@bp.patch("/devices/<int:device_id>")
def update_device(device_id: int):
    body = json_body()
    if "name" in body:
        name = body["name"]
        if name is not None and not isinstance(name, str):
            raise ApiError(400, "invalid", "Name muss Text sein")
        repos().devices.rename(device_id, name)
    if "musician_id" in body:
        mid = body["musician_id"]
        if mid is not None and type(mid) is not int:
            raise ApiError(400, "invalid", "musician_id muss eine Zahl oder null sein")
        repos().devices.assign(device_id, mid)
    return asdict(repos().devices.get(device_id))


@bp.delete("/devices/<int:device_id>")
def delete_device(device_id: int):
    repos().devices.delete(device_id)
    return "", 204


@bp.get("/musicians")
def list_musicians():
    return [asdict(m) for m in repos().musicians.list()]


@bp.post("/musicians")
def create_musician():
    return asdict(repos().musicians.create(json_body().get("name"))), 201


@bp.patch("/musicians/<int:musician_id>")
def rename_musician(musician_id: int):
    return asdict(repos().musicians.rename(musician_id, json_body().get("name")))


@bp.put("/musicians/<int:musician_id>/instruments")
def set_instruments(musician_id: int):
    instruments = json_body().get("instruments")
    if not isinstance(instruments, list) or not all(isinstance(i, str) for i in instruments):
        raise ApiError(400, "invalid", "instruments muss eine Liste sein")
    unknown = [i for i in instruments if not repos().instruments.known(i)]
    if unknown:
        raise ApiError(400, "unknown_instrument", f"Unbekannte Stimmen: {', '.join(unknown)}")
    return asdict(repos().musicians.set_instruments(musician_id, instruments))


@bp.delete("/musicians/<int:musician_id>")
def delete_musician(musician_id: int):
    repos().musicians.delete(musician_id)
    return "", 204

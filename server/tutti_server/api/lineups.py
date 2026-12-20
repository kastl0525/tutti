"""Eigene Stimmen der Kapelle und Besetzungsvarianten."""

from __future__ import annotations

from dataclasses import asdict

from flask import Blueprint

from ..errors import ApiError
from .deps import json_body, repos

bp = Blueprint("lineups", __name__, url_prefix="/api")


@bp.get("/instruments")
def list_instruments():
    return [asdict(i) for i in repos().instruments.list()]


@bp.post("/instruments")
def create_instrument():
    body = json_body()
    return asdict(repos().instruments.create(body.get("name"), body.get("group"))), 201


@bp.patch("/instruments/<instrument_id>")
def update_instrument(instrument_id: str):
    body = json_body()
    return asdict(repos().instruments.update(instrument_id, name=body.get("name"), group=body.get("group")))


@bp.delete("/instruments/<instrument_id>")
def delete_instrument(instrument_id: str):
    repos().instruments.delete(instrument_id)
    return "", 204


@bp.get("/lineups")
def list_lineups():
    return [asdict(lu) for lu in repos().lineups.list()]


@bp.post("/lineups")
def create_lineup():
    body = json_body()
    return asdict(repos().lineups.create(body.get("name"), body.get("instruments"))), 201


@bp.put("/lineups/<int:lineup_id>")
def update_lineup(lineup_id: int):
    body = json_body()
    if "name" not in body and "instruments" not in body:
        raise ApiError(400, "invalid", "name und/oder instruments erwartet")
    lineup = repos().lineups.update(lineup_id, name=body.get("name"), instruments=body.get("instruments"))
    return asdict(lineup)


@bp.delete("/lineups/<int:lineup_id>")
def delete_lineup(lineup_id: int):
    repos().lineups.delete(lineup_id)
    return "", 204

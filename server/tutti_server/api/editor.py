"""Bildeditor: Hochladen, Vorschau, Speichern als Notenseite."""

from __future__ import annotations

import io

from flask import Blueprint, current_app, request, send_file

from ..errors import ApiError
from ..images import PAGE_SIZES, EditOps
from .deps import json_body, pages, repos, store

bp = Blueprint("editor", __name__, url_prefix="/api/editor/sessions")


def sessions():
    return current_app.extensions["tutti_editor"]


def _png(data_or_path):
    source = io.BytesIO(data_or_path) if isinstance(data_or_path, bytes) else data_or_path
    resp = send_file(source, mimetype="image/png", max_age=0)
    resp.headers["Cache-Control"] = "no-store"
    return resp


def _guard(fn, *args):
    try:
        return fn(*args)
    except KeyError as e:
        raise ApiError(404, "not_found", e.args[0] if e.args else "Nicht gefunden") from e
    except FileNotFoundError as e:  # Sitzung währenddessen geschlossen
        message = "Bearbeitung nicht mehr verfügbar – Datei bitte neu hochladen"
        raise ApiError(404, "not_found", message) from e


def _ops(body: dict) -> EditOps:
    return EditOps.from_json(body.get("ops", {}))


@bp.post("")
def create():
    f = request.files.get("file")
    if f is None:
        raise ApiError(400, "bad_request", "Keine Datei übermittelt")
    sessions().purge()
    sid, n = sessions().create(f.filename or "", f.read())
    return {"session_id": sid, "pages": [{"index": i} for i in range(n)]}, 201


@bp.post("/from-page/<int:page_id>")
def from_page(page_id: int):
    page = repos().pages.get(page_id)
    try:
        sid = sessions().from_page(page, store())
    except FileNotFoundError as e:
        raise ApiError(404, "not_found", "Seitenbild fehlt auf dem Server. Seite neu hochladen.") from e
    return {"session_id": sid, "pages": [{"index": 0}], "source": sessions().source(sid)}, 201


@bp.get("/<sid>/pages/<int:i>/original")
def original(sid: str, i: int):
    return _png(_guard(sessions().original_path, sid, i))


@bp.get("/<sid>/pages/<int:i>/preview")
def get_preview(sid: str, i: int):
    return _png(_guard(sessions().last_preview, sid, i))


@bp.post("/<sid>/pages/<int:i>/preview")
def make_preview(sid: str, i: int):
    body = json_body()
    kind = body.get("format", "marsch")
    if kind not in PAGE_SIZES:
        raise ApiError(400, "invalid", "format muss marsch oder konzert sein")
    return _png(_guard(sessions().preview, sid, i, _ops(body), kind))


@bp.post("/<sid>/pages/<int:i>/save")
def save(sid: str, i: int):
    body = json_body()
    ops = _ops(body)
    march_id, instrument, number = body.get("march_id"), body.get("instrument"), body.get("number")
    if type(march_id) is not int:
        raise ApiError(400, "invalid", "march_id fehlt")
    if not isinstance(instrument, str) or not repos().instruments.known(instrument):
        raise ApiError(400, "unknown_instrument", "Unbekannte Stimme")
    if number is not None and (type(number) is not int or number < 1):
        raise ApiError(400, "invalid", "number muss eine positive ganze Zahl sein")
    kind = repos().books.get(repos().marches.get(march_id).book_id).kind
    png = _guard(sessions().render, sid, i, ops, kind)
    page = pages().add(march_id, instrument, png, number)
    return {"page_id": page.id, "number": page.number, "hash": page.hash}, 201


@bp.get("/<sid>")
def state(sid: str):
    n = _guard(sessions().page_count, sid)
    return {"session_id": sid, "pages": [{"index": i} for i in range(n)], "source": sessions().source(sid)}


@bp.delete("/<sid>")
def close(sid: str):
    _guard(sessions().close, sid)
    return "", 204

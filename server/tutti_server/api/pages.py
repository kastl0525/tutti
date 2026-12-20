"""Stimmen (Teile) eines Marsches und einzelne Seiten."""

from __future__ import annotations

from flask import Blueprint, send_file

from ..errors import ApiError
from .deps import pages, repos, store

bp = Blueprint("pages", __name__, url_prefix="/api")


def _instrument(instrument: str) -> str:
    if not repos().instruments.known(instrument):
        raise ApiError(404, "unknown_instrument", f"Unbekanntes Instrument: {instrument}")
    return instrument


def page_json(p) -> dict:
    return {"id": p.id, "number": p.number, "hash": p.hash, "image_url": f"/api/pages/{p.id}/image"}


@bp.get("/marches/<int:march_id>/parts")
def list_parts(march_id: int):
    lineup = set(repos().books.instruments(repos().marches.get(march_id).book_id))
    return [{"instrument": i, "page_count": n} for i, n in repos().pages.parts(march_id) if i in lineup]


@bp.get("/marches/<int:march_id>/parts/<instrument>")
def list_part_pages(march_id: int, instrument: str):
    repos().marches.get(march_id)
    return [page_json(p) for p in repos().pages.list(march_id, _instrument(instrument))]


@bp.delete("/marches/<int:march_id>/parts/<instrument>")
def delete_part(march_id: int, instrument: str):
    repos().marches.get(march_id)
    pages().remove_part(march_id, _instrument(instrument))
    return "", 204


def image_response(page_id: int):
    page = repos().pages.get(page_id)
    path = store().path(page.id)
    if not path.is_file():
        raise ApiError(404, "not_found", "Seitenbild fehlt")
    resp = send_file(path, mimetype="image/png", etag=page.hash, conditional=True, max_age=0)
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@bp.get("/pages/<int:page_id>/image")
def get_image(page_id: int):
    return image_response(page_id)


@bp.delete("/pages/<int:page_id>")
def delete_page(page_id: int):
    pages().remove(page_id)
    return "", 204

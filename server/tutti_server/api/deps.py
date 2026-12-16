"""Pro-Request-Zugriff auf Datenbank, Repositories und Seitenspeicher."""

from __future__ import annotations

from flask import current_app, g

from ..db import Repos, connect
from ..store import PageService, PageStore


def settings():
    return current_app.config["TUTTI"]


def repos() -> Repos:
    if "repos" not in g:
        g.repos = Repos(connect(settings().db_path))
    return g.repos


def store() -> PageStore:
    return current_app.extensions["tutti_store"]


def pages() -> PageService:
    return PageService(repos(), store())


def close(_exc=None) -> None:
    r = g.pop("repos", None)
    if r is not None:
        r.conn.close()


def json_body() -> dict:
    from flask import request

    from ..errors import ApiError

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "bad_request", "JSON-Objekt erwartet")
    return body

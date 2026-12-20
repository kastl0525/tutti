"""Bücher und Märsche."""

from __future__ import annotations

from dataclasses import asdict

from flask import Blueprint

from ..errors import ApiError
from .deps import json_body, repos, store

bp = Blueprint("library", __name__, url_prefix="/api")


def _page_ids(sql: str, arg: int) -> list[int]:
    return [r[0] for r in repos().conn.execute(sql, (arg,))]


@bp.get("/books")
def list_books():
    return [asdict(b) for b in repos().books.list()]


def _lineup_id(value: object) -> int | None:
    if value is not None and type(value) is not int:
        raise ApiError(400, "invalid", "lineup_id muss eine Zahl oder null sein")
    return value  # type: ignore[return-value]


@bp.post("/books")
def create_book():
    body = json_body()
    kind = body.get("kind", "marsch")
    if not isinstance(kind, str):
        raise ApiError(400, "invalid", "kind muss marsch oder konzert sein")
    book = repos().books.create(body.get("name"), lineup_id=_lineup_id(body.get("lineup_id")), kind=kind)
    return asdict(book), 201


@bp.get("/books/<int:book_id>")
def get_book(book_id: int):
    book = asdict(repos().books.get(book_id))
    book["instruments"] = repos().books.instruments(book_id)
    return book


@bp.get("/marches/<int:march_id>")
def get_march(march_id: int):
    return asdict(repos().marches.get(march_id))


@bp.patch("/books/<int:book_id>")
def update_book(book_id: int):
    body = json_body()
    if "lineup_id" in body:
        repos().books.set_lineup(book_id, _lineup_id(body["lineup_id"]))
    if "name" in body:
        repos().books.rename(book_id, body["name"])
    return asdict(repos().books.get(book_id))


@bp.delete("/books/<int:book_id>")
def delete_book(book_id: int):
    repos().books.get(book_id)
    ids = _page_ids(
        "SELECT p.id FROM pages p JOIN marches m ON m.id = p.march_id WHERE m.book_id = ?", book_id
    )
    repos().books.delete(book_id)
    for pid in ids:
        store().delete(pid)
    return "", 204


@bp.get("/books/<int:book_id>/marches")
def list_marches(book_id: int):
    repos().books.get(book_id)
    return [asdict(m) for m in repos().marches.list(book_id)]


@bp.post("/books/<int:book_id>/marches")
def create_march(book_id: int):
    return asdict(repos().marches.create(book_id, json_body().get("name"))), 201


@bp.put("/books/<int:book_id>/marches/order")
def reorder_marches(book_id: int):
    ids = json_body().get("march_ids")
    if not isinstance(ids, list) or not all(type(i) is int for i in ids):
        raise ApiError(400, "bad_request", "march_ids muss eine Liste von IDs sein")
    repos().books.get(book_id)
    repos().marches.reorder(book_id, ids)
    return [asdict(m) for m in repos().marches.list(book_id)]


@bp.patch("/marches/<int:march_id>")
def update_march(march_id: int):
    body = json_body()
    return asdict(repos().marches.update(march_id, name=body.get("name"), label=body.get("label")))


@bp.delete("/marches/<int:march_id>")
def delete_march(march_id: int):
    repos().marches.get(march_id)
    ids = _page_ids("SELECT id FROM pages WHERE march_id = ?", march_id)
    repos().marches.delete(march_id)
    for pid in ids:
        store().delete(pid)
    return "", 204

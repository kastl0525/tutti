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


@bp.post("/books")
def create_book():
    return asdict(repos().books.create(json_body().get("name"))), 201


@bp.get("/books/<int:book_id>")
def get_book(book_id: int):
    return asdict(repos().books.get(book_id))


@bp.get("/marches/<int:march_id>")
def get_march(march_id: int):
    return asdict(repos().marches.get(march_id))


@bp.patch("/books/<int:book_id>")
def rename_book(book_id: int):
    return asdict(repos().books.rename(book_id, json_body().get("name")))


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

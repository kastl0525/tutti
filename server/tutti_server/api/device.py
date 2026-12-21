"""Routen für Geräte (PocketBook, Android-Tablet): Anmeldung, eigene Daten, Manifest, Seiten-Download."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import UTC, datetime

from flask import Blueprint, current_app, g, request, send_file

from ..catalog import CATALOG
from ..db import IN_LINEUP, PLATFORMS, transaction
from ..errors import ApiError
from ..version import get_version
from .deps import json_body, repos
from .pages import image_response

bp = Blueprint("device", __name__, url_prefix="/api/device")

_SERIAL = re.compile(r"^[\x21-\x7e]{1,64}$")
_VERSION = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@bp.before_request
def _authenticate():
    if request.endpoint == "device.register":
        return
    header = request.headers.get("Authorization", "")
    token = header[7:].strip() if header.startswith("Bearer ") else ""
    th = hash_token(token)
    dev = repos().devices.by_token_hash(th) if token else None
    if dev is None:
        raise ApiError(401, "device_unknown", "Gerät unbekannt – bitte neu anmelden")
    stored = repos().conn.execute("SELECT token_hash FROM devices WHERE id = ?", (dev.id,)).fetchone()[0]
    if not hmac.compare_digest(stored, th):
        raise ApiError(401, "device_unknown", "Gerät unbekannt – bitte neu anmelden")
    version = request.headers.get("X-Tutti-Version", "")
    if _VERSION.match(version) and version != dev.app_version:
        repos().devices.set_app_version(dev.id, version)
        dev.app_version = version
    g.device = dev


@bp.post("/register")
def register():
    body = json_body()
    serial, model = body.get("serial"), body.get("model", "")
    platform = body.get("platform", "pocketbook")
    if platform not in PLATFORMS:
        raise ApiError(400, "invalid", "Unbekannte Plattform")
    if not isinstance(serial, str) or not _SERIAL.match(serial):
        raise ApiError(400, "invalid", "Seriennummer fehlt oder ist ungültig")
    if not isinstance(model, str) or len(model) > 40:
        raise ApiError(400, "invalid", "Modell ist ungültig")
    token = secrets.token_urlsafe(32)
    r = repos()
    with transaction(r.conn):
        dev = r.devices.by_serial(serial)
        if dev is None:
            dev = r.devices.create(serial, model, hash_token(token), platform)
        else:
            # Altes Token wird ungültig. Die Seriennummer ist kein Geheimnis, deshalb verliert ein
            # neu angemeldetes Gerät seinen Musiker; der Admin ordnet es im Web erneut zu.
            r.devices.set_token(dev.id, model, hash_token(token), platform)
    return {"device_id": dev.id, "token": token}


@bp.get("/me")
def me():
    repos().devices.touch(g.device.id)
    ids = g.device.instruments
    return {"name": g.device.name, "musician": g.device.musician_name, "platform": g.device.platform,
            "instruments": ids, "labels": _labels(ids), "server_version": get_version(), "update": _update()}


def _apk():
    return current_app.extensions.get("tutti_apk")


def _update() -> dict | None:
    """Aktuelle App-Version zum Server. Tablet: Download vom Server, falls die APK in der exe steckt;
    PocketBook: nur die Version (Aktualisieren per USB über die Weboberfläche)."""
    if g.device.platform == "android":
        return {"version": get_version(), "url": "/api/device/app/android"} if _apk() else None
    return {"version": get_version(), "url": None}


@bp.get("/app/android")
def android_app():
    apk = _apk()
    if apk is None or not apk.is_file():
        raise ApiError(404, "not_found", "Diese Server-Version enthält keine Tablet-App")
    return send_file(apk, mimetype="application/vnd.android.package-archive",
                     download_name=f"tutti-{get_version()}-android.apk")


_SHORT = {i["id"]: i["short"] for i in CATALOG["instruments"]}


def _labels(ids: list[str]) -> dict[str, str]:
    """Anzeigenamen für das Gerät (eigene Stimmen kennt die App nicht aus ihrem Katalog)."""
    custom = {i.id: i.name for i in repos().instruments.list()}
    return {i: _SHORT.get(i) or custom.get(i, i) for i in ids}


def _assigned(instrument: str) -> str:
    if not repos().instruments.known(instrument):
        raise ApiError(404, "unknown_instrument", f"Unbekannte Stimme: {instrument}")
    if instrument not in g.device.instruments:
        raise ApiError(403, "instrument_not_assigned", "Diese Stimme ist dem Gerät nicht zugewiesen")
    return instrument


def _kinds() -> tuple[str, ...]:
    """PocketBook: nur Marschbücher (Querformat). Tablet: Marschbücher und Konzertmappen."""
    return ("marsch",) if g.device.platform == "pocketbook" else ("marsch", "konzert")


@bp.get("/manifest/<instrument>")
def manifest(instrument: str):
    _assigned(instrument)
    rows = repos().conn.execute(
        f"""SELECT b.id AS book_id, b.name AS book_name, b.kind, m.id AS march_id, m.name AS march_name,
                  m.label, p.id AS page_id, p.hash
           FROM pages p JOIN marches m ON m.id = p.march_id JOIN books b ON b.id = m.book_id
           WHERE p.instrument = ? AND {IN_LINEUP} AND b.kind IN ({', '.join('?' * len(_kinds()))})
           ORDER BY b.name COLLATE NOCASE, b.id, m.position, m.id, p.number""",
        (instrument, *_kinds()),
    ).fetchall()
    books: list[dict] = []
    for row in rows:
        if not books or books[-1]["id"] != row["book_id"]:
            books.append({"id": row["book_id"], "name": row["book_name"], "kind": row["kind"], "marches": []})
        marches = books[-1]["marches"]
        if not marches or marches[-1]["id"] != row["march_id"]:
            marches.append(
                {"id": row["march_id"], "name": row["march_name"], "label": row["label"], "pages": []}
            )
        marches[-1]["pages"].append({"id": row["page_id"], "hash": row["hash"]})
    repos().devices.touch(g.device.id)
    generated = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"generated_at": generated, "books": books}


@bp.get("/pages/<int:page_id>")
def page(page_id: int):
    p = repos().pages.get(page_id)
    if p.instrument not in g.device.instruments:
        raise ApiError(403, "instrument_not_assigned", "Seite gehört zu keiner zugewiesenen Stimme")
    book_id = repos().marches.get(p.march_id).book_id
    if repos().books.get(book_id).kind not in _kinds():
        raise ApiError(403, "wrong_platform", "Konzertmappen gibt es nur auf dem Tablet")
    if p.instrument not in repos().books.instruments(book_id):
        raise ApiError(403, "not_in_lineup", "Seite gehört nicht zur Besetzung des Marschbuchs")
    return image_response(page_id)


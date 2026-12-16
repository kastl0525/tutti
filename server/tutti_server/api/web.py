"""Liefert die gebaute Svelte-Oberfläche (web/dist) aus; unbekannte Pfade → index.html."""

from __future__ import annotations

import sys
from pathlib import Path

from flask import Blueprint, abort, current_app, send_from_directory
from werkzeug.security import safe_join

from ..resources import REPO_DIR

bp = Blueprint("web", __name__)

_MISSING = """<!doctype html><html lang="de"><meta charset="utf-8"><title>Tutti</title>
<body style="font-family:sans-serif;max-width:40em;margin:3em auto">
<h1>Tutti-Server läuft</h1><p>Die Web-Oberfläche ist nicht gebaut.
Im Ordner <code>web/</code> einmal <code>npm ci &amp;&amp; npm run build</code> ausführen.</p>
</body></html>"""


def dist_dir() -> Path:
    configured = current_app.config["TUTTI"].web_dist
    if configured is not None:
        return Path(configured)
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "web_dist"
    return REPO_DIR / "web" / "dist"


def _index():
    dist = dist_dir()
    if not (dist / "index.html").is_file():
        resp = current_app.response_class(_MISSING, mimetype="text/html")
    else:
        resp = send_from_directory(dist, "index.html", max_age=0)
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@bp.get("/")
def index():
    return _index()


@bp.get("/<path:path>")
def spa(path: str):
    if path == "api" or path.startswith("api/"):
        abort(404)
    dist = dist_dir()
    target = safe_join(str(dist), path)
    if target is not None and Path(target).is_file():
        resp = send_from_directory(dist, path, max_age=0)
        if path.startswith("assets/"):
            resp.headers["Cache-Control"] = "max-age=31536000, immutable"
        return resp
    if path.startswith("assets/") or "." in path.rsplit("/", 1)[-1]:
        abort(404)  # fehlende Datei, kein Client-Pfad
    return _index()

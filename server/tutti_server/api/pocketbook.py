"""Tutti per USB auf ein am Server-PC angeschlossenes PocketBook installieren."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from flask import Blueprint

from .. import pocketbook as pb
from ..errors import ApiError
from .deps import json_body

bp = Blueprint("pocketbook", __name__, url_prefix="/api/pocketbook")


@bp.get("")
def list_pocketbooks():
    bundle = pb.load_bundle()
    devices = pb.find(pb.candidate_roots(), bundle)
    return {"bundled": bundle is not None, "devices": [asdict(d) for d in devices]}


@bp.post("/install")
def install():
    body = json_body()
    root = body.get("root")
    add_to_bar = body.get("add_to_bar", True)
    if not isinstance(root, str) or not isinstance(add_to_bar, bool):
        raise ApiError(400, "invalid", "root (Text) und add_to_bar (ja/nein) erwartet")
    bundle = pb.load_bundle()
    if bundle is None:
        raise ApiError(409, "app_not_bundled", "Diese Server-Version enthält keine PocketBook-App.")
    # Nur auf Laufwerke schreiben, die der Server selbst als PocketBook erkannt hat.
    known = {d.root: d for d in pb.find(pb.candidate_roots(), bundle)}
    if root not in known:
        raise ApiError(404, "not_found", "Dieses PocketBook ist nicht (mehr) angeschlossen.")
    try:
        device = pb.install(Path(root), bundle, add_to_bar=add_to_bar)
    except pb.InstallError as e:
        raise ApiError(409, "install_failed", str(e)) from e
    except OSError as e:
        raise ApiError(500, "install_failed", f"Schreiben auf das PocketBook fehlgeschlagen: {e}") from e
    return {"device": asdict(device)}

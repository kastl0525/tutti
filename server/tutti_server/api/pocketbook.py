"""Tutti per USB auf ein am Server-PC angeschlossenes PocketBook installieren."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from flask import Blueprint, current_app, request, send_file

from .. import pocketbook as pb
from ..errors import ApiError
from .deps import json_body

bp = Blueprint("pocketbook", __name__, url_prefix="/api/pocketbook")


def _logo_path() -> Path:
    return current_app.config["TUTTI"].data_dir / "kapellen-logo.png"


@bp.get("")
def list_pocketbooks():
    bundle = pb.load_bundle()
    devices = pb.find(pb.candidate_roots(), bundle)
    return {
        "bundled": bundle is not None,
        "band_logo": _logo_path().is_file(),
        "devices": [asdict(d) for d in devices],
    }


@bp.get("/logo")
def get_logo():
    path = _logo_path()
    if not path.is_file():
        raise ApiError(404, "not_found", "Kein Kapellen-Logo hinterlegt.")
    return send_file(path, mimetype="image/png", max_age=0)


@bp.put("/logo")
def put_logo():
    f = request.files.get("file")
    if f is None:
        raise ApiError(400, "invalid", "Bilddatei fehlt (Feld „file“).")
    try:
        data = pb.normalize_logo(f.read())
    except ValueError as e:
        raise ApiError(400, "invalid_image", str(e)) from e
    path = _logo_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".png.tmp")
    tmp.write_bytes(data)
    tmp.replace(path)
    return {"band_logo": True}


@bp.delete("/logo")
def delete_logo():
    _logo_path().unlink(missing_ok=True)
    return "", 204


@bp.post("/install")
def install():
    body = json_body()
    root = body.get("root")
    add_to_bar = body.get("add_to_bar", True)
    set_logo = body.get("set_logo", False)
    if not isinstance(root, str) or not isinstance(add_to_bar, bool) or not isinstance(set_logo, bool):
        raise ApiError(400, "invalid", "root (Text), add_to_bar und set_logo (ja/nein) erwartet")
    bundle = pb.load_bundle()
    if bundle is None:
        raise ApiError(409, "app_not_bundled", "Diese Server-Version enthält keine PocketBook-App.")
    # Nur auf Laufwerke schreiben, die der Server selbst als PocketBook erkannt hat.
    known = {d.root: d for d in pb.find(pb.candidate_roots(), bundle)}
    if root not in known:
        raise ApiError(404, "not_found", "Dieses PocketBook ist nicht (mehr) angeschlossen.")
    try:
        logo = _logo_path().read_bytes() if set_logo and _logo_path().is_file() else None
        if set_logo and logo is None:
            raise ApiError(409, "no_logo", "Zuerst ein Kapellen-Logo hochladen.")
        device = pb.install(Path(root), bundle, add_to_bar=add_to_bar, logo=logo)
    except pb.InstallError as e:
        raise ApiError(409, "install_failed", str(e)) from e
    except OSError as e:
        raise ApiError(500, "install_failed", f"Schreiben auf das PocketBook fehlgeschlagen: {e}") from e
    return {"device": asdict(device)}

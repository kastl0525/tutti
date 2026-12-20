from flask import Blueprint, jsonify

from ..catalog import CATALOG
from ..version import get_version
from .deps import repos

CUSTOM_COLOR = "#6b645a"

bp = Blueprint("meta", __name__, url_prefix="/api")


@bp.get("/version")
def version():
    return jsonify({"version": get_version(), "api": 2})


@bp.get("/catalog")
def catalog():
    """Fester Katalog plus eigene Stimmen der Kapelle (custom: true)."""
    custom = [
        {"id": i.id, "register": i.name, "stimme": "", "short": i.name, "group": i.group,
         "color": CUSTOM_COLOR, "custom": True}
        for i in repos().instruments.list()
    ]
    groups = CATALOG["groups"] + [{"id": "sonstige", "label": "Sonstige"}]
    return jsonify({**CATALOG, "instruments": CATALOG["instruments"] + custom, "groups": groups})

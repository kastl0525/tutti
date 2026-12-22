from flask import Blueprint, jsonify, send_file

from ..catalog import CATALOG
from ..resources import resource
from ..version import get_version
from .deps import repos

CUSTOM_COLOR = "#6b645a"

bp = Blueprint("meta", __name__, url_prefix="/api")


@bp.get("/version")
def version():
    return jsonify({"version": get_version(), "api": 2})


@bp.get("/licenses")
def licenses():
    """Lizenzen von Tutti und allen mitgelieferten fremden Bestandteilen (tools/gen_licenses.py)."""
    return send_file(resource("THIRD_PARTY_LICENSES.txt", "THIRD_PARTY_LICENSES.txt"), mimetype="text/plain")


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

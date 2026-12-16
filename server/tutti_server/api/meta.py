from flask import Blueprint, jsonify

from ..catalog import CATALOG
from ..version import get_version

bp = Blueprint("meta", __name__, url_prefix="/api")


@bp.get("/version")
def version():
    return jsonify({"version": get_version(), "api": 2})


@bp.get("/catalog")
def catalog():
    return jsonify(CATALOG)

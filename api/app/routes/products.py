from flask import Blueprint, request, abort, jsonify

from app.database import open_database_session
from app.deps import get_logged_in_user
from app.product_client import fetch_catalog_products

blueprint = Blueprint("products", __name__)


def read_paging_params():
    offset = request.args.get("offset", "0")
    limit = request.args.get("limit", "20")
    try:
        offset = int(offset)
        limit = int(limit)
    except ValueError:
        abort(400, "offset and limit must be a numbers. ")
    if offset < 0 or limit < 1 or limit > 100:
        abort(400, "offset must be 0 or more or limit must be 1 or more  or limit less thin 100. ")
    return (offset,limit)


@blueprint.get("/api/products")
def list_catalog_products():
    with open_database_session() as session:
        get_logged_in_user(session)
        offset, limit= read_paging_params()
        products = fetch_catalog_products(limit, offset)
        return jsonify(products)


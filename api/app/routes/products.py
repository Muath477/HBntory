from flask import Blueprint, request, abort, jsonify

blueprint = Blueprint("product", __name__)

@blueprint.get("/api/products")
def list_products():
    offset = request.args.get("offset", "0")
    limit = request.args.get("limit", "20")
    try:
        offset = int(offset)
        limit = int(limit)
    except ValueError:
        abort(400, "x and y must be a number. ")
    if offset < 1 and limit >= 0:
        abort(400, "x must be 1 or more and y must be 0 or more. ")
    return (offset,limit)


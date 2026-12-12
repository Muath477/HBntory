from flask import Blueprint, abort, jsonify, request
from sqlalchemy import select

from app.database import open_database_session
from app.deps import require_service_api_key
from app.models import Stock, Branch
from app.routes.stock import describe_stock, validate_stock_quantity



blueprint = Blueprint("internal_stock", __name__)


@blueprint.get("/api/internal/stock/product/<product_id>")
def list_product_stock_by_branch(product_id):
    require_service_api_key()
    with open_database_session() as session:
        rows = session.execute(
            select(Branch.name, Stock.quantity)
            .join(Branch, Branch.id == Stock.branch_id)
            .where(Stock.product_id == product_id, Stock.quantity > 0)
            .order_by(Branch.name)
            )
        return jsonify([{"branch_name": name, "quantity": quantity} for name, quantity in rows])


@blueprint.get("/api/internal/stock/branch/<branch_name>")
def list_branch_stock(branch_name):
    require_service_api_key()
    with open_database_session() as session:
        branch = session.scalar(
            select(Branch)
            .where(Branch.name == branch_name)
            )
        if branch is None:
            abort(404, "Branch not found.")
        stocks = session.scalars(
            select(Stock)
            .where(Stock.branch_id == branch.id, Stock.quantity > 0)
            .order_by(Stock.product_id)
            )
        return jsonify({"branch_name": branch.name,"stock": [describe_stock(stock) for stock in stocks]})


def read_item_list():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Send the items as JSON.")
    items = body.get("items")
    if not isinstance(items, list) or not items:
        abort(400, "The items need a non-empty list.")
    shopping_list = {}
    for item in items:
        if not isinstance(item, dict):
            abort(400, "Each item must be an object.")
        product_id = item.get("product_id")
        if not isinstance(product_id, str) or not product_id.strip():
            abort(400, "Each item needs a product.")
        quantity = item.get("quantity")
        validate_stock_quantity(quantity)
        product_id = product_id.strip()
        shopping_list[product_id] = shopping_list.get(product_id, 0) + quantity
    return shopping_list


@blueprint.post("/api/internal/stock/check")
def check_shopping_list():
    require_service_api_key()
    shopping_list = read_item_list()
    with open_database_session() as session:
        rows = session.execute(
            select(Branch.name, Stock.product_id, Stock.quantity)
            .join(Branch, Branch.id == Stock.branch_id)
            .where(Stock.product_id.in_(list(shopping_list))
            ))
        branch_stock = {}
        full = ([])
        partial = ([])
        for name, product_id, quantity in rows:
            branch_stock.setdefault(name, {})[product_id] = quantity
        for name, products in branch_stock.items():
            missing = []
            for product_id, needed in shopping_list.items():
                available = products.get(product_id, 0)
                if available < needed:
                    missing.append({"product_id":product_id, "needed":needed, "available":available})
            if not missing:
                full.append({"branch_name": name})
            else:
                partial.append({"branch_name": name, "missing": missing})
        return jsonify({"full": full, "partial": partial})

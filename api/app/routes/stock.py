from flask import Blueprint, abort, jsonify, request
from sqlalchemy import select

from app.database import open_database_session
from app.deps import require_common_user
from app.models import Stock
from app.product_client import fetch_catalog_product

blueprint = Blueprint("stock", __name__)


def validate_stock_quantity(quantity):
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        abort(400, "quantity must be a whole number.")
    if quantity < 1 or quantity > 1000000:
        abort(400, "quantity must be between 1 and 1,000,000.")
    return quantity


def describe_stock(stock):
    return {"quantity": stock.quantity, "product_id": stock.product_id}


@blueprint.get("/api/stock")
def list_my_branch_stock():
    with open_database_session() as session:
        user = require_common_user(session)
        stocks = session.scalars(select(Stock).order_by(Stock.product_id).where(Stock.branch_id == user.branch_id))
        return jsonify([describe_stock(stock) for stock in stocks])


def read_stock_change_fields():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Send the stock as JSON.")
    product_id = body.get("product_id")
    if not isinstance(product_id, str) or not product_id.strip():
        abort(400, "The stock needs a product id.")
    quantity = body.get("quantity")
    validate_stock_quantity(quantity)
    return product_id.strip().upper(), quantity


def find_stock_row(session, branch_id, product_id):
    return session.scalar(
        select(Stock).where(Stock.product_id == product_id, Stock.branch_id == branch_id)
    )


@blueprint.get("/api/stock/<product_id>")
def get_my_branch_product_stock(product_id):
    product_id = product_id.strip().upper()
    with open_database_session() as session:
        user = require_common_user(session)
        stock = find_stock_row(session, user.branch_id, product_id)
        if stock is None:
            return jsonify({"product_id": product_id, "quantity": 0})
        return jsonify(describe_stock(stock))


@blueprint.post("/api/stock/add")
def add_stock_to_branch():
    with open_database_session() as session:
        user = require_common_user(session)
        product_id, quantity = read_stock_change_fields()
        product = fetch_catalog_product(product_id)

        if product is None:
            abort(404, "Product not found in the catalog.")

        sku = product["sku"]
        stock = find_stock_row(session, user.branch_id, sku)

        if stock is None:
            stock = Stock(branch_id=user.branch_id, product_id=sku, quantity=quantity)
            session.add(stock)
        else:
            stock.quantity += quantity

        session.commit()
        return jsonify(describe_stock(stock))


@blueprint.post("/api/stock/remove")
def remove_stock_from_branch():
    with open_database_session() as session:
        user = require_common_user(session)
        product_id, quantity = read_stock_change_fields()
        stock = find_stock_row(session, user.branch_id, product_id)
        if stock is None or stock.quantity < quantity:
            abort(400, "Not enough stock.")

        stock.quantity -= quantity
        session.commit()
        return jsonify(describe_stock(stock))

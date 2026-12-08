from flask import Blueprint, abort,jsonify,request
from sqlalchemy import select

from app.database import open_database_session
from app.deps import require_service_api_key
from app.models import Stock, Branch
from app.product_client import fetch_catalog_product
from routes.stock import validate_stock_quantity



blueprint = Blueprint("internal_stock", __name__)


@blueprint.get("/api/internal/stock/product/<product_id")
def list_product_stock_by_branch():
    with open_database_session() as session:
        service = require_service_api_key(session)
        branch_name = session.execute(select(Branch.branch_name, Stock.quantity).join(Branch, Branch.branch_id == Stock.branch_id).where(Branch.branch_id == Stock.branch_id, quantity > 0).order_by(branch_name))
        return jsonify([{"branch_name": name, "quantity": Stock.quantity} for name in branch_name])




# @blueprint.get("/api/internal/stock/branch/<branch_name")




# @blueprint.post("/api/internal/stock/check")

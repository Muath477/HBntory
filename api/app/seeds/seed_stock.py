from sqlalchemy import select
from app.models import Stock, Branch


STARTER_STOCK = [
    {"branch_name": "Paris", "product_id": "HB-LAP-1001", "quantity": 4},
    {"branch_name": "Lyon", "product_id": "HB-LAP-1002", "quantity": 6},
]


def insert_starter_stock(session):
    if session.scalar(select(Stock).limit(1)) is not None:
        return
    branches = session.scalars(select(Branch)).all()
    branch_id_by_branch_name = {branch.name: branch.id for branch in branches}
    for stock in STARTER_STOCK:
        session.add(Stock(branch_id=branch_id_by_branch_name[stock["branch_name"]], product_id=stock["product_id"], quantity=stock["quantity"]))

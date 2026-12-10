from flask import Blueprint, abort, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database import open_database_session
from app.deps import get_logged_in_user, require_admin_user
from app.models import Branch

blueprint = Blueprint("branches", __name__)


def describe_branch(branch):
    return {"id": branch.id, "name": branch.name, "address": branch.address}


def read_new_branch_fields():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Send the branch as JSON with a name and an address.")
    name = body.get("name")
    address = body.get("address")
    if not isinstance(name, str) or not isinstance(address, str):
        abort(400, "The branch needs a name and an address.")
    name = name.strip()
    address = address.strip()
    if len(name) < 1 or len(name) > 50:
        abort(400, "The branch name must be 1 to 50 letters.")
    if len(address) < 1 or len(address) > 255:
        abort(400, "The branch address must be 1 to 255 letters.")
    return name, address


@blueprint.get("/api/branches")
def list_branches():
    with open_database_session() as session:
        get_logged_in_user(session)
        branches = session.scalars(select(Branch).order_by(Branch.name))
        return jsonify([describe_branch(branch) for branch in branches])


@blueprint.post("/api/branches")
def create_branch():
    with open_database_session() as session:
        require_admin_user(session)
        name, address = read_new_branch_fields()
        branch = Branch(name=name, address=address)
        session.add(branch)
        try:
            session.commit()
        except IntegrityError:
            abort(400, "A branch with this name already exists.")
        return jsonify(describe_branch(branch)), 201

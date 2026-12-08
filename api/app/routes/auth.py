from flask import Blueprint, abort, jsonify, request
from sqlalchemy import select

from app.database import open_database_session
from app.models.user import User
from app.security import create_login_token, verify_user_password

blueprint = Blueprint("auth", __name__)


@blueprint.post("/api/login")
def login():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Send the username and password as JSON.")

    username = body.get("username")
    password = body.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        abort(400, "Username and password must be strings.")

    with open_database_session() as session:
        user = session.scalar(select(User).where(User.username == username))
        if user is None or user.is_deleted:
            abort(401, "Invalid username or password.")

        if not verify_user_password(password, user.password_hash):
            abort(401, "Invalid username or password.")

        return jsonify({
            "token": create_login_token(user.id),
            "role": user.role,
            "branch_id": user.branch_id,
        })

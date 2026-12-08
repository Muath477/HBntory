from flask import Blueprint, abort, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import open_database_session
from app.deps import require_admin_user
from app.models.branch import Branch
from app.models.user import User
from app.security import hash_user_password

blueprint = Blueprint("users", __name__)


def describe_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "branch_id": user.branch_id,
    }


def read_user_fields(session: Session, *, creating: bool) -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Send the user details as JSON.")

    fields = {}
    if creating or "username" in body:
        username = body.get("username")
        if not isinstance(username, str) or not 1 <= len(username.strip()) <= 50:
            abort(400, "Username must be between 1 and 50 characters.")
        username = username.strip()
        if username.casefold() == "admin":
            abort(400, "This username is reserved.")
        fields["username"] = username

    if creating or "branch_id" in body:
        branch_id = body.get("branch_id")
        if type(branch_id) is not int or branch_id <= 0:
            abort(400, "Branch ID must be a positive integer.")
        if session.get(Branch, branch_id) is None:
            abort(404, "Branch not found.")
        fields["branch_id"] = branch_id

    if creating or "password" in body:
        password = body.get("password")
        if not isinstance(password, str):
            abort(400, "Password must be a string.")
        try:
            fields["password_hash"] = hash_user_password(password)
        except ValueError as error:
            abort(400, str(error))

    if not fields:
        abort(400, "Provide a username, password, or branch ID.")

    return fields


def get_common_user(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if user is None or user.is_deleted:
        abort(404, "User not found.")
    if user.role != "common":
        abort(403, "The admin account cannot be managed here.")
    return user


def save_user_changes(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        abort(400, "The username is already in use or the branch is invalid.")


@blueprint.get("/api/users")
def list_users():
    with open_database_session() as session:
        require_admin_user(session)
        users = session.scalars(
            select(User).where(User.is_deleted.is_(False)).order_by(User.username)
        )
        return jsonify([describe_user(user) for user in users])


@blueprint.post("/api/users")
def create_common_user():
    with open_database_session() as session:
        require_admin_user(session)
        fields = read_user_fields(session, creating=True)
        user = User(role="common", **fields)
        session.add(user)
        save_user_changes(session)
        return jsonify(describe_user(user)), 201


@blueprint.patch("/api/users/<int:user_id>")
def update_user(user_id: int):
    with open_database_session() as session:
        require_admin_user(session)
        user = get_common_user(session, user_id)
        fields = read_user_fields(session, creating=False)
        for field, value in fields.items():
            setattr(user, field, value)
        save_user_changes(session)
        return jsonify(describe_user(user))


@blueprint.delete("/api/users/<int:user_id>")
def soft_delete_user(user_id: int):
    with open_database_session() as session:
        require_admin_user(session)
        user = get_common_user(session, user_id)
        user.is_deleted = True
        save_user_changes(session)
        return "", 204

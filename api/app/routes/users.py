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
        fields["username"] = validate_username(body.get("username"))
    if creating or "branch_id" in body:
        fields["branch_id"] = validate_branch_id(session, body.get("branch_id"))
    if creating or "password" in body:
        fields["password_hash"] = hash_submitted_password(body.get("password"))
    if not fields:
        abort(400, "Provide a username, password, or branch ID.")
    return fields


def validate_username(username: object) -> str:
    if not isinstance(username, str) or not 1 <= len(username.strip()) <= 50:
        abort(400, "Username must be between 1 and 50 characters.")
    username = username.strip()
    if username.casefold() == "admin":
        abort(400, "This username is reserved.")
    return username


def validate_branch_id(session: Session, branch_id: object) -> int:
    if type(branch_id) is not int or branch_id <= 0:
        abort(400, "Branch ID must be a positive integer.")
    if session.get(Branch, branch_id) is None:
        abort(404, "Branch not found.")
    return branch_id


def hash_submitted_password(password: object) -> str:
    if not isinstance(password, str):
        abort(400, "Password must be a string.")
    try:
        return hash_user_password(password)
    except ValueError as error:
        abort(400, str(error))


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

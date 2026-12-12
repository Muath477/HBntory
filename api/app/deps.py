import os
from hmac import compare_digest

from flask import abort, request
from sqlalchemy.orm import Session

from app.models.user import User
from app.security import read_login_token


def get_logged_in_user(session: Session) -> User:
    authorization = request.headers.get("Authorization", "")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        abort(401, "Login required.")

    user_id = read_login_token(parts[1])
    if user_id is None:
        abort(401, "Invalid or expired token.")

    user = session.get(User, user_id)
    if user is None or user.is_deleted:
        abort(401, "User account unavailable.")

    return user


def require_admin_user(session: Session) -> User:
    user = get_logged_in_user(session)
    if user.role != "admin":
        abort(403, "Admin access required.")

    return user


def require_common_user(session: Session) -> User:
    user = get_logged_in_user(session)
    if user.role != "common" or user.branch_id is None:
        abort(403, "Branch user access required.")

    return user


def require_service_api_key() -> None:
    api_key = request.headers.get("X-API-Key", "")
    expected_key = os.environ.get("SERVICE_API_KEY", "")
    if not expected_key or not api_key:
        abort(401, "Invalid service API key.")

    if not compare_digest(api_key.encode("utf-8"), expected_key.encode("utf-8")):
        abort(401, "Invalid service API key.")

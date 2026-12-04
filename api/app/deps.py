import os
from hmac import compare_digest

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import open_database_session
from app.models.user import User
from app.security import read_login_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_logged_in_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(open_database_session),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Login required.")

    user_id = read_login_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")

    user = session.get(User, user_id)
    if user is None or user.is_deleted:
        raise HTTPException(status_code=401, detail="User account unavailable.")

    return user


def require_admin_user(user: User = Depends(get_logged_in_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")

    return user


def require_common_user(user: User = Depends(get_logged_in_user)) -> User:
    if user.role != "common" or user.branch_id is None:
        raise HTTPException(status_code=403, detail="Branch user access required.")

    return user


def require_service_api_key(
    api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    expected_key = os.environ.get("SERVICE_API_KEY")
    if not expected_key or not api_key:
        raise HTTPException(status_code=401, detail="Invalid service API key.")

    if not compare_digest(api_key.encode("utf-8"), expected_key.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid service API key.")

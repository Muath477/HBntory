from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import open_database_session
from app.models.user import User
from app.security import create_login_token, verify_user_password

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/api/login")
def login(
    request: LoginRequest,
    session: Session = Depends(open_database_session),
):
    user = session.scalar(select(User).where(User.username == request.username))
    if user is None or user.is_deleted:
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    if not verify_user_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    return {
        "token": create_login_token(user.id),
        "role": user.role,
        "branch_id": user.branch_id,
    }

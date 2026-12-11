import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.security import hash_user_password


def insert_admin_user(session: Session) -> None:
    admin = session.scalar(select(User).where(User.username == "admin"))
    if admin is not None:
        if admin.role != "admin" or admin.is_deleted:
            raise RuntimeError("The admin account is invalid")
        return

    password = os.environ["ADMIN_PASSWORD"]
    session.add(
        User(
            username="admin",
            password_hash=hash_user_password(password),
            role="admin",
            branch_id=None,
        )
    )

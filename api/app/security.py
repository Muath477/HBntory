import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

TOKEN_ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=1)


def hash_user_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    if not 1 <= len(password_bytes) <= 72:
        raise ValueError("Password must be between 1 and 72 bytes")

    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return password_hash.decode("ascii")


def verify_user_password(password: str, password_hash: str) -> bool:
    password_bytes = password.encode("utf-8")
    if not 1 <= len(password_bytes) <= 72:
        return False

    return bcrypt.checkpw(password_bytes, password_hash.encode("ascii"))


def create_login_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + TOKEN_LIFETIME
    claims = {"sub": str(user_id), "exp": expires_at}

    return jwt.encode(
        claims,
        os.environ["SECRET_KEY"],
        algorithm=TOKEN_ALGORITHM,
    )


def read_login_token(token: str) -> int | None:
    try:
        claims = jwt.decode(
            token,
            os.environ["SECRET_KEY"],
            algorithms=[TOKEN_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None

    return user_id if user_id > 0 else None

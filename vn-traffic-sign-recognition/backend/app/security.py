from __future__ import annotations

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from backend.app.config import get_settings

ALGO = "HS256"


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8")[:72], bcrypt.gensalt()).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode("utf-8")[:72], hashed.encode())
    except ValueError:
        return False


def create_token(user_id: int, role: str) -> str:
    s = get_settings()
    exp = datetime.now(UTC) + timedelta(minutes=s.token_minutes)
    return jwt.encode({"sub": str(user_id), "role": role, "exp": exp}, s.secret_key, algorithm=ALGO)


def decode_token(token: str) -> dict | None:
    """Trả payload nếu token hợp lệ; None nếu sai chữ ký, hết hạn, thiếu exp/sub hoặc sub không phải mã người dùng (QA-01)."""
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGO], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        return None
    sub = payload.get("sub")
    return payload if isinstance(sub, str) and sub.isdecimal() else None

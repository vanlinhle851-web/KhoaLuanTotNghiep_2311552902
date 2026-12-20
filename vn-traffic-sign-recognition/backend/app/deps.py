from __future__ import annotations

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.errors import AppError, forbidden
from backend.app.models import AuditLog, User
from backend.app.security import decode_token


def user_from_token(token: str | None, db: Session) -> User:
    payload = decode_token(token) if token else None
    if not payload:
        raise AppError(401, "UNAUTHENTICATED", "Phiên đăng nhập không hợp lệ hoặc đã hết hạn")
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise AppError(401, "UNAUTHENTICATED", "Tài khoản không tồn tại hoặc đã bị khoá")
    return user


def current_user(request: Request, authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    token = authorization[7:] if authorization and authorization.lower().startswith("bearer ") else None
    user = user_from_token(token, db)
    request.state.user_id = user.id            # cho dòng log truy cập (BE-02)
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise forbidden("Chức năng chỉ dành cho quản trị viên")
    return user


def audit(db: Session, user: User | None, action: str, target: str = "", detail: str = "") -> None:
    db.add(AuditLog(user_id=user.id if user else None, action=action, target=target, detail=detail))

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.deps import audit, current_user, require_admin
from backend.app.errors import AppError, bad_request, not_found
from backend.app.models import User
from backend.app.schemas import LoginIn, RegisterIn, TokenOut, UserOut, UserPatch
from backend.app.security import create_token, hash_password, verify_password

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    # BR-IAM-01: tên đăng nhập duy nhất, không phân biệt hoa thường
    if db.scalar(select(User).where(func.lower(User.username) == body.username.lower())):
        raise AppError(409, "USERNAME_TAKEN", "Tên đăng nhập đã tồn tại")
    user = User(username=body.username, full_name=body.full_name.strip(), password_hash=hash_password(body.password), role="user")
    db.add(user)
    try:
        db.flush()
    except IntegrityError as e:                 # race giữa bước kiểm tra và INSERT (F-10)
        db.rollback()
        raise AppError(409, "USERNAME_TAKEN", "Tên đăng nhập đã tồn tại") from e
    audit(db, user, "auth.register", f"user:{user.id}")
    db.commit()
    return TokenOut(access_token=create_token(user.id, user.role), user=UserOut.model_validate(user))


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(func.lower(User.username) == body.username.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        # F-12 / FR-014: ghi vết đăng nhập sai (không ghi mật khẩu); cùng một thông báo cho sai tên hay sai mật khẩu
        audit(db, user, "auth.login_failed", f"username:{body.username[:50]}")
        db.commit()
        raise AppError(401, "INVALID_CREDENTIALS", "Sai tên đăng nhập hoặc mật khẩu")
    if not user.is_active:                      # BR-IAM-03
        raise AppError(403, "ACCOUNT_LOCKED", "Tài khoản đã bị khoá")
    audit(db, user, "auth.login", f"user:{user.id}")
    db.commit()
    return TokenOut(access_token=create_token(user.id, user.role), user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.get("/admin/users")
def list_users(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), q: str = "",
               db: Session = Depends(get_db), _: User = Depends(require_admin)):
    stmt = select(User)
    if q:
        stmt = stmt.where(User.username.ilike(f"%{q}%") | User.full_name.ilike(f"%{q}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(User.id).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [UserOut.model_validate(u) for u in rows], "total": total, "page": page, "page_size": page_size}


@router.patch("/admin/users/{user_id}", response_model=UserOut)
def patch_user(user_id: int, body: UserPatch, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    if body.role is None and body.is_active is None:
        raise AppError(422, "VALIDATION_ERROR", "Dữ liệu gửi lên không hợp lệ",
                       [{"field": "", "message": "Cần ít nhất một trong hai trường: role, is_active"}])   # F-13
    user = db.get(User, user_id)
    if not user:
        raise not_found("người dùng")
    # BR-IAM-04: admin không tự khoá / tự hạ quyền chính mình (tránh mất quyền quản trị cuối cùng)
    if user.id == admin.id and (body.is_active is False or (body.role and body.role != "admin")):
        raise bad_request("CANNOT_MODIFY_SELF", "Không thể tự khoá hoặc tự hạ quyền tài khoản đang đăng nhập")
    if body.role is not None:
        user.role = body.role
    if body.is_active is not None:
        user.is_active = body.is_active
    audit(db, admin, "admin.user.update", f"user:{user.id}", body.model_dump_json(exclude_none=True))
    db.commit()
    return user

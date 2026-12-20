"""Lược đồ dữ liệu (SQLAlchemy 2). Thời gian lưu UTC."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def as_utc(dt: datetime | None) -> datetime | None:
    """CSDL lưu UTC không kèm múi giờ; khi trả ra API gắn lại UTC để client không hiểu nhầm thành giờ địa phương."""
    return dt.replace(tzinfo=UTC) if dt is not None and dt.tzinfo is None else dt


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role in ('admin','user')", name="ck_users_role"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100), default="")
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(10), default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class DetectionRun(Base):
    """Một lượt nhận diện trên một ảnh bằng một model."""
    __tablename__ = "detection_runs"
    __table_args__ = (CheckConstraint("kind in ('image','compare','snapshot')", name="ck_runs_kind"),
                      CheckConstraint("review_status in ('auto','needs_review','reviewed')", name="ck_runs_review"),
                      Index("ix_runs_user_created", "user_id", "created_at"),
                      # id không tái sử dụng sau khi xoá (link/bộ đệm ảnh cũ không trỏ sang lượt khác). Chỉ áp dụng cho CSDL
                      # tạo mới: create_all không sửa bảng đã có.
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10), default="image")
    compare_group: Mapped[str | None] = mapped_column(String(36), index=True, default=None)
    model_id: Mapped[str] = mapped_column(String(80), index=True)
    model_version: Mapped[str] = mapped_column(String(80), default="")
    image_path: Mapped[str] = mapped_column(String(300))
    image_name: Mapped[str] = mapped_column(String(200), default="")
    image_w: Mapped[int] = mapped_column(Integer)
    image_h: Mapped[int] = mapped_column(Integer)
    conf: Mapped[float] = mapped_column(Float)
    iou: Mapped[float] = mapped_column(Float)
    n_detections: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    review_status: Mapped[str] = mapped_column(String(15), default="auto")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    items: Mapped[list[DetectionItem]] = relationship(back_populates="run", cascade="all, delete-orphan", order_by="DetectionItem.score.desc()")
    user: Mapped[User] = relationship()


class DetectionItem(Base):
    __tablename__ = "detection_items"
    __table_args__ = (CheckConstraint("feedback is null or feedback in ('correct','wrong')", name="ck_items_feedback"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("detection_runs.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[int] = mapped_column(Integer, index=True)
    class_code: Mapped[str] = mapped_column(String(30))
    score: Mapped[float] = mapped_column(Float)
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    trusted: Mapped[bool] = mapped_column(Boolean, default=True)      # score >= ngưỡng tự chấp nhận
    feedback: Mapped[str | None] = mapped_column(String(10), default=None)
    run: Mapped[DetectionRun] = relationship(back_populates="items")


class ModelSetting(Base):
    """Trạng thái vận hành của model trong registry (bật/tắt, mặc định) do admin quản lý."""
    __tablename__ = "model_settings"
    model_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(50), index=True)
    target: Mapped[str] = mapped_column(String(100), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

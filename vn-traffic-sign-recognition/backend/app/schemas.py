from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from backend.app.models import as_utc


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(default="", max_length=100)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:            # BR-IAM-02
        if not (any(c.isalpha() for c in v) and any(c.isdigit() for c in v)):
            raise ValueError("Mật khẩu phải có cả chữ và số")
        return v


class LoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    @field_serializer("created_at")
    def _utc(self, v: datetime) -> str:
        return as_utc(v).isoformat()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserPatch(BaseModel):
    role: str | None = Field(default=None, pattern="^(admin|user)$")
    is_active: bool | None = None


class ModelPatch(BaseModel):
    enabled: bool | None = None
    is_default: bool | None = None


class FeedbackIn(BaseModel):
    feedback: str | None = Field(default=None, pattern="^(correct|wrong)$")


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    class_id: int
    class_code: str
    score: float
    x1: float
    y1: float
    x2: float
    y2: float
    trusted: bool
    feedback: str | None


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    id: int
    user_id: int
    username: str | None = None
    kind: str
    compare_group: str | None
    model_id: str
    model_version: str
    image_name: str
    image_w: int
    image_h: int
    conf: float
    iou: float
    n_detections: int
    latency_ms: float
    review_status: str
    created_at: datetime
    image_url: str | None = None
    items: list[ItemOut] = []

    @field_serializer("created_at")
    def _utc(self, v: datetime) -> str:
        return as_utc(v).isoformat()


class Page(BaseModel):
    items: list
    total: int
    page: int
    page_size: int

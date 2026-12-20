"""Kiểm thử lược đồ ở TẦNG CSDL (bỏ qua service): khoá chính/ngoại, UNIQUE, CHECK, CASCADE / SET NULL.

Dùng một SQLite trong bộ nhớ riêng, tạo bằng đúng `Base.metadata` + cùng hàm `_make_engine` của ứng dụng
(bật PRAGMA foreign_keys), để chứng minh ràng buộc được CSDL thực thi chứ không chỉ do mã Python.
"""
from __future__ import annotations

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db import Base, _make_engine
from backend.app.models import AuditLog, DetectionItem, DetectionRun, ModelSetting, User


@pytest.fixture()
def db():
    eng = _make_engine("sqlite://")
    Base.metadata.create_all(eng)
    with Session(eng) as s:
        yield s
    eng.dispose()


def _user(db, name="u1", role="user"):
    u = User(username=name, password_hash="x", role=role)
    db.add(u)
    db.commit()
    return u


def _run(db, user, **kw):
    r = DetectionRun(user_id=user.id, model_id="m", image_path="uploads/a.jpg", image_w=10, image_h=10, conf=0.25, iou=0.7, **kw)
    db.add(r)
    db.commit()
    return r


def test_tables_keys_and_indexes_exist(db):
    insp = inspect(db.bind)
    assert set(insp.get_table_names()) == {"users", "detection_runs", "detection_items", "model_settings", "audit_logs"}
    assert insp.get_pk_constraint("model_settings")["constrained_columns"] == ["model_id"]
    fks = {(f["constrained_columns"][0], f["referred_table"], f["options"].get("ondelete")) for f in insp.get_foreign_keys("detection_runs")}
    assert ("user_id", "users", "CASCADE") in fks
    idx = {i["name"]: i["column_names"] for i in insp.get_indexes("detection_runs")}
    assert idx["ix_runs_user_created"] == ["user_id", "created_at"]
    assert {i["name"] for i in insp.get_indexes("detection_items")} >= {"ix_detection_items_run_id", "ix_detection_items_class_id"}


def test_username_unique(db):
    _user(db, "dup")
    db.add(User(username="dup", password_hash="x"))
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.parametrize("model, field, bad", [
    ("user", "role", "superuser"),
    ("run", "kind", "video"),
    ("run", "review_status", "approved"),
    ("item", "feedback", "maybe"),
])
def test_check_constraints_reject_invalid_values(db, model, field, bad):
    u = _user(db)
    if model == "user":
        u.role = bad
    elif model == "run":
        r = _run(db, u)
        setattr(r, field, bad)
    else:
        r = _run(db, u)
        db.add(DetectionItem(run_id=r.id, class_id=0, class_code="W.224", score=0.9, x1=0, y1=0, x2=1, y2=1, feedback=bad))
    with pytest.raises(IntegrityError):
        db.commit()


def test_foreign_key_enforced(db):
    db.add(DetectionRun(user_id=999, model_id="m", image_path="p", image_w=1, image_h=1, conf=0.25, iou=0.7))
    with pytest.raises(IntegrityError):
        db.commit()


def test_delete_user_cascades_runs_items_but_keeps_audit(db):
    u = _user(db)
    r = _run(db, u)
    db.add(DetectionItem(run_id=r.id, class_id=0, class_code="W.224", score=0.9, x1=0, y1=0, x2=1, y2=1))
    db.add_all([AuditLog(user_id=u.id, action="auth.login"), ModelSetting(model_id="m", updated_by=u.id)])
    db.commit()
    db.execute(User.__table__.delete().where(User.id == u.id))       # xoá ở tầng SQL: kiểm ON DELETE của CSDL
    db.commit()
    db.expire_all()
    assert db.query(DetectionRun).count() == 0 and db.query(DetectionItem).count() == 0
    assert db.query(AuditLog).one().user_id is None
    assert db.get(ModelSetting, "m").updated_by is None

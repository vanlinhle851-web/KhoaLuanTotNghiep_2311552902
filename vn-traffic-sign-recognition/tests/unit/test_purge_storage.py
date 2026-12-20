"""scripts/purge_storage.py (docs/14 mục 2): xoá lượt nhận diện + ảnh tải lên, giữ tài khoản và CSDL; chỉ đụng tới <storage>/uploads."""
from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine

from backend.app import models  # noqa: F401  (đăng ký bảng vào Base.metadata)
from backend.app.db import Base

_spec = importlib.util.spec_from_file_location("purge_storage", Path(__file__).parents[2] / "scripts" / "purge_storage.py")
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)


def _setup(tmp: Path) -> tuple[Path, Path]:
    db, storage = tmp / "app.db", tmp / "storage"
    Base.metadata.create_all(create_engine(f"sqlite:///{db.as_posix()}"))
    (storage / "uploads" / "202612").mkdir(parents=True)
    (storage / "uploads" / "202612" / "a.jpg").write_bytes(b"x")
    (storage / "keep.txt").write_text("không thuộc uploads", encoding="utf-8")
    with sqlite3.connect(db) as c:
        c.execute("insert into users (id, username, full_name, password_hash, role, is_active, created_at) "
                  "values (1, 'demo', 'Demo', 'h', 'user', 1, '2026-12-06 00:00:00')")
        c.execute("insert into detection_runs (id, user_id, kind, model_id, model_version, image_path, image_name, image_w, image_h, "
                  "conf, iou, n_detections, latency_ms, review_status, created_at) values "
                  "(1, 1, 'image', 'm', 'v', 'uploads/202612/a.jpg', 'a.jpg', 10, 10, 0.25, 0.7, 1, 1.0, 'auto', '2026-12-06 00:00:00')")
        c.execute("insert into detection_items (run_id, class_id, class_code, score, x1, y1, x2, y2, trusted) "
                  "values (1, 0, 'P.102', 0.9, 0, 0, 5, 5, 1)")
        c.execute("insert into audit_logs (user_id, action, target, detail, created_at) values (null, 'auth.login_failed', '', '', "
                  "'2026-12-06 00:00:00')")
    return db, storage


def test_plan_is_read_only(tmp_path):
    db, storage = _setup(tmp_path)
    assert ps.plan(db, storage) == {"detection_runs": 1, "detection_items": 1, "audit_logs": 1, "upload_files": 1}
    assert ps.plan(db, storage)["detection_runs"] == 1 and (storage / "uploads" / "202612" / "a.jpg").exists()


def test_purge_removes_runs_and_uploads_keeps_users_db_and_other_files(tmp_path):
    db, storage = _setup(tmp_path)
    r = ps.purge(db, storage)
    assert r["removed_files"] == 1 and r["after"]["detection_runs"] == 0 and r["after"]["detection_items"] == 0
    assert r["after"]["upload_files"] == 0 and db.exists() and (storage / "keep.txt").exists()
    with sqlite3.connect(db) as c:
        assert c.execute("select count(*) from users").fetchone()[0] == 1
        actions = [a for (a,) in c.execute("select action from audit_logs order by id")]
    assert actions == ["auth.login_failed", "storage.purge"]          # mặc định giữ nhật ký, thêm một dòng ghi việc dọn


def test_purge_with_audit_clears_log_but_records_the_purge(tmp_path):
    db, storage = _setup(tmp_path)
    ps.purge(db, storage, audit=True)
    with sqlite3.connect(db) as c:
        assert [a for (a,) in c.execute("select action from audit_logs")] == ["storage.purge"]

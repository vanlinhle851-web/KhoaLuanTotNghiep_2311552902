"""QA-01 giai đoạn C: lấp các vế còn thiếu test trong ma trận truy vết (docs/reports/quality-gate-2026-12-06-traceability.md).

FR-010 vai trò mặc định + không nhận trường role từ client (OWASP API3) · FR-011 thời hạn token · NFR-007 băm mật khẩu có salt ·
FR-090 trường health · FR-030/032 hộp trong ảnh, điểm ≥ ngưỡng, ảnh không có biển, cạnh 4097 px · NFR-008 tên file do server sinh ·
NFR-014 log không chứa mật khẩu/token/nội dung ảnh · FR-070/NFR-006 API trả đúng từng chữ số của summary.json, thiếu file → 404.
"""
from __future__ import annotations

import base64
import json
import logging
import re
import time

import cv2
import numpy as np

from backend.app.config import get_settings
from backend.app.db import SessionLocal
from backend.app.models import AuditLog, DetectionRun, User
from backend.app.security import decode_token
from vntsr import __version__

API = "/api/v1"


def _register(client, username: str, password: str = "Khac@12345", **extra) -> dict:
    r = client.post(f"{API}/auth/register", json={"username": username, "password": password, "full_name": "QA", **extra})
    assert r.status_code == 201, r.text
    return r.json()


# ---------------------------------------------------------------- FR-010 · FR-011 · NFR-007
def test_FR010_new_account_is_user_and_client_cannot_choose_role(client):
    body = _register(client, "qa_role_try", role="admin", is_active=True)
    assert body["user"]["role"] == "user"
    hdr = {"Authorization": f"Bearer {body['access_token']}"}
    assert client.get(f"{API}/auth/me", headers=hdr).json()["role"] == "user"
    assert client.get(f"{API}/admin/users", headers=hdr).status_code == 403


def test_FR011_token_lifetime_matches_config(client):
    body = _register(client, "qa_token_life")
    exp = decode_token(body["access_token"])["exp"]
    assert abs(exp - time.time() - get_settings().token_minutes * 60) < 120


def test_NFR007_passwords_are_bcrypt_hashed_with_per_user_salt(client):
    pw = "TrungNhau@123"
    _register(client, "qa_salt_a", pw)
    _register(client, "qa_salt_b", pw)
    with SessionLocal() as db:
        a, b = (db.query(User).filter(User.username == n).one().password_hash for n in ("qa_salt_a", "qa_salt_b"))
    assert pw not in a and a.startswith("$2") and a != b                  # bcrypt, cùng mật khẩu khác hash


# ---------------------------------------------------------------- FR-090
def test_FR090_health_reports_version_and_model_counts(client):
    body = client.get(f"{API}/health").json()
    assert body["version"] == __version__
    assert isinstance(body["models"], int) and body["models"] == 5        # registry giả trong conftest có 5 model
    assert isinstance(body["models_loaded"], list)


# ---------------------------------------------------------------- FR-030 · FR-032 · NFR-008
def test_FR030_boxes_inside_image_and_scores_not_below_threshold(client, demo, upload):
    run = client.post(f"{API}/detect", files=upload, data={"conf": "0.3"}, headers=demo).json()
    assert run["items"], run
    for it in run["items"]:
        x1, y1, x2, y2 = it["box"]
        assert 0 <= x1 < x2 <= run["image_w"] and 0 <= y1 < y2 <= run["image_h"]
        assert it["score"] >= run["conf"]


def test_FR032_image_without_signs_returns_empty_list(client, demo, upload):
    r = client.post(f"{API}/detect", files=upload, data={"conf": "0.95"}, headers=demo)
    run = r.json()
    assert r.status_code == 200 and run["n_detections"] == 0 and run["items"] == [] and run["review_status"] == "auto"


def test_FR032_long_side_over_limit_rejected(client, demo):
    png = cv2.imencode(".png", np.zeros((32, get_settings().max_image_side + 1, 3), np.uint8))[1].tobytes()
    r = client.post(f"{API}/detect", files={"image": ("dai.png", png, "image/png")}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_IMAGE_SIZE"


def test_NFR008_stored_file_name_is_generated_by_server(client, demo, jpeg_bytes):
    r = client.post(f"{API}/detect", files={"image": ("../../ten_cua_toi.png", jpeg_bytes, "image/jpeg")}, headers=demo)
    assert r.status_code == 200
    with SessionLocal() as db:
        path = db.get(DetectionRun, r.json()["id"]).image_path
    assert re.fullmatch(r"uploads/\d{6}/[0-9a-f]{32}\.jpg", path.replace("\\", "/")), path
    assert (get_settings().storage_dir / path).is_file()


# ---------------------------------------------------------------- NFR-014
def test_NFR014_logs_and_audit_hold_no_password_token_or_image(client, upload, caplog):
    pw = "MatKhauDeNhan@987"
    caplog.set_level(logging.DEBUG)
    token = _register(client, "qa_log_probe", pw)["access_token"]
    login = client.post(f"{API}/auth/login", json={"username": "qa_log_probe", "password": pw})
    client.post(f"{API}/auth/login", json={"username": "qa_log_probe", "password": pw + "sai"})
    hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.post(f"{API}/detect", files=upload, headers=hdr).status_code == 200
    jpeg_b64 = base64.b64encode(upload["image"][1][:48]).decode()[:32]
    assert "/api/v1/auth/login" in caplog.text and "/api/v1/detect" in caplog.text     # log thật sự đã được bắt
    for secret in (pw, token, login.json()["access_token"], "/9j/", jpeg_b64):
        assert secret not in caplog.text
    with SessionLocal() as db:
        details = " ".join(f"{a.action} {a.target} {a.detail}" for a in db.query(AuditLog).all())
    assert pw not in details and token not in details


# ---------------------------------------------------------------- FR-070 · NFR-006
def test_FR070_summary_served_digit_for_digit_and_404_when_absent(client, demo):
    f = get_settings().reports_dir / "summary.json"
    original = f.read_text(encoding="utf-8")
    exact = {"generated_at": "2026-12-06T15:40:40", "data_hash": "83fba4093c346c2303ba40404e1740706cfd1405",
             "experiments": [{"id": "E04_yolo11n", "val_map50_95": 0.47690123456789, "val_map50": 0.6931471805599453,
                              "duration_min": 35.123456789, "comparable": True}]}
    try:
        f.write_text(json.dumps(exact), encoding="utf-8")
        r = client.get(f"{API}/experiments/summary", headers=demo)
        assert r.status_code == 200 and r.json() == json.loads(f.read_text(encoding="utf-8"))
        f.unlink()
        r = client.get(f"{API}/experiments/summary", headers=demo)
        assert r.status_code == 404 and r.json()["error"]["code"] == "REPORT_NOT_READY"
    finally:
        f.write_text(original, encoding="utf-8")

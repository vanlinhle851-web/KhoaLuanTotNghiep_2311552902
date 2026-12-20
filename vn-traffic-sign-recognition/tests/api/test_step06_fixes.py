"""Test hồi quy cho các lỗi phát hiện ở step 06 (docs/business/BR_COVERAGE.md mục 4: F-01 … F-17)."""
from __future__ import annotations

import csv
import io
import json
import os
import threading

import numpy as np
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from backend.app import main as app_main
from backend.app.config import Settings, get_settings
from backend.app.db import SessionLocal
from backend.app.models import DetectionRun, ModelSetting, User
from backend.app.routers import auth as auth_router
from backend.app.routers import detect as detect_router
from backend.app.services import detection_service as ds
from vntsr.engines.base import Detection

API = "/api/v1"


def _register(client, username):
    r = client.post(f"{API}/auth/register", json={"username": username, "password": "Abc@12345", "full_name": username})
    assert r.status_code == 201, r.text
    body = r.json()
    return body["user"]["id"], {"Authorization": f"Bearer {body['access_token']}"}


def _models(client, admin):
    return {m["id"]: m for m in client.get(f"{API}/models", headers=admin).json()["items"]}


def _bump_mtime(path, seconds):
    st = path.stat()
    os.utime(path, (st.st_atime + seconds, st.st_mtime + seconds))


# ---------------------------------------------------------------- F-01 · BR-MDL-01 / BR-MDL-03
def test_F01_set_default_on_model_without_settings_row(client, admin):
    with SessionLocal() as db:
        db.query(ModelSetting).filter(ModelSetting.model_id == "fake_e").delete()
        db.commit()
    try:
        r = client.patch(f"{API}/admin/models/fake_e", json={"is_default": True}, headers=admin)
        assert r.status_code == 200, r.text                      # trước đây: 400 MODEL_DISABLED vì enabled=None
        assert r.json()["is_default"] and r.json()["enabled"]
    finally:
        assert client.patch(f"{API}/admin/models/fake_b", json={"is_default": True}, headers=admin).status_code == 200


def test_F01_registry_change_resyncs_without_restart(client, admin, demo, upload):
    reg_file = get_settings().registry_file
    original = reg_file.read_text(encoding="utf-8")
    reg = json.loads(original)
    (reg_file.parent / "fake_f.pt").write_bytes(b"fake")
    new_spec = {**reg["models"][0], "id": "fake_f", "name": "fake_f", "version": "fake_f-test", "recommended": False,
                "path": str(reg_file.parent / "fake_f.pt")}
    reg["models"] = [m for m in reg["models"] if m["id"] != "fake_b"] + [new_spec]    # model mặc định rời registry
    try:
        reg_file.write_text(json.dumps(reg), encoding="utf-8")
        _bump_mtime(reg_file, 10)
        ms = _models(client, admin)
        assert "fake_b" not in ms and ms["fake_f"]["enabled"] is True
        assert sum(m["is_default"] for m in ms.values()) == 1                   # BR-MDL-01 vẫn đúng, không cần khởi động lại
        r = client.post(f"{API}/detect", files=upload, headers=demo)            # trước đây: 503 MODEL_UNAVAILABLE
        assert r.status_code == 200 and r.json()["model_id"] != "fake_b"
        assert client.patch(f"{API}/admin/models/fake_f", json={"is_default": True}, headers=admin).status_code == 200
    finally:
        reg_file.write_text(original, encoding="utf-8")
        _bump_mtime(reg_file, 20)
        assert client.patch(f"{API}/admin/models/fake_b", json={"is_default": True}, headers=admin).status_code == 200
    assert _models(client, admin)["fake_b"]["is_default"]


# ---------------------------------------------------------------- F-02 · F-07 realtime
def test_F02_realtime_closes_when_account_locked(client, admin, jpeg_bytes, monkeypatch):
    monkeypatch.setattr(detect_router, "REALTIME_RECHECK_S", 0.0)
    uid, hdr = _register(client, "rt_lock_user")
    with client.websocket_connect(f"{API}/realtime?token={hdr['Authorization'][7:]}&model_id=fake_a") as ws:
        assert ws.receive_json()["type"] == "ready"
        ws.send_bytes(jpeg_bytes)
        assert ws.receive_json()["type"] == "result"
        assert client.patch(f"{API}/admin/users/{uid}", json={"is_active": False}, headers=admin).status_code == 200
        ws.send_bytes(jpeg_bytes)
        msg = ws.receive_json()
        assert msg["type"] == "error" and msg["code"] == "UNAUTHENTICATED"
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
        assert closed.value.code == 4401


def test_F02_realtime_closes_when_model_disabled(client, admin, demo, jpeg_bytes, monkeypatch):
    monkeypatch.setattr(detect_router, "REALTIME_RECHECK_S", 0.0)
    try:
        with client.websocket_connect(f"{API}/realtime?token={demo['Authorization'][7:]}&model_id=fake_d") as ws:
            assert ws.receive_json()["type"] == "ready"
            assert client.patch(f"{API}/admin/models/fake_d", json={"enabled": False}, headers=admin).status_code == 200
            ws.send_bytes(jpeg_bytes)
            assert ws.receive_json()["code"] == "MODEL_DISABLED"
            with pytest.raises(WebSocketDisconnect) as closed:
                ws.receive_json()
            assert closed.value.code == 4400
    finally:
        client.patch(f"{API}/admin/models/fake_d", json={"enabled": True}, headers=admin)


def test_F07_realtime_non_object_json_keeps_connection(client, demo, jpeg_bytes):
    with client.websocket_connect(f"{API}/realtime?token={demo['Authorization'][7:]}&model_id=fake_a") as ws:
        assert ws.receive_json()["type"] == "ready"
        for bad in ("[1]", '"x"', "42", "{khong phai json"):
            ws.send_text(bad)
            msg = ws.receive_json()
            assert msg["type"] == "error" and msg["code"] == "VALIDATION_ERROR", bad
        ws.send_bytes(jpeg_bytes)
        assert ws.receive_json()["type"] == "result"                            # kết nối vẫn sống


# ---------------------------------------------------------------- F-03 · F-11 history / CSV
@pytest.fixture()
def formula_upload(jpeg_bytes):
    return {"image": ('=HYPERLINK("http://x","bam").jpg', jpeg_bytes, "image/jpeg")}


def test_F03_csv_cells_starting_with_formula_are_escaped(client, formula_upload):
    _, hdr = _register(client, "csv_inject_user2")
    assert client.post(f"{API}/detect", files=formula_upload, headers=hdr).status_code == 200
    text = client.get(f"{API}/history/export.csv", headers=hdr).content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    assert rows and all(r["anh"].startswith("'=") for r in rows)
    assert all(not v.startswith(("=", "+", "-", "@")) for r in rows for v in r.values())


def test_F11_admin_mine_scope_for_export_and_stats(client, admin, demo, upload):
    assert client.post(f"{API}/detect", files=upload, headers=demo).status_code == 200
    assert client.post(f"{API}/detect", files=upload, headers=admin).status_code == 200
    rows = list(csv.DictReader(io.StringIO(client.get(f"{API}/history/export.csv", headers=admin,
                                                      params={"mine": True}).content.decode("utf-8-sig"))))
    assert rows and {r["nguoi_dung"] for r in rows} == {"admin"}
    st = client.get(f"{API}/stats/overview", headers=admin, params={"mine": True}).json()
    assert st["scope"] == "mine" and st["users"] is None
    assert client.get(f"{API}/stats/overview", headers=admin).json()["users"] >= 2


# ---------------------------------------------------------------- F-05 · F-14 lỗi hệ thống
def test_F05_unknown_api_path_is_json_404_even_with_spa(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>spa</title>", encoding="utf-8")
    s = Settings(_env_file=None, frontend_dist=tmp_path)
    monkeypatch.setattr(app_main, "get_settings", lambda: s)
    c = TestClient(app_main.create_app())                  # không chạy lifespan: chỉ kiểm định tuyến
    r = c.get(f"{API}/khong-ton-tai")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"
    page = c.get("/history/123")
    assert page.status_code == 200 and "text/html" in page.headers["content-type"]


def test_F14_unhandled_error_returns_envelope_without_internals():
    app = app_main.create_app()

    @app.get(f"{API}/_boom")
    def boom():
        raise RuntimeError("chi-tiet-noi-bo-khong-duoc-lo")

    r = TestClient(app, raise_server_exceptions=False).get(f"{API}/_boom", headers={"X-Request-ID": "req-f14"})
    assert r.status_code == 500
    err = r.json()["error"]
    assert err["code"] == "INTERNAL_ERROR" and err["details"]["request_id"] == "req-f14"
    assert "chi-tiet-noi-bo" not in r.text


def test_corrupt_summary_returns_503_not_500(client, demo):
    f = get_settings().reports_dir / "summary.json"
    original = f.read_text(encoding="utf-8")
    try:
        f.write_text('{"experiments": [', encoding="utf-8")                     # file ghi dở / hỏng
        r = client.get(f"{API}/experiments/summary", headers=demo)
        assert r.status_code == 503 and r.json()["error"]["code"] == "REPORT_NOT_READY"
    finally:
        f.write_text(original, encoding="utf-8")


# ---------------------------------------------------------------- F-09 · F-10 · F-13 validation
def test_F09_kind_snapshot_accepted_invalid_kind_422_BR_DET_07(client, demo, upload, jpeg_bytes):
    r = client.post(f"{API}/detect", files=upload, data={"kind": "snapshot"}, headers=demo)
    assert r.status_code == 200 and r.json()["kind"] == "snapshot"
    r = client.post(f"{API}/detect", files={"image": ("a.jpg", jpeg_bytes, "image/jpeg")}, data={"kind": "video"}, headers=demo)
    assert r.status_code == 422 and r.json()["error"]["details"][0]["field"] == "kind"


def test_F10_concurrent_register_same_username_gives_one_201_one_409(client, monkeypatch):
    barrier = threading.Barrier(2, timeout=10)
    real_hash = auth_router.hash_password

    def slow_hash(pw):                       # cả hai yêu cầu đều qua bước kiểm tra trùng rồi mới INSERT
        barrier.wait()
        return real_hash(pw)

    monkeypatch.setattr(auth_router, "hash_password", slow_hash)
    codes = []

    def reg(name):
        codes.append(client.post(f"{API}/auth/register", json={"username": name, "password": "Abc@12345"}).status_code)

    # Giới hạn đã biết (docs/database/README.md mục 2): UNIQUE ở CSDL phân biệt hoa thường, nên race giữa
    # 'abc' và 'ABC' chưa được CSDL chặn; ở đây kiểm trường hợp trùng hệt.
    threads = [threading.Thread(target=reg, args=("race_same",)) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    assert sorted(codes) == [201, 409]                                          # trước đây: 201 + 500


def test_F13_feedback_requires_field_null_clears(client, demo, upload):
    run = client.post(f"{API}/detect", files=upload, headers=demo).json()
    item = run["items"][0]["id"]
    url = f"{API}/history/{run['id']}/items/{item}"
    assert client.patch(url, json={"feedback": "wrong"}, headers=demo).status_code == 200
    r = client.patch(url, json={}, headers=demo)
    assert r.status_code == 422 and r.json()["error"]["details"][0]["field"] == "feedback"
    assert client.get(f"{API}/history/{run['id']}", headers=demo).json()["items"][0]["feedback"] == "wrong"
    r = client.patch(url, json={"feedback": None}, headers=demo)
    assert r.status_code == 200 and r.json()["items"][0]["feedback"] is None


def test_F13_patch_user_with_empty_body_is_rejected(client, admin):
    uid, _ = _register(client, "empty_patch_user")
    assert client.patch(f"{API}/admin/users/{uid}", json={}, headers=admin).status_code == 422


# ---------------------------------------------------------------- F-16 BR-DET-05 trên điểm đã lưu
def test_F16_trusted_flag_uses_stored_rounded_score():
    auto = get_settings().auto_accept_score
    just_below = auto - 0.00004                     # lưu thành 0.6 (4 chữ số)
    run = ds.build_run(User(id=1, username="u"), np.zeros((64, 64, 3), np.uint8), "a.jpg", "x.jpg",
                       {"id": "m", "version": "v"}, 0.25, 0.7, [Detection(2, just_below, (1.0, 1.0, 9.0, 9.0))], 5.0)
    item = run.items[0]
    assert item.score == round(auto, 4) and item.trusted is True and run.review_status == "auto"
    assert isinstance(run, DetectionRun)


# ---------------------------------------------------------------- F-08 · F-12 · F-16 (phần còn lại)
def test_F08_history_image_accepts_authorization_header(client, demo, upload):
    run = client.post(f"{API}/detect", files=upload, headers=demo).json()
    url = f"{API}/history/{run['id']}/image"
    r = client.get(url, headers=demo)
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert client.get(url, params={"token": demo["Authorization"][7:]}).status_code == 200     # thẻ <img> vẫn dùng được
    assert client.get(url).status_code == 401


def test_FR_014_failed_login_and_admin_actions_are_audited(client, admin):
    from backend.app.models import AuditLog

    with SessionLocal() as db:
        start = db.query(AuditLog).count()
    assert client.post(f"{API}/auth/login", json={"username": "demo", "password": "Sai-mat-khau-1"}).status_code == 401
    assert client.post(f"{API}/auth/login", json={"username": "khong_co_ai", "password": "x"}).status_code == 401
    assert client.patch(f"{API}/admin/models/fake_c", json={"enabled": True}, headers=admin).status_code == 200
    with SessionLocal() as db:
        rows = db.query(AuditLog).order_by(AuditLog.id).offset(start).all()
    actions = [r.action for r in rows]
    assert actions.count("auth.login_failed") == 2 and "admin.model.update" in actions
    failed = [r for r in rows if r.action == "auth.login_failed"]
    assert failed[0].user_id is not None and failed[1].user_id is None                         # tên có thật / không có thật
    assert all("Sai-mat-khau" not in (r.detail or "") for r in rows)                           # không bao giờ ghi mật khẩu


def test_F16_oversize_upload_rejected_before_full_read(client, demo, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_mb", 1)
    big = b"\xff\xd8" + b"0" * (1024 * 1024 + 10)
    r = client.post(f"{API}/detect", files={"image": ("to.jpg", big, "image/jpeg")}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "FILE_TOO_LARGE"

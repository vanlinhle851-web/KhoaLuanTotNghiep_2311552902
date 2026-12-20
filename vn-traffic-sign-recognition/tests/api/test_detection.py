"""MOD-03 Nhận diện ảnh, MOD-04 So sánh, MOD-05 Thời gian thực — BR-DET-01..06, BR-CMP-01, BR-RT-01."""
import pytest

from backend.app.config import get_settings

API = "/api/v1"


def test_detect_happy_path_persists_run(client, demo, upload):
    r = client.post(f"{API}/detect", files=upload, headers=demo)
    assert r.status_code == 200, r.text
    run = r.json()
    assert run["model_id"] == "fake_b"                       # model mặc định = model 'recommended' trong registry
    assert run["conf"] == 0.3                                # BR-DET-02: bỏ trống -> ngưỡng vận hành của model
    assert run["image_w"] == 960 and run["image_h"] == 540 and run["n_detections"] == 2
    assert run["model_version"] == "fake_b-test"
    codes = [i["class_code"] for i in run["items"]]
    assert codes == ["P.102", "P.130"] and run["items"][0]["name_vi"] == "Cấm đi ngược chiều"
    assert (get_settings().storage_dir / "uploads").exists()
    assert client.get(f"{API}/history/{run['id']}", headers=demo).json()["id"] == run["id"]
    img = client.get(f"{API}/history/{run['id']}/image", params={"token": demo["Authorization"][7:]})
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"


def test_BR_DET_05_trusted_flag_and_review_status(client, demo, upload):
    run = client.post(f"{API}/detect", files=upload, data={"conf": "0.3"}, headers=demo).json()
    assert [i["trusted"] for i in run["items"]] == [True, False]          # 0.91 >= 0.60, 0.45 < 0.60
    assert run["review_status"] == "needs_review"
    run2 = client.post(f"{API}/detect", files=upload, data={"conf": "0.8"}, headers=demo).json()
    assert run2["n_detections"] == 1 and run2["review_status"] == "auto"


def test_BR_DET_06_feedback_moves_run_to_reviewed(client, demo, upload):
    run = client.post(f"{API}/detect", files=upload, headers=demo).json()
    low = next(i for i in run["items"] if not i["trusted"])
    r = client.patch(f"{API}/history/{run['id']}/items/{low['id']}", json={"feedback": "wrong"}, headers=demo)
    assert r.status_code == 200 and r.json()["review_status"] == "reviewed"
    r = client.patch(f"{API}/history/{run['id']}/items/{low['id']}", json={"feedback": None}, headers=demo)
    assert r.json()["review_status"] == "needs_review"
    assert client.patch(f"{API}/history/{run['id']}/items/{low['id']}", json={"feedback": "maybe"}, headers=demo).status_code == 422
    assert client.patch(f"{API}/history/{run['id']}/items/999999", json={"feedback": "correct"}, headers=demo).status_code == 404


@pytest.mark.parametrize("content,ctype,code", [(b"day khong phai anh", "text/plain", "UNSUPPORTED_MEDIA"),
                                                (b"", "image/jpeg", "EMPTY_FILE"),
                                                (b"\xff\xd8 hong", "image/jpeg", "INVALID_IMAGE"),
                                                (b"__HON_10MB__", "image/png", "FILE_TOO_LARGE")],
                         ids=["sai-dinh-dang", "rong", "anh-hong", "qua-10MB"])
def test_BR_DET_01_invalid_uploads(client, demo, content, ctype, code):
    if content == b"__HON_10MB__":
        content = b"0" * (10 * 1024 * 1024 + 1)
    r = client.post(f"{API}/detect", files={"image": ("x", content, ctype)}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == code


def test_BR_DET_01_image_too_small(client, demo):
    import cv2
    import numpy as np

    tiny = cv2.imencode(".png", np.zeros((16, 16, 3), np.uint8))[1].tobytes()
    r = client.post(f"{API}/detect", files={"image": ("t.png", tiny, "image/png")}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_IMAGE_SIZE"


@pytest.mark.parametrize("field,value", [("conf", "0.04"), ("conf", "0.96"), ("iou", "0.05"), ("iou", "0.95")])
def test_BR_DET_02_threshold_out_of_range(client, demo, upload, field, value):
    r = client.post(f"{API}/detect", files=upload, data={field: value}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_THRESHOLD"


@pytest.mark.parametrize("value", ["0.05", "0.95"])
def test_BR_DET_02_threshold_boundaries_accepted(client, demo, upload, value):
    assert client.post(f"{API}/detect", files=upload, data={"conf": value}, headers=demo).status_code == 200


def test_BR_DET_03_unknown_model_404(client, demo, upload):
    r = client.post(f"{API}/detect", files=upload, data={"model_id": "khong_ton_tai"}, headers=demo)
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def test_BR_DET_03_disabled_model_rejected(client, demo, admin, upload):
    assert client.patch(f"{API}/admin/models/fake_e", json={"enabled": False}, headers=admin).status_code == 200
    r = client.post(f"{API}/detect", files=upload, data={"model_id": "fake_e"}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "MODEL_DISABLED"
    ids = [m["id"] for m in client.get(f"{API}/models", headers=demo).json()["items"]]
    assert "fake_e" not in ids                                               # user không thấy model đã tắt
    assert "fake_e" in [m["id"] for m in client.get(f"{API}/models", headers=admin).json()["items"]]
    client.patch(f"{API}/admin/models/fake_e", json={"enabled": True}, headers=admin)


@pytest.mark.parametrize("ids", ["fake_a", "fake_a,fake_a", "fake_a,fake_b,fake_c,fake_d,fake_e", ""])
def test_BR_CMP_01_model_count_must_be_2_to_4_distinct(client, demo, upload, ids):
    r = client.post(f"{API}/compare", files=upload, data={"model_ids": ids}, headers=demo)
    assert r.status_code in (400, 422)
    if r.status_code == 400:
        assert r.json()["error"]["code"] == "INVALID_MODEL_COUNT"


def test_compare_runs_share_group_and_image(client, demo, upload):
    r = client.post(f"{API}/compare", files=upload, data={"model_ids": "fake_a,fake_b,fake_c"}, headers=demo)
    assert r.status_code == 200, r.text
    body = r.json()
    assert [x["model_id"] for x in body["runs"]] == ["fake_a", "fake_b", "fake_c"]
    assert {x["compare_group"] for x in body["runs"]} == {body["compare_group"]}
    assert all(x["kind"] == "compare" for x in body["runs"])
    # xoá từng lượt: ảnh dùng chung chỉ mất khi lượt cuối bị xoá
    from backend.app.db import SessionLocal
    from backend.app.models import DetectionRun

    with SessionLocal() as db:
        rel = db.get(DetectionRun, body["runs"][0]["id"]).image_path
    path = get_settings().storage_dir / rel
    for x in body["runs"]:
        assert path.exists()
        assert client.delete(f"{API}/history/{x['id']}", headers=demo).status_code == 204
    assert not path.exists()


def test_compare_isolates_failing_model_FR_040(client, demo, upload, monkeypatch):
    """FR-040 / GAP-01: một model lỗi không làm mất kết quả model khác; tất cả lỗi -> 5xx, không ghi gì, không file mồ côi."""
    from backend.app.errors import AppError
    from backend.app.services.model_service import model_service

    real = model_service.predict
    broken = {"fake_b"}

    def flaky(spec, img, conf, iou):
        if spec["id"] in broken:
            raise AppError(500, "INFERENCE_FAILED", "lỗi giả lập")
        return real(spec, img, conf, iou)

    monkeypatch.setattr(model_service, "predict", flaky)
    uploads = get_settings().storage_dir / "uploads"

    def snapshot():
        files = set(uploads.rglob("*.jpg")) if uploads.exists() else set()
        return files, client.get(f"{API}/history", headers=demo).json()["total"]

    files0, total0 = snapshot()
    r = client.post(f"{API}/compare", files=upload, data={"model_ids": "fake_a,fake_b,fake_c"}, headers=demo)
    assert r.status_code == 200, r.text
    body = r.json()
    assert [x["model_id"] for x in body["runs"]] == ["fake_a", "fake_c"]
    assert body["errors"] == [{"model_id": "fake_b", "code": "INFERENCE_FAILED", "message": "lỗi giả lập"}]
    files1, total1 = snapshot()
    assert total1 == total0 + 2 and len(files1 - files0) == 1          # hai lượt dùng chung MỘT ảnh

    broken.update({"fake_a", "fake_c"})
    r = client.post(f"{API}/compare", files=upload, data={"model_ids": "fake_a,fake_b,fake_c"}, headers=demo)
    assert r.status_code == 500 and r.json()["error"]["code"] == "INFERENCE_FAILED"
    assert snapshot() == (files1, total1)


def test_realtime_websocket_flow_BR_RT_01(client, demo, jpeg_bytes):
    token = demo["Authorization"][7:]
    before = client.get(f"{API}/history", headers=demo, params={"mine": True}).json()["total"]
    with client.websocket_connect(f"{API}/realtime?token={token}&model_id=fake_a&conf=0.3") as ws:
        assert ws.receive_json()["type"] == "ready"
        ws.send_bytes(jpeg_bytes)
        res = ws.receive_json()
        assert res["type"] == "result" and len(res["detections"]) == 2 and res["image_w"] == 960
        assert res["detections"][0]["class_code"] == "P.102" and res["detections"][1]["trusted"] is False
        ws.send_text('{"conf": 0.8}')
        assert ws.receive_json()["conf"] == 0.8
        ws.send_bytes(jpeg_bytes)
        assert len(ws.receive_json()["detections"]) == 1
        ws.send_bytes(b"khong phai anh")
        assert ws.receive_json()["code"] == "INVALID_IMAGE"
        ws.send_text('{"conf": 5}')
        assert ws.receive_json()["code"] == "INVALID_THRESHOLD"
    # BR-RT-01: khung thời gian thực không ghi vào lịch sử
    assert client.get(f"{API}/history", headers=demo, params={"mine": True}).json()["total"] == before


def test_realtime_rejects_bad_token(client):
    with client.websocket_connect(f"{API}/realtime?token=sai") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "error" and msg["code"] == "UNAUTHENTICATED"

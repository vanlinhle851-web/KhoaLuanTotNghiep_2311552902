"""Cấu hình test: CSDL SQLite tạm, thư mục lưu trữ tạm, registry giả với engine giả (không cần trọng số thật)."""
from __future__ import annotations

import json
import os
import pathlib
import tempfile

_TMP = pathlib.Path(tempfile.mkdtemp(prefix="vntsr_test_"))
(_TMP / "reports" / "data").mkdir(parents=True)
for _n in ("fake_a", "fake_b", "fake_c", "fake_d", "fake_e"):
    (_TMP / f"{_n}.pt").write_bytes(b"fake")
_REG = {"models": [{"id": n, "name": n, "arch": "Fake", "family": "fake", "format": "pytorch", "imgsz": 640, "source": "fine-tuned",
                    "path": str(_TMP / f"{n}.pt"), "version": f"{n}-test", "operating_conf": 0.3, "recommended": n == "fake_b",
                    "comparable": True} for n in ("fake_a", "fake_b", "fake_c", "fake_d", "fake_e")]}
(_TMP / "registry.json").write_text(json.dumps(_REG), encoding="utf-8")
(_TMP / "reports" / "summary.json").write_text(json.dumps({"experiments": [], "generated_at": "test"}), encoding="utf-8")
os.environ.update(VNTSR_DATABASE_URL=f"sqlite:///{(_TMP / 't.db').as_posix()}", VNTSR_STORAGE_DIR=str(_TMP / "storage"),
                  VNTSR_REGISTRY_FILE=str(_TMP / "registry.json"), VNTSR_REPORTS_DIR=str(_TMP / "reports"),
                  VNTSR_FRONTEND_DIST=str(_TMP / "no_dist"), VNTSR_SECRET_KEY="test-secret-key-for-pytest-only-32b", VNTSR_DEVICE="cpu",
                  VNTSR_ADMIN_PASSWORD="Admin@12345", VNTSR_DEMO_PASSWORD="Demo@12345")

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402
from backend.app.services.model_service import model_service  # noqa: E402
from vntsr.engines.base import Detection, Engine  # noqa: E402

TMP = _TMP


class FakeEngine(Engine):
    """Trả kết quả cố định: 1 biển điểm cao (P.102, 0.91) và 1 biển điểm thấp (P.130, 0.45)."""
    family = "fake"
    FIXED = [Detection(2, 0.91, (100.0, 100.0, 160.0, 160.0)), Detection(10, 0.45, (300.0, 200.0, 340.0, 240.0))]

    def predict(self, image_bgr, conf=0.25, iou=0.7, max_det=300):
        self.check_image(image_bgr)
        return [d for d in self.FIXED if d.score >= conf]


@pytest.fixture(scope="session", autouse=True)
def _fake_engines():
    model_service.engine = lambda spec: FakeEngine(spec["path"])      # type: ignore[method-assign]
    yield


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _login(client, username, password):
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin(client):
    return _login(client, "admin", "Admin@12345")


@pytest.fixture(scope="session")
def demo(client):
    return _login(client, "demo", "Demo@12345")


@pytest.fixture(scope="session")
def other(client):
    r = client.post("/api/v1/auth/register", json={"username": "other_user", "password": "Other@12345", "full_name": "Người khác"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def jpeg_bytes() -> bytes:
    img = np.full((540, 960, 3), 127, dtype=np.uint8)
    cv2.circle(img, (130, 130), 30, (0, 0, 255), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


@pytest.fixture()
def upload(jpeg_bytes):
    return {"image": ("anh_thu.jpg", jpeg_bytes, "image/jpeg")}

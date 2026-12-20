"""QA-01: giới hạn thân request trước khi FastAPI phân tích multipart (bước đó chạy TRƯỚC kiểm tra đăng nhập).

Trước bản sửa: POST /detect 200 MB không token được nhận + phân tích hết (3,3 s, ghi file tạm) rồi mới trả 401;
1001 file không token -> 400 "Too many files" (bằng chứng parser chạy trước xác thực).
"""
from __future__ import annotations

from backend.app.config import get_settings

API = "/api/v1"
B = "qa01boundary"


def _multipart(n_bytes: int) -> bytes:
    head = f'--{B}\r\nContent-Disposition: form-data; name="image"; filename="a.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()
    return head + b"\0" * n_bytes + f"\r\n--{B}--\r\n".encode()


def _limit() -> int:
    return (get_settings().max_upload_mb + 1) * 2**20


def test_oversized_body_rejected_before_parsing_without_login(client):
    r = client.post(f"{API}/detect", content=_multipart(_limit() + 1), headers={"Content-Type": f"multipart/form-data; boundary={B}"})
    assert r.status_code == 413 and r.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    assert r.headers["X-Content-Type-Options"] == "nosniff" and "Content-Security-Policy" in r.headers   # vẫn qua request_log


def test_chunked_body_without_content_length_is_counted(client):
    body = _multipart(_limit() + 1)

    def chunks():
        for i in range(0, len(body), 256 * 1024):
            yield body[i:i + 256 * 1024]

    r = client.post(f"{API}/detect", content=chunks(), headers={"Content-Type": f"multipart/form-data; boundary={B}"})
    assert r.status_code == 413 and r.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_body_within_limit_still_reaches_auth_and_upload_rules(client, demo):
    ctype = {"Content-Type": f"multipart/form-data; boundary={B}"}
    assert client.post(f"{API}/detect", content=_multipart(1024), headers=ctype).status_code == 401
    r = client.post(f"{API}/detect", content=_multipart(get_settings().max_upload_mb * 2**20 + 1), headers={**ctype, **demo})
    assert r.status_code == 400 and r.json()["error"]["code"] == "FILE_TOO_LARGE"           # quy tắc 10 MB của BR-DET-01 không đổi

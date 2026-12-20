"""QA-01 (OWASP API2 — xác thực): token hết hạn, sai chữ ký, alg=none, không có sub, user không tồn tại đều bị 401."""
from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from backend.app.config import get_settings

API = "/api/v1"


def _b64(d: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()


def _token(payload: dict, key: str | None = None) -> str:
    return jwt.encode(payload, key or get_settings().secret_key, algorithm="HS256")


def _future(minutes: int = 30) -> datetime:
    return datetime.now(UTC) + timedelta(minutes=minutes)


CASES = {
    "het_han": lambda: _token({"sub": "1", "role": "admin", "exp": datetime.now(UTC) - timedelta(seconds=5)}),
    "sai_chu_ky": lambda: _token({"sub": "1", "role": "admin", "exp": _future()}, key="khoa-khac-" + "x" * 32),
    "alg_none": lambda: f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64({'sub': '1', 'role': 'admin', 'exp': int(_future().timestamp())})}.",
    "thieu_sub": lambda: _token({"role": "admin", "exp": _future()}),           # từng gây 500 KeyError — đã sửa (QA-01)
    "sub_khong_phai_so": lambda: _token({"sub": "admin", "role": "admin", "exp": _future()}),
    "thieu_exp": lambda: _token({"sub": "1", "role": "admin"}),                  # token vĩnh viễn không được chấp nhận
    "user_khong_ton_tai": lambda: _token({"sub": "987654", "role": "admin", "exp": _future()}),
    "rac": lambda: "khong-phai-jwt",
}


@pytest.mark.parametrize("case", list(CASES))
def test_bad_tokens_are_rejected_on_api_and_image_and_websocket(client, case):
    tok = CASES[case]()
    r = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "UNAUTHENTICATED", (case, r.status_code, r.text)
    r = client.get(f"{API}/admin/users", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 401, case                                          # không leo thang nhờ claim role=admin
    assert client.get(f"{API}/history/1/image", params={"token": tok}).status_code == 401, case
    with client.websocket_connect(f"{API}/realtime?token={tok}") as ws:          # JWT là base64url + '.', không cần mã hoá URL
        msg = ws.receive_json()
        assert msg["type"] == "error" and msg["code"] == "UNAUTHENTICATED", (case, msg)


def test_role_claim_is_not_trusted_over_database(client, demo):
    """Token hợp lệ của user thường mà sửa claim role=admin thì chữ ký hỏng; còn token đúng chữ ký vẫn theo vai trò trong CSDL."""
    me = client.get(f"{API}/auth/me", headers=demo).json()
    forged = _token({"sub": str(me["id"]), "role": "admin", "exp": _future()})     # chữ ký đúng (biết khoá) nhưng role giả
    assert client.get(f"{API}/admin/users", headers={"Authorization": f"Bearer {forged}"}).status_code == 403

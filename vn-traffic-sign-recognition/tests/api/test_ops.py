"""BE-01 (chặn cấu hình mặc định ở production), BE-02 (log truy cập có request_id, không lộ token), BE-04 (health)."""
from __future__ import annotations

import json
import logging

import pytest

from backend.app import main as app_main
from backend.app.config import Settings, insecure_defaults

API = "/api/v1"
WEAK = dict(secret_key="dev-only-change-me", admin_password="Admin@12345", demo_password="Demo@12345")   # giá trị mặc định trong config.py


def test_health_reports_db_and_device(client):
    h = client.get(f"{API}/health")
    assert h.status_code == 200
    body = h.json()
    assert body["status"] == "ok" and body["db"] == "ok"
    assert body["device"] in ("cpu",) or body["device"].startswith("cuda:")
    assert isinstance(body["cuda_available"], bool)
    assert not any("storage" in str(v) or "secret" in str(v).lower() for v in body.values())


def test_request_id_echoed_or_generated(client):
    r = client.get(f"{API}/health", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"
    r2 = client.get(f"{API}/health")
    assert len(r2.headers["X-Request-ID"]) >= 8


def test_access_log_has_fields_and_never_contains_token(client, demo, upload, caplog):
    token = demo["Authorization"][7:]
    run = client.post(f"{API}/detect", files=upload, headers=demo).json()
    with caplog.at_level(logging.INFO, logger="vntsr.access"):
        client.get(f"{API}/history/{run['id']}/image", params={"token": token})
        client.post(f"{API}/detect", files=upload, headers=demo)
    lines = [json.loads(r.getMessage()) for r in caplog.records if r.name == "vntsr.access"]
    assert lines, "phải có dòng log truy cập"
    assert all(token not in json.dumps(x) for x in lines)
    det = [x for x in lines if x["path"] == f"{API}/detect"][-1]
    assert det["status"] == 200 and det["user_id"] is not None and det["model_id"] and det["ms"] >= 0 and det["request_id"]


def test_insecure_defaults_detection():
    weak = Settings(_env_file=None, **WEAK)
    assert {"VNTSR_SECRET_KEY", "VNTSR_ADMIN_PASSWORD", "VNTSR_DEMO_PASSWORD"} <= set(insecure_defaults(weak))
    strong = Settings(_env_file=None, secret_key="x" * 40, admin_password="Adm!n-Strong-1", demo_password="Dem0-Strong-1")
    assert insecure_defaults(strong) == []


@pytest.mark.parametrize("env, strong, should_fail", [("production", False, True), ("production", True, False), ("dev", False, False)])
def test_production_refuses_default_secrets_BE_01(monkeypatch, env, strong, should_fail):
    kw = dict(secret_key="x" * 40, admin_password="Adm!n-Strong-1", demo_password="Dem0-Strong-1") if strong else WEAK
    s = Settings(_env_file=None, env=env, **kw)
    monkeypatch.setattr(app_main, "get_settings", lambda: s)
    if should_fail:
        with pytest.raises(app_main.InsecureConfigError) as e:
            app_main.check_production_config()
        assert "x" * 40 not in str(e.value) and "Admin@12345" not in str(e.value)     # không in giá trị secret
    else:
        app_main.check_production_config()


@pytest.mark.parametrize("field", ["admin_password", "demo_password"])
@pytest.mark.parametrize("value", ["", "1234567"], ids=["rong", "7-ky-tu"])
def test_production_refuses_empty_or_short_seed_password_OPS_01(monkeypatch, field, value):
    """OPS-01: `.env` để trống `VNTSR_ADMIN_PASSWORD=` không trùng giá trị mặc định nhưng sẽ tạo admin mật khẩu rỗng
    (LoginIn không giới hạn độ dài) — phải bị chặn như mật khẩu mặc định; ngưỡng 8 ký tự khớp RegisterIn."""
    kw = dict(secret_key="x" * 40, admin_password="Adm!n-Strong-1", demo_password="Dem0-Strong-1")
    kw[field] = value
    s = Settings(_env_file=None, env="production", **kw)
    assert f"VNTSR_{field.upper()} (ngắn hơn 8 ký tự)" in insecure_defaults(s)
    monkeypatch.setattr(app_main, "get_settings", lambda: s)
    with pytest.raises(app_main.InsecureConfigError):
        app_main.check_production_config()


def test_uvicorn_access_log_token_is_redacted_GAP_10():
    app_main.configure_logging()
    rec = logging.LogRecord("uvicorn.access", logging.INFO, __file__, 1, '%s - "%s %s HTTP/%s" %d',
                            ("127.0.0.1:5000", "GET", "/api/v1/history/3/image?token=eyJhbGciOi.abc.def&x=1", "1.1", 200), None)
    for f in logging.getLogger("uvicorn.access").filters:
        f.filter(rec)
    line = rec.getMessage()
    assert "eyJhbGciOi" not in line and "token=***&x=1" in line


def test_security_headers_and_csp_on_spa_and_api(client):
    """QA-01 / S-05: header bảo mật trên mọi phản hồi; CSP chặt cho SPA + API, không áp cho Swagger UI (tải từ CDN)."""
    for path in ("/", f"{API}/health"):
        h = client.get(path).headers
        assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["referrer-policy"] == "no-referrer"
        csp = h["content-security-policy"]
        assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp and "object-src 'none'" in csp
        assert "connect-src 'self' ws://testserver wss://testserver" in csp
    assert "content-security-policy" not in client.get("/docs").headers


def test_csp_host_header_cannot_inject_directives():
    csp = app_main.csp_for("evil.example; script-src *")
    directives = [d.strip().split()[0] for d in csp.split(";")]
    assert directives.count("script-src") == 1 and "*" not in csp                # ";" và "*" bị lọc -> không thêm directive
    assert len(directives) == len(app_main.csp_for("localhost").split(";"))


def test_production_hides_interactive_api_docs(monkeypatch):
    s = Settings(_env_file=None, env="production", secret_key="x" * 40, admin_password="Adm!n-Strong-1", demo_password="Dem0-Strong-1")
    monkeypatch.setattr(app_main, "get_settings", lambda: s)
    paths = {getattr(r, "path", None) for r in app_main.create_app().routes}
    assert not paths & {"/docs", "/redoc", "/openapi.json"} and f"{API}/health" in paths

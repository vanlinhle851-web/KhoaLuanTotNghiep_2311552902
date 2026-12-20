"""Điểm vào ứng dụng VN-TSR.  Chạy:  uvicorn backend.app.main:app --port 8000  (từ thư mục gốc dự án)."""
from __future__ import annotations

import json
import logging
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app import errors
from backend.app.config import get_settings, insecure_defaults
from backend.app.db import Base, SessionLocal, engine
from backend.app.models import User
from backend.app.routers import auth, catalog, detect, experiments, history
from backend.app.security import hash_password
from backend.app.services.model_service import model_service
from vntsr import __version__

log = logging.getLogger("vntsr")
access_log = logging.getLogger("vntsr.access")


class InsecureConfigError(RuntimeError):
    pass


_TOKEN_IN_URL = re.compile(r"(?i)([?&](?:token|access_token)=)[^&\s\"]+")


class RedactTokenFilter(logging.Filter):
    """GAP-10: token còn đi qua query string (ảnh lịch sử, WebSocket) -> che trong log truy cập của uvicorn.
    Sửa tận gốc là đưa token ra khỏi URL (issue BE-03)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(_TOKEN_IN_URL.sub(r"\1***", a) if isinstance(a, str) else a for a in record.args)
        if isinstance(record.msg, str):
            record.msg = _TOKEN_IN_URL.sub(r"\1***", record.msg)
        return True


def configure_logging() -> None:
    """BE-02: uvicorn chỉ cấu hình logger của chính nó; logger 'vntsr' cần handler riêng, nếu không mọi log INFO
    (kể cả log truy cập) bị bỏ qua khi chạy thật. Gọi lặp lại không gắn thêm handler."""
    lg = logging.getLogger("vntsr")
    lg.setLevel(get_settings().log_level.upper())
    if not any(getattr(h, "_vntsr", False) for h in lg.handlers):
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        h._vntsr = True                     # type: ignore[attr-defined]
        lg.addHandler(h)
    for name in ("uvicorn.access", "uvicorn.error"):
        ul = logging.getLogger(name)
        if not any(isinstance(f, RedactTokenFilter) for f in ul.filters):
            ul.addFilter(RedactTokenFilter())


def check_production_config() -> None:
    """BE-01 / NFR-007: ở chế độ production không cho khởi động với secret hoặc mật khẩu seed mặc định."""
    s = get_settings()
    bad = insecure_defaults(s)
    if s.env == "production" and bad:
        raise InsecureConfigError("Không khởi động ở chế độ production vì còn giá trị mặc định / yếu: " + ", ".join(bad)
                                  + ". Đặt các biến này trong .env hoặc biến môi trường.")


def init_db() -> None:
    s = get_settings()
    s.storage_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for username, pw, role, name in ((s.admin_username, s.admin_password, "admin", "Quản trị viên"),
                                         (s.demo_username, s.demo_password, "user", "Người dùng demo")):
            if not db.scalar(select(User).where(User.username == username)):
                db.add(User(username=username, full_name=name, password_hash=hash_password(pw), role=role))
        db.commit()
        model_service.sync_settings(db)
    bad = insecure_defaults(s)
    if bad:
        log.warning("Đang dùng giá trị mặc định cho %s — chỉ dùng cho demo cục bộ (VNTSR_ENV=%s).", ", ".join(bad), s.env)


@asynccontextmanager
async def lifespan(_: FastAPI):
    check_production_config()
    init_db()
    yield


SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                    "Referrer-Policy": "no-referrer"}         # no-referrer: URL ảnh có ?token= không lọt qua Referer (GAP-10)
_DOCS_PATHS = ("/docs", "/redoc")                              # Swagger UI tải tài nguyên từ CDN -> không áp CSP chặt


def csp_for(host: str) -> str:
    """CSP cho SPA: mọi tài nguyên cùng nguồn; blob:/data: cho ảnh-video xem trước; WebSocket realtime về chính host."""
    host = re.sub(r"[^A-Za-z0-9.:\[\]-]", "", host)[:255] or "localhost"     # Host do client gửi: không cho chèn directive
    return ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            f"media-src 'self' blob:; connect-src 'self' ws://{host} wss://{host}; font-src 'self' data:; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'")


class BodySizeLimit:
    """QA-01: chặn thân request quá lớn TRƯỚC khi FastAPI phân tích multipart.

    FastAPI đọc + phân tích form (ghi file tạm) trước khi chạy dependency đăng nhập, nên không có lớp này thì người chưa
    đăng nhập gửi được thân request tuỳ ý lớn (đã thử: 200 MB được nhận hết rồi mới trả 401). Có Content-Length vượt mức
    -> 413 ngay, không đọc; không có (chunked) -> đếm byte khi đọc, vượt mức -> 413.
    """

    def __init__(self, app, max_bytes: int):
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        cl = dict(scope["headers"]).get(b"content-length")
        if cl is not None and (not cl.isdigit() or int(cl) > self.max_bytes):
            await JSONResponse(errors._body("PAYLOAD_TOO_LARGE", self.message()), status_code=413)(scope, receive, send)
            return
        seen = 0

        async def limited_receive():
            nonlocal seen
            msg = await receive()
            if msg["type"] == "http.request":
                seen += len(msg.get("body", b""))
                if seen > self.max_bytes:
                    raise StarletteHTTPException(413, self.message())        # FastAPI để HTTPException đi qua bước đọc body
            return msg

        await self.app(scope, limited_receive, send)

    def message(self) -> str:
        return f"Dữ liệu gửi lên vượt quá {self.max_bytes // 2**20} MB"


def create_app() -> FastAPI:
    s = get_settings()
    configure_logging()
    prod = s.env == "production"                               # production: không công khai tài liệu API tương tác
    app = FastAPI(title="VN-TSR API", version=__version__, lifespan=lifespan,
                  docs_url=None if prod else "/docs", redoc_url=None if prod else "/redoc",
                  openapi_url=None if prod else "/openapi.json",
                  description="Hệ thống nhận diện biển báo giao thông Việt Nam — so sánh và tối ưu đa kiến trúc Deep Learning.")
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in s.cors_origins.split(",") if o.strip()],
                       allow_methods=["*"], allow_headers=["*"])
    errors.install(app)
    # đặt TRƯỚC request_log để request_log (lớp ngoài) vẫn gắn header bảo mật + ghi log cho phản hồi 413
    app.add_middleware(BodySizeLimit, max_bytes=(s.max_upload_mb + 1) * 2**20)   # ảnh tối đa + 1 MB cho phần khung multipart

    @app.middleware("http")
    async def request_log(request: Request, call_next):
        """BE-02 / NFR-014: mỗi yêu cầu một dòng log JSON có request_id, thời gian xử lý; KHÔNG ghi query string, body, token."""
        rid = (request.headers.get("x-request-id") or "")[:64] or uuid.uuid4().hex[:16]
        request.state.request_id = rid
        t0 = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = rid
            for k, v in SECURITY_HEADERS.items():
                response.headers.setdefault(k, v)
            if not request.url.path.startswith(_DOCS_PATHS):
                response.headers.setdefault("Content-Security-Policy", csp_for(request.headers.get("host", "localhost")))
            return response
        finally:
            if request.url.path.startswith("/api/"):
                access_log.info(json.dumps({"request_id": rid, "method": request.method, "path": request.url.path, "status": status,
                                            "ms": round((time.perf_counter() - t0) * 1000, 1),
                                            "user_id": getattr(request.state, "user_id", None),
                                            "model_id": getattr(request.state, "model_id", None)}, ensure_ascii=False))
    for r in (auth.router, catalog.router, detect.router, history.router, experiments.router):
        app.include_router(r, prefix="/api/v1")

    @app.get("/api/v1/health", tags=["system"])
    def health():
        """FR-090: trạng thái ứng dụng, CSDL và thiết bị suy luận (không lộ đường dẫn hay cấu hình)."""
        try:
            with SessionLocal() as db:
                db.execute(text("SELECT 1"))
            db_state = "ok"
        except Exception:  # noqa: BLE001
            db_state = "error"
        try:
            import torch

            cuda = bool(torch.cuda.is_available())
        except Exception:  # noqa: BLE001
            cuda = False
        reg = model_service.registry()
        body = {"status": "ok" if db_state == "ok" else "degraded", "version": __version__, "db": db_state,
                "device": model_service.device_name(), "cuda_available": cuda, "models": len(reg),
                "models_loaded": list(model_service._engines)}
        return body if db_state == "ok" else JSONResponse(body, status_code=503)

    if s.reports_dir.exists():
        app.mount("/reports", StaticFiles(directory=s.reports_dir), name="reports")
    if (s.frontend_dist / "index.html").exists():          # phục vụ bản build React (SPA)
        app.mount("/assets", StaticFiles(directory=s.frontend_dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            if path == "api" or path.startswith("api/"):        # F-05: API lạ -> 404 JSON, không trả index.html
                raise errors.not_found("endpoint")
            root = s.frontend_dist.resolve()
            f = (root / path).resolve()
            inside = f.is_relative_to(root)           # chặn truy cập file ngoài thư mục build
            return FileResponse(f if path and inside and f.is_file() else root / "index.html")
    return app


app = create_app()

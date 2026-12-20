"""Envelope lỗi thống nhất: {"error": {"code", "message", "details"}}."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        self.status, self.code, self.message, self.details = status, code, message, details
        super().__init__(message)


def bad_request(code: str, message: str, details=None) -> AppError:
    return AppError(400, code, message, details)


def not_found(what: str) -> AppError:
    return AppError(404, "NOT_FOUND", f"Không tìm thấy {what}")


def forbidden(message: str = "Bạn không có quyền thực hiện thao tác này") -> AppError:
    return AppError(403, "FORBIDDEN", message)


log = logging.getLogger("vntsr")


def _body(code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


def install(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app(_: Request, e: AppError):
        return JSONResponse(_body(e.code, e.message, e.details), status_code=e.status)

    @app.exception_handler(RequestValidationError)
    async def _val(_: Request, e: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in er["loc"][1:]), "message": er["msg"]} for er in e.errors()]
        return JSONResponse(_body("VALIDATION_ERROR", "Dữ liệu gửi lên không hợp lệ", details), status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, e: StarletteHTTPException):
        code = {401: "UNAUTHENTICATED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "PAYLOAD_TOO_LARGE"}.get(e.status_code, "HTTP_ERROR")
        return JSONResponse(_body(code, str(e.detail)), status_code=e.status_code)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, e: Exception):
        """F-14: lỗi ngoài dự kiến vẫn trả envelope chuẩn; chi tiết chỉ nằm trong log server (tra theo request_id)."""
        rid = getattr(request.state, "request_id", None)
        log.exception("Lỗi không xử lý (request_id=%s) %s %s", rid, request.method, request.url.path)
        return JSONResponse(_body("INTERNAL_ERROR", "Lỗi hệ thống. Vui lòng thử lại sau.", {"request_id": rid}), status_code=500)

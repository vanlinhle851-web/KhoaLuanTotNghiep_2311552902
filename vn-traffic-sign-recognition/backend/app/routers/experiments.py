"""Kết quả nghiên cứu: đọc số liệu THẬT do pipeline ml/ sinh ra trong artifacts/reports (không có số liệu cứng trong code)."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends

from backend.app.config import get_settings
from backend.app.deps import current_user
from backend.app.errors import AppError
from backend.app.models import User

router = APIRouter(tags=["experiments"])


def _load(name: str) -> dict:
    f = get_settings().reports_dir / name
    if not f.exists():
        raise AppError(404, "REPORT_NOT_READY", f"Chưa có báo cáo {name}. Hãy chạy: python -m ml.make_report")
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise AppError(503, "REPORT_NOT_READY", f"Báo cáo {name} đang được cập nhật hoặc bị hỏng. Hãy thử lại / chạy lại ml.make_report") from e


@router.get("/experiments/summary")
def summary(_: User = Depends(current_user)):
    return _load("summary.json")


@router.get("/experiments/dataset")
def dataset(_: User = Depends(current_user)):
    return _load("data/dataset_stats.json")

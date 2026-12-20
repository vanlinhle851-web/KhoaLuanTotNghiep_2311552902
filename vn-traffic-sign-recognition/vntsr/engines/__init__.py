"""Tạo engine suy luận từ một mục trong registry model."""
from __future__ import annotations

from vntsr.engines.base import Detection, Engine, EngineError

__all__ = ["Detection", "Engine", "EngineError", "create_engine"]


def create_engine(family: str, weights: str, imgsz: int = 640, device=None, **kw) -> Engine:
    if family == "ultralytics":
        from vntsr.engines.ultra import UltralyticsEngine

        return UltralyticsEngine(weights, imgsz, device, **kw)
    if family == "torchvision":
        from vntsr.engines.frcnn import FasterRCNNEngine

        return FasterRCNNEngine(weights, imgsz, device)
    raise EngineError(f"Họ model không hỗ trợ: {family}")

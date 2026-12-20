"""Giao diện suy luận thống nhất cho mọi họ kiến trúc (Ultralytics, torchvision, định dạng export)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class Detection:
    class_id: int                      # chỉ số lớp theo danh mục vntsr.catalog (0..51)
    score: float
    box: tuple[float, float, float, float]   # x1, y1, x2, y2 theo pixel ảnh gốc

    def to_dict(self) -> dict:
        return asdict(self)


class EngineError(RuntimeError):
    """Lỗi tải model hoặc suy luận (ứng dụng map sang mã lỗi nghiệp vụ)."""


class Engine(ABC):
    """Một model đã tải sẵn. `predict` nhận ảnh BGR (numpy HxWx3 uint8) và trả danh sách Detection."""

    family: str = "unknown"

    def __init__(self, weights: str, imgsz: int = 640, device: str | int | None = None):
        self.weights = str(weights)
        self.imgsz = int(imgsz)
        self.device = device

    @abstractmethod
    def predict(self, image_bgr: np.ndarray, conf: float = 0.25, iou: float = 0.7, max_det: int = 300) -> list[Detection]:
        ...

    def warmup(self, n: int = 2) -> None:
        dummy = np.zeros((540, 960, 3), dtype=np.uint8)
        for _ in range(n):
            self.predict(dummy)

    @staticmethod
    def check_image(image_bgr: np.ndarray) -> None:
        if not isinstance(image_bgr, np.ndarray) or image_bgr.ndim != 3 or image_bgr.shape[2] != 3 or image_bgr.dtype != np.uint8:
            raise EngineError("Ảnh đầu vào phải là mảng numpy uint8 dạng HxWx3 (BGR)")
        if min(image_bgr.shape[:2]) < 16:
            raise EngineError("Ảnh quá nhỏ (cạnh < 16 px)")

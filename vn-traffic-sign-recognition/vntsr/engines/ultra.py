"""Engine cho model Ultralytics (YOLOv8 / YOLO11 / YOLO26 / RT-DETR) ở mọi định dạng: .pt, .onnx, OpenVINO, TensorRT."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from vntsr.catalog import load_catalog
from vntsr.engines.base import Detection, Engine, EngineError


def _norm(name: str) -> str:
    return str(name).strip().lower().replace("*", "-").rstrip("-")


def build_class_map(model_names: dict[int, str]) -> dict[int, int]:
    """Ánh xạ chỉ số lớp của model -> id trong danh mục (so theo mã lớp, tên gốc hoặc tên tiếng Việt)."""
    lookup: dict[str, int] = {}
    for c in load_catalog():
        lookup[_norm(c["code"])] = c["id"]
        lookup[_norm(c["raw"])] = c["id"]
        lookup.setdefault(_norm(c["name_vi"]), c["id"])     # model bên thứ ba đặt tên lớp bằng tên tiếng Việt
    out = {}
    for i, n in model_names.items():
        key = _norm(n)
        if key not in lookup:
            raise EngineError(f"Lớp '{n}' của model không có trong danh mục biển báo")
        out[int(i)] = lookup[key]
    return out


class UltralyticsEngine(Engine):
    family = "ultralytics"

    def __init__(self, weights: str, imgsz: int = 640, device: str | int | None = None, half: bool = False):
        super().__init__(weights, imgsz, device)
        if not Path(weights).exists():
            raise EngineError(f"Không tìm thấy file trọng số: {weights}")
        try:
            from ultralytics import RTDETR, YOLO

            is_rtdetr = "rtdetr" in Path(weights).as_posix().lower()
            self.model = (RTDETR if is_rtdetr and str(weights).endswith(".pt") else YOLO)(str(weights), task="detect")
        except Exception as e:  # noqa: BLE001
            raise EngineError(f"Không tải được model {weights}: {e}") from e
        self.half = half
        self.class_map = build_class_map(dict(self.model.names))

    def predict(self, image_bgr, conf: float = 0.25, iou: float = 0.7, max_det: int = 300) -> list[Detection]:
        self.check_image(image_bgr)
        kw = dict(conf=conf, iou=iou, imgsz=self.imgsz, max_det=max_det, verbose=False)
        if self.half:
            kw["half"] = True
        if self.device is not None:
            kw["device"] = self.device
        try:
            r = self.model.predict(image_bgr, **kw)[0]
        except Exception as e:  # noqa: BLE001
            raise EngineError(f"Suy luận thất bại: {e}") from e
        self.last_speed = dict(r.speed)
        b = r.boxes
        xyxy = b.xyxy.cpu().numpy().astype(np.float64)
        return [Detection(self.class_map[int(c)], float(s), tuple(round(float(v), 2) for v in bb))
                for bb, s, c in zip(xyxy, b.conf.cpu().numpy(), b.cls.cpu().numpy(), strict=True)]

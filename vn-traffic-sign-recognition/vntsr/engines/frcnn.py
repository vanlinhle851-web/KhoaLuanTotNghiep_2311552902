"""Engine cho Faster R-CNN (torchvision) — detector hai giai đoạn."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from vntsr.engines.base import Detection, Engine, EngineError


def build_frcnn(num_classes: int, min_size, max_size: int, pretrained: bool = False):
    """Faster R-CNN MobileNetV3-Large FPN, thay đầu phân loại cho `num_classes` lớp (+1 nền)."""
    from torchvision.models.detection import FasterRCNN_MobileNet_V3_Large_FPN_Weights, fasterrcnn_mobilenet_v3_large_fpn
    from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

    w = FasterRCNN_MobileNet_V3_Large_FPN_Weights.COCO_V1 if pretrained else None
    model = fasterrcnn_mobilenet_v3_large_fpn(weights=w, weights_backbone=None, min_size=min_size, max_size=max_size,
                                              box_detections_per_img=300)
    in_f = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_f, num_classes + 1)
    return model


class FasterRCNNEngine(Engine):
    family = "torchvision"

    def __init__(self, weights: str, imgsz: int = 960, device: str | int | None = None):
        super().__init__(weights, imgsz, device)
        import torch

        if not Path(weights).exists():
            raise EngineError(f"Không tìm thấy file trọng số: {weights}")
        self.torch = torch
        dev = device if device is not None else (0 if torch.cuda.is_available() else "cpu")
        self.dev = torch.device(f"cuda:{dev}" if isinstance(dev, int) else dev)
        try:
            ckpt = torch.load(weights, map_location="cpu", weights_only=True)
            self.model = build_frcnn(ckpt["num_classes"], ckpt["min_size"], ckpt["max_size"])
            self.model.load_state_dict(ckpt["state_dict"])
        except Exception as e:  # noqa: BLE001
            raise EngineError(f"Không tải được model {weights}: {e}") from e
        self.model.to(self.dev).eval()

    def predict(self, image_bgr, conf: float = 0.25, iou: float = 0.7, max_det: int = 300) -> list[Detection]:
        self.check_image(image_bgr)
        torch = self.torch
        self.model.roi_heads.score_thresh = float(conf)
        self.model.roi_heads.nms_thresh = float(iou)
        self.model.roi_heads.detections_per_img = int(max_det)
        x = torch.from_numpy(np.ascontiguousarray(image_bgr[:, :, ::-1])).permute(2, 0, 1).float().div(255).to(self.dev)
        try:
            with torch.inference_mode():
                out = self.model([x])[0]
        except Exception as e:  # noqa: BLE001
            raise EngineError(f"Suy luận thất bại: {e}") from e
        return [Detection(int(l) - 1, float(s), tuple(round(float(v), 2) for v in bb))
                for bb, s, l in zip(out["boxes"].cpu().numpy(), out["scores"].cpu().numpy(), out["labels"].cpu().numpy(), strict=True)]

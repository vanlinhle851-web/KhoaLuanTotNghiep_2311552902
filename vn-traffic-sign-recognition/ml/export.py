"""Export model Ultralytics sang định dạng triển khai: ONNX, OpenVINO, TensorRT (FP16).

    python -m ml.export --models E05_yolo11s --formats onnx openvino engine

File export nằm cạnh best.pt trong artifacts/models/<exp>/ và được tham chiếu bằng id `<exp>@<format>`.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from ml.common import ROOT, now, write_json
from ml.registry import EXPORT_SUFFIX, resolve_model


def export_one(model_id: str, fmt: str) -> dict:
    from ultralytics import RTDETR, YOLO

    spec = resolve_model(model_id)
    if spec["family"] != "ultralytics":
        raise ValueError("Chỉ export model họ Ultralytics")
    src = ROOT / spec["path"]
    dst = src.parent / EXPORT_SUFFIX[fmt]
    if dst.exists():
        return {"model_id": model_id, "format": fmt, "status": "exists", "path": str(dst.relative_to(ROOT))}
    model = (RTDETR if "rtdetr" in src.as_posix().lower() else YOLO)(str(src))
    kw = dict(format=fmt, imgsz=spec["imgsz"], device=0 if fmt == "engine" else "cpu")
    if fmt == "engine":
        kw["half"] = True
    if fmt == "onnx":
        kw["simplify"] = True
    out = Path(model.export(**kw))
    if out.resolve() != dst.resolve():
        shutil.move(str(out), str(dst))
    return {"model_id": model_id, "format": fmt, "status": "exported", "path": str(dst.relative_to(ROOT)), "at": now()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--formats", nargs="+", default=["onnx", "openvino"], choices=list(EXPORT_SUFFIX))
    a = ap.parse_args()
    log = []
    for m in a.models:
        for f in a.formats:
            try:
                r = export_one(m, f)
            except Exception as e:  # noqa: BLE001
                r = {"model_id": m, "format": f, "status": "failed", "error": f"{type(e).__name__}: {e}"}
            print(r)
            log.append(r)
    write_json(ROOT / "artifacts" / "reports" / "benchmark" / "_export_log.json", log)


if __name__ == "__main__":
    main()

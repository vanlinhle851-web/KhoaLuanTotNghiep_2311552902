"""Đo hiệu năng suy luận THẬT trên phần cứng mục tiêu: độ trễ end-to-end (tiền xử lý + mạng + hậu xử lý), FPS,
số tham số, GFLOPs, kích thước file.

    python -m ml.benchmark --models E01_yolov8n_base E05_yolo11s --devices gpu cpu
    python -m ml.benchmark --models E05_yolo11s@onnx E05_yolo11s@openvino --devices cpu

Phải chạy khi GPU/CPU rảnh (không huấn luyện song song) để số đo có ý nghĩa.
Kết quả: artifacts/reports/benchmark/<model_id>__<device>[_fp16].json
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

from ml.common import ROOT, environment, now, write_json
from ml.registry import resolve_model
from vntsr.engines import create_engine

BENCH_DIR = ROOT / "artifacts" / "reports" / "benchmark"


def model_complexity(engine, spec: dict) -> dict:
    out = {"params_m": None, "gflops": None}
    try:
        if spec["family"] == "ultralytics" and spec["format"] == "pytorch":
            info = engine.model.info(verbose=False, imgsz=spec["imgsz"])       # (layers, params, gradients, GFLOPs)
            out = {"params_m": round(info[1] / 1e6, 3), "gflops": round(float(info[3]), 2)}
        elif spec["family"] == "torchvision":
            out["params_m"] = round(sum(p.numel() for p in engine.model.parameters()) / 1e6, 3)
    except Exception as e:  # noqa: BLE001
        out["note"] = f"không tính được độ phức tạp: {e}"
    return out


def size_mb(path: Path) -> float:
    files = [path] if path.is_file() else [p for p in path.rglob("*") if p.is_file()]
    return round(sum(p.stat().st_size for p in files) / 2**20, 2)


def bench(model_id: str, device: str, n_images: int, warmup: int, half: bool, force: bool) -> dict | None:
    spec = resolve_model(model_id)
    tag = f"{device}{'_fp16' if half else ''}"
    out = BENCH_DIR / f"{model_id.replace('@', '__')}__{tag}.json"
    if out.exists() and not force:
        print(f"[{model_id}] {tag}: đã có — bỏ qua")
        return None
    root = Path(yaml.safe_load((ROOT / "data/processed/vnts/data.yaml").read_text(encoding="utf-8"))["path"])
    imgs = [cv2.imread(str(p)) for p in sorted((root / "images" / "val").glob("*.jpg"))[:n_images]]
    kw = {"half": True} if half else {}
    eng = create_engine(spec["family"], str(ROOT / spec["path"]), spec["imgsz"], device=0 if device == "gpu" else "cpu", **kw)
    for im in imgs[:warmup]:
        eng.predict(im, conf=0.25)
    lat = []
    for im in imgs:
        t = time.perf_counter()
        eng.predict(im, conf=0.25, iou=0.7)
        lat.append((time.perf_counter() - t) * 1000)
    lat = np.array(lat)
    env = environment()
    res = {"model_id": model_id, "device": device, "precision": "fp16" if half else "fp32", "format": spec["format"], "arch": spec["arch"],
           "imgsz": spec["imgsz"], "n_images": len(imgs), "batch": 1, "conf": 0.25,
           "ms_mean": round(float(lat.mean()), 2), "ms_p50": round(float(np.percentile(lat, 50)), 2),
           "ms_p95": round(float(np.percentile(lat, 95)), 2), "fps": round(1000 / float(lat.mean()), 1),
           "size_mb": size_mb(ROOT / spec["path"]), **model_complexity(eng, spec),
           "hardware": env.get("gpu") if device == "gpu" else env.get("cpu"), "measured_at": now(), "env": env}
    write_json(out, res)
    print(f"[{model_id}] {tag}: p50={res['ms_p50']} ms p95={res['ms_p95']} ms fps={res['fps']} size={res['size_mb']} MB params={res['params_m']} M")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--devices", nargs="+", default=["gpu"], choices=["gpu", "cpu"])
    ap.add_argument("--n-images", type=int, default=200)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--half", action="store_true", help="FP16 (chỉ GPU, định dạng PyTorch)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for m in a.models:
        for d in a.devices:
            try:
                bench(m, d, a.n_images, a.warmup, a.half and d == "gpu", a.force)
            except Exception as e:  # noqa: BLE001 — ghi nhận trung thực cấu hình không chạy được
                print(f"[{m}] {d}: THẤT BẠI — {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()

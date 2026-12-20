"""Huấn luyện một thực nghiệm theo config (config-driven, tái lập được).

    python -m ml.train --exp E01_yolov8n_base            # full run
    python -m ml.train --exp E01_yolov8n_base --smoke    # smoke run: 1 epoch, 10% dữ liệu

Mỗi run ghi `run_meta.json` (config, seed, phiên bản dữ liệu, commit, thư viện, phần cứng, thời gian,
metric validation tốt nhất) và chép checkpoint tốt nhất sang `artifacts/models/<exp>/`.
Tập test KHÔNG được dùng ở đây.
"""
from __future__ import annotations

import argparse
import csv
import shutil
import time
from pathlib import Path

from ml.common import ROOT, data_manifest, environment, git_commit, load_experiment, now, write_json


def fetch_pretrained(name: str, pretrained_dir: Path) -> Path:
    """Tải trọng số pretrained (COCO) của Ultralytics về thư mục dự án nếu chưa có."""
    from ultralytics.utils.downloads import attempt_download_asset

    pretrained_dir.mkdir(parents=True, exist_ok=True)
    dst = pretrained_dir / name
    if not dst.exists():
        attempt_download_asset(str(dst))
    if not dst.exists():
        raise FileNotFoundError(f"Không tải được trọng số pretrained {name}")
    return dst


def best_val_from_csv(results_csv: Path) -> dict:
    rows = list(csv.DictReader(results_csv.open(encoding="utf-8")))
    rows = [{k.strip(): v.strip() for k, v in r.items()} for r in rows]
    key = "metrics/mAP50-95(B)"
    best = max(rows, key=lambda r: float(r[key]))
    return {"epochs_ran": len(rows), "best_epoch": int(float(best["epoch"])),
            "val_precision": float(best["metrics/precision(B)"]), "val_recall": float(best["metrics/recall(B)"]),
            "val_map50": float(best["metrics/mAP50(B)"]), "val_map50_95": float(best[key])}


def train_ultralytics(exp: dict, smoke: bool, run_name: str) -> dict:
    from ultralytics import RTDETR, YOLO

    weights = fetch_pretrained(exp["weights"], ROOT / exp["pretrained_dir"])
    model = (RTDETR if exp["weights"].startswith("rtdetr") else YOLO)(str(weights))
    args = dict(data=str(ROOT / exp["data"]), project=str(ROOT / exp["out_dir"]), name=run_name, exist_ok=True,
                epochs=exp["epochs"], patience=exp["patience"], imgsz=exp["imgsz"], batch=exp["batch"],
                workers=exp["workers"], device=exp["device"], amp=exp["amp"], seed=exp["seed"], deterministic=True,
                plots=True, verbose=False, **exp["train_args"])
    if smoke:
        args.update(epochs=1, fraction=0.1, plots=False, patience=1)
    model.train(**args)
    run_dir = Path(model.trainer.save_dir)
    return {"run_dir": run_dir, "best": run_dir / "weights" / "best.pt", **best_val_from_csv(run_dir / "results.csv")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--smoke", action="store_true", help="1 epoch trên 10% dữ liệu để kiểm tra pipeline")
    a = ap.parse_args()
    exp = load_experiment(a.exp)
    run_name = f"_smoke_{a.exp}" if a.smoke else a.exp
    meta = {"exp": a.exp, "smoke": a.smoke, "status": "running", "config": exp, "data": data_manifest(ROOT / exp["data"]),
            "git_commit": git_commit(), "env": environment(), "started": now()}
    meta_path = ROOT / exp["out_dir"] / run_name / "run_meta.json"
    write_json(meta_path, meta)
    t0 = time.time()
    try:
        if exp["family"] == "ultralytics":
            res = train_ultralytics(exp, a.smoke, run_name)
        elif exp["family"] == "torchvision":
            from ml.train_frcnn import train_frcnn

            res = train_frcnn(exp, a.smoke, run_name)
        else:
            raise ValueError(f"family không hỗ trợ: {exp['family']}")
    except Exception as e:
        meta.update(status="failed", error=f"{type(e).__name__}: {e}", finished=now(), duration_min=round((time.time() - t0) / 60, 2))
        write_json(meta_path, meta)
        raise
    best: Path = res.pop("best")
    run_dir: Path = res.pop("run_dir")
    if not a.smoke:
        dst = ROOT / exp["models_dir"] / a.exp / best.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(best, dst)
        meta["model_path"] = str(dst.relative_to(ROOT)).replace("\\", "/")
    meta.update(status="done", finished=now(), duration_min=round((time.time() - t0) / 60, 2),
                run_dir=str(run_dir.relative_to(ROOT)).replace("\\", "/"), val=res)
    write_json(meta_path, meta)
    print(f"[{a.exp}] done in {meta['duration_min']} min · val: {res}")
    if not a.smoke:
        post_process(a.exp)


def post_process(exp_id: str) -> None:
    """Chấm val + báo cáo + nhật ký ngay sau run (hàng đợi chạy nền không có người theo dõi). Lỗi ở đây KHÔNG làm hỏng
    kết quả huấn luyện đã ghi — chỉ in ra log; chạy lại tay được bằng `python -m ml.post_run <id>`."""
    import gc

    gc.collect()
    try:
        import torch

        torch.cuda.empty_cache()             # trả VRAM của trainer trước khi tiến trình chấm điểm dùng GPU
    except Exception:  # noqa: BLE001
        pass
    try:
        from ml.post_run import run

        run(exp_id)
    except Exception as e:  # noqa: BLE001
        print(f"[{exp_id}] post_run lỗi (kết quả huấn luyện vẫn giữ): {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()

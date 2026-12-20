"""Tiện ích dùng chung cho pipeline thực nghiệm: đọc config, thông tin môi trường, ghi metadata."""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
EXP_CONFIG = ROOT / "ml" / "configs" / "experiments.yaml"


def load_experiment(exp_id: str, config: Path = EXP_CONFIG) -> dict:
    """Trả về config đã gộp defaults cho một thực nghiệm."""
    cfg = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    if exp_id not in cfg["experiments"]:
        raise KeyError(f"Không có thực nghiệm '{exp_id}'. Có: {', '.join(cfg['experiments'])}")
    exp = {**cfg["defaults"], **cfg["experiments"][exp_id]}
    exp["train_args"] = {**cfg["defaults"].get("train_args", {}), **cfg["experiments"][exp_id].get("train_args", {})}
    exp["id"] = exp_id
    return exp


def list_experiments(config: Path = EXP_CONFIG) -> list[str]:
    return list(yaml.safe_load(Path(config).read_text(encoding="utf-8"))["experiments"])


def data_manifest(data_yaml: str | Path) -> dict:
    """Thông tin phiên bản dữ liệu (không gồm danh sách file) để ghi vào metadata của run."""
    m = json.loads((Path(data_yaml).parent / "manifest.json").read_text(encoding="utf-8"))
    return {k: m[k] for k in ("dataset", "version", "data_hash", "n_images", "seed")}


def git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def environment() -> dict:
    import torch
    import torchvision
    import ultralytics

    env = {"python": sys.version.split()[0], "platform": platform.platform(), "torch": torch.__version__,
           "torchvision": torchvision.__version__, "ultralytics": ultralytics.__version__,
           "cuda": torch.version.cuda, "cuda_available": torch.cuda.is_available(), "cpu": platform.processor()}
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        env["gpu"] = p.name
        env["gpu_vram_gb"] = round(p.total_memory / 2**30, 2)
    return env


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def write_json(path: Path, obj) -> None:
    """Ghi nguyên tử (file tạm + os.replace): tiến trình khác (backend) không bao giờ đọc phải file ghi dở."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    for _ in range(50):                 # Windows: đích đang được mở để đọc -> PermissionError, thử lại ngắn
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.02)
    os.replace(tmp, path)

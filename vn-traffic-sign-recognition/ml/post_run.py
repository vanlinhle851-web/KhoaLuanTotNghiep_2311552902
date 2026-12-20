"""Hậu xử lý sau khi một run huấn luyện xong: chấm validation → sinh báo cáo + hình → nhật ký thực nghiệm.

Được `ml.train` gọi tự động (không gọi cho smoke run) để hàng đợi chạy nền vẫn cập nhật số liệu mà không cần người theo dõi.
Chỉ chấm **validation** — tập test để dành cho `ml.finalize` sau khi chốt model (BR-ML-03).

    python -m ml.post_run E05_yolo11s
"""
from __future__ import annotations

import subprocess
import sys

from ml.common import ROOT


def unevaluated_done_runs() -> list[str]:
    """Run đã `done` nhưng chưa có metrics_val.json (ví dụ run kết thúc khi chưa có hook này) — chấm bù."""
    import json

    import yaml

    from ml.common import EXP_CONFIG

    cfg = yaml.safe_load(EXP_CONFIG.read_text(encoding="utf-8"))
    out = []
    for eid in cfg["experiments"]:
        meta = ROOT / cfg["defaults"]["out_dir"] / eid / "run_meta.json"
        done = meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("status") == "done"
        if done and not (ROOT / "artifacts" / "reports" / "eval" / eid / "metrics_val.json").exists():
            out.append(eid)
    return out


def steps(exp_id: str) -> list[list[str]]:
    py = [sys.executable, "-X", "utf8", "-m"]
    models = [exp_id] + [e for e in unevaluated_done_runs() if e != exp_id]
    return [py + ["ml.evaluate", "--models", *models, "--split", "val"],
            py + ["ml.make_report", "--figures"],
            py + ["ml.experiment_log"]]


def run(exp_id: str) -> int:
    for cmd in steps(exp_id):
        print(f"[post_run {exp_id}] $ {' '.join(cmd[3:])}", flush=True)
        rc = subprocess.call(cmd, cwd=ROOT)
        if rc != 0:
            print(f"[post_run {exp_id}] DỪNG: '{cmd[4]}' trả mã {rc}", flush=True)
            return rc
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Cách dùng: python -m ml.post_run <exp_id>")
    raise SystemExit(run(sys.argv[1]))

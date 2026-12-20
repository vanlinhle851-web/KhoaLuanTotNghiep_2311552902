"""Chuỗi bước sau huấn luyện (chạy khi GPU rảnh):  python -m ml.finalize [--skip-bench] [--skip-export]

1. Chấm mọi model đã huấn luyện xong trên VALIDATION → chọn model khuyến nghị theo quy tắc (ml.make_report).
2. Chấm trên TEST (mỗi model một lần; file kết quả đã có thì không chạy lại).
3. Benchmark độ trễ GPU / CPU của từng model (PyTorch FP32).
4. Tối ưu triển khai cho model khuyến nghị + baseline: export ONNX / OpenVINO / TensorRT-FP16, chấm lại mAP, đo độ trễ.
5. Tổng hợp summary.json, registry.json, bảng CSV và hình.
Mỗi bước chạy ở tiến trình riêng; bước lỗi được ghi lại và chuỗi vẫn tiếp tục (trung thực về phần không chạy được).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

import yaml

from ml.common import EXP_CONFIG, ROOT, now, write_json
from ml.registry import external_models

LOG: list[dict] = []


def run(*args: str) -> bool:
    cmd = [sys.executable, "-X", "utf8", "-m", *args]
    print(">>", " ".join(args), flush=True)
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = "\n".join((p.stdout + p.stderr).strip().splitlines()[-4:])
    print(tail, flush=True)
    LOG.append({"cmd": " ".join(args), "rc": p.returncode, "tail": tail, "at": now()})
    return p.returncode == 0


def done_models() -> list[str]:
    cfg = yaml.safe_load(EXP_CONFIG.read_text(encoding="utf-8"))
    out = []
    for exp_id in cfg["experiments"]:
        meta = ROOT / cfg["defaults"]["out_dir"] / exp_id / "run_meta.json"
        if meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("status") == "done":
            out.append(exp_id)
    return out + [m for m, e in external_models().items() if (ROOT / e["path"]).exists()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-bench", action="store_true")
    ap.add_argument("--skip-export", action="store_true")
    ap.add_argument("--skip-test", action="store_true", help="chỉ chấm validation (dùng khi hàng đợi huấn luyện chưa xong)")
    a = ap.parse_args()
    models = done_models()
    for m in models:
        run("ml.evaluate", "--models", m, "--split", "val")
    run("ml.make_report")
    summary = json.loads((ROOT / "artifacts/reports/summary.json").read_text(encoding="utf-8"))
    best = summary.get("recommended")
    if not a.skip_test:
        for m in models:
            run("ml.evaluate", "--models", m, "--split", "test")
    if not a.skip_bench:
        for m in models:
            run("ml.benchmark", "--models", m, "--devices", "gpu", "cpu")
    if not a.skip_export and best:
        base = next((e["id"] for e in summary["experiments"] if e.get("role") == "baseline"), None)
        for m in dict.fromkeys([best, base] if base else [best]):
            run("ml.export", "--models", m, "--formats", "onnx", "openvino", "engine")
            run("ml.benchmark", "--models", m, "--devices", "gpu", "--half")
            for fmt, devs in (("onnx", ["gpu", "cpu"]), ("openvino", ["cpu"]), ("engine", ["gpu"])):
                if run("ml.evaluate", "--models", f"{m}@{fmt}", "--split", "val" if a.skip_test else "test"):
                    run("ml.benchmark", "--models", f"{m}@{fmt}", "--devices", *devs)
    run("ml.make_report", "--figures")
    write_json(ROOT / "artifacts" / "reports" / "finalize_log.json", {"finished": now(), "steps": LOG})
    failed = [s for s in LOG if s["rc"] != 0]
    print(f"FINALIZE DONE — {len(LOG)} bước, {len(failed)} bước lỗi" + "".join(f"\n  ! {s['cmd']}" for s in failed), flush=True)


if __name__ == "__main__":
    main()

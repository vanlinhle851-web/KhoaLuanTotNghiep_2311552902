"""ml.experiment_log: cột "Thay đổi so với cha" phản ánh đúng MỘT yếu tố; khác họ kiến trúc thì không so từng tham số."""
from __future__ import annotations

from ml.experiment_log import build, diff_vs_parent

CFG = {
    "defaults": {"epochs": 60, "batch": 16, "imgsz": 640, "data": "data/processed/vnts/data.yaml", "train_args": {}},
    "experiments": {
        "A": {"family": "ultralytics", "arch": "YOLOv8n", "weights": "yolov8n.pt"},
        "B": {"family": "ultralytics", "arch": "YOLOv8n", "weights": "yolov8n.pt", "parent": "A", "train_args": {"fliplr": 0.0}},
        "C": {"family": "ultralytics", "arch": "YOLOv8n", "weights": "yolov8n.pt", "parent": "B", "train_args": {"fliplr": 0.0},
              "data": "data/processed/vnts_random/data.yaml"},
        "D": {"family": "torchvision", "arch": "FRCNN", "weights": "x", "parent": "B", "epochs": 30, "train_args": {"lr": 0.01}},
    },
}


def test_baseline_has_no_parent():
    assert diff_vs_parent(CFG, "A") == "— (mốc)"


def test_single_factor_change_is_reported_exactly():
    assert diff_vs_parent(CFG, "B") == "`fliplr`: mặc định → 0.0"
    assert diff_vs_parent(CFG, "C") == "chia dữ liệu: `vnts` → `vnts_random`"


def test_cross_family_does_not_compare_parameter_by_parameter():
    d = diff_vs_parent(CFG, "D")
    assert d.startswith("đổi họ kiến trúc") and "fliplr" not in d and "`lr`=0.01" in d


def test_build_from_real_artifacts_lists_every_configured_experiment():
    import yaml

    from ml.common import EXP_CONFIG

    text = build()
    for eid in yaml.safe_load(EXP_CONFIG.read_text(encoding="utf-8"))["experiments"]:
        assert f"| {eid} |" in text
    assert "comparable = false" in text or "(chưa có)" in text

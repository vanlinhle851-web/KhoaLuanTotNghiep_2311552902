"""FR-007: số liệu báo cáo ghi nguồn + data_hash của đúng tập dữ liệu mà từng model được huấn luyện/chấm (trên artifact thật)."""
from __future__ import annotations

import json

import pytest
import yaml

from ml.common import EXP_CONFIG, ROOT
from ml.make_report import REPORTS, provenance


def _done_runs() -> list[tuple[str, dict]]:
    cfg = yaml.safe_load(EXP_CONFIG.read_text(encoding="utf-8"))
    out = []
    for exp_id, e in cfg["experiments"].items():
        meta = ROOT / {**cfg["defaults"], **e}["out_dir"] / exp_id / "run_meta.json"
        if meta.exists() and (m := json.loads(meta.read_text(encoding="utf-8"))).get("status") == "done":
            out.append((exp_id, m))
    return out


def test_provenance_hash_matches_training_data_of_each_run():
    runs = _done_runs()
    if not runs:
        pytest.skip("chưa có run nào hoàn tất trên máy này")
    for exp_id, meta in runs:
        h, sources = provenance(exp_id, ROOT / "artifacts" / "experiments" / exp_id)
        assert h == meta["data"]["data_hash"], exp_id                      # không ghi nhầm hash của cách chia khác
        assert sources and all((ROOT / s).exists() for s in sources), exp_id


def test_generated_reports_carry_per_model_hash_and_sources():
    f = REPORTS / "summary.json"
    s = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    if not s or not s.get("experiments") or "data_hash" not in s["experiments"][0]:
        pytest.skip("summary.json chưa được sinh bằng make_report có FR-007")
    for e in s["experiments"]:
        assert e["data_hash"] and e["sources"], e["id"]
        if e["split_protocol"] == "scene":
            assert e["data_hash"] == s["dataset"]["data_hash"], e["id"]
        else:
            assert e["data_hash"] != s["dataset"]["data_hash"], e["id"]    # E11 chia ngẫu nhiên: hash riêng

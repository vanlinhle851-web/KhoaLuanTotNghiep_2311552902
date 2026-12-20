"""F-06 / BR-ML-03: ngưỡng vận hành chỉ lấy từ validation; ghi JSON báo cáo nguyên tử."""
from __future__ import annotations

import json

import pytest

from ml.common import write_json
from ml.evaluate import operating_conf


def test_val_split_uses_its_own_best_f1(tmp_path):
    assert operating_conf(tmp_path, "val", 0.35) == (0.35, "self")


def test_test_split_reuses_validation_threshold(tmp_path):
    (tmp_path / "metrics_val.json").write_text(json.dumps({"best_f1": {"conf": 0.2}}), encoding="utf-8")
    assert operating_conf(tmp_path, "test", 0.55) == (0.2, "validation")


def test_test_split_without_validation_is_refused_F06(tmp_path):
    with pytest.raises(RuntimeError, match="--split val"):
        operating_conf(tmp_path, "test", 0.55)          # trước đây: lặng lẽ chọn ngưỡng trên test, ghi source='validation'


def test_explicit_threshold_is_labelled_given(tmp_path):
    assert operating_conf(tmp_path, "test", 0.55, op_conf=0.3) == (0.3, "given")


def test_write_json_is_atomic_and_leaves_no_temp_file(tmp_path):
    f = tmp_path / "sub" / "summary.json"
    write_json(f, {"a": 1})
    write_json(f, {"a": 2, "vi": "biển báo"})
    assert json.loads(f.read_text(encoding="utf-8")) == {"a": 2, "vi": "biển báo"}
    assert [p.name for p in f.parent.iterdir()] == ["summary.json"]

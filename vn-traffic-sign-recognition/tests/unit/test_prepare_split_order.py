"""Cách chia tập không được phụ thuộc thứ tự khoá `ratios` trong YAML (val và test cùng tỉ lệ -> hoà, thứ tự phá hoà phải cố định).

Phát hiện khi nghiệm thu THS-01: ghi lại dataset.yaml bằng yaml.safe_dump (mặc định sắp khoá theo ABC) làm 6 ảnh đổi tập val <-> test.
"""
from __future__ import annotations

from ml.prepare_data import ordered_splits, stratified_group_split

# 12 cảnh một ảnh, mỗi cảnh một hộp lớp 0 hoặc 1 -> nhiều lần val và test hoà nhau ở cả hai tiêu chí, phải phá hoà ngẫu nhiên
RECORDS = [{"boxes": [(i % 2, 0.5, 0.5, 0.1, 0.1)]} for i in range(12)]
SCENES = [[i] for i in range(12)]


def test_ordered_splits_is_canonical():
    assert ordered_splits({"test": 0.15, "train": 0.7, "val": 0.15}) == ["train", "val", "test"]


def test_assignment_does_not_depend_on_key_order():
    a = stratified_group_split(SCENES, RECORDS, 2, {"train": 0.7, "val": 0.15, "test": 0.15}, seed=42)
    b = stratified_group_split(SCENES, RECORDS, 2, {"test": 0.15, "train": 0.7, "val": 0.15}, seed=42)
    assert a == b

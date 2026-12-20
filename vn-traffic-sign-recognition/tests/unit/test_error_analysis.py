"""ML-05: phân loại lỗi của ml.error_analysis.analyse_image trên ca dựng sẵn (đủ mọi loại FP / FN)."""
from __future__ import annotations

import numpy as np

from ml.error_analysis import analyse_image, size_bucket, wilson

A, B, C, D = [0, 0, 40, 40], [100, 0, 140, 40], [200, 0, 240, 40], [300, 0, 340, 40]
GB = np.array([A, B, C, D], dtype=float)
GC = np.array([0, 1, 4, 5])
PREDS = [
    (0, 0.90, A),                       # TP
    (0, 0.60, A),                       # trùng lặp (A đã được ghép)
    (0, 0.70, [20, 0, 60, 40]),         # lệch vị trí: IoU với A = 1/3
    (2, 0.80, B),                       # sai lớp (B thật là lớp 1) -> B bị gán sai lớp
    (3, 0.95, [500, 500, 540, 540]),    # báo nhầm nền
    (4, 0.10, C),                       # dưới ngưỡng -> C bỏ sót loại "dưới ngưỡng"
]                                       # D: không có dự đoán -> "không phát hiện"


def test_taxonomy_on_constructed_case():
    fps, fns, tp = analyse_image(GB, GC, PREDS, conf=0.25)
    assert list(tp) == [0]
    assert sorted(f["type"] for f in fps) == ["lech_vi_tri", "nen", "sai_lop", "trung_lap"]
    assert next(f for f in fps if f["type"] == "sai_lop")["gt_class"] == 1
    assert {f["gt_class"]: f["type"] for f in fns} == {1: "bi_gan_sai_lop", 4: "duoi_nguong", 5: "khong_phat_hien"}
    above = sum(1 for p in PREDS if p[1] >= 0.25)
    assert len(tp) + len(fps) == above and len(tp) + len(fns) == len(GB)          # bất biến đếm


def test_no_predictions_means_all_missed():
    fps, fns, tp = analyse_image(GB, GC, [], conf=0.25)
    assert fps == [] and len(tp) == 0 and {f["type"] for f in fns} == {"khong_phat_hien"}


def test_size_buckets_follow_coco_areas():
    assert (size_bucket(31 * 31), size_bucket(32 * 32), size_bucket(96 * 96)) == ("nho", "vua", "lon")


def test_wilson_interval_contains_point_estimate():
    lo, hi = wilson(16, 24)
    assert lo < 16 / 24 < hi and round(lo, 2) == 0.47 and round(hi, 2) == 0.82

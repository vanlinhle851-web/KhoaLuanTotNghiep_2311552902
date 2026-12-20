"""Kiểm thử đơn vị cho lõi nghiên cứu: danh mục, ánh xạ lớp, phép đo IoU / ghép cặp / ma trận nhầm lẫn, chia tập theo cảnh."""
import numpy as np
import pytest

from ml.evaluate import confusion, iou_matrix, match_same_class
from ml.prepare_data import build_scenes, read_labels, stratified_group_split
from vntsr.catalog import class_names, get_sign, load_catalog
from vntsr.engines import create_engine
from vntsr.engines.base import Engine, EngineError
from vntsr.engines.ultra import build_class_map


def test_catalog_integrity():
    cat = load_catalog()
    assert [c["id"] for c in cat] == list(range(52))
    assert len(set(class_names())) == 52
    assert all(c["name_vi"] and c["description"] and c["group"] in {"cam", "nguy_hiem", "hieu_lenh", "chi_dan", "phu", "khac"} for c in cat)
    assert get_sign(2)["code"] == "P.102"
    with pytest.raises(KeyError):
        get_sign(52)


def test_class_map_accepts_code_raw_and_vietnamese_names():
    cat = load_catalog()
    assert build_class_map({i: c["code"] for i, c in enumerate(cat)}) == {i: i for i in range(52)}
    assert build_class_map({i: c["raw"] for i, c in enumerate(cat)}) == {i: i for i in range(52)}
    assert build_class_map({0: "Cấm đi ngược chiều", 1: "Chỉ dành cho xe máy*"}) == {0: 2, 1: 25}
    with pytest.raises(EngineError):
        build_class_map({0: "lop_khong_ton_tai"})


def test_engine_input_validation_and_factory():
    with pytest.raises(EngineError):
        Engine.check_image(np.zeros((10, 10), dtype=np.uint8))
    with pytest.raises(EngineError):
        Engine.check_image(np.zeros((8, 8, 3), dtype=np.uint8))
    with pytest.raises(EngineError):
        create_engine("khong_ho_tro", "x.pt")
    with pytest.raises(EngineError):
        create_engine("ultralytics", "khong_co_file.pt")


def test_iou_matrix():
    a = np.array([[0, 0, 10, 10]], dtype=float)
    b = np.array([[0, 0, 10, 10], [5, 0, 15, 10], [20, 20, 30, 30]], dtype=float)
    np.testing.assert_allclose(iou_matrix(a, b)[0], [1.0, 1 / 3, 0.0], atol=1e-6)
    assert iou_matrix(np.zeros((0, 4)), b).shape == (0, 3)


def test_match_same_class_greedy_by_score():
    gt = (np.array([[0, 0, 10, 10], [50, 50, 60, 60]], dtype=float), np.array([1, 2]))
    preds = [(1, 0.9, (0, 0, 10, 10)), (1, 0.8, (1, 1, 10, 10)),      # trùng một GT -> cái điểm thấp là FP
             (3, 0.7, (50, 50, 60, 60)),                               # sai lớp -> FP
             (2, 0.6, (50, 50, 60, 61))]
    res = sorted(match_same_class(gt, preds), reverse=True)
    assert [(round(s, 1), tp) for s, tp, _ in res] == [(0.9, True), (0.8, False), (0.7, False), (0.6, True)]


def test_confusion_matrix_counts_misclass_miss_and_false_alarm():
    gts = {1: (np.array([[0, 0, 10, 10], [50, 50, 60, 60], [100, 100, 110, 110]], dtype=float), np.array([0, 1, 2]))}
    dets = {1: [(0, 0.9, (0, 0, 10, 10)), (2, 0.9, (50, 50, 60, 60)), (1, 0.9, (200, 200, 210, 210)), (0, 0.1, (100, 100, 110, 110))]}
    cm = confusion(gts, dets, n_cls=3, conf=0.5)
    assert cm[0, 0] == 1 and cm[1, 2] == 1          # đúng; nhầm lớp 1 -> 2
    assert cm[2, 3] == 1 and cm[3, 1] == 1          # bỏ sót lớp 2; báo nhầm lớp 1 trên nền
    assert cm.sum() == 4


def test_read_labels_reports_errors(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("0 0.5 0.5 0.1 0.1\n99 0.5 0.5 0.1 0.1\n1 1.5 0.5 0.1 0.1\n1 0.5 0.5\n\n2 0.2 0.2 0.0 0.1\n", encoding="utf-8")
    boxes, errs = read_labels(p, n_classes=52)
    assert boxes == [(0, 0.5, 0.5, 0.1, 0.1)] and len(errs) == 4


def test_scenes_cut_on_visual_change_size_change_and_max_len():
    def rec(v, size=(960, 540)):
        return {"thumb": np.full((18, 32), v, dtype=np.float32), "size": size}
    recs = [rec(10), rec(12), rec(11), rec(90), rec(91), rec(91, (1920, 1080)), rec(92, (1920, 1080))]
    assert build_scenes(recs, threshold=30, max_len=40) == [[0, 1, 2], [3, 4], [5, 6]]
    assert build_scenes([rec(1)] * 5, threshold=30, max_len=2) == [[0, 1], [2, 3], [4]]


def test_group_split_keeps_scenes_whole_and_spreads_classes():
    rng = np.random.default_rng(0)
    records, scenes = [], []
    for g in range(60):
        idx = []
        for _ in range(5):
            idx.append(len(records))
            records.append({"boxes": [(g % 4, 0.5, 0.5, 0.1, 0.1)] * int(rng.integers(1, 3))})
        scenes.append(idx)
    ratios = {"train": 0.7, "val": 0.15, "test": 0.15}
    a1 = stratified_group_split(scenes, records, 4, ratios, seed=42)
    assert a1 == stratified_group_split(scenes, records, 4, ratios, seed=42)          # tất định theo seed
    assert set(a1) == set(range(60)) and set(a1.values()) == {"train", "val", "test"}
    for s in ratios:                                                                  # mỗi tập có đủ 4 lớp
        assert {g % 4 for g, sp in a1.items() if sp == s} == {0, 1, 2, 3}
    share = sum(1 for sp in a1.values() if sp == "train") / 60
    assert 0.55 <= share <= 0.8

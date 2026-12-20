"""Data test trên dữ liệu thật đã xử lý (bỏ qua nếu chưa chạy ml.prepare_data)."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed" / "vnts"
pytestmark = pytest.mark.skipif(not (OUT / "manifest.json").exists(), reason="chưa có data/processed/vnts — chạy: python -m ml.prepare_data")


@pytest.fixture(scope="module")
def manifest():
    return json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))


def test_schema_and_counts(manifest):
    files = manifest["files"]
    assert manifest["n_images"] == len(files) == 3216
    assert {f["split"] for f in files} == {"train", "val", "test"}
    for s in ("train", "val", "test"):
        n = sum(1 for f in files if f["split"] == s)
        assert len(list((OUT / "images" / s).glob("*.jpg"))) == n == len(list((OUT / "labels" / s).glob("*.txt")))


def test_splits_disjoint_by_image_and_by_scene(manifest):
    by = {s: [f for f in manifest["files"] if f["split"] == s] for s in ("train", "val", "test")}
    stems = [{f["stem"] for f in v} for v in by.values()]
    scenes = [{f["scene"] for f in v} for v in by.values()]
    sha = [{f["sha1"] for f in v} for v in by.values()]
    for sets in (stems, scenes, sha):                 # không ảnh, cảnh hay nội dung ảnh nào nằm ở hai tập
        assert not (sets[0] & sets[1]) and not (sets[0] & sets[2]) and not (sets[1] & sets[2])


def test_labels_valid_and_train_has_all_classes():
    seen = {s: set() for s in ("train", "val", "test")}
    for s in seen:
        for p in (OUT / "labels" / s).glob("*.txt"):
            for row in p.read_text().splitlines():
                c, x, y, w, h = row.split()
                assert 0 <= int(c) < 52 and all(0 <= float(v) <= 1 for v in (x, y, w, h)) and float(w) > 0 and float(h) > 0
                seen[s].add(int(c))
    assert len(seen["train"]) == 52
    assert seen["val"] <= seen["train"] and seen["test"] <= seen["train"]


def test_manifest_hash_reproducible(manifest):
    digest = hashlib.sha1("".join(f"{f['stem']}{f['split']}{f['sha1']}{f['label_sha1']}" for f in manifest["files"]).encode()).hexdigest()
    assert digest == manifest["data_hash"]
    stats = json.loads((ROOT / "artifacts" / "reports" / "data" / "dataset_stats.json").read_text(encoding="utf-8"))
    assert stats["data_hash"] == manifest["data_hash"] and stats["n_boxes"] == 8334
    assert stats["validation"]["n_label_errors"] == 0 and stats["validation"]["corrupt_images"] == []


def test_coco_annotations_match_yolo_labels():
    for s in ("val", "test"):
        coco = json.loads((OUT / f"annotations_{s}.json").read_text(encoding="utf-8"))
        n_boxes = sum(len(p.read_text().splitlines()) for p in (OUT / "labels" / s).glob("*.txt"))
        assert len(coco["annotations"]) == n_boxes and len(coco["images"]) == len(list((OUT / "images" / s).glob("*.jpg")))
        assert len(coco["categories"]) == 52

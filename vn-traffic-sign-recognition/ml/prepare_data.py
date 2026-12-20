"""Chuẩn bị dữ liệu VNTS: xác thực -> gom cảnh -> chia train/val/test theo nhóm có phân tầng -> manifest.

Chạy (từ thư mục gốc dự án):
    python -m ml.prepare_data --config ml/configs/dataset.yaml

Đầu ra (trong out_dir):
    images/{train,val,test}/*.jpg, labels/{train,val,test}/*.txt   (bố cục Ultralytics YOLO)
    data.yaml                      (cấu hình dataset cho Ultralytics)
    annotations_{split}.json       (COCO, dùng cho bộ đánh giá thống nhất pycocotools)
    manifest.json                  (phiên bản dữ liệu: danh sách file + sha1 + hash tổng)
và báo cáo thống kê trong report_dir.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import random
import shutil
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from vntsr.catalog import load_catalog

IMG_EXTS = {".jpg", ".jpeg", ".png"}
SPLIT_ORDER = ("train", "val", "test")


def ordered_splits(ratios: dict) -> list[str]:
    """Thứ tự tập cố định, KHÔNG phụ thuộc thứ tự khoá trong YAML: val và test cùng tỉ lệ nên hoà nhau, và thứ tự duyệt
    quyết định cách phá hoà — trước đây một file cấu hình bị ghi lại với khoá sắp theo ABC đã cho ra cách chia khác."""
    return sorted(ratios, key=SPLIT_ORDER.index)


def read_labels(path: Path, n_classes: int) -> tuple[list[tuple[int, float, float, float, float]], list[str]]:
    """Đọc 1 file nhãn YOLO, trả (các hộp hợp lệ, danh sách lỗi)."""
    boxes, errors = [], []
    for ln, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not row.strip():
            continue
        parts = row.split()
        if len(parts) != 5:
            errors.append(f"{path.name}:{ln} số cột != 5")
            continue
        try:
            c = int(parts[0])
            x, y, w, h = (float(v) for v in parts[1:])
        except ValueError:
            errors.append(f"{path.name}:{ln} không parse được")
            continue
        if not 0 <= c < n_classes:
            errors.append(f"{path.name}:{ln} class id {c} ngoài phạm vi")
            continue
        if w <= 0 or h <= 0 or not all(0.0 <= v <= 1.0 for v in (x, y, w, h)):
            errors.append(f"{path.name}:{ln} toạ độ ngoài [0,1] hoặc kích thước <= 0")
            continue
        boxes.append((c, x, y, w, h))
    return boxes, errors


def gray_thumb(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("L").resize((32, 18)), dtype=np.float32)


def dhash(img: Image.Image, size: int = 8) -> int:
    g = np.asarray(img.convert("L").resize((size + 1, size)), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_scenes(records: list[dict], threshold: float, max_len: int) -> list[list[int]]:
    """Gom các khung hình liên tiếp (theo số thứ tự file) thành cảnh."""
    scenes, cur = [], [0]
    for i in range(1, len(records)):
        prev, now = records[i - 1], records[i]
        diff = float(np.abs(now["thumb"] - prev["thumb"]).mean())
        cut = diff > threshold or now["size"] != prev["size"] or len(cur) >= max_len
        if cut:
            scenes.append(cur)
            cur = []
        cur.append(i)
    scenes.append(cur)
    return scenes


def stratified_group_split(scenes, records, n_classes, ratios, seed):
    """Phân tầng lặp theo nhóm: xử lý lớp hiếm trước, gán cả cảnh vào tập đang thiếu lớp đó nhất."""
    rng = random.Random(seed)
    splits = ordered_splits(ratios)
    g_counts = []
    for sc in scenes:
        cnt = np.zeros(n_classes, dtype=np.int64)
        for i in sc:
            for b in records[i]["boxes"]:
                cnt[b[0]] += 1
        g_counts.append(cnt)
    g_counts = np.stack(g_counts)
    g_sizes = np.array([len(s) for s in scenes])
    total_c = g_counts.sum(0)
    desired_c = {s: total_c * ratios[s] for s in splits}
    desired_n = {s: g_sizes.sum() * ratios[s] for s in splits}
    assign: dict[int, str] = {}

    def put(g: int, s: str) -> None:
        assign[g] = s
        desired_c[s] = desired_c[s] - g_counts[g]
        desired_n[s] -= g_sizes[g]

    for c in np.argsort(total_c, kind="stable"):
        groups = [g for g in range(len(scenes)) if g not in assign and g_counts[g, c] > 0]
        rng.shuffle(groups)
        groups.sort(key=lambda g: -g_counts[g, c])
        for g in groups:
            best = max(splits, key=lambda s: (desired_c[s][c], desired_n[s], rng.random()))
            put(g, best)
    rest = [g for g in range(len(scenes)) if g not in assign]
    rng.shuffle(rest)
    for g in rest:
        put(g, max(splits, key=lambda s: (desired_n[s], rng.random())))

    # Bước sửa: lớp có >= 3 cảnh mà vắng mặt ở một tập -> chuyển cảnh nhỏ nhất chứa lớp đó sang,
    # với điều kiện tập cho không mất lớp nào (do các biển hay xuất hiện cùng nhau trong một cảnh).
    def present(s: str) -> np.ndarray:
        idx = [g for g, sp in assign.items() if sp == s]
        return g_counts[idx].sum(0) if idx else np.zeros(n_classes, dtype=np.int64)

    n_groups_c = (g_counts > 0).sum(0)
    for _ in range(3):
        moved = False
        for s in splits:
            for c in np.argsort(total_c, kind="stable"):
                if present(s)[c] > 0 or n_groups_c[c] < 3:
                    continue
                cands = []
                for g, donor in assign.items():
                    if donor == s or g_counts[g, c] == 0:
                        continue
                    after = present(donor) - g_counts[g]
                    if np.all((after > 0) | (g_counts[g] == 0)):
                        cands.append((donor != "train", g_sizes[g], g))
                if cands:
                    assign[min(cands)[2]] = s
                    moved = True
        if not moved:
            break
    return assign


def place(src: Path, dst: Path, mode: str) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    if mode == "hardlink":
        try:
            os.link(src, dst)
            return
        except OSError:
            pass
    shutil.copy2(src, dst)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="ml/configs/dataset.yaml")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    raw, out, rep = Path(cfg["raw_dir"]), Path(cfg["out_dir"]), Path(cfg["report_dir"])
    catalog = load_catalog()
    n_classes = len(catalog)

    raw_names = (raw / "classes.txt").read_text(encoding="utf-8").splitlines()
    assert [c["raw"] for c in catalog] == raw_names, "Catalog không khớp classes.txt của dữ liệu gốc"

    # ---- 1. Kiểm kê + xác thực -------------------------------------------------
    img_paths = sorted(p for p in (raw / "images").iterdir() if p.suffix.lower() in IMG_EXTS)
    records, errors, corrupt, missing_label = [], [], [], []
    for p in img_paths:
        lp = raw / "labels" / f"{p.stem}.txt"
        if not lp.exists():
            missing_label.append(p.name)
            continue
        try:
            with Image.open(p) as im:
                im.load()
                size, thumb, dh = im.size, gray_thumb(im), dhash(im, cfg["leakage_check"]["dhash_size"])
        except Exception as e:  # ảnh hỏng
            corrupt.append(f"{p.name}: {e}")
            continue
        boxes, errs = read_labels(lp, n_classes)
        errors += errs
        records.append({"stem": p.stem, "img": p, "lbl": lp, "size": size, "thumb": thumb, "dhash": dh, "boxes": boxes})
    records.sort(key=lambda r: r["stem"])

    exact_dups = collections.Counter(sha1_file(r["img"]) for r in records)
    n_exact_dup = sum(v - 1 for v in exact_dups.values() if v > 1)

    # ---- 2. Gom cảnh + chia tập -----------------------------------------------
    sp = cfg["split"]
    scenes = build_scenes(records, sp["scene_cut_threshold"], sp["max_scene_len"])
    assign = stratified_group_split(scenes, records, n_classes, sp["ratios"], cfg["seed"])
    for g, sc in enumerate(scenes):
        for i in sc:
            records[i]["scene"], records[i]["split"] = g, assign[g]

    # ---- 3. Ghi dataset đã xử lý ----------------------------------------------
    if out.exists():
        shutil.rmtree(out)
    files = []
    for r in records:
        s = r["split"]
        place(r["img"], out / "images" / s / r["img"].name, cfg["link_mode"])
        place(r["lbl"], out / "labels" / s / r["lbl"].name, cfg["link_mode"])
        files.append({"stem": r["stem"], "split": s, "scene": r["scene"], "width": r["size"][0], "height": r["size"][1],
                      "n_boxes": len(r["boxes"]), "sha1": sha1_file(r["img"]),
                      "label_sha1": sha1_file(r["lbl"])})

    data_yaml = {"path": str(out.resolve()).replace("\\", "/"), "train": "images/train", "val": "images/val",
                 "test": "images/test", "names": {c["id"]: c["code"] for c in catalog}}
    (out / "data.yaml").write_text(yaml.safe_dump(data_yaml, allow_unicode=True, sort_keys=False), encoding="utf-8")

    for s in sp["ratios"]:
        coco = {"images": [], "annotations": [], "categories": [{"id": c["id"], "name": c["code"]} for c in catalog]}
        aid = 1
        for r in (r for r in records if r["split"] == s):
            W, H = r["size"]
            iid = int(r["stem"])
            coco["images"].append({"id": iid, "file_name": r["img"].name, "width": W, "height": H})
            for c, x, y, w, h in r["boxes"]:
                bw, bh = w * W, h * H
                coco["annotations"].append({"id": aid, "image_id": iid, "category_id": c, "iscrowd": 0,
                                            "bbox": [round(x * W - bw / 2, 2), round(y * H - bh / 2, 2), round(bw, 2), round(bh, 2)],
                                            "area": round(bw * bh, 2)})
                aid += 1
        (out / f"annotations_{s}.json").write_text(json.dumps(coco), encoding="utf-8")

    digest = hashlib.sha1("".join(f"{f['stem']}{f['split']}{f['sha1']}{f['label_sha1']}" for f in files).encode()).hexdigest()
    manifest = {"dataset": cfg["name"], "version": cfg["version"], "source": cfg["source"], "seed": cfg["seed"],
                "split_config": sp, "n_images": len(files), "data_hash": digest, "files": files}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    # ---- 4. Thống kê + kiểm tra rò rỉ ----------------------------------------
    splits = ordered_splits(sp["ratios"])
    per_split = {s: {"images": 0, "boxes": 0, "scenes": set(), "class_boxes": [0] * n_classes} for s in splits}
    side_px, sizes = [], collections.Counter()
    for r in records:
        d = per_split[r["split"]]
        d["images"] += 1
        d["scenes"].add(r["scene"])
        sizes[f"{r['size'][0]}x{r['size'][1]}"] += 1
        for c, _x, _y, w, h in r["boxes"]:
            d["boxes"] += 1
            d["class_boxes"][c] += 1
            side_px.append(float(np.sqrt(w * r["size"][0] * h * r["size"][1])))
    for d in per_split.values():
        d["scenes"] = len(d["scenes"])
    side = np.array(side_px)

    # gần trùng khác tập: so dHash giữa (train) và (val+test), giữa val và test
    max_h = cfg["leakage_check"]["max_hamming"]
    by_split = {s: np.array([r["dhash"] for r in records if r["split"] == s], dtype=np.uint64) for s in splits}

    def near_dups(a: np.ndarray, b: np.ndarray) -> int:
        """Số cặp (ảnh tập a, ảnh tập b) có khoảng cách Hamming dHash <= ngưỡng."""
        return int(sum(int((np.bitwise_count(np.bitwise_xor(b, h)) <= max_h).sum()) for h in a))

    leak = {"train~val": near_dups(by_split["val"], by_split["train"]),
            "train~test": near_dups(by_split["test"], by_split["train"]),
            "val~test": near_dups(by_split["test"], by_split["val"])}

    total_boxes = [sum(per_split[s]["class_boxes"][c] for s in splits) for c in range(n_classes)]
    stats = {
        "dataset": cfg["name"], "version": cfg["version"], "data_hash": digest,
        "n_images": len(records), "n_boxes": int(len(side)), "n_classes": n_classes,
        "n_scenes": len(scenes), "image_sizes": dict(sizes),
        "validation": {"corrupt_images": corrupt, "missing_label_files": missing_label, "label_errors": errors[:50],
                       "n_label_errors": len(errors), "exact_duplicate_images": n_exact_dup,
                       "images_without_boxes": sum(1 for r in records if not r["boxes"])},
        "box_side_px": {"min": float(side.min()), "p5": float(np.percentile(side, 5)), "p25": float(np.percentile(side, 25)),
                        "median": float(np.median(side)), "p75": float(np.percentile(side, 75)),
                        "p95": float(np.percentile(side, 95)), "max": float(side.max())},
        "box_size_share": {"small_lt32": float((side < 32).mean()), "medium_32_96": float(((side >= 32) & (side < 96)).mean()),
                           "large_ge96": float((side >= 96).mean())},
        "splits": per_split,
        "near_duplicate_pairs_across_splits": {"max_hamming": max_h, **leak},
        "classes": [{"id": c["id"], "code": c["code"], "name_vi": c["name_vi"], "group": c["group"], "boxes": total_boxes[c["id"]],
                     **{s: per_split[s]["class_boxes"][c["id"]] for s in splits}} for c in catalog],
        "classes_missing_in": {s: [catalog[c]["code"] for c in range(n_classes) if per_split[s]["class_boxes"][c] == 0] for s in splits},
    }
    rep.mkdir(parents=True, exist_ok=True)
    (rep / "dataset_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"images={len(records)} boxes={len(side)} scenes={len(scenes)} data_hash={digest[:12]}")
    for s in splits:
        d = per_split[s]
        print(f"  {s:5s}: images={d['images']:4d} ({d['images'] / len(records):.1%}) boxes={d['boxes']:4d} scenes={d['scenes']:3d} "
              f"classes_present={sum(1 for v in d['class_boxes'] if v)}/{n_classes}")
    print("  validation:", {k: (len(v) if isinstance(v, list) else v) for k, v in stats["validation"].items()})
    print("  near-duplicate pairs across splits:", leak)
    print("  classes missing:", stats["classes_missing_in"])


if __name__ == "__main__":
    main()

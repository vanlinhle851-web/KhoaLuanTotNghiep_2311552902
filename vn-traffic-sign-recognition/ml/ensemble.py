"""Kết hợp ĐA KIẾN TRÚC bằng Weighted Boxes Fusion (WBF) từ dự đoán đã lưu của từng model — không cần GPU.

    python -m ml.ensemble --name ENS01_wbf_top3 --members E05_yolo11s E03_yolov8s E08_frcnn_mnv3 --split val

Đọc artifacts/reports/eval/<member>/predictions_<split>.json (sinh bởi ml.evaluate), hợp nhất hộp cùng lớp có IoU >= iou_thr
(toạ độ trung bình có trọng số theo điểm; điểm = tổng điểm / số model), rồi chấm bằng đúng bộ đánh giá pycocotools.
Kết quả: artifacts/reports/eval/<name>/metrics_<split>.json (cùng schema với ml.evaluate, thêm khối `ensemble`).
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

from ml.common import ROOT, data_manifest, now, write_json
from ml.evaluate import CONF_GRID, EVAL_DIR, confusion, iou_matrix, match_same_class, operating_conf
from vntsr.catalog import load_catalog


def wbf_image(dets_per_model: list[list[tuple[int, float, tuple]]], iou_thr: float = 0.55, skip: float = 0.001) -> list[tuple[int, float, tuple]]:
    """WBF cho một ảnh. Mỗi phần tử: (class_id, score, (x1, y1, x2, y2))."""
    n_models = len(dets_per_model)
    by_cls: dict[int, list[tuple[float, tuple]]] = defaultdict(list)
    for dets in dets_per_model:
        for c, s, b in dets:
            if s >= skip:
                by_cls[c].append((s, b))
    out = []
    for c, items in by_cls.items():
        items.sort(key=lambda t: -t[0])
        clusters: list[dict] = []           # mỗi cụm: tổng điểm, tổng toạ độ có trọng số, số hộp, hộp hợp nhất hiện tại
        for s, b in items:
            b = np.array(b, dtype=np.float64)
            best, best_iou = None, iou_thr
            if clusters:
                ious = iou_matrix(b[None, :], np.stack([cl["box"] for cl in clusters]))[0]
                j = int(np.argmax(ious))
                if ious[j] >= best_iou:
                    best = clusters[j]
            if best is None:
                clusters.append({"sum_s": s, "sum_b": b * s, "n": 1, "box": b})
            else:
                best["sum_s"] += s
                best["sum_b"] += b * s
                best["n"] += 1
                best["box"] = best["sum_b"] / best["sum_s"]
        for cl in clusters:
            score = cl["sum_s"] / cl["n"] * min(cl["n"], n_models) / n_models     # phạt cụm chỉ có ít model đồng thuận
            out.append((c, float(score), tuple(float(v) for v in cl["box"])))
    return sorted(out, key=lambda t: -t[1])[:300]


def run(name: str, members: list[str], split: str, iou_thr: float) -> dict:
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval

    catalog = load_catalog()
    n_cls = len(catalog)
    data_yaml = ROOT / "data" / "processed" / "vnts" / "data.yaml"
    root = Path(yaml.safe_load(data_yaml.read_text(encoding="utf-8"))["path"])
    with contextlib.redirect_stdout(io.StringIO()):
        coco = COCO(str(root / f"annotations_{split}.json"))
    per_model = []
    for m in members:
        f = EVAL_DIR / m / f"predictions_{split}.json"
        if not f.exists():
            raise FileNotFoundError(f"Thiếu dự đoán của {m} trên {split}: chạy python -m ml.evaluate --models {m} --split {split}")
        d = defaultdict(list)
        for p in json.loads(f.read_text(encoding="utf-8")):
            x, y, w, h = p["bbox"]
            d[p["image_id"]].append((p["category_id"], p["score"], (x, y, x + w, y + h)))
        per_model.append(d)

    gts, dets, coco_dets = {}, {}, []
    for iid in sorted(coco.imgs):
        anns = coco.loadAnns(coco.getAnnIds(imgIds=iid))
        gts[iid] = (np.array([[a["bbox"][0], a["bbox"][1], a["bbox"][0] + a["bbox"][2], a["bbox"][1] + a["bbox"][3]] for a in anns]).reshape(-1, 4),
                    np.array([a["category_id"] for a in anns], dtype=np.int64))
        dets[iid] = wbf_image([pm.get(iid, []) for pm in per_model], iou_thr)
        coco_dets += [{"image_id": iid, "category_id": c, "bbox": [b[0], b[1], b[2] - b[0], b[3] - b[1]], "score": round(s, 5)} for c, s, b in dets[iid]]

    with contextlib.redirect_stdout(io.StringIO()):
        ev = COCOeval(coco, coco.loadRes(coco_dets), "bbox")
        ev.evaluate()
        ev.accumulate()
        ev.summarize()
    names = ["map50_95", "map50", "map75", "ap_small", "ap_medium", "ap_large", "ar1", "ar10", "ar100", "ar_small", "ar_medium", "ar_large"]
    stats = {k: float(v) for k, v in zip(names, ev.stats, strict=True)}
    n_gt_c = defaultdict(int)
    for a in coco.anns.values():
        n_gt_c[a["category_id"]] += 1
    per_class = []
    for k, cid in enumerate(ev.params.catIds):
        if n_gt_c[cid]:
            pa, p5 = ev.eval["precision"][:, :, k, 0, 2], ev.eval["precision"][0, :, k, 0, 2]
            per_class.append({"id": int(cid), "code": catalog[cid]["code"], "name_vi": catalog[cid]["name_vi"], "group": catalog[cid]["group"],
                              "n_gt": n_gt_c[cid], "ap50_95": float(pa[pa > -1].mean()) if (pa > -1).any() else 0.0,
                              "ap50": float(p5[p5 > -1].mean()) if (p5 > -1).any() else 0.0})

    matched = [m for iid in gts for m in match_same_class(gts[iid], dets[iid])]
    n_gt = int(sum(len(g[1]) for g in gts.values()))
    sc, tp = np.array([m[0] for m in matched]), np.array([m[1] for m in matched], dtype=bool)
    pc = np.array([m[2] for m in matched], dtype=np.int64)
    curve = []
    for c in CONF_GRID:
        keep = sc >= c
        p, r = (tp[keep].sum() / keep.sum() if keep.sum() else 0.0), (tp[keep].sum() / n_gt if n_gt else 0.0)
        curve.append({"conf": float(c), "precision": float(p), "recall": float(r), "f1": float(2 * p * r / (p + r)) if p + r else 0.0})
    best = max(curve, key=lambda d: d["f1"])
    out_dir = EVAL_DIR / name
    op_conf, op_source = operating_conf(out_dir, split, best["conf"])
    op = min(curve, key=lambda d: abs(d["conf"] - op_conf))
    keep = sc >= op_conf
    tp_c, pred_c = np.bincount(pc[keep & tp], minlength=n_cls), np.bincount(pc[keep], minlength=n_cls)
    for row in per_class:
        i = row["id"]
        row["precision"] = float(tp_c[i] / pred_c[i]) if pred_c[i] else 0.0
        row["recall"] = float(tp_c[i] / n_gt_c[i])
    out_dir.mkdir(parents=True, exist_ok=True)
    np.save(out_dir / f"confusion_{split}.npy", confusion(gts, dets, n_cls, op_conf))
    (out_dir / f"predictions_{split}.json").write_text(json.dumps(coco_dets), encoding="utf-8")
    res = {"model_id": name, "split": split, "evaluated_at": now(), "ensemble": {"method": "WBF", "members": members, "iou_thr": iou_thr},
           "data": data_manifest(data_yaml), "n_images": len(gts), "n_gt": n_gt, "n_classes_in_split": len(per_class),
           "eval_settings": {"conf": 0.001, "evaluator": "pycocotools COCOeval bbox", "fusion": f"WBF iou_thr={iou_thr}"},
           **stats, "best_f1": best, "operating_point": {"conf": float(op_conf), "source": op_source,
                                                         **{k: op[k] for k in ("precision", "recall", "f1")}},
           "pr_curve": curve, "per_class": per_class}
    write_json(out_dir / f"metrics_{split}.json", res)
    print(f"[{name}] {split}: mAP50-95={stats['map50_95']:.4f} mAP50={stats['map50']:.4f} APs={stats['ap_small']:.4f} "
          f"F1={op['f1']:.3f}@{op_conf:.2f} · thành viên: {', '.join(members)}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--members", nargs="+", required=True)
    ap.add_argument("--split", choices=["val", "test"], default="val")
    ap.add_argument("--iou-thr", type=float, default=0.55)
    a = ap.parse_args()
    if len(a.members) < 2:
        raise SystemExit("Cần ít nhất 2 model thành viên")
    run(a.name, a.members, a.split, a.iou_thr)


if __name__ == "__main__":
    main()

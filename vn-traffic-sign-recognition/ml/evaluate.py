"""Bộ đánh giá THỐNG NHẤT cho mọi họ kiến trúc (cùng dữ liệu, cùng mã chấm điểm pycocotools).

    python -m ml.evaluate --models E01_yolov8n_base E04_yolo11n --split val
    python -m ml.evaluate --models E05_yolo11s --split test          # test: chỉ chạy cho model đã chốt

Mỗi model được suy luận qua `vntsr.engines` (đúng đường code mà ứng dụng web dùng) với conf=0.001,
sau đó tính:
  - mAP@0.5:0.95, mAP@0.5, mAP@0.75, AP theo cỡ vật thể (small/medium/large), AR — pycocotools;
  - AP theo từng lớp; precision / recall / F1 vi mô tại IoU 0.5 theo ngưỡng conf và ngưỡng F1 tốt nhất;
  - ma trận nhầm lẫn tại ngưỡng vận hành (ngưỡng F1 tốt nhất tìm trên VALIDATION, không tìm trên test).
Kết quả: artifacts/reports/eval/<model_id>/metrics_<split>.json (+ dự đoán COCO, ma trận nhầm lẫn .npy).
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

from ml.common import ROOT, data_manifest, environment, now, write_json
from ml.registry import resolve_model
from vntsr.catalog import load_catalog
from vntsr.engines import create_engine

EVAL_DIR = ROOT / "artifacts" / "reports" / "eval"
CONF_GRID = np.round(np.arange(0.05, 0.96, 0.05), 2)


def iou_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU giữa hai tập hộp xyxy: (N,4) x (M,4) -> (N,M)."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (area_a[:, None] + area_b[None, :] - inter + 1e-9)


def match_same_class(gt, preds, iou_thr=0.5):
    """Ghép tham lam theo điểm số, cùng lớp. Trả list (score, is_tp, class_id) cho mọi dự đoán."""
    out = []
    gb, gc = gt
    used = np.zeros(len(gb), dtype=bool)
    order = np.argsort([-p[1] for p in preds])
    for i in order:
        c, s, box = preds[i]
        cand = np.where((gc == c) & ~used)[0]
        tp = False
        if len(cand):
            ious = iou_matrix(np.array([box]), gb[cand])[0]
            j = int(np.argmax(ious))
            if ious[j] >= iou_thr:
                used[cand[j]] = True
                tp = True
        out.append((s, tp, c))
    return out


def confusion(gts: dict, dets: dict, n_cls: int, conf: float, iou_thr=0.5) -> np.ndarray:
    """Ma trận (n_cls+1)x(n_cls+1): hàng = lớp thật, cột = lớp dự đoán; chỉ số cuối = nền (bỏ sót / báo nhầm)."""
    cm = np.zeros((n_cls + 1, n_cls + 1), dtype=np.int64)
    for iid, (gb, gc) in gts.items():
        pr = [p for p in dets.get(iid, []) if p[1] >= conf]
        pb = np.array([p[2] for p in pr]).reshape(-1, 4)
        ious = iou_matrix(gb, pb)
        g_used, p_used = set(), set()
        pairs = sorted(((ious[g, p], g, p) for g in range(len(gb)) for p in range(len(pr)) if ious[g, p] >= iou_thr), reverse=True)
        for _, g, p in pairs:
            if g in g_used or p in p_used:
                continue
            g_used.add(g)
            p_used.add(p)
            cm[gc[g], pr[p][0]] += 1
        for g in range(len(gb)):
            if g not in g_used:
                cm[gc[g], n_cls] += 1
        for p in range(len(pr)):
            if p not in p_used:
                cm[n_cls, pr[p][0]] += 1
    return cm


def operating_conf(out_dir: Path, split: str, best_conf: float, op_conf: float | None = None) -> tuple[float, str]:
    """BR-ML-03: ngưỡng vận hành được chọn trên validation. Chấm tập khác khi chưa có số validation -> báo lỗi,
    KHÔNG lặng lẽ chọn ngưỡng trên chính tập đó (trước đây vẫn ghi source='validation' — lỗi F-06)."""
    if op_conf is not None:
        return float(op_conf), "given"
    if split == "val":
        return float(best_conf), "self"
    vfile = out_dir / "metrics_val.json"
    if not vfile.exists():
        raise RuntimeError(f"Chưa có {vfile} — chạy với --split val trước để lấy ngưỡng vận hành (không chọn ngưỡng trên '{split}').")
    return float(json.loads(vfile.read_text(encoding="utf-8"))["best_f1"]["conf"]), "validation"


def evaluate_model(model_id: str, split: str, force: bool = False, op_conf: float | None = None) -> dict:
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval

    spec = resolve_model(model_id)
    out_dir = EVAL_DIR / model_id
    out_file = out_dir / f"metrics_{split}.json"
    if out_file.exists() and not force:
        print(f"[{model_id}] đã có {out_file.name} — bỏ qua (dùng --force để chạy lại)")
        return json.loads(out_file.read_text(encoding="utf-8"))
    catalog = load_catalog()
    n_cls = len(catalog)
    data_yaml = ROOT / spec["data"]                      # mỗi model được chấm trên đúng cách chia dữ liệu mà nó được huấn luyện
    root = Path(yaml.safe_load(data_yaml.read_text(encoding="utf-8"))["path"])
    ann_file = root / f"annotations_{split}.json"
    with contextlib.redirect_stdout(io.StringIO()):
        coco = COCO(str(ann_file))
    engine = create_engine(spec["family"], str(ROOT / spec["path"]), spec["imgsz"], device=0)
    engine.warmup()

    gts, dets, coco_dets, lat = {}, {}, [], []
    for iid, info in sorted(coco.imgs.items()):
        img = cv2.imread(str(root / "images" / split / info["file_name"]))
        anns = coco.loadAnns(coco.getAnnIds(imgIds=iid))
        gts[iid] = (np.array([[a["bbox"][0], a["bbox"][1], a["bbox"][0] + a["bbox"][2], a["bbox"][1] + a["bbox"][3]] for a in anns]).reshape(-1, 4),
                    np.array([a["category_id"] for a in anns], dtype=np.int64))
        t = time.perf_counter()
        res = engine.predict(img, conf=0.001, iou=0.7, max_det=300)
        lat.append((time.perf_counter() - t) * 1000)
        dets[iid] = [(d.class_id, d.score, d.box) for d in res]
        for d in res:
            x1, y1, x2, y2 = d.box
            coco_dets.append({"image_id": iid, "category_id": d.class_id, "bbox": [x1, y1, x2 - x1, y2 - y1], "score": round(d.score, 5)})

    # ---- COCO metrics ---------------------------------------------------------
    names = ["map50_95", "map50", "map75", "ap_small", "ap_medium", "ap_large", "ar1", "ar10", "ar100", "ar_small", "ar_medium", "ar_large"]
    per_class = []
    if coco_dets:
        with contextlib.redirect_stdout(io.StringIO()):
            ev = COCOeval(coco, coco.loadRes(coco_dets), "bbox")
            ev.evaluate()
            ev.accumulate()
            ev.summarize()
        stats = {k: float(v) for k, v in zip(names, ev.stats, strict=True)}
        prec = ev.eval["precision"]          # [T, R, K, A, M]
        cat_ids = ev.params.catIds
        n_gt_c = {c: 0 for c in cat_ids}
        for a in coco.anns.values():
            n_gt_c[a["category_id"]] += 1
        for k, cid in enumerate(cat_ids):
            if n_gt_c[cid] == 0:
                continue
            p_all, p_50 = prec[:, :, k, 0, 2], prec[0, :, k, 0, 2]
            per_class.append({"id": int(cid), "code": catalog[cid]["code"], "name_vi": catalog[cid]["name_vi"], "group": catalog[cid]["group"],
                              "n_gt": n_gt_c[cid], "ap50_95": float(p_all[p_all > -1].mean()) if (p_all > -1).any() else 0.0,
                              "ap50": float(p_50[p_50 > -1].mean()) if (p_50 > -1).any() else 0.0})
    else:
        stats = {k: 0.0 for k in names}

    # ---- P / R / F1 vi mô tại IoU 0.5 theo ngưỡng conf -------------------------
    matched = [m for iid in gts for m in match_same_class(gts[iid], dets[iid])]
    n_gt = int(sum(len(g[1]) for g in gts.values()))
    sc = np.array([m[0] for m in matched])
    tp = np.array([m[1] for m in matched], dtype=bool)
    pc = np.array([m[2] for m in matched], dtype=np.int64)
    curve = []
    for c in CONF_GRID:
        keep = sc >= c
        n_tp, n_pred = int(tp[keep].sum()), int(keep.sum())
        p, r = (n_tp / n_pred if n_pred else 0.0), (n_tp / n_gt if n_gt else 0.0)
        curve.append({"conf": float(c), "precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0})
    best = max(curve, key=lambda d: d["f1"])
    op_conf, op_source = operating_conf(out_dir, split, best["conf"], op_conf)
    op = min(curve, key=lambda d: abs(d["conf"] - op_conf))
    gt_per_c = np.bincount(np.concatenate([g[1] for g in gts.values()]) if n_gt else np.array([], dtype=np.int64), minlength=n_cls)
    keep = sc >= op_conf
    tp_c = np.bincount(pc[keep & tp], minlength=n_cls)
    pred_c = np.bincount(pc[keep], minlength=n_cls)
    for row in per_class:
        i = row["id"]
        row["precision"] = float(tp_c[i] / pred_c[i]) if pred_c[i] else 0.0
        row["recall"] = float(tp_c[i] / gt_per_c[i]) if gt_per_c[i] else 0.0

    cm = confusion(gts, dets, n_cls, op_conf)
    out_dir.mkdir(parents=True, exist_ok=True)
    np.save(out_dir / f"confusion_{split}.npy", cm)
    (out_dir / f"predictions_{split}.json").write_text(json.dumps(coco_dets), encoding="utf-8")
    lat = np.array(lat[5:] or lat)
    res = {"model_id": model_id, "split": split, "evaluated_at": now(), "model": spec, "data": data_manifest(data_yaml),
           "n_images": len(gts), "n_gt": n_gt, "n_classes_in_split": len(per_class),
           "eval_settings": {"conf": 0.001, "nms_iou": 0.7, "max_det": 300, "evaluator": "pycocotools COCOeval bbox"},
           **stats, "best_f1": best, "operating_point": {"conf": float(op_conf), "source": op_source, **{k: op[k] for k in ("precision", "recall", "f1")}},
           "pr_curve": curve, "per_class": per_class,
           "latency_eval_ms": {"note": "end-to-end tại conf=0.001, batch 1, GPU — chỉ tham khảo; số đo chính thức ở ml.benchmark",
                               "p50": float(np.percentile(lat, 50)), "p95": float(np.percentile(lat, 95))},
           "env": environment()}
    write_json(out_file, res)
    print(f"[{model_id}] {split}: mAP50-95={stats['map50_95']:.4f} mAP50={stats['map50']:.4f} APs={stats['ap_small']:.4f} "
          f"F1={op['f1']:.3f}@{op_conf:.2f} (P={op['precision']:.3f} R={op['recall']:.3f}) lat p50={res['latency_eval_ms']['p50']:.1f} ms")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--split", choices=["val", "test"], default="val")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for m in a.models:
        evaluate_model(m, a.split, a.force)


if __name__ == "__main__":
    main()

"""ML-05 · Phân tích lỗi từ dự đoán ĐÃ LƯU (không cần GPU, không chạy lại model).

Đầu vào: artifacts/reports/eval/<id>/predictions_<split>.json + metrics_<split>.json (ngưỡng vận hành), nhãn COCO của
đúng cách chia mà model được huấn luyện. Mọi phép ghép dùng IoU >= 0,5 tại ngưỡng vận hành — cùng quy ước với
`ml/evaluate.py` (P/R/F1, ma trận nhầm lẫn).

Phân loại lỗi:
  Dự đoán sai (FP) — trùng lặp (cùng lớp, hộp thật đã được ghép) · sai lớp (IoU >= 0,5 với hộp thật lớp khác) ·
                     lệch vị trí (cùng lớp, 0,1 <= IoU < 0,5) · lệch + sai lớp · báo nhầm nền (IoU < 0,1 với mọi hộp thật)
  Bỏ sót (FN)      — bị gán sai lớp · điểm dưới ngưỡng (có dự đoán đúng lớp, IoU >= 0,5 nhưng score < ngưỡng) ·
                     định vị kém (dự đoán đúng lớp trên ngưỡng nhưng IoU < 0,5) · không phát hiện

    python -m ml.error_analysis --models E04_yolo11n --split val
Kết quả: artifacts/reports/error_analysis/<id>_<split>.json + hình errors_<id>_<split>_*.jpg; tổng hợp docs/ai/ERROR_ANALYSIS.md
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml

from ml.common import ROOT, now, write_json
from ml.evaluate import EVAL_DIR, iou_matrix
from ml.registry import resolve_model
from vntsr.catalog import load_catalog

OUT_DIR = ROOT / "artifacts" / "reports" / "error_analysis"
DOC = ROOT / "docs" / "ai" / "ERROR_ANALYSIS.md"
STATS = ROOT / "artifacts" / "reports" / "data" / "dataset_stats.json"
SIZE_EDGES = (32 ** 2, 96 ** 2)                       # ngưỡng diện tích COCO (pixel ảnh gốc)
FREQ_EDGES = (30, 100)                                # số hộp của lớp trong tập train: hiếm < 30 <= vừa < 100 <= nhiều
FP_TYPES = ("trung_lap", "sai_lop", "lech_vi_tri", "lech_va_sai_lop", "nen")
FN_TYPES = ("bi_gan_sai_lop", "duoi_nguong", "dinh_vi_kem", "khong_phat_hien")
LABEL = {"trung_lap": "Trùng lặp", "sai_lop": "Sai lớp", "lech_vi_tri": "Lệch vị trí", "lech_va_sai_lop": "Lệch + sai lớp",
         "nen": "Báo nhầm nền", "bi_gan_sai_lop": "Bị gán sai lớp", "duoi_nguong": "Điểm dưới ngưỡng",
         "dinh_vi_kem": "Định vị kém", "khong_phat_hien": "Không phát hiện"}


def size_bucket(area: float) -> str:
    return "nho" if area < SIZE_EDGES[0] else ("vua" if area < SIZE_EDGES[1] else "lon")


def freq_bucket(n_train: int) -> str:
    return "hiem" if n_train < FREQ_EDGES[0] else ("vua" if n_train < FREQ_EDGES[1] else "nhieu")


def load_inputs(model_id: str, split: str):
    spec = resolve_model(model_id)
    root = Path(yaml.safe_load((ROOT / spec["data"]).read_text(encoding="utf-8"))["path"])
    ann = json.loads((root / f"annotations_{split}.json").read_text(encoding="utf-8"))
    preds = json.loads((EVAL_DIR / model_id / f"predictions_{split}.json").read_text(encoding="utf-8"))
    metrics = json.loads((EVAL_DIR / model_id / f"metrics_{split}.json").read_text(encoding="utf-8"))
    return spec, root, ann, preds, metrics


def analyse_image(gb: np.ndarray, gc: np.ndarray, preds: list, conf: float):
    """Trả (fp_records, fn_records, tp_gt_idx). preds: list (class, score, xyxy) của MỌI dự đoán (kể cả dưới ngưỡng)."""
    above = sorted([p for p in preds if p[1] >= conf], key=lambda p: -p[1])
    pb = np.array([p[2] for p in above]).reshape(-1, 4)
    ious = iou_matrix(pb, gb)                                   # (P, G)
    used = np.zeros(len(gb), dtype=bool)
    matched_pred = np.zeros(len(above), dtype=bool)
    for i, (c, _, _) in enumerate(above):                       # ghép tham lam theo điểm, cùng lớp (như evaluate.match_same_class)
        cand = np.where((gc == c) & ~used)[0]
        if len(cand):
            j = cand[int(np.argmax(ious[i, cand]))]
            if ious[i, j] >= 0.5:
                used[j] = True
                matched_pred[i] = True
    fps = []
    for i, (c, s, box) in enumerate(above):
        if matched_pred[i]:
            continue
        same = ious[i, gc == c].max() if (gc == c).any() else 0.0
        other = ious[i, gc != c].max() if (gc != c).any() else 0.0
        if same >= 0.5:
            kind, gt_c = "trung_lap", c
        elif other >= 0.5:
            j = int(np.argmax(np.where(gc != c, ious[i], -1)))
            kind, gt_c = "sai_lop", int(gc[j])
        elif same >= 0.1:
            kind, gt_c = "lech_vi_tri", c
        elif other >= 0.1:
            kind, gt_c = "lech_va_sai_lop", None
        else:
            kind, gt_c = "nen", None
        fps.append({"type": kind, "pred_class": int(c), "gt_class": gt_c, "score": float(s), "box": [float(v) for v in box]})
    allb = np.array([p[2] for p in preds]).reshape(-1, 4)
    iou_all = iou_matrix(allb, gb)
    fns = []
    for j in np.where(~used)[0]:
        c = gc[j]
        wrong = [i for i, p in enumerate(above) if p[0] != c and ious[i, j] >= 0.5]
        low = [k for k, p in enumerate(preds) if p[0] == c and p[1] < conf and iou_all[k, j] >= 0.5]
        loc = [i for i, p in enumerate(above) if p[0] == c and 0.1 <= ious[i, j] < 0.5]
        if wrong:
            kind, extra = "bi_gan_sai_lop", {"pred_class": int(above[wrong[0]][0])}
        elif low:
            kind, extra = "duoi_nguong", {"best_score": float(max(preds[k][1] for k in low))}
        elif loc:
            kind, extra = "dinh_vi_kem", {}
        else:
            kind, extra = "khong_phat_hien", {}
        fns.append({"type": kind, "gt_class": int(c), "gt_index": int(j), **extra})
    return fps, fns, np.where(used)[0]


def analyse(model_id: str, split: str) -> dict:
    spec, root, ann, preds, metrics = load_inputs(model_id, split)
    conf = float(metrics["operating_point"]["conf"])
    cat = load_catalog()
    train_boxes = json.loads(STATS.read_text(encoding="utf-8"))["splits"]["train"]["class_boxes"]
    imgs = {im["id"]: im for im in ann["images"]}
    gts = defaultdict(list)
    for a in ann["annotations"]:
        x, y, w, h = a["bbox"]
        gts[a["image_id"]].append((a["category_id"], [x, y, x + w, y + h], w * h))
    dets = defaultdict(list)
    for p in preds:
        x, y, w, h = p["bbox"]
        dets[p["image_id"]].append((int(p["category_id"]), float(p["score"]), [x, y, x + w, y + h]))

    fp_all, fn_all = [], []
    n_gt = Counter()
    tp_by = Counter()
    for iid in sorted(imgs):
        g = gts.get(iid, [])
        gb = np.array([x[1] for x in g]).reshape(-1, 4)
        gc = np.array([x[0] for x in g], dtype=np.int64)
        fps, fns, tp_idx = analyse_image(gb, gc, dets.get(iid, []), conf)
        for k, (c, _, area) in enumerate(g):
            keys = [("size", size_bucket(area)), ("freq", freq_bucket(train_boxes[c])), ("group", cat[c]["group"]),
                    ("directional", "co_huong" if cat[c].get("directional") else "khong_huong")]
            for key in keys:
                n_gt[key] += 1
                if k in tp_idx:
                    tp_by[key] += 1
        for f in fps:
            fp_all.append({**f, "image_id": iid})
        for f in fns:
            c, box, area = g[f["gt_index"]]
            fn_all.append({**f, "image_id": iid, "box": box, "size": size_bucket(area), "area": area})

    def recall_table(dim: str, order: list[str]) -> list[dict]:
        return [{"bucket": b, "n_gt": n_gt[(dim, b)], "recall": round(tp_by[(dim, b)] / n_gt[(dim, b)], 4) if n_gt[(dim, b)] else None}
                for b in order if n_gt[(dim, b)]]

    pairs = Counter((f["gt_class"], f["pred_class"]) for f in fp_all if f["type"] == "sai_lop")
    top_pairs = []
    for (g, p), n in pairs.most_common(12):
        top_pairs.append({"gt": cat[g]["code"], "gt_name": cat[g]["name_vi"], "pred": cat[p]["code"], "pred_name": cat[p]["name_vi"],
                          "count": n, "mirror_pair": cat[g].get("mirror_of") == cat[p]["code"] or cat[p].get("mirror_of") == cat[g]["code"],
                          "same_group": cat[g]["group"] == cat[p]["group"]})
    worst = sorted((r for r in metrics["per_class"] if r.get("n_gt")), key=lambda r: r["ap50_95"])[:10]
    groups = sorted({c["group"] for c in cat}, key=lambda g: next(c["group_name"] for c in cat if c["group"] == g))
    res = {
        "model_id": model_id, "split": split, "generated_at": now(), "operating_conf": conf,
        "operating_source": metrics["operating_point"].get("source"), "n_images": len(imgs),
        "n_gt": sum(len(v) for v in gts.values()), "n_pred_above_conf": sum(1 for p in preds if p["score"] >= conf),
        "tp": sum(tp_by[("size", b)] for b in ("nho", "vua", "lon")),
        "fp_types": {t: sum(1 for f in fp_all if f["type"] == t) for t in FP_TYPES},
        "fn_types": {t: sum(1 for f in fn_all if f["type"] == t) for t in FN_TYPES},
        "fn_types_by_size": {s: {t: sum(1 for f in fn_all if f["type"] == t and f["size"] == s) for t in FN_TYPES} for s in ("nho", "vua", "lon")},
        "recall_by_size": recall_table("size", ["nho", "vua", "lon"]),
        "recall_by_train_frequency": recall_table("freq", ["hiem", "vua", "nhieu"]),
        "recall_by_group": [{**r, "group_name": next(c["group_name"] for c in cat if c["group"] == r["bucket"])}
                            for r in recall_table("group", groups)],
        "recall_by_direction": recall_table("directional", ["co_huong", "khong_huong"]),
        "top_confusions": top_pairs,
        "worst_classes": [{"code": r["code"], "name_vi": r["name_vi"], "n_gt": r["n_gt"], "ap50_95": round(r["ap50_95"], 4),
                           "recall": round(r["recall"], 4), "train_boxes": train_boxes[r["id"]]} for r in worst],
        "definitions": {"size_area_px2": SIZE_EDGES, "train_frequency_edges": FREQ_EDGES, "iou_match": 0.5,
                        "fp": {t: LABEL[t] for t in FP_TYPES}, "fn": {t: LABEL[t] for t in FN_TYPES}},
    }
    assert res["tp"] + sum(res["fn_types"].values()) == res["n_gt"], "TP + FN phải bằng số hộp thật"
    assert res["tp"] + sum(res["fp_types"].values()) == res["n_pred_above_conf"], "TP + FP phải bằng số dự đoán trên ngưỡng"
    res["_examples"] = {"fn": fn_all, "fp": fp_all}
    res["_paths"] = {"root": str(root), "split": split, "files": {iid: im["file_name"] for iid, im in imgs.items()}}
    return res


def gallery(res: dict, kind: str, n: int = 12) -> Path | None:
    """Lưới ảnh cắt quanh lỗi: xanh = hộp thật, đỏ = dự đoán. Lấy mẫu tất định (lỗi có điểm cao nhất / biển lớn nhất trước)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cat = load_catalog()
    if kind == "fp":
        pool = sorted((f for f in res["_examples"]["fp"] if f["type"] in ("sai_lop", "nen")), key=lambda f: -f["score"])
        key = "pred_class"
    else:
        pool = sorted((f for f in res["_examples"]["fn"] if f["type"] == "khong_phat_hien"), key=lambda f: -f["area"])
        key = "gt_class"
    items, seen = [], set()
    for f in pool:                                   # mỗi lớp một mẫu: tránh một cảnh (nhiều khung liên tiếp) chiếm cả lưới
        if f[key] not in seen:
            seen.add(f[key])
            items.append(f)
        if len(items) == n:
            break
    if not items:
        return None
    root, split, files = Path(res["_paths"]["root"]), res["_paths"]["split"], res["_paths"]["files"]
    cols = 4
    rows = (len(items) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.2, rows * 3.4), dpi=110)
    for ax in np.atleast_1d(axes).ravel():
        ax.axis("off")
    for ax, f in zip(np.atleast_1d(axes).ravel(), items, strict=False):
        img = cv2.imread(str(root / "images" / split / files[f["image_id"]]))
        x1, y1, x2, y2 = (int(round(v)) for v in f["box"])
        pad = max(40, int(1.5 * max(x2 - x1, y2 - y1)))
        cx1, cy1 = max(0, x1 - pad), max(0, y1 - pad)
        cx2, cy2 = min(img.shape[1], x2 + pad), min(img.shape[0], y2 + pad)
        color = (0, 0, 230) if kind == "fp" else (0, 170, 0)
        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
        ax.imshow(cv2.cvtColor(img[cy1:cy2, cx1:cx2], cv2.COLOR_BGR2RGB))
        if kind == "fp":
            title = f"dự đoán {cat[f['pred_class']]['code']} ({f['score']:.2f})"
            title += f"\nthật: {cat[f['gt_class']]['code']}" if f.get("gt_class") is not None and f["type"] == "sai_lop" else "\nthật: nền"
        else:
            title = f"bỏ sót {cat[f['gt_class']]['code']}\n{int(x2 - x1)}×{int(y2 - y1)} px"
        ax.set_title(title, fontsize=8)
    fig.suptitle(f"{res['model_id']} · {res['split']} · " + ("dự đoán sai (đỏ)" if kind == "fp" else "biển bị bỏ sót hoàn toàn (xanh = nhãn)"), fontsize=10)
    fig.tight_layout()
    out = OUT_DIR / f"errors_{res['model_id']}_{res['split']}_{kind}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, pil_kwargs={"quality": 85})
    plt.close(fig)
    return out


def bg_audit_sample(res: dict, n: int = 24, seed: int = 0, min_score: float = 0.5) -> Path | None:
    """Mẫu NGẪU NHIÊN (seed cố định) các 'báo nhầm nền' có điểm >= min_score để người xem kiểm tra thủ công:
    biển thật bị thiếu nhãn hay báo nhầm thật. Lưu lưới ảnh đánh số + danh sách mẫu (JSON) để ghi phán định."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cat = load_catalog()
    pool = sorted((f for f in res["_examples"]["fp"] if f["type"] == "nen" and f["score"] >= min_score),
                  key=lambda f: (f["image_id"], f["box"]))
    if not pool:
        return None
    rng = np.random.default_rng(seed)
    idx = sorted(rng.choice(len(pool), size=min(n, len(pool)), replace=False).tolist())
    items = [pool[i] for i in idx]
    root, split, files = Path(res["_paths"]["root"]), res["_paths"]["split"], res["_paths"]["files"]
    cols = 6
    rows = (len(items) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 2.8, rows * 3.0), dpi=120)
    for ax in np.atleast_1d(axes).ravel():
        ax.axis("off")
    sample = []
    for k, (ax, f) in enumerate(zip(np.atleast_1d(axes).ravel(), items, strict=False), start=1):
        img = cv2.imread(str(root / "images" / split / files[f["image_id"]]))
        x1, y1, x2, y2 = (int(round(v)) for v in f["box"])
        pad = max(60, 2 * max(x2 - x1, y2 - y1))
        crop = img[max(0, y1 - pad):min(img.shape[0], y2 + pad), max(0, x1 - pad):min(img.shape[1], x2 + pad)].copy()
        ox, oy = max(0, x1 - pad), max(0, y1 - pad)
        cv2.rectangle(crop, (x1 - ox, y1 - oy), (x2 - ox, y2 - oy), (0, 0, 230), 2)
        ax.imshow(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        ax.set_title(f"#{k} {cat[f['pred_class']]['code']} ({f['score']:.2f})", fontsize=8)
        sample.append({"n": k, "file": files[f["image_id"]], "image_id": f["image_id"], "pred": cat[f["pred_class"]]["code"],
                       "score": round(f["score"], 3), "box": [round(v, 1) for v in f["box"]]})
    fig.suptitle(f"{res['model_id']} · {split} · mẫu ngẫu nhiên (seed {seed}) {len(items)}/{len(pool)} 'báo nhầm nền' có điểm ≥ {min_score}",
                 fontsize=10)
    fig.tight_layout()
    out = OUT_DIR / f"errors_{res['model_id']}_{split}_bg_audit.jpg"
    fig.savefig(out, pil_kwargs={"quality": 85})
    plt.close(fig)
    write_json(OUT_DIR / f"{res['model_id']}_{split}_bg_audit_sample.json",
               {"model_id": res["model_id"], "split": split, "seed": seed, "min_score": min_score, "pool_size": len(pool), "items": sample})
    return out


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))


def bg_audit_markdown(model_id: str, split: str) -> list[str]:
    """Tổng hợp phán định thủ công (file *_bg_audit_review.json do người kiểm tra ghi) — không có file thì ghi 'chưa kiểm'."""
    sp, rv = OUT_DIR / f"{model_id}_{split}_bg_audit_sample.json", OUT_DIR / f"{model_id}_{split}_bg_audit_review.json"
    if not sp.exists():
        return []
    s = json.loads(sp.read_text(encoding="utf-8"))
    L = ["### Kiểm tra thủ công các 'báo nhầm nền' điểm cao (nghi thiếu nhãn)", "",
         f"Mẫu ngẫu nhiên seed {s['seed']}: {len(s['items'])} / {s['pool_size']} dự đoán 'nền' có điểm ≥ {s['min_score']} "
         f"(`errors_{model_id}_{split}_bg_audit.jpg`, danh sách `{sp.name}`)."]
    if not rv.exists():
        return L + ["", "Chưa có phán định (`" + rv.name + "`).", ""]
    r = json.loads(rv.read_text(encoding="utf-8"))
    v = Counter(r["verdicts"].values())
    n = sum(v.values())
    k = v.get("bien_that_thieu_nhan", 0)
    lo, hi = wilson(k, n)
    L += ["", f"Người kiểm tra: {r['reviewer']}. Cách làm: {r['method']}", "",
          "| Phán định | Số mẫu |", "|---|---:|",
          f"| Biển báo thật nhưng **không có nhãn** trong bộ dữ liệu | {k} |",
          f"| Báo nhầm thật (không phải biển báo / không thuộc 52 lớp) | {v.get('bao_nham_that', 0)} |",
          f"| Không chắc | {v.get('khong_chac', 0)} |", "",
          f"Tỉ lệ thiếu nhãn ước lượng: **{k}/{n} = {k / n:.0%}** (khoảng tin cậy Wilson 95%: {lo:.0%}–{hi:.0%}). "
          "Hệ quả: precision và mAP của mọi model trên tập này là **cận dưới** của chất lượng thật. Ảnh hưởng không hẳn đều nhau: "
          "model phát hiện được nhiều biển thật (kể cả biển thiếu nhãn) bị tính thêm nhiều 'báo nhầm' hơn, nên chênh lệch nhỏ "
          "giữa các model cần được diễn giải thận trọng.",
          "> Phán định do AI xem ảnh cắt; sinh viên nên tự xem lại lưới ảnh trước khi dùng con số này trong khóa luận.", ""]
    if r.get("notes"):
        L += ["Ghi chú của người kiểm tra:", "", *[f"- {x}" for x in r["notes"]], ""]
    return L


def to_markdown(results: list[dict]) -> str:
    L = ["# Phân tích lỗi (ERROR_ANALYSIS) — VN-TSR", "",
         f"> **Tệp sinh tự động** bởi `python -m ml.error_analysis` lúc {now()} từ dự đoán đã lưu (`artifacts/reports/eval/<id>/predictions_<split>.json`); "
         "ghép IoU ≥ 0,5 tại ngưỡng vận hành của từng model (chọn trên validation). Số liệu chi tiết: `artifacts/reports/error_analysis/<id>_<split>.json`.",
         "> Đây là phân tích trên **validation** để định hướng cải thiện; không dùng để chọn ngưỡng hay model.", ""]
    for r in results:
        L += [f"## {r['model_id']} · {r['split']} (ngưỡng {r['operating_conf']:.2f}, nguồn: {r['operating_source']})", "",
              f"{r['n_images']} ảnh · {r['n_gt']} hộp thật · {r['n_pred_above_conf']} dự đoán trên ngưỡng · TP {r['tp']} "
              f"(recall {r['tp'] / r['n_gt']:.3f}, precision {r['tp'] / max(1, r['n_pred_above_conf']):.3f}).", "",
              "### Phân loại lỗi", "", "| Dự đoán sai (FP) | Số | Bỏ sót (FN) | Số |", "|---|---:|---|---:|"]
        fp, fn = list(r["fp_types"].items()), list(r["fn_types"].items())
        for i in range(max(len(fp), len(fn))):
            a = f"{LABEL[fp[i][0]]} | {fp[i][1]}" if i < len(fp) else " | "
            b = f"{LABEL[fn[i][0]]} | {fn[i][1]}" if i < len(fn) else " | "
            L.append(f"| {a} | {b} |")
        L += ["", "### Recall theo cỡ biển (diện tích hộp thật, pixel ảnh gốc)", "", "| Cỡ | Hộp thật | Recall | Không phát hiện | Dưới ngưỡng |", "|---|---:|---:|---:|---:|"]
        names = {"nho": "Nhỏ (< 32²)", "vua": "Vừa (32²–96²)", "lon": "Lớn (≥ 96²)"}
        for row in r["recall_by_size"]:
            fs = r["fn_types_by_size"][row["bucket"]]
            L.append(f"| {names[row['bucket']]} | {row['n_gt']} | {row['recall']:.3f} | {fs['khong_phat_hien']} | {fs['duoi_nguong']} |")
        L += ["", f"### Recall theo độ phổ biến của lớp trong tập train (hiếm < {FREQ_EDGES[0]} ≤ vừa < {FREQ_EDGES[1]} ≤ nhiều hộp)", "",
              "| Nhóm | Hộp thật | Recall |", "|---|---:|---:|"]
        fnames = {"hiem": "Lớp hiếm", "vua": "Lớp vừa", "nhieu": "Lớp nhiều"}
        L += [f"| {fnames[x['bucket']]} | {x['n_gt']} | {x['recall']:.3f} |" for x in r["recall_by_train_frequency"]]
        L += ["", "### Recall theo nhóm biển và theo tính có hướng", "", "| Nhóm | Hộp thật | Recall |", "|---|---:|---:|"]
        L += [f"| {x['group_name']} | {x['n_gt']} | {x['recall']:.3f} |" for x in r["recall_by_group"]]
        dn = {"co_huong": "Biển có hướng (trái/phải)", "khong_huong": "Biển không có hướng"}
        L += [f"| {dn[x['bucket']]} | {x['n_gt']} | {x['recall']:.3f} |" for x in r["recall_by_direction"]]
        L += ["", "### Cặp nhầm lớp nhiều nhất", "", "| Thật | Dự đoán | Số lần | Cặp gương | Cùng nhóm |", "|---|---|---:|:-:|:-:|"]
        L += [f"| {p['gt']} {p['gt_name']} | {p['pred']} {p['pred_name']} | {p['count']} | {'có' if p['mirror_pair'] else ''} | {'có' if p['same_group'] else ''} |"
              for p in r["top_confusions"]] or ["| — | — | 0 | | |"]
        L += ["", "### 10 lớp có AP thấp nhất", "", "| Lớp | Hộp thật (val) | Hộp train | AP50-95 | Recall |", "|---|---:|---:|---:|---:|"]
        L += [f"| {w['code']} {w['name_vi']} | {w['n_gt']} | {w['train_boxes']} | {w['ap50_95']:.3f} | {w['recall']:.3f} |" for w in r["worst_classes"]]
        figs = [f"`artifacts/reports/error_analysis/errors_{r['model_id']}_{r['split']}_{k}.jpg`" for k in ("fp", "fn")]
        L += ["", f"Ảnh minh hoạ: {', '.join(figs)}.", ""]
        L += bg_audit_markdown(r["model_id"], r["split"])
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--split", default="val", choices=["val", "test"])
    a = ap.parse_args()
    results = []
    for m in a.models:
        r = analyse(m, a.split)
        for k in ("fp", "fn"):
            p = gallery(r, k)
            print(f"  + {p.relative_to(ROOT) if p else '(không có mẫu ' + k + ')'}")
        p = bg_audit_sample(r)
        if p:
            print(f"  + {p.relative_to(ROOT)} (mẫu kiểm tra thủ công)")
        public = {k: v for k, v in r.items() if not k.startswith("_")}
        write_json(OUT_DIR / f"{m}_{a.split}.json", public)
        results.append(public)
        print(f"[{m}] {a.split}: TP {r['tp']}/{r['n_gt']} · FP {r['fp_types']} · FN {r['fn_types']}")
    DOC.write_bytes(to_markdown(results).encode("utf-8"))
    print(f"-> {DOC.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

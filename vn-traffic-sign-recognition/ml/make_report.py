"""Tổng hợp mọi kết quả THẬT thành số liệu dùng chung cho dashboard và khóa luận.

    python -m ml.make_report            # summary.json + registry.json (+ bảng CSV)
    python -m ml.make_report --figures  # kèm sinh hình (ml.figures)

Đọc: run_meta.json + results.csv của từng run, artifacts/reports/eval/*, artifacts/reports/benchmark/*.
Ghi: artifacts/reports/summary.json, artifacts/reports/tables/*.csv, artifacts/models/registry.json.
Không có con số nào được gõ tay trong file này.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

import yaml

from ml.common import EXP_CONFIG, ROOT, environment, now, write_json
from ml.registry import EXPORT_SUFFIX, external_models

REPORTS = ROOT / "artifacts" / "reports"
FAMILY_LABEL = {"YOLOv8": "CNN một giai đoạn (anchor-free)", "YOLO11": "CNN một giai đoạn (anchor-free)",
                "YOLO26": "CNN một giai đoạn, end-to-end không NMS", "RT-DETR": "Transformer (DETR thời gian thực)",
                "Faster R-CNN": "CNN hai giai đoạn"}
RUN_FIGURES = ["results.png", "confusion_matrix_normalized.png", "confusion_matrix.png", "BoxPR_curve.png", "BoxF1_curve.png",
               "PR_curve.png", "F1_curve.png", "labels.jpg", "val_batch0_pred.jpg", "val_batch0_labels.jpg", "train_batch0.jpg"]


def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def family_label(arch: str) -> str:
    return next((v for k, v in FAMILY_LABEL.items() if arch.startswith(k)), "Khác")


def read_curves(results_csv: Path) -> dict | None:
    if not results_csv.exists():
        return None
    rows = [{k.strip(): v.strip() for k, v in r.items()} for r in csv.DictReader(results_csv.open(encoding="utf-8"))]
    if not rows:
        return None

    def col(*names):
        for n in names:
            if n in rows[0]:
                return [round(float(r[n]), 5) if r[n] not in ("", "nan") else None for r in rows]
        return None

    return {"epoch": [int(float(r["epoch"])) for r in rows], "time_s": col("time"),
            "train_box_loss": col("train/box_loss", "train/giou_loss", "train/loss_box_reg"),
            "train_cls_loss": col("train/cls_loss", "train/loss_classifier"), "train_loss": col("train/loss"),
            "val_box_loss": col("val/box_loss", "val/giou_loss"), "val_cls_loss": col("val/cls_loss"),
            "val_precision": col("metrics/precision(B)"), "val_recall": col("metrics/recall(B)"),
            "val_map50": col("metrics/mAP50(B)"), "val_map50_95": col("metrics/mAP50-95(B)")}


def eval_block(model_id: str, split: str) -> dict | None:
    m = jload(REPORTS / "eval" / model_id.replace("@", "@") / f"metrics_{split}.json")
    if not m:
        return None
    op = m["operating_point"]
    return {"map50": m["map50"], "map50_95": m["map50_95"], "map75": m["map75"], "ap_small": m["ap_small"], "ap_medium": m["ap_medium"],
            "ap_large": m["ap_large"], "ar100": m["ar100"], "precision": op["precision"], "recall": op["recall"], "f1": op["f1"],
            "conf": op["conf"], "n_images": m["n_images"], "n_gt": m["n_gt"], "n_classes": m["n_classes_in_split"]}


def bench_block(model_id: str) -> dict:
    out = {}
    for tag, key in (("gpu", "gpu"), ("gpu_fp16", "gpu_fp16"), ("cpu", "cpu")):
        b = jload(REPORTS / "benchmark" / f"{model_id.replace('@', '__')}__{tag}.json")
        if b:
            out[key] = {k: b[k] for k in ("ms_mean", "ms_p50", "ms_p95", "fps", "hardware")}
            for k in ("size_mb", "params_m", "gflops"):
                if b.get(k) is not None:
                    out[k] = b[k]
    return out


def provenance(model_id: str, run_dir: Path | None) -> tuple[str | None, list[str]]:
    """FR-007: `data_hash` của dữ liệu mà số đo dựa trên + các file nguồn (đường dẫn tương đối repo) của một model."""
    files = [run_dir / "run_meta.json"] if run_dir else []
    files += [REPORTS / "eval" / model_id / f"metrics_{s}.json" for s in ("val", "test")]
    if (REPORTS / "benchmark").exists():
        files += sorted((REPORTS / "benchmark").glob(f"{model_id}__*.json"))
    found = [f for f in files if f.exists()]
    hashes = sorted({((jload(f) or {}).get("data") or {}).get("data_hash") for f in found} - {None})
    if len(hashes) > 1:
        print(f"CẢNH BÁO {model_id}: các file nguồn ghi data_hash khác nhau {hashes}")
    return ("+".join(hashes) or None), [str(f.relative_to(ROOT)).replace("\\", "/") for f in found]


def copy_figures(run_dir: Path, model_id: str) -> dict:
    figs = {}
    dst = REPORTS / "figures" / "runs" / model_id
    for name in RUN_FIGURES:
        src = run_dir / name
        if src.exists():
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst / name)
            key = name.rsplit(".", 1)[0].replace("Box", "").lower()
            figs[key] = f"/reports/figures/runs/{model_id}/{name}"
    return figs


def build() -> dict:
    cfg = yaml.safe_load(EXP_CONFIG.read_text(encoding="utf-8"))
    ds = jload(REPORTS / "data" / "dataset_stats.json")
    experiments, per_class, registry = [], {}, []

    def add(model_id, arch, family, imgsz, source, run_dir: Path | None, weights: Path, extra: dict):
        if not weights.exists():
            return
        val, test, bench = eval_block(model_id, "val"), eval_block(model_id, "test"), bench_block(model_id)
        protocol = extra.pop("split_protocol", "scene")
        comparable = source == "fine-tuned" and protocol == "scene"
        data_hash, sources = provenance(model_id, run_dir)
        entry = {"id": model_id, "arch": arch, "family": family, "family_label": family_label(arch), "imgsz": imgsz, "source": source,
                 "split_protocol": protocol, "data_hash": data_hash, "sources": sources, "comparable": comparable, "size_mb": bench.pop("size_mb", round(weights.stat().st_size / 2**20, 2)),
                 "params_m": bench.pop("params_m", None), "gflops": bench.pop("gflops", None), "val": val, "test": test,
                 "latency": bench, "curves": read_curves(run_dir / "results.csv") if run_dir else None,
                 "figures": copy_figures(run_dir, model_id) if run_dir else {}, **extra}
        experiments.append(entry)
        for split in ("test", "val"):
            m = jload(REPORTS / "eval" / model_id / f"metrics_{split}.json")
            if m:
                per_class[model_id] = {"split": split, "rows": m["per_class"]}
                break
        if protocol != "scene":
            return                                  # model của nghiên cứu rò rỉ chỉ phục vụ phân tích, không đưa vào ứng dụng
        registry.append({"id": model_id, "name": f"{arch} · {imgsz}px" + (" · tham chiếu" if source == "external" else ""), "arch": arch,
                         "family": family, "family_label": family_label(arch), "format": "pytorch", "imgsz": imgsz, "source": source,
                         "path": str(weights.relative_to(ROOT)).replace("\\", "/"), "version": f"{model_id}-{ds['data_hash'][:8]}",
                         "data_hash": data_hash, "operating_conf": val["conf"] if val else 0.25, "comparable": comparable, "size_mb": entry["size_mb"],
                         "params_m": entry["params_m"], "metrics": {"split": "test" if test else "val", **(test or val)} if (test or val) else None,
                         "latency": bench, "provenance": extra.get("provenance"), "note": extra.get("note")})

    for exp_id, e in cfg["experiments"].items():
        exp = {**cfg["defaults"], **e}
        run_dir = ROOT / exp["out_dir"] / exp_id
        meta = jload(run_dir / "run_meta.json")
        if not meta or meta.get("status") != "done":
            continue
        weights = ROOT / exp["models_dir"] / exp_id / ("best.pth" if exp["family"] == "torchvision" else "best.pt")
        add(exp_id, exp["arch"], exp["family"], exp["imgsz"], "fine-tuned", run_dir, weights,
            {"role": exp.get("role"), "parent": exp.get("parent"), "hypothesis": exp.get("hypothesis"),
             "split_protocol": "scene" if exp["data"] == cfg["defaults"]["data"] else "random",
             "pretrained": exp["weights"], "train": {"epochs_max": exp["epochs"], "epochs_ran": meta["val"]["epochs_ran"],
                                                     "best_epoch": meta["val"]["best_epoch"], "duration_min": meta["duration_min"],
                                                     "batch": exp["batch"], "seed": exp["seed"], "train_args": exp.get("train_args", {}),
                                                     "started": meta["started"], "finished": meta["finished"]}})
    for mid, e in external_models().items():
        run_dir = ROOT / e["artifacts_dir"] if e.get("artifacts_dir") else None
        add(mid, e["arch"], e["family"], e["imgsz"], "external", run_dir, ROOT / e["path"],
            {"role": "reference", "parent": None, "hypothesis": None, "pretrained": None, "train": None,
             "provenance": {k: e.get(k) for k in ("author", "url", "license")}, "note": e.get("note")})

    # ---- bản export (tối ưu triển khai) -----------------------------------
    deployment = []
    for f in sorted((REPORTS / "benchmark").glob("*.json")) if (REPORTS / "benchmark").exists() else []:
        if f.name.startswith("_"):
            continue
        b = jload(f)
        base, _, fmt = b["model_id"].partition("@")
        ev_test = eval_block(b["model_id"], "test")
        ev = ev_test or eval_block(b["model_id"], "val")
        deployment.append({"split": ("test" if ev_test else "val") if ev else None,   # số mAP thuộc tập nào: không ghi val là test
                           "model_id": base, "variant": b["model_id"], "arch": b["arch"], "format": b["format"], "device": b["device"],
                           "precision": b["precision"], "imgsz": b["imgsz"], "size_mb": b["size_mb"], "ms_p50": b["ms_p50"],
                           "ms_p95": b["ms_p95"], "fps": b["fps"], "hardware": b["hardware"],
                           "map50": ev["map50"] if ev else None, "map50_95": ev["map50_95"] if ev else None})
        w = ROOT / "artifacts" / "models" / base / EXPORT_SUFFIX.get(fmt, "")
        parent = next((r for r in registry if r["id"] == base), None)
        if fmt and fmt in ("onnx", "openvino") and w.exists() and parent and not any(r["id"] == b["model_id"] for r in registry):
            registry.append({**parent, "id": b["model_id"], "name": f"{parent['arch']} · {parent['imgsz']}px · {fmt.upper()}", "format": fmt,
                             "path": str(w.relative_to(ROOT)).replace("\\", "/"), "version": f"{b['model_id']}-{ds['data_hash'][:8]}",
                             "size_mb": b["size_mb"], "latency": {b["device"]: {k: b[k] for k in ("ms_mean", "ms_p50", "ms_p95", "fps", "hardware")}}})

    # ---- model khuyến nghị: mAP@0.5:0.95 (validation) cao nhất trong các model so sánh công bằng,
    #      ưu tiên các model đạt >= 30 FPS trên GPU nếu đã có số đo độ trễ ------------------------------
    cands = [e for e in experiments if e["comparable"] and e["val"]]
    fast = [e for e in cands if e["latency"].get("gpu") and e["latency"]["gpu"]["fps"] >= 30]
    best = max(fast or cands, key=lambda e: e["val"]["map50_95"], default=None)
    for r in registry:
        r["recommended"] = bool(best and r["id"] == best["id"])

    # ---- nhận định sinh từ số liệu ---------------------------------------
    by_id = {e["id"]: e for e in experiments}
    findings = []

    def delta(a: str, b: str, text: str, metric: str = "map50_95", split: str = "val"):
        if a in by_id and b in by_id and by_id[a][split] and by_id[b][split]:
            va, vb = by_id[a][split][metric], by_id[b][split][metric]
            findings.append({"compare": [b, a], "metric": metric, "split": split, "from": round(vb, 4), "to": round(va, 4),
                             "delta": round(va - vb, 4), "text": text})

    for exp_id, e in cfg["experiments"].items():
        if e.get("parent"):
            delta(exp_id, e["parent"], e.get("hypothesis", ""))
    if best:
        findings.append({"text": f"Model khuyến nghị theo quy tắc chọn trên validation: {best['id']} ({best['arch']}, {best['imgsz']}px).",
                         "recommended": best["id"]})

    leakage = None
    rnd = next((e for e in experiments if e["split_protocol"] == "random"), None)
    if rnd and rnd.get("parent") in by_id:
        par = by_id[rnd["parent"]]
        ds_rnd = jload(REPORTS / "data_random" / "dataset_stats.json") or {}
        leakage = {"scene_split": {"model_id": par["id"], "val": par["val"], "test": par["test"],
                                   "near_duplicate_pairs": ds["near_duplicate_pairs_across_splits"]},
                   "random_split": {"model_id": rnd["id"], "val": rnd["val"], "test": rnd["test"],
                                    "near_duplicate_pairs": ds_rnd.get("near_duplicate_pairs_across_splits")},
                   "note": "Cùng kiến trúc, cùng siêu tham số, cùng tỉ lệ chia; chỉ khác cách chia (theo cảnh so với ngẫu nhiên theo ảnh). "
                           "Mỗi model được chấm trên tập val/test của chính cách chia của nó."}

    direction = direction_study(cfg, by_id)

    summary = {"generated_at": now(), "project": "VN-TSR", "dataset": ds, "environment": environment(), "leakage_study": leakage,
               "direction_study": direction,
               "selection_rule": "mAP@0.5:0.95 trên validation cao nhất; ưu tiên model đạt >= 30 FPS (GPU, batch 1) khi đã có benchmark",
               "recommended": best["id"] if best else None, "experiments": experiments, "per_class": per_class,
               "deployment": deployment, "findings": findings,
               "notes": ["Mọi model E.. được fine-tune từ trọng số pretrained COCO trên cùng một cách chia dữ liệu theo cảnh (seed 42).",
                         "Model X.. là model có sẵn của bên thứ ba, huấn luyện theo cách chia của tác giả gốc: ảnh val/test của dự án có thể "
                         "đã nằm trong tập train của họ, nên số đo của chúng chỉ để tham khảo, không so sánh công bằng."]}
    write_json(REPORTS / "summary.json", summary)
    write_json(ROOT / "artifacts" / "models" / "registry.json", {"generated_at": now(), "models": registry})

    # ---- bảng CSV cho khóa luận -----------------------------------------
    tdir = REPORTS / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    with open(tdir / "model_comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "kien_truc", "ho", "imgsz", "nguon", "params_M", "GFLOPs", "size_MB", "epochs", "train_min",
                    "val_mAP50", "val_mAP50_95", "test_mAP50", "test_mAP50_95", "test_AP_small", "test_AP_medium", "test_AP_large",
                    "test_P", "test_R", "test_F1", "conf", "gpu_ms_p50", "gpu_fps", "cpu_ms_p50", "cpu_fps",
                    "chia_du_lieu", "data_hash", "tep_nguon"])                     # FR-007: nguồn + data_hash cho từng dòng
        for e in experiments:
            v, t, lat = e["val"] or {}, e["test"] or {}, e["latency"]
            w.writerow([e["id"], e["arch"], e["family_label"], e["imgsz"], e["source"], e["params_m"], e["gflops"], e["size_mb"],
                        (e["train"] or {}).get("epochs_ran"), (e["train"] or {}).get("duration_min"),
                        *[round(x, 4) if isinstance(x, float) else x for x in (v.get("map50"), v.get("map50_95"), t.get("map50"), t.get("map50_95"),
                                                                              t.get("ap_small"), t.get("ap_medium"), t.get("ap_large"),
                                                                              t.get("precision"), t.get("recall"), t.get("f1"), t.get("conf") or v.get("conf"))],
                        lat.get("gpu", {}).get("ms_p50"), lat.get("gpu", {}).get("fps"), lat.get("cpu", {}).get("ms_p50"), lat.get("cpu", {}).get("fps"),
                        e["split_protocol"], e["data_hash"], "; ".join(e["sources"])])
    print(f"summary.json: {len(experiments)} model · registry.json: {len(registry)} model · khuyến nghị: {best['id'] if best else None}")
    return summary


def direction_study(cfg: dict, by_id: dict, split: str = "val") -> dict | None:
    """H1: tắt lật ngang có giúp các biển có hướng (trái/phải) không? So model gốc và model fliplr=0 theo nhóm lớp
    và đếm số lần nhầm giữa hai biển là ảnh gương của nhau (ma trận nhầm lẫn tại ngưỡng vận hành)."""
    import numpy as np

    from vntsr.catalog import load_catalog

    abl = next((k for k, e in cfg["experiments"].items() if e.get("parent") and (e.get("train_args") or {}).get("fliplr") == 0.0), None)
    if not abl or abl not in by_id or cfg["experiments"][abl]["parent"] not in by_id:
        return None
    base = cfg["experiments"][abl]["parent"]
    cat = load_catalog()
    code_to_id = {s["code"]: s["id"] for s in cat}
    pairs = sorted({tuple(sorted((s["id"], code_to_id[s["mirror_of"]]))) for s in cat if s.get("mirror_of")})
    out = {"split": split, "baseline": base, "ablation": abl, "directional_classes": [s["code"] for s in cat if s.get("directional")],
           "mirror_pairs": [[cat[a]["code"], cat[b]["code"]] for a, b in pairs], "models": {}}
    for mid in (base, abl):
        m = jload(REPORTS / "eval" / mid / f"metrics_{split}.json")
        cm_file = REPORTS / "eval" / mid / f"confusion_{split}.npy"
        if not m or not cm_file.exists():
            return None
        rows = {r["id"]: r for r in m["per_class"]}
        d_ap = [rows[i]["ap50_95"] for i in rows if cat[i].get("directional")]
        n_ap = [rows[i]["ap50_95"] for i in rows if not cat[i].get("directional")]
        cm = np.load(cm_file)
        swaps = {f"{cat[a]['code']}<->{cat[b]['code']}": int(cm[a, b] + cm[b, a]) for a, b in pairs}
        out["models"][mid] = {"directional_map50_95": round(float(np.mean(d_ap)), 4) if d_ap else None, "n_directional_in_split": len(d_ap),
                              "other_map50_95": round(float(np.mean(n_ap)), 4) if n_ap else None, "n_other_in_split": len(n_ap),
                              "mirror_swaps": swaps, "mirror_swaps_total": sum(swaps.values()),
                              "per_class_directional": {cat[i]["code"]: round(rows[i]["ap50_95"], 4) for i in rows if cat[i].get("directional")}}
    b, a = out["models"][base], out["models"][abl]
    if b["directional_map50_95"] is not None and a["directional_map50_95"] is not None:
        out["delta_directional"] = round(a["directional_map50_95"] - b["directional_map50_95"], 4)
        out["delta_other"] = round(a["other_map50_95"] - b["other_map50_95"], 4)
    out["note"] = ("Một seed duy nhất; số lớp có hướng trong split nhỏ nên chênh lệch vài điểm % có thể nằm trong nhiễu. "
                   "mAP nhóm = trung bình AP@0.5:0.95 của các lớp có mặt trong split.")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--figures", action="store_true")
    a = ap.parse_args()
    build()
    if a.figures:
        from ml.figures import make_all

        make_all()


if __name__ == "__main__":
    main()

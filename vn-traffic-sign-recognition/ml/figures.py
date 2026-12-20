"""Sinh hình cho khóa luận và dashboard từ số liệu thật (summary.json, dataset_stats.json, eval/*).

    python -m ml.figures          # hoặc: python -m ml.make_report --figures

Mỗi hình chỉ được vẽ khi đã có dữ liệu tương ứng; hình nào thiếu dữ liệu sẽ được bỏ qua và in lý do.
Đầu ra: artifacts/reports/figures/*.png (300 dpi) + figures_index.json (tên hình, chú thích, nguồn số liệu).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from ml.common import ROOT, now, write_json  # noqa: E402
from vntsr.catalog import load_catalog  # noqa: E402

REPORTS = ROOT / "artifacts" / "reports"
FIG = REPORTS / "figures"
# Bảng màu phân loại (thứ tự cố định, đã kiểm tra phân biệt màu cho người mù màu) + mực chữ
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2, GRID, MUTED = "#191919", "#666666", "#e6e6e6", "#b8b8b8"
GROUP_COLOR = {"cam": "#ec4647", "nguy_hiem": "#f2a600", "hieu_lenh": "#257de0", "chi_dan": "#008a17", "phu": "#8a8a8a", "khac": "#00b894"}
GROUP_NAME = {"cam": "Biển báo cấm", "nguy_hiem": "Biển nguy hiểm, cảnh báo", "hieu_lenh": "Biển hiệu lệnh", "chi_dan": "Biển chỉ dẫn",
              "phu": "Biển phụ", "khac": "Khác"}
SEQ = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

plt.rcParams.update({"font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                     "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "figure.dpi": 110, "savefig.dpi": 300, "savefig.bbox": "tight", "legend.frameon": False})

INDEX: list[dict] = []


def _vi_decimal(fig) -> None:
    """Trục số dùng dấu phẩy thập phân như nhãn giá trị (khóa luận tiếng Việt); trục phân loại, log, colorbar riêng giữ nguyên."""
    from matplotlib.ticker import FuncFormatter, ScalarFormatter

    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            if type(axis.get_major_formatter()) is ScalarFormatter:
                axis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{v:g}".replace(".", ",")))


def save(fig, name: str, caption: str, source: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    _vi_decimal(fig)
    fig.savefig(FIG / name, facecolor="white")
    plt.close(fig)
    INDEX.append({"file": f"figures/{name}", "url": f"/reports/figures/{name}", "caption": caption, "source": source})
    print(f"  + {name}")


def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def short(e: dict) -> str:
    return f"{e['arch']}" + (f"@{e['imgsz']}" if e["imgsz"] != 640 else "") + (" (cơ sở)" if e.get("role") == "baseline" else "") \
        + (" (tham chiếu)" if not e["comparable"] else "") + (" · tắt lật" if e["id"].endswith("noflip") else "")


def metric_split(exps: list[dict]) -> str:
    """Dùng test khi mọi model so sánh được đều đã có số test; ngược lại dùng validation."""
    comp = [e for e in exps if e["comparable"]]
    return "test" if comp and all(e["test"] for e in comp) else "val"


# ---------------------------------------------------------------- dữ liệu
def fig_class_distribution(ds: dict) -> None:
    rows = sorted(ds["classes"], key=lambda c: c["boxes"])
    fig, ax = plt.subplots(figsize=(7.2, 9.6))
    ax.barh([c["code"] for c in rows], [c["boxes"] for c in rows], color=[GROUP_COLOR[c["group"]] for c in rows], height=0.72)
    for i, c in enumerate(rows):
        ax.text(c["boxes"] + 8, i, str(c["boxes"]), va="center", fontsize=7.5, color=INK2)
    ax.set_xlabel("Số hộp biển báo (toàn bộ dữ liệu)")
    ax.grid(axis="y", visible=False)
    ax.margins(y=0.005)
    ax.tick_params(axis="y", labelsize=7.5, length=0)
    groups = [g for g in GROUP_COLOR if any(c["group"] == g for c in rows)]
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=GROUP_COLOR[g]) for g in groups], [GROUP_NAME[g] for g in groups], loc="lower right", fontsize=8.5)
    ax.set_title(f"Phân bố {ds['n_boxes']:,} hộp theo {ds['n_classes']} lớp biển báo".replace(",", "."), loc="left")
    save(fig, "data_class_distribution.png", "Phân bố số hộp theo lớp của bộ dữ liệu VNTS (mất cân bằng dạng đuôi dài)", "dataset_stats.json")


def fig_box_sizes(ds: dict) -> None:
    root = ROOT / "data" / "processed" / "vnts"
    man = jload(root / "manifest.json")
    if not man:
        print("  - bỏ qua data_box_size_hist (không có manifest)")
        return
    sides = []
    for f in man["files"]:
        for row in (root / "labels" / f["split"] / f"{f['stem']}.txt").read_text().splitlines():
            _, _, _, w, h = row.split()
            sides.append(np.sqrt(float(w) * f["width"] * float(h) * f["height"]))
    sides = np.array(sides)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    bins = np.logspace(np.log10(5), np.log10(300), 46)
    ax.hist(sides, bins=bins, color=SERIES[0], edgecolor="white", linewidth=0.6)
    ax.set_xscale("log")
    ax.set_xticks([8, 16, 32, 64, 96, 128, 256], ["8", "16", "32", "64", "96", "128", "256"])
    top = ax.get_ylim()[1]
    share = ds["box_size_share"]
    for x in (32, 96):
        ax.axvline(x, color=INK2, lw=1, ls=(0, (4, 3)))
    for x, t in ((12.5, f"Nhỏ (< 32 px)\n{share['small_lt32']:.1%}"), (55, f"Trung bình\n{share['medium_32_96']:.1%}"), (165, f"Lớn (≥ 96 px)\n{share['large_ge96']:.1%}")):
        ax.text(x, top * 0.97, t.replace(".", ","), ha="center", va="top", fontsize=9, color=INK)
    ax.set_xlabel("Cạnh quy đổi của hộp √(rộng × cao), pixel (thang log)")
    ax.set_ylabel("Số hộp")
    ax.set_title("Phân bố kích thước biển báo trong ảnh", loc="left")
    save(fig, "data_box_size_hist.png", "Phân bố kích thước hộp biển báo; phần lớn là vật thể nhỏ theo chuẩn COCO", "data/processed/vnts/labels + manifest.json")


def fig_split(ds: dict) -> None:
    rows = sorted(ds["classes"], key=lambda c: -c["boxes"])
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    x = np.arange(len(rows))
    bottom = np.zeros(len(rows))
    for s, col, lab in (("train", SERIES[0], "Huấn luyện"), ("val", SERIES[1], "Kiểm định"), ("test", SERIES[2], "Kiểm tra")):
        v = np.array([c[s] for c in rows], dtype=float)
        ax.bar(x, v, bottom=bottom, color=col, width=0.8, label=f"{lab} ({ds['splits'][s]['images']} ảnh)", edgecolor="white", linewidth=0.4)
        bottom += v
    ax.set_yscale("log")
    ax.set_xticks(x, [c["code"] for c in rows], rotation=90, fontsize=6)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Số hộp (thang log)")
    ax.legend(ncols=3, loc="upper right", fontsize=8.5)
    ax.set_title("Số hộp mỗi lớp trong ba tập sau khi chia theo cảnh", loc="left")
    save(fig, "data_split_per_class.png", "Phân bố lớp trong ba tập train/val/test (chia theo cảnh, có phân tầng)", "dataset_stats.json")


# ---------------------------------------------------------------- so sánh model
def fig_map_bars(exps: list[dict], split: str) -> None:
    rows = sorted([e for e in exps if e[split]], key=lambda e: e[split]["map50_95"])
    if not rows:
        return
    height = 0.42 * len(rows) + 1.3
    fig, axes = plt.subplots(1, 2, figsize=(7.6, height), sharey=True)
    for ax, key, title in ((axes[0], "map50", "mAP@0.5"), (axes[1], "map50_95", "mAP@0.5:0.95")):
        vals = [e[split][key] for e in rows]
        ax.barh([short(e) for e in rows], vals, color=[SERIES[0] if e["comparable"] else MUTED for e in rows], height=0.62)
        for i, v in enumerate(vals):
            ax.text(v + 0.012, i, f"{v:.3f}".replace(".", ","), va="center", fontsize=8.5)
        ax.set_xlim(0, 1.08)
        ax.set_title(title, loc="left", fontsize=10, fontweight="normal", color=INK2)
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
    name = "kiểm tra (test)" if split == "test" else "kiểm định (validation)"
    fig.text(0.01, 1 + 0.42 / height, f"Độ chính xác của các kiến trúc trên tập {name}", ha="left", va="bottom", fontsize=11, fontweight="bold")
    if any(not e["comparable"] for e in rows):
        fig.text(0.01, -0.42 / height, "Cột xám: model không so sánh công bằng (model tham chiếu của bên thứ ba hoặc thực nghiệm chia ngẫu nhiên — có rò rỉ dữ liệu).",
                 fontsize=7.5, color=INK2, va="top")
    save(fig, f"cmp_map_{split}.png", f"So sánh mAP giữa các kiến trúc trên tập {name}", f"eval/*/metrics_{split}.json")


def fig_accuracy_latency(exps: list[dict], split: str) -> None:
    rows = [e for e in exps if e["comparable"] and e[split] and e["latency"].get("gpu")]
    if len(rows) < 2:
        print("  - bỏ qua cmp_accuracy_latency (chưa đủ benchmark GPU)")
        return
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for e in rows:
        x, y = e["latency"]["gpu"]["ms_p50"], e[split]["map50_95"]
        ax.scatter(x, y, s=40 + 16 * (e["params_m"] or 5), color=SERIES[0], edgecolor="white", linewidth=1.5, zorder=3)
        ax.annotate(short(e), (x, y), xytext=(7, 5), textcoords="offset points", fontsize=8.5)
    ax.axvline(1000 / 30, color=INK2, lw=1, ls=(0, (4, 3)))
    ax.text(1000 / 30, ax.get_ylim()[0], " 30 FPS", fontsize=8, color=INK2, va="bottom")
    ax.set_xlabel(f"Độ trễ suy luận p50, ms/ảnh ({rows[0]['latency']['gpu']['hardware']}, batch 1) — thấp hơn là tốt hơn")
    ax.set_ylabel(f"mAP@0.5:0.95 ({split})")
    ax.set_title("Đánh đổi độ chính xác – tốc độ (kích thước điểm ~ số tham số)", loc="left")
    save(fig, "cmp_accuracy_latency.png", "Quan hệ độ chính xác – độ trễ của các kiến trúc trên GPU mục tiêu", "eval + benchmark")


def fig_training_curves(exps: list[dict]) -> None:
    rows = [e for e in exps if e["comparable"] and e["curves"] and e["curves"]["val_map50_95"]]
    if not rows:
        return
    rows = sorted(rows, key=lambda e: -max(v or 0 for v in e["curves"]["val_map50_95"]))
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    for i, e in enumerate(rows):
        hi = i < len(SERIES)
        y = [v or 0 for v in e["curves"]["val_map50_95"]]
        ax.plot(e["curves"]["epoch"], y, color=SERIES[i] if hi else MUTED, lw=2 if hi else 1.2, label=short(e))
    ax.set_xlabel("Epoch")
    ax.set_ylabel("mAP@0.5:0.95 trên validation")
    ax.legend(fontsize=8, ncols=2, loc="lower right")
    ax.set_title("Quá trình hội tụ của các kiến trúc (fine-tune từ trọng số COCO)", loc="left")
    save(fig, "cmp_training_curves.png", "Đường cong mAP@0.5:0.95 trên validation theo epoch", "results.csv của từng run")


def fig_ap_by_size(exps: list[dict], split: str) -> None:
    rows = [e for e in exps if e["comparable"] and e[split]]
    if not rows:
        return
    rows = sorted(rows, key=lambda e: -e[split]["map50_95"])
    x, w = np.arange(len(rows)), 0.26
    fig, ax = plt.subplots(figsize=(7.6, 4.0))
    for k, (key, lab) in enumerate((("ap_small", "Nhỏ (< 32 px)"), ("ap_medium", "Trung bình (32–96 px)"), ("ap_large", "Lớn (≥ 96 px)"))):
        ax.bar(x + (k - 1) * w, [max(e[split][key], 0) for e in rows], width=w - 0.02, color=SERIES[k], label=lab)
    ax.set_xticks(x, [short(e) for e in rows], rotation=28, ha="right", fontsize=8)
    ax.set_ylabel(f"AP@0.5:0.95 ({split})")
    ax.grid(axis="x", visible=False)
    ax.legend(ncols=3, fontsize=8.5, loc="upper right")
    ax.set_title("AP theo kích thước biển báo", loc="left")
    save(fig, "cmp_ap_by_size.png", "AP theo cỡ vật thể (chuẩn COCO) của các kiến trúc", f"eval/*/metrics_{split}.json")


def fig_hypotheses(summary: dict) -> None:
    by = {e["id"]: e for e in summary["experiments"]}
    rows = [f for f in summary["findings"] if "delta" in f and by[f["compare"][1]]["split_protocol"] == "scene"]
    if not rows:
        return
    fig, ax = plt.subplots(figsize=(7.6, 0.5 * len(rows) + 1.2))
    labels = [f"{short(by[f['compare'][0]])}  →  {short(by[f['compare'][1]])}" for f in rows]
    vals = [f["delta"] for f in rows]
    ax.barh(labels[::-1], vals[::-1], color=["#257de0" if v >= 0 else "#ec4647" for v in vals[::-1]], height=0.55)
    for i, v in enumerate(vals[::-1]):
        ax.text(v + (0.003 if v >= 0 else -0.003), i, f"{v:+.3f}".replace(".", ","), va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
    ax.axvline(0, color=INK2, lw=1)
    lim = max(abs(v) for v in vals) * 1.35 + 0.01
    ax.set_xlim(-lim, lim)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0, labelsize=8.5)
    ax.set_xlabel("Chênh lệch mAP@0.5:0.95 trên validation (run con − run cha)")
    ax.set_title("Tác động của từng thay đổi (mỗi thực nghiệm đổi một yếu tố)", loc="left")
    save(fig, "cmp_ablation_deltas.png", "Mức thay đổi mAP@0.5:0.95 của từng thực nghiệm so với run cha", "summary.json (findings)")


def fig_leakage(summary: dict) -> None:
    lk = summary.get("leakage_study")
    if not lk:
        print("  - bỏ qua leakage_split_comparison (chưa có thực nghiệm chia ngẫu nhiên)")
        return
    split = "test" if lk["scene_split"]["test"] and lk["random_split"]["test"] else "val"
    a, b = lk["scene_split"][split], lk["random_split"][split]
    if not a or not b:
        return
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    x, w = np.arange(2), 0.36
    for k, (lab, d) in enumerate((("Chia theo cảnh (dự án)", a), ("Chia ngẫu nhiên theo ảnh", b))):
        vals = [d["map50"], d["map50_95"]]
        ax.bar(x + (k - 0.5) * w, vals, width=w - 0.03, color=SERIES[k], label=lab)
        for xi, v in zip(x, vals, strict=True):
            ax.text(xi + (k - 0.5) * w, v + 0.012, f"{v:.3f}".replace(".", ","), ha="center", fontsize=9)
    ax.set_xticks(x, ["mAP@0.5", "mAP@0.5:0.95"])
    ax.set_ylim(0, 1.12)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", fontsize=8.5, ncols=2)
    ax.set_title(f"Ảnh hưởng của cách chia dữ liệu (YOLOv8n, tập {split})", loc="left")
    save(fig, "leakage_split_comparison.png", "Cùng một model, chia ngẫu nhiên theo ảnh cho số đo cao hơn nhiều so với chia theo cảnh do rò rỉ khung hình gần trùng",
         "summary.json (leakage_study)")


def fig_direction(summary: dict) -> None:
    ds = summary.get("direction_study")
    if not ds:
        print("  - bỏ qua direction_flip_ablation (chưa có cặp thực nghiệm fliplr)")
        return
    base, abl = ds["baseline"], ds["ablation"]
    a, b = ds["models"][base]["per_class_directional"], ds["models"][abl]["per_class_directional"]
    codes = sorted(a, key=lambda c: b.get(c, 0) - a[c])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.9), gridspec_kw={"width_ratios": [3, 1.1]})
    y, h = np.arange(len(codes)), 0.38
    for k, (lab, d) in enumerate((("Có lật ngang (E01)", a), ("Tắt lật ngang (E02)", b))):
        ax.barh(y + (0.5 - k) * h, [d.get(c, 0) for c in codes], height=h - 0.04, color=SERIES[k], label=lab)
    ax.set_yticks(y, codes, fontsize=8.5)
    ax.set_xlim(0, 1)
    ax.set_xlabel("AP@0.5:0.95")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title(f"Biển có hướng (trái/phải) · tập {ds['split']}", loc="left")
    mb, ma = ds["models"][base], ds["models"][abl]
    groups = ["Nhóm có hướng", "Nhóm còn lại"]
    vals = [(mb["directional_map50_95"], ma["directional_map50_95"]), (mb["other_map50_95"], ma["other_map50_95"])]
    x, w = np.arange(2), 0.36
    for k in range(2):
        ax2.bar(x + (k - 0.5) * w, [v[k] for v in vals], width=w - 0.03, color=SERIES[k])
        for xi, v in zip(x, vals, strict=True):
            ax2.text(xi + (k - 0.5) * w, v[k] + 0.01, f"{v[k]:.3f}".replace(".", ","), ha="center", fontsize=8)
    ax2.set_xticks(x, groups, fontsize=8.5)
    ax2.set_ylim(0, 0.62)
    ax2.grid(axis="x", visible=False)
    ax2.set_title(f"Nhầm cặp gương: {mb['mirror_swaps_total']} → {ma['mirror_swaps_total']}", loc="left", fontsize=9.5)
    save(fig, "direction_flip_ablation.png",
         "Tắt lật ngang khi tăng cường dữ liệu: AP của các biển có hướng và số lần nhầm giữa hai biển là ảnh gương của nhau (một seed)",
         "summary.json (direction_study)")


# ---------------------------------------------------------------- model khuyến nghị
def fig_per_class(summary: dict, model_id: str) -> None:
    pc = summary["per_class"].get(model_id)
    if not pc:
        return
    rows = sorted(pc["rows"], key=lambda r: r["ap50"])
    fig, ax = plt.subplots(figsize=(7.2, 0.19 * len(rows) + 1.2))
    ax.barh([f"{r['code']} (n={r['n_gt']})" for r in rows], [r["ap50"] for r in rows], color=[GROUP_COLOR[r["group"]] for r in rows], height=0.72)
    ax.set_xlim(0, 1.0)
    ax.grid(axis="y", visible=False)
    ax.margins(y=0.005)
    ax.tick_params(axis="y", labelsize=7, length=0)
    ax.set_xlabel(f"AP@0.5 trên tập {pc['split']}")
    groups = [g for g in GROUP_COLOR if any(r["group"] == g for r in rows)]
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=GROUP_COLOR[g]) for g in groups], [GROUP_NAME[g] for g in groups], loc="lower right", fontsize=8)
    ax.set_title(f"AP theo từng lớp — {model_id}", loc="left")
    save(fig, "best_per_class_ap.png", f"AP@0.5 theo từng lớp của model {model_id} (n = số hộp thật trong tập {pc['split']})", f"eval/{model_id}/metrics_{pc['split']}.json")


def fig_confusion(model_id: str) -> None:
    from matplotlib.colors import LinearSegmentedColormap

    split = "test" if (REPORTS / "eval" / model_id / "confusion_test.npy").exists() else "val"
    f = REPORTS / "eval" / model_id / f"confusion_{split}.npy"
    if not f.exists():
        return
    cm = np.load(f).astype(float)
    cat = load_catalog()
    keep = [i for i in range(len(cat)) if cm[i, :].sum() > 0]
    idx = keep + [len(cat)]
    sub = cm[np.ix_(idx, idx)]
    norm = sub / np.clip(sub.sum(1, keepdims=True), 1, None)
    names = [cat[i]["code"] for i in keep] + ["(nền)"]
    fig, ax = plt.subplots(figsize=(8.6, 8.2))
    im = ax.imshow(norm, cmap=LinearSegmentedColormap.from_list("seq", SEQ), vmin=0, vmax=1)
    ax.set_xticks(range(len(names)), names, rotation=90, fontsize=6)
    ax.set_yticks(range(len(names)), names, fontsize=6)
    ax.grid(False)
    ax.set_xlabel("Lớp dự đoán (cột cuối: bỏ sót)")
    ax.set_ylabel("Lớp thật (hàng cuối: báo nhầm trên nền)")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="Tỉ lệ theo hàng")
    ax.set_title(f"Ma trận nhầm lẫn chuẩn hoá — {model_id} ({split})", loc="left")
    save(fig, "best_confusion_matrix.png", f"Ma trận nhầm lẫn chuẩn hoá theo hàng của model {model_id} tại ngưỡng vận hành (IoU 0,5)", f"eval/{model_id}/confusion_{split}.npy")


def fig_deployment(summary: dict) -> None:
    rows = summary["deployment"]
    rec = summary.get("recommended")
    rows = [r for r in rows if r["model_id"] == rec] or rows
    if len(rows) < 2:
        print("  - bỏ qua deploy_formats (chưa có benchmark nhiều định dạng)")
        return
    rows = sorted(rows, key=lambda r: (r["device"], r["ms_p50"]))
    labels = [f"{r['format']} · {r['precision'].upper()} · {r['device'].upper()}" for r in rows]
    fig, ax = plt.subplots(figsize=(7.4, 0.45 * len(rows) + 1.2))
    ax.barh(labels[::-1], [r["ms_p50"] for r in rows][::-1], color=[SERIES[0] if r["device"] == "gpu" else SERIES[1] for r in rows][::-1], height=0.6)
    for i, r in enumerate(rows[::-1]):
        ax.text(r["ms_p50"], i, f"  {r['ms_p50']:.1f} ms · {r['fps']:.0f} FPS".replace(".", ","), va="center", fontsize=8.5)
    ax.set_xlim(0, max(r["ms_p50"] for r in rows) * 1.3)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Độ trễ p50, ms/ảnh (batch 1)")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=SERIES[0]), plt.Rectangle((0, 0), 1, 1, color=SERIES[1])], ["GPU", "CPU"], loc="lower right", fontsize=8.5)
    ax.set_title(f"Tối ưu triển khai: độ trễ theo định dạng — {rows[0]['arch']}", loc="left")
    save(fig, "deploy_formats.png", "Độ trễ suy luận theo định dạng triển khai và thiết bị", "benchmark/*.json")


def make_all() -> None:
    summary, ds = jload(REPORTS / "summary.json"), jload(REPORTS / "data" / "dataset_stats.json")
    if not summary or not ds:
        raise SystemExit("Thiếu summary.json hoặc dataset_stats.json — chạy ml.prepare_data và ml.make_report trước")
    INDEX.clear()
    exps = summary["experiments"]
    split = metric_split(exps)
    print(f"Sinh hình (số liệu so sánh lấy từ tập: {split})")
    fig_class_distribution(ds)
    fig_box_sizes(ds)
    fig_split(ds)
    fig_map_bars(exps, "val")
    if split == "test":
        fig_map_bars(exps, "test")
    fig_accuracy_latency(exps, split)
    fig_training_curves(exps)
    fig_ap_by_size(exps, split)
    fig_hypotheses(summary)
    fig_leakage(summary)
    fig_direction(summary)
    best = summary.get("recommended") or (exps[0]["id"] if exps else None)
    if best:
        fig_per_class(summary, best)
        fig_confusion(best)
    fig_deployment(summary)
    write_json(REPORTS / "figures" / "figures_index.json",
               {"generated_at": now(), "metric_split": split,
                "data_hash": {"dataset": ds.get("data_hash"), "experiments": {e["id"]: e.get("data_hash") for e in exps}},   # FR-007
                "figures": INDEX})


if __name__ == "__main__":
    make_all()

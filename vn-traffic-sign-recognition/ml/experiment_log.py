"""Sinh docs/ai/EXPERIMENT_LOG.md từ file kết quả THẬT — không gõ số bằng tay.

Nguồn: ml/configs/experiments.yaml (giả thuyết, run cha, cấu hình), artifacts/reports/summary.json (số đo đã chấm bằng
bộ đánh giá thống nhất), artifacts/experiments/<id>/run_meta.json (trạng thái, data_hash, thời gian),
artifacts/experiments/_queue/{queue.txt,status.json} (hàng đợi), artifacts/experiments/_aborted/ (run bị dừng giữa chừng).

    python -m ml.experiment_log            # chạy lại sau mỗi `python -m ml.make_report`
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from ml.common import EXP_CONFIG, ROOT, now

OUT = ROOT / "docs" / "ai" / "EXPERIMENT_LOG.md"
EXP_DIR = ROOT / "artifacts" / "experiments"
SUMMARY = ROOT / "artifacts" / "reports" / "summary.json"
CAP_MARGIN = 3        # best_epoch trong 3 epoch cuối của ngân sách -> có thể chưa hội tụ
DIFF_KEYS = ("arch", "weights", "imgsz", "batch", "epochs", "patience", "data", "train_args")


def _load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _fmt(v, nd=4):
    return "—" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def _fmt_pairs(p: dict | None) -> str:
    if not p:
        return "—"
    return " · ".join(f"{k} {p[k]}" for k in ("train~val", "train~test", "val~test") if k in p) + f" (dHash, Hamming ≤ {p.get('max_hamming')})"


def _abort_reason(name: str) -> str:
    """Lý do ghi trong `_aborted/<run>/REASON.txt` (dòng đầu); thiếu file thì ghi chung chung, không đoán nguyên nhân."""
    f = EXP_DIR / "_aborted" / name / "REASON.txt"
    first = f.read_text(encoding="utf-8").strip().splitlines()[0] if f.exists() and f.read_text(encoding="utf-8").strip() else ""
    return first or "run bị dừng giữa chừng; đã chạy lại từ đầu."


def resolved(cfg: dict, eid: str) -> dict:
    return {**cfg["defaults"], **cfg["experiments"][eid]}


def diff_vs_parent(cfg: dict, eid: str) -> str:
    me = resolved(cfg, eid)
    parent = me.get("parent")
    if not parent:
        return "— (mốc)"
    pa = resolved(cfg, parent)
    if me.get("family") != pa.get("family"):
        # trainer khác họ có công thức huấn luyện riêng -> không so từng tham số (tham số cùng tên không cùng nghĩa)
        ta = ", ".join(f"`{k}`={v}" for k, v in (me.get("train_args") or {}).items())
        return (f"đổi họ kiến trúc: {pa.get('arch')} (`{pa.get('family')}`) → {me.get('arch')} (`{me.get('family')}`), "
                f"dùng công thức huấn luyện riêng của họ (`ml/train_frcnn.py`: không lật ngang, ColorJitter, đa tỉ lệ); "
                f"`epochs` {me.get('epochs')}, `batch` {me.get('batch')}" + (f"; {ta}" if ta else ""))
    out = []
    for k in DIFF_KEYS:
        if me.get(k) != pa.get(k):
            if k == "train_args":
                keys = sorted(set(me.get(k) or {}) | set(pa.get(k) or {}))
                out += [f"`{a}`: {(pa.get(k) or {}).get(a, 'mặc định')} → {(me.get(k) or {}).get(a, 'mặc định')}"
                        for a in keys if (me.get(k) or {}).get(a) != (pa.get(k) or {}).get(a)]
            elif k == "data":
                out.append(f"chia dữ liệu: `{Path(pa[k]).parent.name}` → `{Path(me[k]).parent.name}`")
            elif k != "weights" or me.get("arch") == pa.get("arch"):
                out.append(f"`{k}`: {pa.get(k)} → {me.get(k)}")
    return "; ".join(out) or "(không khác)"


def run_state(eid: str, status: dict, aborted: list[str]) -> str:
    meta = _load_json(EXP_DIR / eid / "run_meta.json")
    if meta and meta.get("status") == "done":
        return "xong"
    q = (status.get("runs") or {}).get(eid, {})
    if q.get("state", "").startswith("failed"):
        return f"lỗi ({q['state']})"
    if q.get("state") == "running":
        return f"đang chạy (từ {q.get('started', '?')[11:16]})"
    if any(a.startswith(eid) for a in aborted):
        return "chờ (đã có lần bị dừng giữa chừng)"
    return "chờ"


def build() -> str:
    cfg = yaml.safe_load(EXP_CONFIG.read_text(encoding="utf-8"))
    summary = _load_json(SUMMARY) or {"experiments": []}
    by_id = {e["id"]: e for e in summary.get("experiments", [])}
    status = _load_json(EXP_DIR / "_queue" / "status.json") or {}
    qfile = EXP_DIR / "_queue" / "queue.txt"
    queue = [ln.strip() for ln in qfile.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")] if qfile.exists() else []
    aborted = sorted(p.name for p in (EXP_DIR / "_aborted").glob("*") if p.is_dir()) if (EXP_DIR / "_aborted").exists() else []
    order = [e for e in queue if e in cfg["experiments"]] + [e for e in cfg["experiments"] if e not in queue]

    L = ["# Nhật ký thực nghiệm (EXPERIMENT_LOG) — VN-TSR", "",
         f"> **Tệp sinh tự động** bởi `python -m ml.experiment_log` lúc {now()} — không sửa tay; số liệu lấy từ "
         "`artifacts/reports/summary.json` (bộ chấm pycocotools thống nhất cho mọi họ kiến trúc, `ml/evaluate.py`) và "
         "`artifacts/experiments/<id>/run_meta.json`.",
         f"> Quy tắc chọn model (chỉ trên validation): {summary.get('selection_rule', '—')}. Tập test chưa được dùng cho bất kỳ quyết định nào.",
         "> Mọi run: một seed (42), fine-tune từ trọng số pretrained COCO chính thức, cùng cách chia theo cảnh "
         f"(`data_hash` {str((summary.get('dataset') or {}).get('data_hash', ''))[:12]}…), ngân sách mặc định "
         f"{cfg['defaults']['epochs']} epoch, early stopping patience {cfg['defaults']['patience']}.", "",
         "## 1. Bảng thực nghiệm (theo thứ tự hàng đợi)", "",
         "| ID | Cha | Giả thuyết | Thay đổi so với cha | Trạng thái | Val mAP50-95 | mAP50 | AP nhỏ | F1 @conf | Epoch chạy/tối đa (best) | Phút | Δ mAP50-95 so với cha |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    notes = []
    for eid in order:
        c = resolved(cfg, eid)
        e = by_id.get(eid, {})
        v, t = e.get("val") or {}, e.get("train") or {}
        parent = c.get("parent")
        pv = (by_id.get(parent, {}).get("val") or {}) if parent else {}
        delta = (v.get("map50_95") - pv["map50_95"]) if v.get("map50_95") is not None and pv.get("map50_95") is not None else None
        ep = "—"
        if t.get("epochs_ran") is not None:
            ep = f"{t['epochs_ran']}/{t.get('epochs_max')} ({t.get('best_epoch')})"
            if t.get("epochs_max") and t.get("best_epoch") and t["best_epoch"] >= t["epochs_max"] - CAP_MARGIN:
                ep += " ⚠"
                notes.append(f"- `{eid}`: best epoch {t['best_epoch']}/{t['epochs_max']} — chạm trần ngân sách, có thể chưa hội tụ; "
                             "so sánh chỉ có nghĩa **trong cùng ngân sách epoch**.")
        f1 = f"{v['f1']:.3f} @{v['conf']:.2f}" if v.get("f1") is not None else "—"
        L.append(f"| {eid} | {parent or '—'} | {c.get('hypothesis', '')} | {diff_vs_parent(cfg, eid)} | {run_state(eid, status, aborted)} | "
                 f"{_fmt(v.get('map50_95'))} | {_fmt(v.get('map50'))} | {_fmt(v.get('ap_small'))} | {f1} | {ep} | "
                 f"{_fmt(t.get('duration_min'), 1)} | {('+' if delta and delta > 0 else '') + _fmt(delta) if delta is not None else '—'} |")
    L += ["", "⚠ = best epoch nằm trong 3 epoch cuối của ngân sách. Δ chỉ là chênh lệch một seed — chưa đủ để kết luận khi nhỏ (xem mục 4).", ""]
    if notes:
        L += ["Ghi chú hội tụ:", *notes, ""]

    ext = [e for e in summary.get("experiments", []) if e.get("source") == "external"]
    L += ["## 2. Model tham chiếu của bên thứ ba (không so sánh công bằng)", ""]
    if ext:
        L += ["| ID | Kiến trúc | Val mAP50-95 | mAP50 | Ghi chú |", "|---|---|---|---|---|"]
        for e in ext:
            v = e.get("val") or {}
            L.append(f"| {e['id']} | {e.get('arch')} | {_fmt(v.get('map50_95'))} | {_fmt(v.get('map50'))} | `comparable = false` — {e.get('note') or ''} |")
        L += ["", "Lý do không so sánh: model được huấn luyện trên chính VNTS theo cách chia của tác giả gốc; 487/622 ảnh test của dự án nằm "
              "trong danh sách train của cách chia gốc (`docs/ai/DATA_CARD.md` mục 6). Số đo cao chủ yếu phản ánh rò rỉ dữ liệu, không phải kiến trúc.", ""]
    else:
        L += ["(chưa có)", ""]

    L += ["## 3. Nghiên cứu theo giả thuyết", ""]
    ds = summary.get("direction_study")
    if ds:
        L += ["**H1 — biển có hướng và lật ngang** (`summary.direction_study`, validation):", "",
              "| Model | mAP50-95 nhóm có hướng | mAP50-95 nhóm còn lại | Nhầm cặp gương |", "|---|---|---|---|"]
        for mid, m in (ds.get("models") or {}).items():
            L.append(f"| {mid} | {_fmt(m.get('directional_map50_95'))} | {_fmt(m.get('other_map50_95'))} | {m.get('mirror_swaps_total', '—')} |")
        L += ["", f"Δ nhóm có hướng {_fmt(ds.get('delta_directional'))}, Δ nhóm còn lại {_fmt(ds.get('delta_other'))}. "
              "Một seed duy nhất → **chưa kết luận**; cần ≥ 3 seed nếu dùng làm luận điểm chính.", ""]
    ls = summary.get("leakage_study")
    L += ["**H4 — rò rỉ do chia ngẫu nhiên** (`summary.leakage_study`):", ""]
    if ls:
        L += ["| Cách chia | Model | Val mAP50-95 | Cặp ảnh gần trùng giữa các tập |", "|---|---|---|---|"]
        for k in ("scene_split", "random_split"):
            s = ls.get(k) or {}
            L.append(f"| {k} | {s.get('model_id')} | {_fmt((s.get('val') or {}).get('map50_95'))} | {_fmt_pairs(s.get('near_duplicate_pairs'))} |")
        sv, rv = ((ls.get(k) or {}).get("val") or {} for k in ("scene_split", "random_split"))
        if sv.get("map50_95") is not None and rv.get("map50_95") is not None:
            d = rv["map50_95"] - sv["map50_95"]
            L += ["", f"Chia ngẫu nhiên báo mAP50-95 cao hơn **{d:+.4f}** ({d / sv['map50_95']:+.0%} tương đối). Mỗi model chấm trên "
                  "val của chính cách chia của nó — đây đúng là con số mà một báo cáo dùng cách chia đó sẽ công bố. Một seed."]
        L.append("")
    else:
        L += ["Chưa có số (E11 chưa xong).", ""]

    L += ["## 4. Quyết định và giới hạn", "",
          f"- Model khuyến nghị hiện tại theo quy tắc trên validation: **{summary.get('recommended') or '—'}** "
          "(sẽ đổi khi hàng đợi chạy xong; chưa có benchmark FPS nên vế ưu tiên ≥ 30 FPS chưa áp dụng).",
          "- Một seed cho mọi run: chênh lệch < ~0,01 mAP50-95 coi là trong nhiễu cho tới khi có nhiều seed.",
          "- Số trên tập **test** chỉ được chạy một lần sau khi chốt model (`python -m ml.finalize`), không dùng để chọn."]
    if aborted:
        L += ["", "## 5. Run bị dừng giữa chừng (không dùng số liệu)", ""]
        L += [f"- `artifacts/experiments/_aborted/{a}` — {_abort_reason(a)}" for a in aborted]
    L.append("")
    return "\n".join(L)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build().encode("utf-8"))
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""THS-01 · Đóng gói nộp khóa luận: dataset gốc + cách chia + manifest + kết quả THẬT + hướng dẫn tái lập.

    python scripts/package_submission.py                      # đầy đủ (nén data/raw/vnts ~770 MB)
    python scripts/package_submission.py --skip-raw           # không nén dataset gốc (kiểm tra nhanh)
    python scripts/package_submission.py --with-weights       # kèm trọng số đã fine-tune (artifacts/models/*/*.pt)

Kết quả: submission/VN-TSR_goi_nop_<ngày-giờ>/ (không commit). Mọi file có trong CHECKSUMS.sha256; dataset gốc được
kiểm lại sau khi nén (số file + SHA-1 từng ảnh/nhãn so với manifest).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "vnts"
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "artifacts" / "reports"
EXPS = ROOT / "artifacts" / "experiments"
STORED_EXT = {".jpg", ".jpeg", ".png", ".zip"}          # đã nén sẵn -> lưu nguyên (nhanh, không phình)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_split(manifest: Path, dst: Path, name: str) -> dict:
    m = json.loads(manifest.read_text(encoding="utf-8"))
    dst.mkdir(parents=True, exist_ok=True)
    rows = m["files"]
    with (dst / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stem", "split", "scene", "width", "height", "n_boxes", "sha1", "label_sha1"])
        w.writeheader()
        w.writerows({k: r.get(k) for k in w.fieldnames} for r in rows)
    counts = {}
    for s in ("train", "val", "test"):
        stems = [r["stem"] for r in rows if r["split"] == s]
        (dst / f"{name}_{s}.txt").write_text("\n".join(f"{x}.jpg" for x in stems) + "\n", encoding="utf-8")
        counts[s] = len(stems)
    shutil.copy2(manifest, dst / f"manifest_{name}.json")
    return {"n_images": len(rows), "data_hash": m["data_hash"], "counts": counts}


def zip_raw(dst_zip: Path) -> int:
    files = sorted(p for p in RAW.rglob("*") if p.is_file())
    with zipfile.ZipFile(dst_zip, "w") as z:
        for p in files:
            z.write(p, p.relative_to(RAW.parent).as_posix(),
                    compress_type=zipfile.ZIP_STORED if p.suffix.lower() in STORED_EXT else zipfile.ZIP_DEFLATED)
    return len(files)


def verify_raw_zip(dst_zip: Path, manifest: Path, n_expected: int) -> dict:
    """Mở lại file zip: đủ số file, và SHA-1 của mọi ảnh/nhãn khớp manifest (ảnh đổi tên/hỏng -> lỗi)."""
    want = {r["stem"]: (r["sha1"], r["label_sha1"]) for r in json.loads(manifest.read_text(encoding="utf-8"))["files"]}
    checked, bad = 0, []
    with zipfile.ZipFile(dst_zip) as z:
        names = z.namelist()
        if len(names) != n_expected:
            raise SystemExit(f"Zip có {len(names)} file, thư mục gốc có {n_expected}")
        for n in names:
            parts = Path(n)
            if parts.stem in want and parts.parent.name in ("images", "labels"):
                exp = want[parts.stem][0 if parts.parent.name == "images" else 1]
                if exp and hashlib.sha1(z.read(n)).hexdigest() != exp:
                    bad.append(n)
                checked += 1
    if bad:
        raise SystemExit(f"{len(bad)} file trong zip không khớp manifest, ví dụ {bad[:3]}")
    return {"files": len(names), "sha1_checked": checked}


def copy_tree(src: Path, dst: Path, patterns: tuple[str, ...] = ("*",), exclude: tuple[str, ...] = ()) -> int:
    n = 0
    for pat in patterns:
        for p in src.rglob(pat):
            if p.is_file() and not any(p.match(e) for e in exclude):
                q = dst / p.relative_to(src)
                q.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, q)
                n += 1
    return n


def guide(summary: dict, info: dict) -> str:
    env = summary.get("environment") or {}
    envs = ", ".join(f"{k}: {v}" for k, v in env.items() if not isinstance(v, (dict, list))) or "xem summary.json → environment"
    return f"""# Hướng dẫn tái lập kết quả — VN-TSR

Gói được tạo lúc {info['created']} từ commit `{info['git']}`. Môi trường đã dùng để sinh số liệu: {envs}.

## 1. Dữ liệu
1. Giải nén `01_du_lieu/vnts_goc.zip` vào `data/raw/` của mã nguồn (được `data/raw/vnts/archive/...`).
2. `python -m ml.prepare_data --config ml/configs/dataset.yaml` → `data/processed/vnts` (chia theo cảnh, seed 42);
   `python -m ml.prepare_data --config ml/configs/dataset_random.yaml` → `data/processed/vnts_random` (chia ngẫu nhiên
   theo ảnh, chỉ dùng cho nghiên cứu rò rỉ E11). Hai file cấu hình có bản sao trong `01_du_lieu/chia_tap/`.
3. Kiểm tra: `data/processed/vnts/manifest.json` phải có `data_hash = {info['data']['vnts']['data_hash']}` — trùng với
   `01_du_lieu/chia_tap/manifest_vnts.json`; danh sách ảnh từng tập ở `01_du_lieu/chia_tap/vnts_{{train,val,test}}.txt`.
4. `pytest tests/data` kiểm không ảnh/cảnh nào nằm ở hai tập.

## 2. Huấn luyện và đánh giá
- Ma trận thực nghiệm: `02_ket_qua/experiments.yaml` (mỗi thực nghiệm đổi một yếu tố so với run cha).
- Một run: `python -m ml.train --exp <ID>`; cả hàng đợi: `python -m ml.run_queue` (thứ tự `artifacts/experiments/_queue/queue.txt`).
- Chấm validation: `python -m ml.evaluate --models <ID> --split val` (pycocotools, cùng một bộ chấm cho mọi họ kiến trúc).
- Báo cáo + hình: `python -m ml.make_report --figures`; nhật ký: `python -m ml.experiment_log`; phân tích lỗi: `python -m ml.error_analysis --models <ID>`.
- Tập test chỉ chấm một lần cho model đã chốt: `python -m ml.finalize`.

## 3. Ứng dụng web
`uvicorn backend.app.main:app --port 8000` (xem README của mã nguồn). Trọng số: {'kèm trong `04_trong_so/`' if info['weights'] else 'không kèm trong gói này (tạo lại bằng bước 2)'}.

## 4. Ghi chú trung thực
- Số liệu trong `02_ket_qua/` là kết quả chạy thật; một seed cho mỗi run.
- Model `X..` là model của bên thứ ba, huấn luyện theo cách chia của tác giả gốc → không so sánh công bằng (xem `DATA_CARD.md`).
- Nhãn của bộ dữ liệu chưa đầy đủ (`DATA_CARD.md` mục 6, `ERROR_ANALYSIS.md`) → precision/mAP tuyệt đối là cận dưới.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--skip-raw", action="store_true")
    ap.add_argument("--with-weights", action="store_true")
    a = ap.parse_args()
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out = a.out or ROOT / "submission" / f"VN-TSR_goi_nop_{stamp}"
    if out.exists():
        raise SystemExit(f"{out} đã tồn tại — chọn --out khác")
    d1, d2 = out / "01_du_lieu", out / "02_ket_qua"
    import subprocess

    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip() or "?"
    info = {"created": datetime.now().isoformat(timespec="seconds"), "git": git, "weights": a.with_weights, "data": {}}

    # 1. Dữ liệu + cách chia
    for name in ("vnts", "vnts_random"):
        mf = PROC / name / "manifest.json"
        if mf.exists():
            info["data"][name] = write_split(mf, d1 / "chia_tap", name)
    if "vnts" not in info["data"]:
        raise SystemExit("Thiếu data/processed/vnts/manifest.json — chạy python -m ml.prepare_data trước")
    for cfg in ("dataset.yaml", "dataset_random.yaml"):
        shutil.copy2(ROOT / "ml" / "configs" / cfg, d1 / "chia_tap" / cfg)
    for src in (REPORTS / "data" / "dataset_stats.json", ROOT / "docs" / "ai" / "DATA_CARD.md"):
        shutil.copy2(src, d1 / src.name)
    (d1 / "GHI_CONG_VA_GIAY_PHEP.md").write_text(
        "# Ghi công dữ liệu\n\nVietnamese Traffic Signs (VNTS) — Kaggle `maitam/vietnamese-traffic-signs`, "
        "https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs — giấy phép **CC BY-SA 4.0**.\n\n"
        "Bản trong gói này là bản gốc tải về ngày 2026-12-05, không chỉnh sửa. Phân phối lại phải ghi công tác giả và giữ cùng giấy phép.\n",
        encoding="utf-8")
    if not a.skip_raw:
        n = zip_raw(d1 / "vnts_goc.zip")
        info["raw_zip"] = verify_raw_zip(d1 / "vnts_goc.zip", PROC / "vnts" / "manifest.json", n)

    # 2. Kết quả thật
    copy_tree(REPORTS, d2, exclude=("*predictions_*.json",))
    for doc in ("EXPERIMENT_LOG.md", "ERROR_ANALYSIS.md"):
        if (ROOT / "docs" / "ai" / doc).exists():
            shutil.copy2(ROOT / "docs" / "ai" / doc, d2 / doc)
    shutil.copy2(ROOT / "ml" / "configs" / "experiments.yaml", d2 / "experiments.yaml")
    runs, pending = 0, []
    for meta in sorted(EXPS.glob("*/run_meta.json")):
        if meta.parent.name.startswith("_"):
            continue
        if json.loads(meta.read_text(encoding="utf-8")).get("status") != "done":
            pending.append(meta.parent.name)          # đang chạy / bị huỷ: log dở dang không đưa vào gói
            continue
        for f in ("run_meta.json", "results.csv", "args.yaml"):
            if (meta.parent / f).exists():
                (d2 / "runs" / meta.parent.name).mkdir(parents=True, exist_ok=True)
                shutil.copy2(meta.parent / f, d2 / "runs" / meta.parent.name / f)
        runs += 1
    info["runs"] = runs
    info["runs_not_done"] = pending
    if a.with_weights:
        info["weights_files"] = copy_tree(ROOT / "artifacts" / "models", out / "04_trong_so", patterns=("*.pt", "registry.json"))

    # 3. Hướng dẫn + mục lục + checksum
    summary = json.loads((REPORTS / "summary.json").read_text(encoding="utf-8"))
    (out / "03_tai_lap").mkdir(parents=True, exist_ok=True)
    (out / "03_tai_lap" / "HUONG_DAN_TAI_LAP.md").write_text(guide(summary, info), encoding="utf-8")
    (out / "README.md").write_text(
        f"# Gói nộp — VN-TSR\n\nTạo lúc {info['created']} (commit `{git}`).\n\n"
        "| Thư mục | Nội dung |\n|---|---|\n"
        f"| `01_du_lieu/` | {'`vnts_goc.zip` (dataset gốc, ' + str(info['raw_zip']['files']) + ' file, đã kiểm SHA-1 với manifest), ' if 'raw_zip' in info else ''}"
        f"cách chia theo cảnh và ngẫu nhiên (`chia_tap/`: CSV từng ảnh + danh sách train/val/test + manifest), thống kê, Data Card, ghi công |\n"
        f"| `02_ket_qua/` | `summary.json`, bảng, hình, chỉ số từng model (`eval/`), phân tích lỗi, nhật ký thực nghiệm, cấu hình và log {runs} run |\n"
        "| `03_tai_lap/` | Hướng dẫn chạy lại từ đầu |\n"
        + ("| `04_trong_so/` | Trọng số đã fine-tune + registry |\n" if a.with_weights else "")
        + (f"\n**Chưa hoàn tất lúc đóng gói** (không có trong gói): {', '.join(pending)} — chạy lại script sau khi hàng đợi xong.\n"
           if pending else "")
        + "\nKiểm tính toàn vẹn: `sha256sum -c CHECKSUMS.sha256` (Linux) hoặc so từng dòng bằng `Get-FileHash` (Windows).\n",
        encoding="utf-8")
    write_json_info = out / "goi_nop_info.json"
    write_json_info.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"{sha256(p)}  {p.relative_to(out).as_posix()}" for p in sorted(out.rglob("*")) if p.is_file()]
    # LF bắt buộc: sha256sum -c đọc "\r" là một phần tên file (write_text trên Windows sẽ ghi CRLF)
    (out / "CHECKSUMS.sha256").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"-> {out}  ({len(lines)} file, {size / 2**20:.1f} MB)")
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()

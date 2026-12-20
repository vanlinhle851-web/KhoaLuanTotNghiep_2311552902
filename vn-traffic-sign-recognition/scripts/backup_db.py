"""Sao lưu / kiểm tra / khôi phục dữ liệu ứng dụng VN-TSR (SQLite + ảnh tải lên).

    python scripts/backup_db.py backup                 # -> backups/<YYYYmmdd-HHMMSS>/ (vntsr.db + uploads/ + manifest.json)
    python scripts/backup_db.py verify backups/<thư mục>
    python scripts/backup_db.py restore backups/<thư mục>   # DỪNG backend trước; bản hiện tại được giữ ở storage/_before_restore_*

Dùng SQLite Online Backup API nên sao lưu được cả khi backend đang chạy (bản sao nhất quán tại một thời điểm).
Đường dẫn CSDL và kho ảnh đọc từ cấu hình ứng dụng (VNTSR_DATABASE_URL, VNTSR_STORAGE_DIR).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TABLES = ("users", "detection_runs", "detection_items", "model_settings", "audit_logs")


def db_path() -> Path:
    from backend.app.config import get_settings

    url = get_settings().database_url
    if not url.startswith("sqlite:///"):
        raise SystemExit("Script này chỉ dành cho SQLite; PostgreSQL dùng pg_dump (xem docs/database/BACKUP_AND_RECOVERY.md)")
    return Path(url.removeprefix("sqlite:///"))


def storage_dir() -> Path:
    from backend.app.config import get_settings

    return Path(get_settings().storage_dir)


def counts(db: Path) -> dict:
    with sqlite3.connect(db) as c:
        have = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
        return {t: c.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLES if t in have}


def integrity(db: Path) -> str:
    with sqlite3.connect(db) as c:
        return c.execute("pragma integrity_check").fetchone()[0]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def backup(out_root: Path) -> Path:
    src = db_path()
    if not src.exists():
        raise SystemExit(f"Không thấy CSDL: {src}")
    dst = out_root / datetime.now().strftime("%Y%m%d-%H%M%S")
    dst.mkdir(parents=True, exist_ok=False)
    with sqlite3.connect(src) as s, sqlite3.connect(dst / "vntsr.db") as d:
        s.backup(d)                                     # bản sao nhất quán kể cả khi đang có ghi
    up = storage_dir() / "uploads"
    n_files = 0
    if up.exists():
        shutil.copytree(up, dst / "uploads")
        n_files = sum(1 for p in (dst / "uploads").rglob("*") if p.is_file())
    manifest = {"created_at": datetime.now().isoformat(timespec="seconds"), "source_db": str(src), "rows": counts(dst / "vntsr.db"),
                "upload_files": n_files, "db_sha256": sha256(dst / "vntsr.db"), "integrity": integrity(dst / "vntsr.db")}
    (dst / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"backup": str(dst), **manifest}, ensure_ascii=False, indent=2))
    return dst


def verify(bk: Path) -> bool:
    m = json.loads((bk / "manifest.json").read_text(encoding="utf-8"))
    db = bk / "vntsr.db"
    checks = {"sha256_khop": sha256(db) == m["db_sha256"], "integrity_ok": integrity(db) == "ok", "so_dong_khop": counts(db) == m["rows"],
              "so_file_anh_khop": sum(1 for p in (bk / "uploads").rglob("*") if p.is_file()) == m["upload_files"] if (bk / "uploads").exists() else m["upload_files"] == 0}
    with sqlite3.connect(db) as c:          # mọi lượt đều trỏ tới file ảnh có trong bản sao
        missing = [r[0] for r in c.execute("select distinct image_path from detection_runs")
                   if not (bk / r[0]).exists()] if "detection_runs" in m["rows"] else []
    checks["moi_luot_co_anh"] = not missing
    print(json.dumps({"backup": str(bk), **checks, "thieu_anh": missing[:5]}, ensure_ascii=False, indent=2))
    return all(checks.values())


def restore(bk: Path) -> None:
    if not verify(bk):
        raise SystemExit("Bản sao lưu không hợp lệ — dừng khôi phục")
    db, st = db_path(), storage_dir()
    keep = st / f"_before_restore_{datetime.now():%Y%m%d-%H%M%S}"
    keep.mkdir(parents=True)
    if db.exists():
        shutil.move(str(db), keep / db.name)
    if (st / "uploads").exists():
        shutil.move(str(st / "uploads"), keep / "uploads")
    shutil.copy2(bk / "vntsr.db", db)
    if (bk / "uploads").exists():
        shutil.copytree(bk / "uploads", st / "uploads")
    print(f"Đã khôi phục từ {bk}. Dữ liệu cũ giữ tại {keep}. Số dòng: {counts(db)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["backup", "verify", "restore"])
    ap.add_argument("path", nargs="?", default=str(ROOT / "backups"))
    a = ap.parse_args()
    if a.cmd == "backup":
        backup(Path(a.path))
    elif a.cmd == "verify":
        sys.exit(0 if verify(Path(a.path)) else 1)
    else:
        restore(Path(a.path))


if __name__ == "__main__":
    main()

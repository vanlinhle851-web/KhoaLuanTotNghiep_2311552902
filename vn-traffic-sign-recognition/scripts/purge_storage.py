"""Dọn dữ liệu người dùng của ứng dụng VN-TSR trước khi giao máy / nộp sản phẩm (docs/14 mục 2).

    python scripts/purge_storage.py                    # CHẠY THỬ: chỉ in sẽ xoá gì, không xoá
    python scripts/purge_storage.py --yes              # xoá mọi lượt nhận diện + ảnh tải lên; giữ tài khoản, cấu hình model
    python scripts/purge_storage.py --yes --audit      # xoá thêm nhật ký thao tác (có tên đăng nhập, kể cả lần đăng nhập sai)

DỪNG backend trước khi chạy. Nên sao lưu trước: python scripts/backup_db.py backup
Thứ tự an toàn (ADR-023): xoá bản ghi -> COMMIT -> mới xoá file. Chỉ xoá file nằm trong <storage>/uploads/.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def paths() -> tuple[Path, Path]:
    from backend.app.config import get_settings

    s = get_settings()
    if not s.database_url.startswith("sqlite:///"):
        raise SystemExit("Script này chỉ dành cho SQLite")
    return Path(s.database_url.removeprefix("sqlite:///")), Path(s.storage_dir)


def plan(db: Path, storage: Path) -> dict:
    with sqlite3.connect(db) as c:
        n = {t: c.execute(f"select count(*) from {t}").fetchone()[0] for t in ("detection_runs", "detection_items", "audit_logs")}
    uploads = storage / "uploads"
    n["upload_files"] = sum(1 for p in uploads.rglob("*") if p.is_file()) if uploads.exists() else 0
    return n


def purge(db: Path, storage: Path, audit: bool = False) -> dict:
    before = plan(db, storage)
    with sqlite3.connect(db) as c:
        c.execute("pragma foreign_keys = on")
        c.execute("delete from detection_items")
        c.execute("delete from detection_runs")
        if audit:
            c.execute("delete from audit_logs")
        c.execute("insert into audit_logs (user_id, action, target, detail, created_at) values (null, 'storage.purge', '', ?, ?)",
                  (f"runs={before['detection_runs']} items={before['detection_items']} files={before['upload_files']}"
                   + (f" audit_logs={before['audit_logs']}" if audit else ""), datetime.now(UTC).replace(tzinfo=None).isoformat(sep=" ")))
        c.commit()
    uploads = (storage / "uploads").resolve()
    removed = 0
    if uploads.exists():
        for p in sorted(uploads.rglob("*"), reverse=True):        # file trước, thư mục rỗng sau
            if p.is_file():
                p.unlink()
                removed += 1
            elif p.is_dir() and not any(p.iterdir()):
                p.rmdir()
    return {"before": before, "removed_files": removed, "after": plan(db, storage)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--yes", action="store_true", help="thực sự xoá (mặc định chỉ chạy thử)")
    ap.add_argument("--audit", action="store_true", help="xoá cả nhật ký thao tác")
    a = ap.parse_args()
    db, storage = paths()
    n = plan(db, storage)
    print(f"CSDL: {db}\nKho ảnh: {storage / 'uploads'}")
    print(f"Sẽ xoá: {n['detection_runs']} lượt nhận diện, {n['detection_items']} biển, {n['upload_files']} file ảnh"
          + (f", {n['audit_logs']} dòng nhật ký" if a.audit else "") + ". Giữ: tài khoản, cấu hình model.")
    if not a.yes:
        print("Chạy thử — chưa xoá gì. Thêm --yes để xoá (dừng backend và sao lưu trước).")
        return
    r = purge(db, storage, audit=a.audit)
    print(f"Đã xoá {r['removed_files']} file ảnh. Còn lại: {r['after']}")


if __name__ == "__main__":
    main()

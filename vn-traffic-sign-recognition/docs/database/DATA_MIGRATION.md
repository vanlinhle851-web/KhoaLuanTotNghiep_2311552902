# Khởi tạo lược đồ và kế hoạch migration

## 1. Hiện tại (ADR-021)

- Khi backend khởi động (`backend/app/main.py`, lifespan): `Base.metadata.create_all(engine)` tạo các bảng **chưa có**, sau đó seed tài khoản `admin`/`demo` (nếu chưa có) và đồng bộ `model_settings` với `registry.json`.
- Khởi tạo CSDL mới: xoá `backend/storage/vntsr.db` (sao lưu trước nếu cần — `BACKUP_AND_RECOVERY.md`) rồi chạy lại backend. Đã kiểm chứng gián tiếp: mỗi lần chạy test, `tests/conftest.py` tạo một CSDL mới hoàn toàn; `scripts/bench_db.py` cũng vậy.
- **Giới hạn:** `create_all` không thêm/sửa cột của bảng đã tồn tại. Đổi lược đồ trong giai đoạn phát triển ⇒ xoá file CSDL demo.

## 2. Kế hoạch chuyển sang migration có phiên bản (PROPOSED — làm ở step 09 hoặc khi có dữ liệu thật)

1. Thêm `alembic` vào `requirements.txt`; `alembic init backend/migrations`; `env.py` đọc `get_settings().database_url` và `Base.metadata`.
2. Tạo revision gốc `0001_initial` bằng `--autogenerate` từ lược đồ hiện tại; so DDL sinh ra với phụ lục DDL trong `TABLE_DICTIONARY.md`.
3. CSDL đang chạy: `alembic stamp 0001_initial` (không tạo lại bảng).
4. Revision `0002`: bỏ chỉ mục thừa `ix_detection_runs_user_id`; thêm UNIQUE trên `lower(username)`; partial unique index cho model mặc định (xem `QUERY_OPTIMIZATION.md` mục 5). Với SQLite dùng `batch_alter_table`.
5. Thay `create_all` trong lifespan bằng kiểm tra “CSDL đang ở revision mới nhất” — lệch thì dừng khởi động và in lệnh `alembic upgrade head`.
6. Test migration: CSDL rỗng → `upgrade head` → chạy toàn bộ `tests/`; và `downgrade -1` → `upgrade head` không lỗi.

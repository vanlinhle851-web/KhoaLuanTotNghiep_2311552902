# Sao lưu và khôi phục

Công cụ: `scripts/backup_db.py` (đọc đường dẫn CSDL và kho ảnh từ cấu hình ứng dụng `VNTSR_DATABASE_URL`, `VNTSR_STORAGE_DIR`).

| Lệnh | Tác dụng |
|---|---|
| `python scripts/backup_db.py backup` | Tạo `backups/<YYYYmmdd-HHMMSS>/` gồm `vntsr.db` (SQLite Online Backup API — an toàn khi backend đang chạy), `uploads/` và `manifest.json` (số dòng từng bảng, số file ảnh, SHA-256, `integrity_check`) |
| `python scripts/backup_db.py verify backups/<thư mục>` | Kiểm SHA-256, `PRAGMA integrity_check`, số dòng, số file và **mọi lượt đều có file ảnh**; mã thoát ≠ 0 nếu sai |
| `python scripts/backup_db.py restore backups/<thư mục>` | Kiểm bản sao trước, chuyển dữ liệu hiện tại sang `storage/_before_restore_<thời điểm>/` (không xoá), rồi chép bản sao vào. **Dừng backend trước khi khôi phục.** |

Thư mục `backups/` đã được loại khỏi git (`.gitignore`) vì chứa dữ liệu người dùng.

## Bằng chứng đã chạy (2026-12-06)

1. `backup` trên CSDL đang dùng khi phát triển → `backups/20261206-012119`: 2 users, 3 lượt, 9 biển, 1 `model_settings`, 6 `audit_logs`, 3 file ảnh, `integrity = ok`.
2. `verify` → tất cả kiểm tra `true`, mã thoát 0.
3. `restore` vào một thư mục tạm (đặt `VNTSR_DATABASE_URL`, `VNTSR_STORAGE_DIR` sang thư mục tạm để không đụng dữ liệu đang chạy) → khởi động ứng dụng trên dữ liệu khôi phục, đăng nhập admin, `GET /history` trả `total = 3`, `GET /history/{id}/image` trả 200 với ảnh 154.456 byte.

## Lịch đề xuất khi chạy trên máy chủ (PROPOSED, step 09)

- Hằng ngày 02:00: `backup` qua cron/systemd timer; giữ 7 bản ngày + 4 bản tuần.
- Hằng tuần: `verify` bản mới nhất; hằng tháng: diễn tập `restore` vào thư mục tạm như bước 3.
- Chép bản sao ra ngoài máy chủ (ổ khác hoặc lưu trữ đám mây) — chưa thiết lập.
- PostgreSQL (nếu nâng cấp): thay bằng `pg_dump -Fc` + `pg_restore`, cùng quy trình kiểm tra.

## Mục tiêu phục hồi

| Chỉ số | Giá trị đề xuất | Căn cứ |
|---|---|---|
| RPO (dữ liệu tối đa có thể mất) | 24 giờ | Sao lưu hằng ngày; dữ liệu demo, không giao dịch tài chính |
| RTO (thời gian khôi phục) | < 15 phút | Khôi phục là chép file; CSDL demo vài chục MB |

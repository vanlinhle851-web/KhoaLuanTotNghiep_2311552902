# Tài liệu cơ sở dữ liệu — VN-TSR

> Step 02 · prompt 2/2 (Database Engineering). Chế độ (b): dự án đã có code → tài liệu mô tả lược đồ **đang chạy** trong `backend/app/models.py`; phần đề xuất được ghi rõ `PROPOSED`.

| File | Nội dung |
|---|---|
| [DATABASE_SELECTION.md](DATABASE_SELECTION.md) | Phân tích tải, so sánh SQLite / PostgreSQL / MySQL / MongoDB, quyết định |
| [DATA_MODEL.md](DATA_MODEL.md) | Nơi lưu từng loại dữ liệu, ánh xạ quan hệ, chuẩn hoá, toàn vẹn, giao dịch |
| [../architecture/DATABASE_ERD.md](../architecture/DATABASE_ERD.md) | ERD (D07) + nguồn Mermaid `../architecture/diagrams/d07_database_erd.mmd` |
| [TABLE_DICTIONARY.md](TABLE_DICTIONARY.md) | Từ điển bảng sinh từ metadata ORM + DDL |
| [QUERY_OPTIMIZATION.md](QUERY_OPTIMIZATION.md) | Mẫu truy vấn ↔ chỉ mục, phương pháp đo, tối ưu thống kê có số đo trước/sau |
| [DATA_MIGRATION.md](DATA_MIGRATION.md) | Khởi tạo lược đồ hiện tại và kế hoạch Alembic |
| [BACKUP_AND_RECOVERY.md](BACKUP_AND_RECOVERY.md) | Sao lưu / kiểm tra / khôi phục bằng `scripts/backup_db.py` (đã diễn tập), RPO/RTO |
| [SCALABILITY_ROADMAP.md](SCALABILITY_ROADMAP.md) | Lộ trình nâng cấp theo điều kiện đo được |
| `perf_before_optimization.json`, `perf_results.json` | Số đo thô của `scripts/bench_db.py` |

Hướng dẫn triển khai CSDL trên máy chủ nằm chung với triển khai ứng dụng ở `docs/deployment/` (step 09) — với SQLite không có dịch vụ CSDL riêng để cài.

## Kiểm tra bảo mật dữ liệu

| Mục | Trạng thái | Bằng chứng |
|---|---|---|
| Mật khẩu băm bcrypt, không lưu dạng rõ | Đạt | `backend/app/security.py` |
| Chuỗi kết nối / secret đọc từ biến môi trường, không commit `.env` | Đạt | `backend/app/config.py`, `.gitignore` |
| CSDL, ảnh tải lên, bản sao lưu không vào git | Đạt | `.gitignore`: `backend/storage/`, `/backups/` |
| Truy vấn tham số hoá (không ghép chuỗi SQL từ đầu vào) | Đạt | Mọi truy vấn qua SQLAlchemy Core/ORM; tham số lọc qua `where(...)` |
| Phân quyền theo dòng dữ liệu ở server | Đạt | `routers/history.py::scoped`, `get_run`; `tests/api/test_auth_rbac.py` |
| Ảnh người dùng chỉ chủ sở hữu và admin xem được | Đạt | `GET /history/{id}/image` gọi `get_run` |
| Mã hoá CSDL khi lưu trữ | Chưa có | Chấp nhận cho demo; dùng mã hoá đĩa của máy chủ khi triển khai |
| Thời hạn lưu giữ ảnh / quyền xoá dữ liệu cá nhân | Một phần | Người dùng xoá được từng lượt (xoá cả ảnh); chưa có chính sách tự xoá theo thời gian |

## Bảng nghiệm thu (mục 18 của prompt)

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Lựa chọn CSDL có lý do | Đạt | `DATABASE_SELECTION.md`, ADR-008 |
| Thực thể nghiệp vụ được xác định | Đạt | `DATA_MODEL.md`, `TABLE_DICTIONARY.md` |
| ERD khớp lược đồ | Đạt | D07 viết từ `models.py`; từ điển sinh từ metadata; render được |
| Khoá chính/ngoại đúng | Đạt | `tests/unit/test_schema.py::test_tables_keys_and_indexes_exist`, `test_foreign_key_enforced` |
| Ràng buộc toàn vẹn được thực thi | Đạt | CHECK + FK + UNIQUE, `tests/unit/test_schema.py` (8 test) |
| Mẫu truy vấn được ghi lại | Đạt | `QUERY_OPTIMIZATION.md` mục 1 |
| Có chỉ mục phù hợp | Đạt | 9 chỉ mục phụ; 1 chỉ mục thừa đã ghi nhận |
| Dữ liệu lớn truy cập phía server, có phân trang/lọc | Đạt | `GET /history` (page_size ≤ 100, 7 bộ lọc) |
| Migration có phiên bản | **Chưa** | ADR-021: `create_all`; kế hoạch Alembic ở `DATA_MIGRATION.md` |
| Môi trường phát triển tái lập được | Đạt | CSDL tự tạo khi khởi động; không cần cài dịch vụ |
| Bảo vệ thông tin đăng nhập | Đạt (có cảnh báo) | Secret và mật khẩu seed đọc từ env; giá trị mặc định chỉ cho demo — GAP-05 ở `docs/13` |
| Sao lưu và khôi phục được ghi lại | Đạt | `BACKUP_AND_RECOVERY.md`, đã diễn tập |
| Kiểm thử hiệu năng có bằng chứng | Đạt | `scripts/bench_db.py`, `perf_*.json` |
| Hướng dẫn triển khai đầy đủ | Chờ step 09 | `docs/deployment/` |
| Đề xuất mở rộng dựa trên tải | Đạt | `SCALABILITY_ROADMAP.md` |

## Giới hạn đã biết và điều kiện nâng cấp

1. `create_all` không đổi được bảng đã tồn tại → đổi lược đồ phải xoá CSDL demo (kích hoạt Alembic khi có dữ liệu thật).
2. Tên đăng nhập: UNIQUE ở CSDL phân biệt hoa thường; tính không phân biệt hoa thường chỉ do service bảo đảm.
3. “Đúng một model mặc định” chỉ do service bảo đảm.
4. SQLite một người ghi — đủ cho một tiến trình; nhiều worker/máy ⇒ PostgreSQL.
5. Số đo hiệu năng lấy trên máy đang huấn luyện ở nền, dữ liệu tổng hợp, một luồng — không dùng làm cam kết năng lực.

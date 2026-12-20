# Lộ trình mở rộng CSDL

Mỗi giai đoạn chỉ kích hoạt khi **có số đo** chạm điều kiện — không nâng cấp trước.

| Giai đoạn | Điều kiện kích hoạt (đo được) | Thay đổi | Trạng thái |
|---|---|---|---|
| 0 — Hiện tại | Một máy, vài người dùng; 50k lượt: lịch sử p95 < 50 ms, thống kê admin ~0,6 s (`QUERY_OPTIMIZATION.md`) | SQLite + chỉ mục + phân trang server + thống kê một lượt quét | **Đã có** |
| 1 — Dữ liệu thật cần giữ | Có người dùng thật ngoài demo | Alembic (`DATA_MIGRATION.md`), sao lưu định kỳ (`BACKUP_AND_RECOVERY.md`), bỏ chỉ mục thừa, UNIQUE `lower(username)` | Proposed |
| 2 — Thống kê chậm | `/stats/overview` admin p95 > 1 s hoặc > ~100k lượt | Bảng tổng hợp theo ngày × model × lớp, cập nhật trong cùng transaction ghi lượt; endpoint thống kê đọc bảng tổng hợp | Proposed |
| 3 — Ghi đồng thời / nhiều tiến trình | Lỗi `database is locked`, hoặc cần nhiều worker / nhiều máy | PostgreSQL + connection pool (SQLAlchemy `pool_size`), ảnh chuyển sang object storage | Proposed |
| 4 — Dữ liệu rất lớn | > vài triệu biển | Phân vùng `detection_items`/`detection_runs` theo tháng (PostgreSQL declarative partitioning), materialized view cho thống kê, lưu trữ lạnh lượt cũ | Proposed |

Không dự kiến: CSDL tài liệu (MongoDB), cache Redis cho kết quả (ảnh mỗi lần khác nhau), ClickHouse (khối lượng phân tích nhỏ).

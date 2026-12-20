# Lựa chọn hệ quản trị CSDL

> Step 02 · prompt 2/2. Quyết định gốc: ADR-008 (FastAPI + SQLAlchemy + SQLite), ADR-021 (`create_all`, chưa Alembic) trong `docs/16_architecture_decision_records.md`.

## 1. Đặc điểm tải thật của hệ thống

| Yếu tố | Giá trị | Nguồn |
|---|---|---|
| Loại ứng dụng | Web app demo khóa luận, chạy trên một máy | `docs/00`, `docs/12` |
| Người dùng đồng thời | Vài người (giảng viên, sinh viên chấm demo) `[GIẢ ĐỊNH]` | `docs/01` NFR |
| Ghi | 1 lượt nhận diện = 1 dòng `detection_runs` + 0–n dòng `detection_items` (trung bình ~2,7 trong dữ liệu tổng hợp); tần suất ghi bị chặn bởi suy luận (một ảnh một lúc trên GPU) | `backend/app/services/model_service.py` (khoá suy luận) |
| Đọc | Lịch sử phân trang, lọc; thống kê tổng hợp; xuất CSV | `backend/app/routers/history.py` |
| Dữ liệu lớn | Ảnh tải lên → lưu **file** trên đĩa, CSDL chỉ giữ đường dẫn | ADR-023 |
| Dữ liệu ML | Danh mục lớp, registry model, kết quả thực nghiệm → **file JSON** do pipeline sinh, không vào CSDL | ADR-012, ADR-015 |

## 2. So sánh phương án

| Tiêu chí | SQLite (chọn) | PostgreSQL | MySQL | MongoDB |
|---|---|---|---|---|
| Cài đặt cho người chấm chạy lại | Không cần cài gì (có sẵn trong Python) | Cần cài dịch vụ hoặc Docker | Cần cài dịch vụ | Cần cài dịch vụ |
| ACID, khoá ngoại, CHECK | Có (bật `PRAGMA foreign_keys=ON` trong `backend/app/db.py`) | Có | Có | Hạn chế |
| Ghi đồng thời | Một người ghi tại một thời điểm (khoá cả file) — đủ vì suy luận vốn đã tuần tự | Nhiều người ghi | Nhiều người ghi | Nhiều người ghi |
| Sao lưu | Online Backup API, một file | `pg_dump` | `mysqldump` | `mongodump` |
| Phù hợp khi mở rộng nhiều máy | Không | Có | Có | Có |
| Mô hình dữ liệu | Quan hệ, ít bảng — hợp | Hợp | Hợp | Không cần: dữ liệu có cấu trúc rõ |

## 3. Quyết định

**SQLite** cho giai đoạn hiện tại (một máy, demo). Lý do chính: người chấm chạy lại được bằng một lệnh, không cài dịch vụ; tải ghi thấp và vốn đã tuần tự theo GPU; số đo hiệu năng thật trên 50.000 lượt nằm trong mục tiêu (xem `QUERY_OPTIMIZATION.md`).

**PostgreSQL** là đích nâng cấp khi có một trong các điều kiện ở `SCALABILITY_ROADMAP.md`. Mã dùng kiểu dữ liệu chung của SQLAlchemy và đọc `VNTSR_DATABASE_URL`, nên đổi sang PostgreSQL chủ yếu là đổi chuỗi kết nối + cài driver `[GIẢ ĐỊNH — chưa chạy thử trên PostgreSQL]`. Hai điểm phụ thuộc SQLite cần sửa khi chuyển: `connect_args={"check_same_thread": False}` và `PRAGMA foreign_keys` trong `backend/app/db.py` (đã được rào bằng `if url.startswith("sqlite")`), và hàm `func.date()` trong thống kê theo ngày (PostgreSQL cũng có `date()` nhưng kiểu trả về là `date` thay vì chuỗi — cần kiểm tra lại `by_day`).

Không dùng thêm Redis, MongoDB, ClickHouse hay message broker: không có yêu cầu nào cần đến.

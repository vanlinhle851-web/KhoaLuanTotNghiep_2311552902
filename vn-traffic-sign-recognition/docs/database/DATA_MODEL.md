# Mô hình dữ liệu và ánh xạ quan hệ

> ERD: `docs/architecture/DATABASE_ERD.md` (D07, nguồn `docs/architecture/diagrams/d07_database_erd.mmd`). Chi tiết cột: `TABLE_DICTIONARY.md`.

## 1. Nơi lưu từng loại dữ liệu

| Dữ liệu | Nơi lưu | Chủ sở hữu (ghi) | Bên đọc | Lý do |
|---|---|---|---|---|
| Người dùng, lượt nhận diện, biển phát hiện, phản hồi, nhật ký, trạng thái model | SQLite `backend/storage/vntsr.db` | Backend | Backend | Dữ liệu giao dịch, cần ACID + ràng buộc |
| Ảnh tải lên | File `backend/storage/uploads/YYYYMM/<uuid>.jpg` | Backend | Backend (`/history/{id}/image` có kiểm quyền) | File lớn không đưa vào CSDL |
| Danh mục 52 lớp biển báo | `vntsr/data/signs.json` | Người phát triển | Backend + pipeline ML | Dùng chung hai phía, gắn với phiên bản mã |
| Registry model, số đo, hình | `artifacts/models/registry.json`, `artifacts/reports/**` | Pipeline ML (`ml.make_report`) | Backend | Sản phẩm của thực nghiệm, có `data_hash` |
| Trọng số model | `artifacts/models/<id>/best.pt|pth` (không commit) | Pipeline ML | Backend | File nhị phân lớn |

## 2. Ánh xạ quan hệ

| Quan hệ | Bản số | Khoá | Hành vi khi xoá cha | Thực thi ở |
|---|---|---|---|---|
| `users` → `detection_runs` | 1 – 0..n | `detection_runs.user_id` | CASCADE | CSDL (FK) + ORM |
| `detection_runs` → `detection_items` | 1 – 0..n | `detection_items.run_id` | CASCADE | CSDL (FK) + ORM `cascade="all, delete-orphan"` |
| `users` → `audit_logs` | 0..1 – 0..n | `audit_logs.user_id` | SET NULL (giữ nhật ký) | CSDL |
| `users` → `model_settings` (người sửa gần nhất) | 0..1 – 0..n | `model_settings.updated_by` | SET NULL | CSDL |
| `detection_runs` ↔ nhóm so sánh | n lượt – 1 nhóm | `compare_group` (UUID, không phải bảng) | — | Ứng dụng |
| `detection_runs.model_id` → registry | n – 1 | id dạng chuỗi | — (registry là file) | Ứng dụng (BR-DET-03) |
| `detection_items.class_id` → `signs.json` | n – 1 | số nguyên 0..51 | — | Ứng dụng; `class_code` được chép vào dòng để đọc lịch sử không phụ thuộc file danh mục |

## 3. Chuẩn hoá và các chỗ phi chuẩn hoá có chủ đích

Lược đồ ở dạng 3NF, trừ ba cột phi chuẩn hoá có lý do:
- `detection_runs.n_detections` — đếm sẵn số biển để danh sách lịch sử và thống kê không phải đếm bảng con.
- `detection_items.class_code` — chép mã biển tại thời điểm nhận diện; lịch sử vẫn đúng nếu danh mục đổi về sau.
- `detection_runs.model_version` — chép phiên bản model + dữ liệu tại thời điểm chạy; registry có thể đã đổi.

## 4. Toàn vẹn dữ liệu

| Quy tắc | Tầng CSDL | Tầng service | Test |
|---|---|---|---|
| Vai trò ∈ {admin, user} | CHECK `ck_users_role` | Pydantic | `tests/unit/test_schema.py` |
| Loại lượt, trạng thái duyệt, phản hồi hợp lệ | CHECK `ck_runs_kind`, `ck_runs_review`, `ck_items_feedback` | Pydantic, service | `tests/unit/test_schema.py` |
| Tên đăng nhập duy nhất | UNIQUE (phân biệt hoa thường) | So khớp không phân biệt hoa thường (BR-IAM-01) | `tests/api/test_auth_rbac.py` |
| Khoá ngoại hợp lệ, xoá dây chuyền | FK + `PRAGMA foreign_keys=ON` | — | `tests/unit/test_schema.py` |
| Đúng một model mặc định | — | `model_service.sync_settings`, `patch_model` (BR-MDL-01..03) | `tests/api/test_history_stats_models.py` |
| Một lượt chỉ được ghi khi suy luận thành công | — | Suy luận trước, ghi sau, một transaction (ADR-022, ADR-023) | `tests/api/test_detection.py` |
| Lượt và file ảnh không lệch nhau | — | `persist_runs`, `delete_run` (ADR-023) | `tests/api/test_detection.py` |

## 5. Giao dịch và đồng thời

- Một yêu cầu HTTP = một `Session` (`backend/app/db.py::get_db`), COMMIT một lần ở cuối thao tác ghi.
- SQLite cho phép một người ghi tại một thời điểm; suy luận vốn tuần tự (khoá `_infer_lock`) nên tranh chấp ghi rất thấp. Cập nhật đồng thời cùng một dòng (ví dụ hai tab cùng phản hồi một biển) theo nguyên tắc ghi sau thắng — chấp nhận được vì phản hồi là thao tác cá nhân, idempotent theo giá trị.
- Không có khoá lạc quan (cột version) — chưa có thao tác nào cần.

# D07 — Sơ đồ thực thể – quan hệ (ERD)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D07 |
| Mục tiêu | Thể hiện đúng lược đồ CSDL **đang chạy** (SQLAlchemy 2, `backend/app/models.py`): bảng, khoá chính, khoá ngoại, quan hệ, ràng buộc quan trọng. |
| Phạm vi | CSDL ứng dụng `backend/storage/vntsr.db` (SQLite). Danh mục biển báo và registry model **không** nằm trong CSDL mà ở file (`vntsr/data/signs.json`, `artifacts/models/registry.json`) — chúng do pipeline ML sở hữu. |
| Tác nhân / thành phần | 5 bảng: `users`, `detection_runs`, `detection_items`, `model_settings`, `audit_logs`. |
| Giải thích luồng | Một người dùng có nhiều lượt nhận diện; một lượt có nhiều biển đã phát hiện. Các lượt của cùng một thao tác so sánh chia sẻ `compare_group` (UUID) và cùng `image_path`. `model_settings.model_id` và `detection_runs.model_id` tham chiếu **logic** tới id trong `registry.json` (không phải khoá ngoại vì registry là file). `detection_items.class_id` tham chiếu logic tới `signs.json`. |
| Giả định kỹ thuật | Bảng được tạo bằng `Base.metadata.create_all` khi khởi động (chưa dùng Alembic — xem ADR). Thời gian lưu UTC không kèm múi giờ. |
| Tài liệu liên quan | `docs/database/DATA_MODEL.md`, `docs/database/TABLE_DICTIONARY.md` |
| Trạng thái | **Existing** — khớp `backend/app/models.py`. |

```mermaid
erDiagram
    users ||--o{ detection_runs : "tạo"
    detection_runs ||--o{ detection_items : "gồm"
    users |o--o{ model_settings : "cập nhật gần nhất (updated_by)"
    users |o--o{ audit_logs : "thực hiện"

    users {
        int id PK
        string username UK "duy nhất, so khớp không phân biệt hoa thường (BR-IAM-01)"
        string full_name
        string password_hash "bcrypt"
        string role "CHECK in (admin, user)"
        bool is_active "false = bị khoá (BR-IAM-03)"
        datetime created_at
    }
    detection_runs {
        int id PK
        int user_id FK "users.id ON DELETE CASCADE"
        string kind "CHECK in (image, compare, snapshot)"
        string compare_group "UUID, nullable, index"
        string model_id "id trong registry.json, index"
        string model_version "id + 8 ký tự đầu data_hash"
        string image_path "uploads/YYYYMM/uuid.jpg"
        string image_name
        int image_w
        int image_h
        float conf
        float iou
        int n_detections
        float latency_ms
        string review_status "CHECK in (auto, needs_review, reviewed)"
        datetime created_at "index, index kép (user_id, created_at)"
    }
    detection_items {
        int id PK
        int run_id FK "detection_runs.id ON DELETE CASCADE"
        int class_id "0..51 theo signs.json, index"
        string class_code "ví dụ P.127-60"
        float score
        float x1
        float y1
        float x2
        float y2
        bool trusted "score >= 0.60 (BR-DET-05)"
        string feedback "CHECK null hoặc in (correct, wrong)"
    }
    model_settings {
        string model_id PK "id trong registry.json"
        bool enabled
        bool is_default "đúng một dòng true (BR-MDL-01, kiểm ở service)"
        datetime updated_at
        int updated_by FK "users.id ON DELETE SET NULL"
    }
    audit_logs {
        int id PK
        int user_id FK "users.id ON DELETE SET NULL, index"
        string action "ví dụ auth.login, history.delete, admin.model.update"
        string target
        text detail
        datetime created_at "index"
    }
```

**Ràng buộc đáng chú ý**
- `ck_users_role`, `ck_runs_kind`, `ck_runs_review`, `ck_items_feedback` là ràng buộc CHECK ở CSDL — giá trị sai bị chặn ngay cả khi bỏ qua tầng service.
- “Đúng một model mặc định” (BR-MDL-01) được bảo đảm ở service (`model_service.sync_settings`, `routers/catalog.py::patch_model`), chưa có partial unique index — xem `docs/database/` mục rủi ro.
- Xoá người dùng sẽ xoá dây chuyền các lượt nhận diện (CASCADE) nhưng **giữ** nhật ký kiểm toán (SET NULL). Ứng dụng hiện chỉ cho **khoá** tài khoản, không có API xoá người dùng.

**Truy vết:** `backend/app/models.py`, `backend/app/db.py`.

# Từ điển bảng (Table Dictionary)

> Sinh tự động từ metadata SQLAlchemy (`backend/app/models.py`) ngày 2026-12-06 — khớp lược đồ đang chạy. Kiểu dữ liệu là kiểu SQLAlchemy/SQLite. Cột `created_at`/`updated_at` lưu giờ UTC không kèm múi giờ.

## `users`

**Ý nghĩa nghiệp vụ:** Tài khoản đăng nhập. Một dòng = một người dùng (role `user`) hoặc quản trị viên (`admin`). Không có xoá cứng qua API; khoá bằng `is_active = false` (BR-IAM-03).

| Cột | Kiểu | Null | Mặc định | Khoá / ràng buộc |
|---|---|---|---|---|
| `id` | INTEGER | không |  | PK |
| `username` | VARCHAR(50) | không |  | UNIQUE, INDEX |
| `full_name` | VARCHAR(100) | không |  |  |
| `password_hash` | VARCHAR(200) | không |  |  |
| `role` | VARCHAR(10) | không | 'user' |  |
| `is_active` | BOOLEAN | không | True |  |
| `created_at` | DATETIME | không | utcnow() |  |

CHECK `ck_users_role`: `role in ('admin','user')`
INDEX `ix_users_username` (username) UNIQUE

## `audit_logs`

**Ý nghĩa nghiệp vụ:** Nhật ký kiểm toán chỉ ghi thêm: đăng ký, đăng nhập, xoá lượt, phản hồi đúng/sai, thao tác quản trị người dùng và model. `user_id` giữ nguyên nhật ký khi người dùng bị xoá (SET NULL).

| Cột | Kiểu | Null | Mặc định | Khoá / ràng buộc |
|---|---|---|---|---|
| `id` | INTEGER | không |  | PK |
| `user_id` | INTEGER | có |  | FK → `users.id` ON DELETE SET NULL, INDEX |
| `action` | VARCHAR(50) | không |  | INDEX |
| `target` | VARCHAR(100) | không |  |  |
| `detail` | TEXT | không |  |  |
| `created_at` | DATETIME | không | utcnow() | INDEX |

INDEX `ix_audit_logs_user_id` (user_id)
INDEX `ix_audit_logs_created_at` (created_at)
INDEX `ix_audit_logs_action` (action)

## `detection_runs`

**Ý nghĩa nghiệp vụ:** Một lượt nhận diện: một ảnh × một model. Lượt so sánh đa kiến trúc gồm nhiều dòng chung `compare_group` và `image_path`. `model_version` = id model + 8 ký tự đầu `data_hash` để truy vết về phiên bản dữ liệu huấn luyện. `review_status` suy ra từ điểm tin cậy và phản hồi (D10a).

| Cột | Kiểu | Null | Mặc định | Khoá / ràng buộc |
|---|---|---|---|---|
| `id` | INTEGER | không |  | PK |
| `user_id` | INTEGER | không |  | FK → `users.id` ON DELETE CASCADE, INDEX |
| `kind` | VARCHAR(10) | không | 'image' |  |
| `compare_group` | VARCHAR(36) | có |  | INDEX |
| `model_id` | VARCHAR(80) | không |  | INDEX |
| `model_version` | VARCHAR(80) | không |  |  |
| `image_path` | VARCHAR(300) | không |  |  |
| `image_name` | VARCHAR(200) | không |  |  |
| `image_w` | INTEGER | không |  |  |
| `image_h` | INTEGER | không |  |  |
| `conf` | FLOAT | không |  |  |
| `iou` | FLOAT | không |  |  |
| `n_detections` | INTEGER | không | 0 |  |
| `latency_ms` | FLOAT | không | 0.0 |  |
| `review_status` | VARCHAR(15) | không | 'auto' |  |
| `created_at` | DATETIME | không | utcnow() | INDEX |

CHECK `ck_runs_kind`: `kind in ('image','compare','snapshot')`
CHECK `ck_runs_review`: `review_status in ('auto','needs_review','reviewed')`
INDEX `ix_detection_runs_compare_group` (compare_group)
INDEX `ix_detection_runs_created_at` (created_at)
INDEX `ix_detection_runs_user_id` (user_id)
INDEX `ix_detection_runs_model_id` (model_id)
INDEX `ix_runs_user_created` (user_id, created_at)

## `model_settings`

**Ý nghĩa nghiệp vụ:** Trạng thái vận hành của model do admin quản lý (bật/tắt, mặc định). Danh sách model và số đo nằm ở `artifacts/models/registry.json`; bảng này chỉ giữ phần thay đổi được trong lúc chạy (ADR-015).

| Cột | Kiểu | Null | Mặc định | Khoá / ràng buộc |
|---|---|---|---|---|
| `model_id` | VARCHAR(80) | không |  | PK |
| `enabled` | BOOLEAN | không | True |  |
| `is_default` | BOOLEAN | không | False |  |
| `updated_at` | DATETIME | không | utcnow() |  |
| `updated_by` | INTEGER | có |  | FK → `users.id` ON DELETE SET NULL |

## `detection_items`

**Ý nghĩa nghiệp vụ:** Một biển báo được phát hiện trong một lượt: lớp (0–51 theo `vntsr/data/signs.json`), điểm, hộp toạ độ pixel ảnh gốc (x1, y1, x2, y2), cờ tin cậy (`score ≥ VNTSR_AUTO_ACCEPT_SCORE`, mặc định 0,60) và phản hồi của người dùng.

| Cột | Kiểu | Null | Mặc định | Khoá / ràng buộc |
|---|---|---|---|---|
| `id` | INTEGER | không |  | PK |
| `run_id` | INTEGER | không |  | FK → `detection_runs.id` ON DELETE CASCADE, INDEX |
| `class_id` | INTEGER | không |  | INDEX |
| `class_code` | VARCHAR(30) | không |  |  |
| `score` | FLOAT | không |  |  |
| `x1` | FLOAT | không |  |  |
| `y1` | FLOAT | không |  |  |
| `x2` | FLOAT | không |  |  |
| `y2` | FLOAT | không |  |  |
| `trusted` | BOOLEAN | không | True |  |
| `feedback` | VARCHAR(10) | có |  |  |

CHECK `ck_items_feedback`: `feedback is null or feedback in ('correct','wrong')`
INDEX `ix_detection_items_class_id` (class_id)
INDEX `ix_detection_items_run_id` (run_id)

## Phụ lục — DDL tương ứng (SQLite)

Sinh bằng `sqlalchemy.schema.CreateTable` trên dialect SQLite; đây là lược đồ mà `Base.metadata.create_all` tạo khi khởi động.

```sql
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	full_name VARCHAR(100) NOT NULL, 
	password_hash VARCHAR(200) NOT NULL, 
	role VARCHAR(10) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_users_role CHECK (role in ('admin','user'))
);
CREATE UNIQUE INDEX ix_users_username ON users (username);
CREATE TABLE audit_logs (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(50) NOT NULL, 
	target VARCHAR(100) NOT NULL, 
	detail TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);
CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);
CREATE INDEX ix_audit_logs_action ON audit_logs (action);
CREATE TABLE detection_runs (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	kind VARCHAR(10) NOT NULL, 
	compare_group VARCHAR(36), 
	model_id VARCHAR(80) NOT NULL, 
	model_version VARCHAR(80) NOT NULL, 
	image_path VARCHAR(300) NOT NULL, 
	image_name VARCHAR(200) NOT NULL, 
	image_w INTEGER NOT NULL, 
	image_h INTEGER NOT NULL, 
	conf FLOAT NOT NULL, 
	iou FLOAT NOT NULL, 
	n_detections INTEGER NOT NULL, 
	latency_ms FLOAT NOT NULL, 
	review_status VARCHAR(15) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_runs_kind CHECK (kind in ('image','compare','snapshot')), 
	CONSTRAINT ck_runs_review CHECK (review_status in ('auto','needs_review','reviewed')), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_detection_runs_compare_group ON detection_runs (compare_group);
CREATE INDEX ix_detection_runs_created_at ON detection_runs (created_at);
CREATE INDEX ix_detection_runs_user_id ON detection_runs (user_id);
CREATE INDEX ix_detection_runs_model_id ON detection_runs (model_id);
CREATE INDEX ix_runs_user_created ON detection_runs (user_id, created_at);
CREATE TABLE model_settings (
	model_id VARCHAR(80) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	is_default BOOLEAN NOT NULL, 
	updated_at DATETIME NOT NULL, 
	updated_by INTEGER, 
	PRIMARY KEY (model_id), 
	FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);
CREATE TABLE detection_items (
	id INTEGER NOT NULL, 
	run_id INTEGER NOT NULL, 
	class_id INTEGER NOT NULL, 
	class_code VARCHAR(30) NOT NULL, 
	score FLOAT NOT NULL, 
	x1 FLOAT NOT NULL, 
	y1 FLOAT NOT NULL, 
	x2 FLOAT NOT NULL, 
	y2 FLOAT NOT NULL, 
	trusted BOOLEAN NOT NULL, 
	feedback VARCHAR(10), 
	PRIMARY KEY (id), 
	CONSTRAINT ck_items_feedback CHECK (feedback is null or feedback in ('correct','wrong')), 
	FOREIGN KEY(run_id) REFERENCES detection_runs (id) ON DELETE CASCADE
);
CREATE INDEX ix_detection_items_class_id ON detection_items (class_id);
CREATE INDEX ix_detection_items_run_id ON detection_items (run_id);
```

# Ma trận quyền — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 · Nguồn sự thật trong code `[ĐÃ XÁC MINH]`: dependency `current_user`, `require_admin`, hàm `user_from_token` (`backend/app/deps.py`); hàm `scoped`, `get_run` (`backend/app/routers/history.py`); `model_service.list` (`include_disabled`). Đối chiếu đủ 21 thao tác trong `docs/api/openapi.json` + 1 kênh WebSocket + file tĩnh.
>
> **Mặc định: TỪ CHỐI.** Thao tác không có trong bảng thì không ai làm được qua API.
> Ký hiệu: ✔ ALL = mọi dữ liệu · ✔ OWN = chỉ dữ liệu của chính mình · ✔ = không có điều kiện theo dòng · ✘ = bị từ chối.
> Hệ thống kiểm theo **vai trò** (2 vai trò cố định), không có bảng permission; tên `resource:action` dưới đây là nhãn tài liệu để truy vết, chưa tồn tại dưới dạng hằng số trong code.

## 1. Ma trận role × action × điều kiện theo dòng

| Action | Endpoint | Khách | `user` | `admin` | Dependency / hàm kiểm | Điều kiện theo dòng | BR | Module |
| --- | --- | :-: | :-: | :-: | --- | --- | --- | --- |
| `auth:register` | `POST /auth/register` | ✔ | ✔ | ✔ | (công khai) | Luôn tạo `role = user` | BR-IAM-01, 02, 06⊕ | MOD-01 |
| `auth:login` | `POST /auth/login` | ✔ | ✔ | ✔ | (công khai) | Tài khoản phải `active` | BR-IAM-03, 07⊕ | MOD-01 |
| `auth:me` | `GET /auth/me` | ✘ 401 | ✔ OWN | ✔ OWN | `current_user` | Chỉ hồ sơ của người gọi | BR-IAM-05⊕ | MOD-01 |
| `user:list` | `GET /admin/users` | ✘ 401 | ✘ 403 | ✔ ALL | `require_admin` | — | BR-IAM-05⊕ | MOD-01 |
| `user:update` | `PATCH /admin/users/{user_id}` | ✘ 401 | ✘ 403 | ✔ ALL trừ chính mình khi khoá / hạ quyền | `require_admin` + kiểm trong `patch_user` | `user_id ≠ admin.id` khi `is_active = false` hoặc `role ≠ admin` | BR-IAM-04 | MOD-01 |
| `sign:read` | `GET /signs`, `GET /signs/{class_id}` | ✔ | ✔ | ✔ | (công khai) | — | BR-CAT-01⊕ | MOD-02 |
| `model:read` | `GET /models` | ✘ 401 | ✔ chỉ model đang bật | ✔ ALL (cả model đã tắt) | `current_user` + `model_service.list(include_disabled = role == "admin")` | `enabled = true` với `user`; trường `path` bị loại với mọi vai trò | BR-MDL-04⊕ | MOD-08 |
| `model:update` | `PATCH /admin/models/{model_id}` | ✘ 401 | ✘ 403 | ✔ ALL | `require_admin` | Model phải có trong registry | BR-MDL-01, 02, 03 | MOD-08 |
| `detection:create` | `POST /detect` | ✘ 401 | ✔ | ✔ | `current_user` | Lượt tạo ra thuộc người gọi; model phải đang bật | BR-DET-01 … 05, 07⊕ | MOD-03 |
| `detection:compare` | `POST /compare` | ✘ 401 | ✔ | ✔ | `current_user` | Như trên, mọi model đều phải đang bật | BR-CMP-01, 02⊕, 03⊕ | MOD-04 |
| `detection:realtime` | `WS /realtime?token=` | ✘ `error` + đóng 4401 | ✔ | ✔ | `user_from_token` (token ở query), **chỉ lúc bắt tay** | Model phải đang bật lúc bắt tay / lúc đổi cấu hình | BR-RT-01 | MOD-05 |
| `detection:feedback` | `PATCH /history/{run_id}/items/{item_id}` | ✘ 401 | ✔ OWN | ✔ ALL | `current_user` + `get_run` | `run.user_id = user.id` hoặc admin; `item` thuộc `run` | BR-DET-06, BR-HIS-01 | MOD-03 |
| `history:list` | `GET /history` | ✘ 401 | ✔ OWN | ✔ ALL (`mine = true` → OWN) | `current_user` + `scoped(…, mine)` | `detection_runs.user_id = user.id` | BR-HIS-01 | MOD-06 |
| `history:read` | `GET /history/{run_id}` | ✘ 401 | ✔ OWN | ✔ ALL | `current_user` + `get_run` | Lượt của người khác → 403 `FORBIDDEN` | BR-HIS-01 | MOD-06 |
| `history:image` | `GET /history/{run_id}/image?token=` | ✘ 401 | ✔ OWN | ✔ ALL | `user_from_token` (token **chỉ** ở query) + `get_run` | Như trên | BR-HIS-01 | MOD-06 |
| `history:delete` | `DELETE /history/{run_id}` | ✘ 401 | ✔ OWN | ✔ ALL | `current_user` + `get_run` | Như trên | BR-HIS-01, 02⊕ | MOD-06 |
| `history:export` | `GET /history/export.csv` | ✘ 401 | ✔ OWN | ✔ ALL (không có `mine`) | `current_user` + `scoped(…)` | `detection_runs.user_id = user.id` với `user` | BR-HIS-01, 03⊕ | MOD-06 |
| `stats:read` | `GET /stats/overview` | ✘ 401 | ✔ OWN | ✔ ALL (`mine = true` → OWN) | `current_user` + `scoped(…, mine)` | Trường `users` chỉ có giá trị với admin | BR-HIS-01 | MOD-06 |
| `experiment:read` | `GET /experiments/summary`, `GET /experiments/dataset` | ✘ 401 | ✔ | ✔ | `current_user` | — | BR-EXP-01⊕ | MOD-07 |
| `system:health` | `GET /health` | ✔ | ✔ | ✔ | (công khai) | — | — | Chung |
| `report_file:read` | `GET /reports/*` (file tĩnh) | ✔ | ✔ | ✔ | **Không có kiểm tra** (`StaticFiles`) | — | — | MOD-07 |

Pipeline nghiên cứu không có dòng trong ma trận: nó không gọi API, chỉ ghi file trong `artifacts/` mà backend đọc.

## 2. Phạm vi theo dòng — hai cơ chế trong code

| Cơ chế | Hàm | Dùng ở | Hành vi với dữ liệu ngoài phạm vi |
| --- | --- | --- | --- |
| Lọc truy vấn | `scoped(stmt, user, mine_only)` → thêm `WHERE detection_runs.user_id = :user.id` khi `user.role != "admin"` hoặc `mine_only` | `history:list`, `history:export`, `stats:read` | Không xuất hiện trong kết quả |
| Kiểm theo bản ghi | `get_run(db, run_id, user)` | `history:read`, `history:image`, `history:delete`, `detection:feedback` | Không tồn tại → 404 `NOT_FOUND`; của người khác → **403 `FORBIDDEN`** |

## 3. Thao tác nhạy cảm và audit

| Action | Audit `action` | `target` | `detail` | Test có kiểm dòng audit |
| --- | --- | --- | --- | :-: |
| `auth:register` | `auth.register` | `user:<id>` | — | Chưa |
| `auth:login` (thành công) | `auth.login` | `user:<id>` | — | Chưa |
| `user:update` | `admin.user.update` | `user:<id>` | thân yêu cầu (JSON) | Chưa |
| `model:update` | `admin.model.update` | `model:<id>` | thân yêu cầu (JSON) | Chưa |
| `detection:feedback` | `detection.feedback` | `item:<id>` | giá trị hoặc `cleared` | Chưa |
| `history:delete` | `history.delete` | `run:<id>` | — | Chưa |
| `history:export` | `history.export` | — | `runs=<số lượt>` | Chưa |

Không ghi audit: đăng nhập thất bại, yêu cầu bị từ chối quyền (401 / 403), `detection:create` và `detection:compare` (bản thân lượt nhận diện là dấu vết). Chưa có endpoint đọc `audit_logs` (Q-11).

## 4. Điểm lệch và lỗ hổng đã phát hiện

| # | Vấn đề | Bằng chứng | Mức |
| --- | --- | --- | --- |
| P-1 | `GET /reports/summary.json` và mọi file trong `artifacts/reports/` đọc được **không cần đăng nhập**, trong khi `GET /experiments/summary` yêu cầu token cho cùng nội dung | `main.py` mount `StaticFiles`; chạy thử trả 200 không token | Trung bình (docs/13 GAP-10) |
| P-2 | Phiên `WS /realtime` chỉ kiểm quyền lúc bắt tay: khoá tài khoản hoặc tắt model giữa phiên không có tác dụng với phiên đang mở | Chạy thử: sau khi khoá + tắt model, khung kế tiếp vẫn trả `result` | Trung bình |
| P-3 | `history:image` không đọc header `Authorization`, chỉ nhận `?token=`; token nằm trong URL (lịch sử trình duyệt, log truy cập) | Chạy thử: header hợp lệ, không có query → 401 | Thấp – Trung bình |
| P-4 | Truy cập lượt của người khác trả 403 (lộ sự tồn tại của `run_id`); docs/14 quy ước 404 | `get_run`; test khẳng định 403 | Thấp — cần quyết định (Q-04) |
| P-5 | `history:export` không có `mine` nên admin không xuất riêng phần của mình; khác `history:list` và `stats:read` | Chữ ký hàm `export_csv` | Thấp |
| P-6 | `stats:read` với admin + `mine = true` vẫn trả `users` (tổng số tài khoản) dù `scope = "mine"` | Chạy thử | Thấp |
| P-7 | Danh mục biển công khai trong code; docs/14 ghi khách không được xem | `catalog.py:signs` không có dependency; `test_public_endpoints_need_no_token` | Thấp — lệch tài liệu (X-04) |
| P-8 | Ma trận 401 tự động chưa phủ `history:read`, `history:delete`, `detection:feedback` | `PROTECTED` trong `tests/api/test_auth_rbac.py` | Thấp — bổ sung test |

## 5. Test của ma trận

| Nội dung | Test |
| --- | --- |
| Khách → 401 trên 12 thao tác (7 cần đăng nhập, 3 quản trị, `POST /detect`, `POST /compare`), cả khi token sai và khi không có token | `tests/api/test_auth_rbac.py::test_matrix_anonymous_gets_401` |
| `user` → 403 trên 3 thao tác quản trị | `tests/api/test_auth_rbac.py::test_matrix_user_gets_403_on_admin_endpoints` |
| `admin` được phép | `tests/api/test_auth_rbac.py::test_matrix_admin_allowed` |
| Endpoint công khai | `tests/api/test_auth_rbac.py::test_public_endpoints_need_no_token` |
| Phạm vi theo dòng: danh sách, chi tiết, xoá, phản hồi, ảnh | `tests/api/test_history_stats_models.py::test_BR_HIS_01_user_sees_only_own_runs_admin_sees_all` |
| Phạm vi của xuất CSV | `tests/api/test_history_stats_models.py::test_export_csv_respects_scope_and_has_bom` |
| Phạm vi của thống kê | `tests/api/test_history_stats_models.py::test_admin_stats_scope_all_vs_mine`, `test_RM_stats_reconcile_with_known_data` |
| Danh sách model theo vai trò | `tests/api/test_detection.py::test_BR_DET_03_disabled_model_rejected` |
| WebSocket từ chối token sai | `tests/api/test_detection.py::test_realtime_rejects_bad_token` |

Kiểm tra: mọi endpoint ghi dữ liệu trong OpenAPI (`POST /auth/register`, `POST /auth/login`, `PATCH /admin/users/{user_id}`, `PATCH /admin/models/{model_id}`, `POST /detect`, `POST /compare`, `DELETE /history/{run_id}`, `PATCH /history/{run_id}/items/{item_id}`) đều có dòng; mỗi vai trò trong ACTORS_AND_ROLES có cột.

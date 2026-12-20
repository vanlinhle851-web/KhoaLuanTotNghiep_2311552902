# MOD-01 · iam — Tài khoản và phân quyền

> Trạng thái: IN PROGRESS (backend đã có, frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: — · Cập nhật 2026-12-06

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: đăng ký, đăng nhập, cấp và kiểm JWT, hai vai trò `admin` / `user`, khoá / mở tài khoản, đổi vai trò, ghi nhật ký thao tác (`audit_logs`), seed tài khoản `admin` và `demo`.
Không thuộc trách nhiệm: phạm vi theo dòng của lịch sử (BR-HIS-01, MOD-06); bật / tắt model (MOD-08).
Chưa có: đổi mật khẩu, thu hồi token, xoá tài khoản, đọc nhật ký (Q-10, Q-11).
Actor: Khách, Người dùng, Quản trị viên.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-001 | Đăng ký và đăng nhập | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BP | BP-011 | Quản trị người dùng | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR | BR-IAM-01, 02, 03, 04 | Tên duy nhất; định dạng tên và mật khẩu; tài khoản khoá; admin không tự khoá / tự hạ quyền | [BUSINESS_RULES](../BUSINESS_RULES.md) |
| BR ⊕ | BR-IAM-05, 06, 07 | Cần token / vai trò; tự đăng ký luôn là `user`; lỗi đăng nhập không phân biệt sai tên hay sai mật khẩu | đề xuất bổ sung mã vào code và test |
| SM | SM-003 | Trạng thái tài khoản `active` ↔ `locked` | [STATE_MACHINES](../STATE_MACHINES.md) |
| RM | — | (RM-007 đếm tài khoản thuộc MOD-06) | |

## 3. Dữ liệu

| Bảng | Vai trò | Ghi chú |
| --- | --- | --- |
| `users` | Chủ sở hữu | `username` unique (phân biệt hoa thường ở DB, không phân biệt ở router); CHECK `ck_users_role`; `is_active` |
| `audit_logs` | Chủ sở hữu | Ghi qua `deps.audit(db, user, action, target, detail)`; mọi module gọi hàm này |

## 4. API

| Method | Path | Action quyền | BR | Trong docs/13 |
| --- | --- | --- | --- | --- |
| POST | `/api/v1/auth/register` | `auth:register` | BR-IAM-01, 02, 06⊕ | Có |
| POST | `/api/v1/auth/login` | `auth:login` | BR-IAM-03, 07⊕ | Có |
| GET | `/api/v1/auth/me` | `auth:me` | BR-IAM-05⊕ | Có |
| GET | `/api/v1/admin/users` | `user:list` | BR-IAM-05⊕ | Có |
| PATCH | `/api/v1/admin/users/{user_id}` | `user:update` | BR-IAM-04 | Có |

Mã lỗi: `USERNAME_TAKEN` (409), `VALIDATION_ERROR` (422), `INVALID_CREDENTIALS` (401), `ACCOUNT_LOCKED` (403), `UNAUTHENTICATED` (401), `FORBIDDEN` (403), `CANNOT_MODIFY_SELF` (400), `NOT_FOUND` (404).

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/login` | Đăng nhập | `auth:login` | Khách |
| `/register` | Đăng ký | `auth:register` | Khách |
| `/admin` (phần người dùng) | Quản trị người dùng | `user:list`, `user:update` | `admin` |
| (khung ứng dụng) | Route guard, menu theo vai trò | `auth:me` | Đã đăng nhập |

File hiện có trong `frontend/src/features/auth/`, `frontend/src/features/admin/`, `frontend/src/app/guards.tsx`; chưa kiểm chứng mức hoàn thiện.

## 6. Quyền (trích PERMISSION_MATRIX)

Khách: `auth:register`, `auth:login`. `user`: thêm `auth:me`. `admin`: thêm `user:list`, `user:update` (trừ tự khoá / tự hạ quyền). Dependency: `current_user`, `require_admin` trong `backend/app/deps.py`. Vai trò đọc từ CSDL ở mỗi request.

## 7. Sự kiện và job

| Sự kiện (dòng audit) | Ai tiêu thụ | Nội dung |
| --- | --- | --- |
| `auth.register`, `auth.login` | Chưa có | `target = user:<id>` |
| `admin.user.update` | Chưa có | `detail` = thân yêu cầu (JSON) |

Không có job nền. Seed tài khoản chạy trong `main.py:init_db` mỗi lần khởi động.

## 8. AI

Không áp dụng.

## 9. Test

| Loại | Phạm vi | Test hiện có (`tests/api/test_auth_rbac.py`) |
| --- | --- | --- |
| Integration | BR-IAM-01 | `test_BR_IAM_01_username_unique_case_insensitive` |
| Integration | BR-IAM-02 | `test_BR_IAM_02_register_validation` (5 ca) |
| Integration | BR-IAM-03, SM-003 | `test_BR_IAM_03_locked_account_cannot_login_or_use_token` |
| Integration | BR-IAM-04 | `test_BR_IAM_04_admin_cannot_lock_or_demote_self` |
| Integration | BR-IAM-05⊕ | `test_matrix_anonymous_gets_401` (12 ca), `test_matrix_user_gets_403_on_admin_endpoints` (3 ca), `test_matrix_admin_allowed`, `test_public_endpoints_need_no_token` |
| Integration | Khác | `test_login_wrong_password_401`, `test_me_returns_profile`, `test_admin_can_change_role` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_guest_is_redirected_to_login`, `::test_login_shows_server_error_for_wrong_password`, `::test_register_validates_like_server_before_sending`, `::test_regular_user_cannot_open_admin`, `::test_admin_opens_admin_page_and_sees_models_and_users`.

Cần thêm: BR-IAM-06 (đăng ký kèm `"role": "admin"` vẫn ra `user`); BR-IAM-07 (tên không tồn tại → cùng lỗi); mở khoá và hạ quyền admin khác (SM-003); kiểm dòng `audit_logs`; ma trận 401 cho `GET /history/{id}`, `DELETE /history/{id}`, `PATCH /history/{id}/items/{item_id}`.

## 10. Rủi ro và câu hỏi mở

- Q-10 (đổi mật khẩu, thu hồi token), Q-11 (đọc audit).
- GAP-05: token 720 phút; `secret_key` và mật khẩu `admin` / `demo` có giá trị mặc định.
- Phát hiện F-10, F-12, F-13 trong [BR_COVERAGE](../BR_COVERAGE.md) mục 4.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE, còn phát hiện | 03 | `backend/app/routers/auth.py`, `deps.py`, `security.py`; 28 test của `test_auth_rbac.py` nằm trong `88 passed` |
| AI | NOT APPLICABLE | — | |
| Frontend | IN PROGRESS | 05 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | Một phần | 4 / 7 BR; BR-IAM-05 … 07 chưa có mã |
| 2 | Ràng buộc DB cho BR loại CONSTRAINT | Một phần | `unique(username)` phân biệt hoa thường; migration `NOT APPLICABLE` |
| 3 | Endpoint khớp docs/13, lỗi thống nhất | ✔ | 5 thao tác có trong `docs/api/openapi.json` |
| 4 | Test 401 / 403 mỗi action | ✔ (backend) | Ma trận trong `test_auth_rbac.py`; giao diện chưa kiểm |
| 5 | Chuyển trạng thái theo SM + test | Một phần | Khoá có test; mở khoá chưa có |
| 6 | Audit log | Một phần | Có ghi; chưa có test |
| 7 | Màn hình nối API thật, đủ 4 trạng thái | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

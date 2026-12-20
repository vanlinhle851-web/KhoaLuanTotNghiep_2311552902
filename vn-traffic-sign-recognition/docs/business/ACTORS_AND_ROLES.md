# Actor và vai trò — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 · Nguồn `[ĐÃ XÁC MINH]`: `backend/app/deps.py` (`current_user`, `require_admin`, `user_from_token`), `backend/app/routers/history.py` (`scoped`, `get_run`), `backend/app/main.py` (`init_db`), `docs/01` mục 3 (UC-01 … UC-09).

## 1. Bảng actor

| Actor | Loại | Mục tiêu chính | Tần suất · thiết bị | Phạm vi dữ liệu (row-level) | Role kỹ thuật |
| --- | --- | --- | --- | --- | --- |
| Khách (chưa đăng nhập) | Người | Tra cứu danh mục biển báo; đăng ký, đăng nhập | Thỉnh thoảng · trình duyệt | Chỉ dữ liệu công khai: 52 lớp biển, `/health` | Không có token (không phải một `role` trong CSDL) |
| Người dùng | Người | Nhận diện ảnh, so sánh model, thời gian thực, xem lại lịch sử và thống kê của mình, xem kết quả nghiên cứu | Mỗi buổi demo · trình duyệt + webcam | **Chỉ lượt nhận diện của chính mình** (`detection_runs.user_id = user.id`, BR-HIS-01); model đang bật | `user` |
| Quản trị viên | Người | Như người dùng, cộng: bật/tắt model, đặt mặc định, khoá/mở và đổi vai trò tài khoản | Khi cần · trình duyệt | **Toàn hệ thống**: mọi lượt nhận diện, mọi model (kể cả đã tắt), mọi tài khoản. Có thể thu hẹp về "của mình" bằng `mine=true` | `admin` |
| Pipeline nghiên cứu | Hệ thống (tiến trình ngoại tuyến `python -m ml.*`) | Sinh số liệu thật: dữ liệu đã chia, trọng số, metric, benchmark, `summary.json`, `registry.json`, hình | Theo đợt thực nghiệm · máy có GPU | Đọc `data/raw/`; ghi `data/processed/`, `artifacts/`. **Không** đọc/ghi CSDL ứng dụng, không gọi API | Không có role; giao tiếp với web app **chỉ qua file** trong `artifacts/` |
| Nhà nghiên cứu (sinh viên) | Người | Vận hành pipeline nghiên cứu, kiểm tra số liệu, đưa vào khóa luận (UC-09) | Theo đợt · dòng lệnh | File trên máy; trong web app là một tài khoản `admin` hoặc `user` | (ngoài hệ thống phân quyền của web) |
| Engine suy luận | Hệ thống (trong tiến trình backend) | Trả phát hiện cho một ảnh | Mỗi lượt / mỗi khung hình | Không đọc CSDL; chỉ nhận ảnh + ngưỡng | `vntsr.engines` qua `model_service` |
| Khởi tạo ứng dụng | Hệ thống (`init_db` khi khởi động) | Tạo bảng, seed tài khoản, đồng bộ `model_settings` với registry | Mỗi lần khởi động | `users`, `model_settings` | — |

## 2. Vai trò kỹ thuật

| Role | Cách có được | Kiểm ở đâu | Ghi chú |
| --- | --- | --- | --- |
| (khách) | Không gửi token | Endpoint công khai không gắn dependency | 5 endpoint công khai: `POST /auth/register`, `POST /auth/login`, `GET /signs`, `GET /signs/{class_id}`, `GET /health`; cộng file tĩnh `/reports/*` (xem PERMISSION_MATRIX mục 4) |
| `user` | Tự đăng ký (`POST /auth/register` luôn gán `role="user"`); tài khoản seed `demo` | `current_user` → 401 `UNAUTHENTICATED` nếu thiếu / sai token hoặc tài khoản bị khoá | Vai trò mặc định |
| `admin` | Tài khoản seed từ `VNTSR_ADMIN_USERNAME` / `VNTSR_ADMIN_PASSWORD`; hoặc được admin khác nâng quyền | `require_admin` → 403 `FORBIDDEN` | Vai trò đọc từ CSDL ở **mỗi request** (không tin `role` trong JWT) nên đổi quyền có hiệu lực ngay |

- Không có role `SYSTEM` trong CSDL: pipeline không gọi API. `[ĐÃ XÁC MINH]`
- Không có bảng `roles` / `permissions`: phân quyền là 2 vai trò cố định (CHECK `ck_users_role`). Đủ cho phạm vi khóa luận `[ĐỀ XUẤT]`.

## 3. Use case ↔ actor

| UC (docs/01) | Actor | Quy trình |
| --- | --- | --- |
| UC-01 Đăng ký, đăng nhập | Khách | BP-001 |
| UC-02 Tra cứu biển báo | Khách, Người dùng, Quản trị viên | BP-006 |
| UC-03 Nhận diện ảnh | Người dùng, Quản trị viên | BP-002, BP-003 |
| UC-04 So sánh nhiều model | Người dùng, Quản trị viên | BP-004 |
| UC-05 Webcam / video | Người dùng, Quản trị viên | BP-005 |
| UC-06 Lịch sử và thống kê | Người dùng, Quản trị viên | BP-007, BP-008 |
| UC-07 Xem kết quả thực nghiệm | Người dùng, Quản trị viên | BP-009 |
| UC-08 Quản trị model, người dùng | Quản trị viên | BP-010, BP-011 |
| UC-09 Chạy pipeline | Nhà nghiên cứu + Pipeline nghiên cứu | BP-012 |

Kiểm tra: mọi UC có actor; mọi actor người có ít nhất một UC. UC-02 trong docs/01 ghi actor "User", code cho cả khách (xem OPEN_QUESTIONS X-04).

## 4. Điều actor **không** làm được (theo code)

| Actor | Giới hạn | Nơi thực thi |
| --- | --- | --- |
| Khách | Không nhận diện, không xem model, lịch sử, thống kê, kết quả nghiên cứu qua API | `current_user` (401) |
| Người dùng | Không xem / xoá / phản hồi / lấy ảnh lượt của người khác | `get_run` (403 `FORBIDDEN`), `scoped` |
| Người dùng | Không thấy và không dùng được model đã tắt | `model_service.list`, `model_service.resolve` (400 `MODEL_DISABLED`) |
| Người dùng | Không vào `/admin/*` | `require_admin` (403) |
| Quản trị viên | Không tự khoá, không tự hạ quyền | BR-IAM-04 (400 `CANNOT_MODIFY_SELF`) |
| Quản trị viên | Không tắt model mặc định, không để hệ thống thiếu model mặc định | BR-MDL-01, BR-MDL-02 |
| Mọi người | Không xoá tài khoản, không đổi mật khẩu, không đọc nhật ký thao tác qua API | Chưa có endpoint (OPEN_QUESTIONS Q-10, Q-11) |

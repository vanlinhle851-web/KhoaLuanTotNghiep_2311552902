# D09 — Xác thực và phân quyền (Authentication & Authorization)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D09 |
| Mục tiêu | Mô tả cách cấp, kiểm tra, hết hạn phiên và cách kiểm quyền theo vai trò + theo dòng dữ liệu. |
| Phạm vi | Mọi endpoint `/api/v1/*` (trừ `/health`, `/auth/login`, `/auth/register`, `/signs*`), WebSocket `/realtime`, ảnh lịch sử. |
| Tác nhân / thành phần | SPA (`lib/auth/AuthContext.tsx`, `lib/api/client.ts`, `app/guards.tsx`), backend (`security.py`, `deps.py`, `routers/history.py::scoped/get_run`). |
| Giải thích luồng | Đăng nhập trả JWT HS256 chứa `sub` (id người dùng), `role`, `exp`. Mỗi yêu cầu: `deps.current_user` giải mã token rồi **đọc lại người dùng từ CSDL** — vai trò và trạng thái khoá lấy từ CSDL chứ không tin `role` trong token, nên khoá tài khoản hoặc đổi vai trò có hiệu lực ngay ở yêu cầu kế tiếp. `require_admin` chặn endpoint quản trị (403). Dữ liệu lịch sử được lọc theo chủ sở hữu ở server (`scoped`, `get_run`, BR-HIS-01). Không có đăng xuất phía server (JWT không trạng thái): đăng xuất = SPA xoá token; token cũ hết hạn sau 720 phút. |
| Giả định kỹ thuật | Mật khẩu băm bcrypt (cắt 72 byte theo giới hạn của bcrypt). `VNTSR_SECRET_KEY` bắt buộc đổi khi chạy thật. Route guard ở SPA chỉ để tiện dùng; server là nơi quyết định. |
| Tài liệu liên quan | `docs/business/PERMISSION_MATRIX.md`, `docs/14_security_privacy_and_responsible_ai.md`, `tests/api/test_auth_rbac.py` |
| Trạng thái | **Existing**. Thu hồi token phía server (danh sách đen, refresh token) là **Proposed** — chưa cần ở quy mô hiện tại. |

```mermaid
flowchart TD
    subgraph LOGIN["Cấp phiên"]
        L1["POST /auth/login"] --> L2{"username (không phân biệt hoa thường)<br/>+ bcrypt.checkpw?"}
        L2 -- sai --> L401["401 INVALID_CREDENTIALS"]
        L2 -- đúng --> L3{"is_active?"}
        L3 -- không --> L403["403 ACCOUNT_LOCKED"]
        L3 -- có --> L4["JWT HS256 {sub, role, exp = +720 phút}<br/>+ audit auth.login"]
        L4 --> L5["SPA lưu token (localStorage)"]
    end

    subgraph REQ["Mỗi yêu cầu"]
        R1["Header Authorization: Bearer …<br/>(WebSocket, ảnh lịch sử: ?token=…)"] --> R2{"Chữ ký hợp lệ<br/>và chưa hết hạn?"}
        R2 -- không --> R401["401 UNAUTHENTICATED<br/>SPA tự đăng xuất, về /login"]
        R2 -- có --> R3{"User còn tồn tại<br/>và is_active? (đọc CSDL)"}
        R3 -- không --> R401
        R3 -- có --> R4{"Endpoint /admin/*?"}
        R4 -- có --> R5{"role = admin<br/>(theo CSDL)?"}
        R5 -- không --> R403["403 FORBIDDEN"]
        R5 -- có --> OK["Xử lý"]
        R4 -- không --> R6{"Truy cập một lượt<br/>nhận diện cụ thể?"}
        R6 -- có --> R7{"Chủ sở hữu hoặc admin?<br/>(BR-HIS-01)"}
        R7 -- không --> R403
        R7 -- có --> OK
        R6 -- "không (danh sách)" --> R8["scoped(): user thường chỉ thấy<br/>dữ liệu của mình, admin thấy tất cả"] --> OK
    end

    L5 --> R1
```

## Ma trận quyền tóm tắt

| Chức năng | Khách | `user` | `admin` |
|---|---|---|---|
| Đăng ký, đăng nhập, xem danh mục biển báo | ✔ | ✔ | ✔ |
| Nhận diện ảnh, so sánh, thời gian thực | — | ✔ | ✔ |
| Xem/xoá/phản hồi lịch sử | — | của mình | tất cả |
| Thống kê tổng quan | — | của mình | toàn hệ thống (`mine=true` để xem của mình) |
| Xem bảng kết quả thực nghiệm | — | ✔ | ✔ |
| Quản lý người dùng (khoá/mở, đổi vai trò) | — | — | ✔ (không tự khoá/tự hạ quyền, BR-IAM-04) |
| Bật/tắt model, chọn mặc định | — | — | ✔ |

Ma trận đầy đủ theo từng endpoint và điều kiện: `docs/business/PERMISSION_MATRIX.md`. Kiểm thử tự động: `tests/api/test_auth_rbac.py`.

**Truy vết:** `backend/app/security.py`, `backend/app/deps.py`, `backend/app/routers/auth.py`, `backend/app/routers/history.py`, `frontend/src/lib/api/client.ts` (tự đăng xuất khi 401), `frontend/src/app/guards.tsx`.

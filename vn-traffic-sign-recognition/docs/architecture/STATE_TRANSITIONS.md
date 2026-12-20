# D10 — Sơ đồ chuyển trạng thái (State Transitions)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D10a Trạng thái duyệt của lượt nhận diện · D10b Phản hồi của một biển · D10c Tài khoản · D10d Model trong ứng dụng · D10e Lượt huấn luyện |
| Mục tiêu | Chỉ ra trạng thái ban đầu, chuyển đổi được phép, điều kiện, trạng thái cuối và chuyển đổi bị cấm cho các thực thể **thật sự có vòng đời**. |
| Phạm vi | `detection_runs.review_status`, `detection_items.feedback`, `users.is_active`, `model_settings`, `run_meta.json.status`. `audit_logs` chỉ ghi thêm (append-only) nên không có máy trạng thái. |
| Tác nhân / thành phần | Người dùng, admin, service backend, pipeline ML. |
| Giải thích luồng | Xem từng sơ đồ. |
| Giả định kỹ thuật | Không có bảng trạng thái riêng; trạng thái là một cột có ràng buộc CHECK. |
| Tài liệu liên quan | `docs/business/STATE_MACHINES.md`, `docs/business/BUSINESS_RULES.md` |
| Trạng thái | **Existing**. |

## D10a — `detection_runs.review_status`

```mermaid
stateDiagram-v2
    [*] --> auto: Tạo lượt, mọi biển có điểm ≥ 0.60 (hoặc không có biển nào)
    [*] --> needs_review: Tạo lượt, có ít nhất một biển điểm < 0.60 (BR-DET-05)
    needs_review --> reviewed: Mọi biển chưa tin cậy đã có phản hồi (BR-DET-06)
    reviewed --> needs_review: Xoá phản hồi của một biển chưa tin cậy
    auto --> auto: Phản hồi bất kỳ (không đổi trạng thái)
    auto --> [*]: Xoá lượt
    needs_review --> [*]: Xoá lượt
    reviewed --> [*]: Xoá lượt
```

**Bị cấm:** `auto → needs_review/reviewed` (lượt tin cậy không bao giờ cần duyệt), đặt `review_status` trực tiếp qua API (không có endpoint nào nhận trường này — chỉ suy ra từ phản hồi).

## D10b — `detection_items.feedback`

```mermaid
stateDiagram-v2
    [*] --> chua_phan_hoi: Biển được phát hiện (feedback = null)
    chua_phan_hoi --> correct: Người dùng xác nhận Đúng
    chua_phan_hoi --> wrong: Người dùng đánh dấu Sai
    correct --> wrong: Đổi ý
    wrong --> correct: Đổi ý
    correct --> chua_phan_hoi: Xoá phản hồi (null)
    wrong --> chua_phan_hoi: Xoá phản hồi (null)
```

Ràng buộc CHECK `ck_items_feedback` chặn mọi giá trị khác `null`, `correct`, `wrong`. Mỗi lần đổi đều ghi `audit_logs` (`detection.feedback`).

## D10c — Tài khoản (`users.is_active`)

```mermaid
stateDiagram-v2
    [*] --> hoat_dong: Đăng ký (role = user) hoặc seed khi khởi động
    hoat_dong --> bi_khoa: Admin khoá (PATCH /admin/users/{id} is_active=false)
    bi_khoa --> hoat_dong: Admin mở khoá
    note right of bi_khoa
        Đăng nhập → 403 ACCOUNT_LOCKED
        Token cũ → 401 ở yêu cầu kế tiếp
    end note
```

**Bị cấm:** admin tự khoá hoặc tự hạ quyền chính mình (BR-IAM-04, 400). Không có trạng thái “đã xoá” — ứng dụng không có API xoá người dùng.

## D10d — Model trong ứng dụng (`model_settings`)

```mermaid
stateDiagram-v2
    [*] --> bat: Xuất hiện trong registry.json (sync_settings khi khởi động hoặc khi registry đổi — ADR-024)
    bat --> tat: Admin tắt (chỉ khi không phải mặc định, BR-MDL-02)
    tat --> bat: Admin bật
    bat --> mac_dinh: Admin đặt mặc định (model khác mất cờ mặc định)
    mac_dinh --> bat: Admin đặt model khác làm mặc định
    note right of mac_dinh
        Luôn có đúng một model mặc định (BR-MDL-01).
        Không thể tắt hoặc bỏ cờ trực tiếp.
    end note
```

**Bị cấm:** `tat → mac_dinh` (BR-MDL-03), `mac_dinh → tat`. Model biến khỏi `registry.json` không còn được liệt kê và không dùng được (BR-DET-03), dù dòng `model_settings` vẫn còn.

## D10e — Lượt huấn luyện (`artifacts/experiments/<id>/run_meta.json`)

```mermaid
stateDiagram-v2
    [*] --> running: ml.train bắt đầu (ghi config, data_hash, môi trường)
    running --> done: Huấn luyện xong, chép best.* sang artifacts/models/<id>/
    running --> failed: Ngoại lệ (ghi error, thời gian)
    failed --> running: Chạy lại thủ công (hàng đợi không tự chạy lại trong cùng phiên)
    done --> [*]
```

`run_queue` bỏ qua thực nghiệm đã `done`; `make_report` chỉ đưa vào báo cáo các lượt `done`.

**Truy vết:** `backend/app/services/detection_service.py::run_detection`, `backend/app/routers/history.py::feedback`, `backend/app/routers/auth.py::patch_user`, `backend/app/routers/catalog.py::patch_model`, `backend/app/services/model_service.py::sync_settings`, `ml/train.py::main`, `ml/run_queue.py`.

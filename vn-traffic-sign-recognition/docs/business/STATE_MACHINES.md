# Máy trạng thái (SM) — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 · Nguồn `[ĐÃ XÁC MINH]`: `backend/app/models.py` (CHECK constraint), `services/detection_service.py:build_run`, `routers/history.py:feedback`, `routers/catalog.py:patch_model`, `services/model_service.py:sync_settings`, `routers/auth.py:patch_user`, `deps.py:user_from_token`.
> Mặc định: cặp (trạng thái, sự kiện) không có trong bảng là không xảy ra được qua API.

| SM | Thực thể | Cột | Trạng thái | Module |
| --- | --- | --- | --- | --- |
| SM-001 | Lượt nhận diện `DetectionRun` | `detection_runs.review_status` | `auto` · `needs_review` · `reviewed` | MOD-03 |
| SM-002 | Cấu hình vận hành model `ModelSetting` | `model_settings.enabled` × `is_default` | `ENABLED` · `DEFAULT` · `DISABLED` | MOD-08 |
| SM-003 | Tài khoản `User` | `users.is_active` | `active` · `locked` | MOD-01 |

---

## SM-001 · Trạng thái duyệt của lượt nhận diện (`DetectionRun.review_status`)

**Trạng thái**

- `auto` — không có biển nào dưới ngưỡng tự chấp nhận (kể cả lượt không có biển); không cần người kiểm tra.
- `needs_review` — còn ít nhất một biển `trusted = false` chưa có phản hồi.
- `reviewed` — mọi biển `trusted = false` đã có phản hồi `correct` hoặc `wrong`.

Không có trạng thái kết thúc: `reviewed` có thể quay lại `needs_review`. Lượt rời vòng đời bằng cách **bị xoá cứng** (`DELETE /history/{run_id}`), không phải bằng một trạng thái. Ràng buộc DB: `ck_runs_review`.

**Khởi tạo** (factory `build_run`, không phải chuyển trạng thái) — BR-DET-05: có biển `score < auto_accept_score` (0,60) → `needs_review`; ngược lại → `auto`.

**Sự kiện:** `SET_FEEDBACK` (thân `correct` / `wrong`) · `CLEAR_FEEDBACK` (thân `null` hoặc `{}`) — cùng một endpoint `PATCH /history/{run_id}/items/{item_id}`.

**Bảng chuyển** (P = số biển `trusted = false` còn thiếu phản hồi sau khi ghi)

| Từ | Sự kiện | Đến | Guard | Actor / quyền | Side effect | Audit |
| --- | --- | --- | --- | --- | --- | --- |
| `auto` | `SET_FEEDBACK`, `CLEAR_FEEDBACK` | `auto` | BR-DET-06 (lượt `auto` không đổi trạng thái), BR-HIS-01 | Chủ sở hữu, admin · `detection:feedback` | Lưu `feedback` của biển | Có (`detection.feedback`) |
| `needs_review` | `SET_FEEDBACK` | `needs_review` | P ≥ 1 | như trên | Lưu `feedback` | Có |
| `needs_review` | `SET_FEEDBACK` | `reviewed` | P = 0 | như trên | Lưu `feedback` | Có |
| `needs_review` | `CLEAR_FEEDBACK` | `needs_review` | (P ≥ 1 luôn đúng) | như trên | Xoá `feedback` | Có |
| `reviewed` | `SET_FEEDBACK` | `reviewed` | P = 0 | như trên | Đổi `feedback` | Có |
| `reviewed` | `CLEAR_FEEDBACK` | `needs_review` | Biển bị xoá phản hồi có `trusted = false` (P ≥ 1) | như trên | Xoá `feedback` | Có |
| `reviewed` | `CLEAR_FEEDBACK` | `reviewed` | Biển bị xoá phản hồi có `trusted = true` (P = 0) | như trên | Xoá `feedback` | Có |

Một cặp (trạng thái, sự kiện) rẽ hai đích theo guard P — code tính lại trạng thái từ dữ liệu sau mỗi lần ghi, không dùng bảng chuyển tường minh.

```mermaid
stateDiagram-v2
    [*] --> auto : tạo lượt, mọi biển đạt ngưỡng 0.60
    [*] --> needs_review : tạo lượt, có biển dưới ngưỡng 0.60
    auto --> auto : phản hồi bất kỳ
    needs_review --> needs_review : còn biển chưa tin cậy thiếu phản hồi
    needs_review --> reviewed : biển chưa tin cậy cuối cùng có phản hồi
    reviewed --> reviewed : đổi phản hồi
    reviewed --> needs_review : xoá phản hồi của biển chưa tin cậy
    auto --> [*] : xoá lượt
    needs_review --> [*] : xoá lượt
    reviewed --> [*] : xoá lượt
```

**Khớp code**

| Điểm | Code | Test |
| --- | --- | --- |
| Khởi tạo | `detection_service.py:build_run` (dòng gán `review_status=`) | `test_BR_DET_05_trusted_flag_and_review_status` |
| Tính lại khi phản hồi | `history.py:feedback` (`if run.review_status != "auto": …`) | `test_BR_DET_06_feedback_moves_run_to_reviewed` (`needs_review → reviewed → needs_review`) |
| `auto` giữ nguyên | cùng hàm | Chưa có test (đã chạy thử: lượt `auto` nhận phản hồi `wrong` vẫn `auto`) |

**Nhận xét** `[ĐỀ XUẤT]`: cột trạng thái đang được gán ở hai file (service khi tạo, router khi phản hồi), không có khoá lạc quan và không có bảng lịch sử chuyển trạng thái (chỉ có `audit_logs`). Ở quy mô demo một người dùng là chấp nhận được; nếu chỉnh, gom thành một hàm `recompute_review_status(run)` trong `detection_service`.

---

## SM-002 · Trạng thái vận hành của model (`ModelSetting.enabled` × `is_default`)

Hai cờ boolean tạo thành **ba** trạng thái hợp lệ; tổ hợp thứ tư bị quy tắc chặn.

| Trạng thái | `enabled` | `is_default` | Ý nghĩa |
| --- | :-: | :-: | --- |
| `ENABLED` | true | false | Người dùng chọn được |
| `DEFAULT` | true | true | Được dùng khi không chỉ định `model_id`; toàn hệ thống có đúng một (BR-MDL-01) |
| `DISABLED` | false | false | Ẩn với người dùng, bị từ chối khi suy luận (BR-DET-03) |
| (không hợp lệ) | false | true | Bị chặn bởi BR-MDL-02 và BR-MDL-03 |

Ngoài ba trạng thái trên còn hai tình huống do registry (file) quyết định, không phải do admin:

- **Chưa có dòng cấu hình** — model có trong registry nhưng chưa có dòng `model_settings`: được coi như `ENABLED`. Dòng được tạo khi khởi động (`sync_settings`) hoặc khi admin `PATCH` lần đầu.
- **Ngoài registry** — file trọng số không còn: model biến mất khỏi mọi danh sách; lần khởi động kế tiếp bỏ cờ mặc định của nó.

**Khởi tạo** (`sync_settings` khi khởi động): model mới → `ENABLED`. Nếu số model `DEFAULT` trong các model đang bật khác 1 → bỏ hết cờ và chọn model `recommended` của registry, không có thì model đầu tiên.

**Sự kiện** — các tổ hợp trường của `PATCH /admin/models/{model_id}`: `ENABLE` (`enabled = true`) · `DISABLE` (`enabled = false`) · `SET_DEFAULT` (`is_default = true`) · `UNSET_DEFAULT` (`is_default = false`) · `ENABLE_AND_SET_DEFAULT` (cả hai `true`).

**Bảng chuyển** (rút gọn từ bảng quyết định 27 dòng trong BUSINESS_RULES.md)

| Từ | Sự kiện | Đến | Guard / lỗi | Actor | Side effect | Audit |
| --- | --- | --- | --- | --- | --- | --- |
| `ENABLED` | `DISABLE` | `DISABLED` | — | admin · `model:update` | Model biến mất khỏi danh sách của `user` | Có (`admin.model.update`) |
| `ENABLED` | `SET_DEFAULT` | `DEFAULT` | — | admin | Model `DEFAULT` cũ → `ENABLED` trong cùng transaction | Có |
| `ENABLED` | `ENABLE`, `UNSET_DEFAULT` | `ENABLED` | Không đổi | admin | — | Có |
| `DEFAULT` | `DISABLE` | (chặn) | BR-MDL-02 → 400 `CANNOT_DISABLE_DEFAULT` | admin | — | Không |
| `DEFAULT` | `UNSET_DEFAULT` | (chặn) | BR-MDL-01 → 400 `DEFAULT_REQUIRED` | admin | — | Không |
| `DEFAULT` | `ENABLE`, `SET_DEFAULT` | `DEFAULT` | Không đổi | admin | — | Có |
| `DEFAULT` | (model khác nhận `SET_DEFAULT`) | `ENABLED` | — | admin (gián tiếp) | — | Chỉ ghi cho model được đặt |
| `DISABLED` | `ENABLE` | `ENABLED` | — | admin | Model hiện lại với `user` | Có |
| `DISABLED` | `SET_DEFAULT` | (chặn) | BR-MDL-03 → 400 `MODEL_DISABLED` | admin | — | Không |
| `DISABLED` | `ENABLE_AND_SET_DEFAULT` | `DEFAULT` | — | admin | Model `DEFAULT` cũ → `ENABLED` | Có |
| `DISABLED` | `DISABLE`, `UNSET_DEFAULT` | `DISABLED` | Không đổi | admin | — | Có |
| bất kỳ | `DISABLE` kèm `is_default = true` | (chặn) | BR-MDL-02 → 400 `CANNOT_DISABLE_DEFAULT` | admin | — | Không |

```mermaid
stateDiagram-v2
    [*] --> ENABLED : model mới trong registry
    ENABLED --> DISABLED : tắt
    DISABLED --> ENABLED : bật
    ENABLED --> DEFAULT : đặt mặc định
    DISABLED --> DEFAULT : bật và đặt mặc định cùng lúc
    DEFAULT --> ENABLED : model khác được đặt mặc định
    ENABLED --> [*] : file trọng số không còn
    DISABLED --> [*] : file trọng số không còn
```

Chuyển bị chặn (không vẽ): `DEFAULT → DISABLED` (BR-MDL-02), `DEFAULT → ENABLED` bằng cách tự bỏ cờ (BR-MDL-01), `DISABLED → DEFAULT` khi không bật cùng lúc (BR-MDL-03).

**Khớp code:** `catalog.py:patch_model` (thứ tự kiểm BR-MDL-02 → 01 → áp `enabled` → 03), `model_service.py:sync_settings`. Test: `test_BR_MDL_01_exactly_one_default`, `test_BR_MDL_02_cannot_disable_default`, `test_BR_MDL_03_disabled_model_cannot_become_default`, `test_switch_default_model_changes_detection_default`, `test_BR_DET_03_disabled_model_rejected`.

**Nhận xét:** dùng hai cờ boolean thay cho một cột trạng thái. Chấp nhận được vì ba tổ hợp hợp lệ được quy tắc bảo vệ, nhưng DB không có ràng buộc `NOT (is_default AND NOT enabled)` và không có chỉ mục "một dòng mặc định" (xem BUSINESS_RULES mục 4).

---

## SM-003 · Trạng thái tài khoản (`User.is_active`)

**Trạng thái:** `active` (`is_active = true`) · `locked` (`is_active = false`). Không có trạng thái kết thúc; hệ thống không có chức năng xoá tài khoản.

**Khởi tạo:** đăng ký (`POST /auth/register`) hoặc seed khi khởi động → `active`.

**Sự kiện:** `LOCK` (`is_active = false`) · `UNLOCK` (`is_active = true`) qua `PATCH /admin/users/{user_id}`.

| Từ | Sự kiện | Đến | Guard | Actor / quyền | Side effect | Audit |
| --- | --- | --- | --- | --- | --- | --- |
| `active` | `LOCK` | `locked` | BR-IAM-04: đích không phải chính admin đang gọi → nếu vi phạm 400 `CANNOT_MODIFY_SELF` | admin · `user:update` | Đăng nhập trả 403 `ACCOUNT_LOCKED`; token đã cấp bị từ chối 401 `UNAUTHENTICATED` ở request kế tiếp (BR-IAM-03) | Có (`admin.user.update`) |
| `locked` | `UNLOCK` | `active` | — | admin · `user:update` | Đăng nhập lại được; token cũ còn hạn dùng lại được | Có |
| `active` | `UNLOCK` | `active` | Không đổi | admin | — | Có |
| `locked` | `LOCK` | `locked` | Không đổi | admin | — | Có |

```mermaid
stateDiagram-v2
    [*] --> active : đăng ký hoặc seed
    active --> locked : admin khoá
    locked --> active : admin mở khoá
```

**Thuộc tính vai trò** (`users.role`, CHECK `ck_users_role`) không phải vòng đời nhưng đổi cùng endpoint:

| Từ | Thao tác | Đến | Guard | Hiệu lực |
| --- | --- | --- | --- | --- |
| `user` | admin gửi `role = admin` | `admin` | — | Ngay ở request kế tiếp (vai trò đọc từ CSDL, không từ JWT) |
| `admin` | admin **khác** gửi `role = user` | `user` | BR-IAM-04 chặn tự hạ quyền | Ngay ở request kế tiếp |

**Khớp code:** `auth.py:patch_user`, `auth.py:login`, `deps.py:user_from_token`. Test: `test_BR_IAM_03_locked_account_cannot_login_or_use_token` (`active → locked`), `test_BR_IAM_04_admin_cannot_lock_or_demote_self`, `test_admin_can_change_role` (`user → admin`). Chưa có test cho `locked → active` và `admin → user`.

**Giới hạn đã biết:** dữ liệu của tài khoản `locked` (lượt nhận diện, ảnh) được giữ nguyên và admin vẫn xem được. Phiên WebSocket mở trước khi khoá tiếp tục hoạt động cho tới khi ngắt kết nối (đã chạy thử).

---

## Kiểm tra

- Không có trạng thái mồ côi: mọi trạng thái của ba SM đều vào được và ra được (SM-001, SM-003 không có trạng thái kết thúc — có chủ đích).
- Cột trạng thái có CHECK constraint: `ck_runs_review` (SM-001); SM-002 và SM-003 dùng kiểu Boolean.
- Ngoài phạm vi ba SM: `run_meta.json.status` (`running` → `done` / `failed`) của run huấn luyện là trạng thái file do `ml/train.py` ghi, mô tả ở BP-012.

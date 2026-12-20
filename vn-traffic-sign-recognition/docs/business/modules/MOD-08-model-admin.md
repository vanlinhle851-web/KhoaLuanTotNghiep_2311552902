# MOD-08 · model-admin — Quản trị model

> Trạng thái: IN PROGRESS (backend đã có và còn phát hiện F-01, frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: MOD-01, PIPE · Cập nhật 2026-12-06

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: đọc registry model do pipeline sinh, giữ cấu hình vận hành từng model (bật / tắt, mặc định), liệt kê model theo vai trò, phân giải model cho các module nhận diện (`model_service.resolve`), nạp engine theo LRU và tuần tự hoá suy luận.
Không thuộc trách nhiệm: huấn luyện, đánh giá, chọn model khuyến nghị (PIPE); kiểm tra ảnh và ngưỡng (MOD-03).
Actor: Quản trị viên (ghi), Người dùng (đọc model đang bật), Khởi tạo ứng dụng (`sync_settings`).

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-010 | Quản trị model | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR | BR-MDL-01, 02, 03 | Đúng một model mặc định; không tắt model mặc định; model tắt không làm mặc định | [BUSINESS_RULES](../BUSINESS_RULES.md) — có bảng quyết định 27 dòng |
| BR ⊕ | BR-MDL-04, 05 | Danh sách theo vai trò, không lộ `path`; chỉ phục vụ model có file trọng số, nạp tối đa 3, một suy luận một lúc | đề xuất bổ sung mã vào code và test |
| SM | SM-002 | `ENABLED` · `DEFAULT` · `DISABLED` | [STATE_MACHINES](../STATE_MACHINES.md) |
| RM | — | (số đo của model hiển thị ở đây là bản sao RM-021 … RM-023 trong registry) | |

## 3. Dữ liệu

| Dữ liệu | Vai trò | Ghi chú |
| --- | --- | --- |
| Bảng `model_settings` | Chủ sở hữu | `model_id` (khoá), `enabled`, `is_default`, `updated_by`. Không có ràng buộc DB cho "đúng một mặc định" |
| `artifacts/models/registry.json` | Chỉ đọc (PIPE) | Đọc lại khi `mtime` đổi (`model_service.registry`); model thiếu file trọng số bị loại |
| Trọng số trong `artifacts/models/<model_id>/` | Chỉ đọc (PIPE) | |

## 4. API

| Method | Path | Action quyền | BR | Trong docs/13 |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/models` | `model:read` | BR-MDL-04⊕ | Có (schema phản hồi rỗng — X-09) |
| PATCH | `/api/v1/admin/models/{model_id}` | `model:update` | BR-MDL-01, 02, 03 | Có |

Mã lỗi: `NOT_FOUND` (404), `CANNOT_DISABLE_DEFAULT` (400), `DEFAULT_REQUIRED` (400), `MODEL_DISABLED` (400), `MODEL_UNAVAILABLE` (503), `MODEL_LOAD_FAILED` (503), `INFERENCE_FAILED` (500).

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/admin` (phần model) | Bật / tắt, đặt mặc định | `model:read`, `model:update` | `admin` |
| (ô chọn model ở `/detect`, `/compare`, `/realtime`) | Chọn model đang bật | `model:read` | Đã đăng nhập |

File hiện có: `frontend/src/features/admin/AdminPage.tsx`; chưa kiểm chứng mức hoàn thiện.

## 6. Quyền (trích PERMISSION_MATRIX)

`model:read`: `user` chỉ thấy model đang bật, `admin` thấy tất cả; trường `path` bị loại với mọi vai trò. `model:update`: chỉ `admin` (`require_admin`).

## 7. Sự kiện và job

| Sự kiện | Ai tiêu thụ | Nội dung |
| --- | --- | --- |
| Dòng audit `admin.model.update` | Chưa có | `target = model:<id>`, `detail` = thân yêu cầu |
| Khởi động ứng dụng → `model_service.sync_settings` | MOD-08 | Tạo dòng cấu hình cho model mới, sửa lại "đúng một mặc định" (ưu tiên model `recommended`) |

## 8. AI

Module này là lớp phục vụ model: `model_service.engine` nạp engine (`vntsr.engines`) theo LRU tối đa `VNTSR_MAX_LOADED_MODELS` (mặc định 4 sau F-17); `model_service.predict` khoá tuần tự một suy luận tại một thời điểm và đo độ trễ. Ngưỡng vận hành mặc định của từng model (`operating_conf`) lấy từ registry. Chi tiết rà ở prompt 04.

## 9. Test

| Loại | Phạm vi | Test hiện có (`tests/api/test_history_stats_models.py`) |
| --- | --- | --- |
| Integration | BR-MDL-01 | `test_BR_MDL_01_exactly_one_default` |
| Integration | BR-MDL-02 | `test_BR_MDL_02_cannot_disable_default` |
| Integration | BR-MDL-03 | `test_BR_MDL_03_disabled_model_cannot_become_default` |
| Integration | BP-010 | `test_switch_default_model_changes_detection_default` |
| Integration | BR-MDL-04⊕ | `test_models_response_hides_filesystem_path`; `tests/api/test_detection.py::test_BR_DET_03_disabled_model_rejected` (phần danh sách) |
| Integration | Quyền | `tests/api/test_auth_rbac.py::test_matrix_user_gets_403_on_admin_endpoints`, `::test_matrix_anonymous_gets_401` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_admin_opens_admin_page_and_sees_models_and_users`.

Cần thêm: tham số hoá 27 dòng của bảng quyết định (hiện chỉ khẳng định các dòng 2, 7, 12, 16, 20); `PATCH is_default` trên model có trong registry nhưng **chưa có dòng** `model_settings` (F-01); `sync_settings` khi model mặc định biến mất khỏi registry; BR-MDL-05 (gỡ theo LRU, `MODEL_LOAD_FAILED`, `MODEL_UNAVAILABLE`); dòng audit.

## 10. Rủi ro và câu hỏi mở

- **F-01 (Cao):** model mới trong registry lúc server đang chạy không đặt mặc định được bằng `{"is_default": true}` (trả 400 `MODEL_DISABLED`); Q-12.
- Q-08: model `external` làm mặc định. GAP-07: nạp tối đa 3 model nhưng so sánh cho phép 4.
- F-10: BR-MDL-01 không có ràng buộc DB.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE, còn phát hiện | 03 | `backend/app/routers/catalog.py:models`, `patch_model`; `backend/app/services/model_service.py`; 5 test ở mục 9 nằm trong `88 passed` |
| AI | NOT STARTED (rà theo prompt 04) | 04 | Chưa đo VRAM khi phục vụ |
| Frontend | IN PROGRESS | 05 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | Một phần | 3 / 5 BR; BR-MDL-04, 05 chưa có mã |
| 2 | Ràng buộc DB cho BR loại CONSTRAINT | ☐ | BR-MDL-01 chỉ kiểm ở router |
| 3 | Endpoint khớp docs/13 | Một phần | Có; schema phản hồi `GET /models` rỗng |
| 4 | Test 401 / 403 | ✔ (backend) | Ma trận trong `test_auth_rbac.py` |
| 5 | Chuyển trạng thái theo SM + test | Một phần | 5 / 27 dòng bảng quyết định có test; F-01 |
| 6 | Audit log | Một phần | Có ghi; chưa có test |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

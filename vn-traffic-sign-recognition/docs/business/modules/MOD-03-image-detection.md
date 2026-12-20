# MOD-03 · image-detection — Nhận diện ảnh

> Trạng thái: IN PROGRESS (backend đã có, frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: MOD-01, MOD-02, MOD-08 · Cập nhật 2026-12-06 (code lúc 01:23)

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: nhận ảnh tải lên, kiểm tra ảnh và ngưỡng, gọi một model, lưu lượt nhận diện cùng từng biển, gắn cờ tin cậy theo ngưỡng tự chấp nhận, nhận phản hồi đúng / sai của người dùng (human-in-the-loop) và chuyển trạng thái duyệt.
Không thuộc trách nhiệm: chọn / bật / tắt model (MOD-08); chạy nhiều model (MOD-04); khung hình webcam (MOD-05, nhưng "lưu khung hình" dùng `POST /detect` với `kind = snapshot` của module này); liệt kê, xoá, thống kê (MOD-06).
Actor: Người dùng, Quản trị viên, Engine suy luận.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-002 | Nhận diện biển báo trên ảnh | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BP | BP-003 | Phản hồi đúng / sai kết quả nhận diện | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR | BR-DET-01, 02, 03, 05, 06 | Ảnh hợp lệ; ngưỡng trong khoảng; model trong registry và đang bật; cờ tin cậy + trạng thái khởi tạo; phản hồi đủ → `reviewed` | [BUSINESS_RULES](../BUSINESS_RULES.md) — có bảng quyết định cho BR-DET-05, 06 |
| BR ⊕ | BR-DET-04, 07 | Mỗi lượt thành công lưu đúng một bản ghi kèm `model_version`, ngưỡng, độ trễ; `kind` chỉ nhận `image` / `snapshot` | đề xuất bổ sung mã vào code và test |
| SM | SM-001 | `auto` · `needs_review` · `reviewed` | [STATE_MACHINES](../STATE_MACHINES.md) |
| RM | — | (RM-004, 005, 006 tính từ dữ liệu của module này, thuộc MOD-06) | |

Mã BR-DET-04 **không tồn tại trong code** (dãy trong code là 01, 02, 03, 05, 06); mã 04 và 07 là mã đề xuất.

## 3. Dữ liệu

| Dữ liệu | Vai trò | Ghi chú |
| --- | --- | --- |
| Bảng `detection_runs` | Chủ sở hữu | CHECK `ck_runs_kind` (`image`, `compare`, `snapshot`), `ck_runs_review`; `model_id`, `model_version`, `conf`, `iou`, `latency_ms`, `n_detections`, `review_status`, `compare_group` |
| Bảng `detection_items` | Chủ sở hữu | `class_id`, `class_code`, `score`, hộp, `trusted`, `feedback` (CHECK `ck_items_feedback`) |
| File `storage/uploads/<YYYYMM>/<uuid>.jpg` | Chủ sở hữu | `detection_service.save_image`; ghi ảnh và bản ghi trong một lần, COMMIT lỗi thì xoá ảnh (`persist_runs`) |
| `model_settings`, registry | Chỉ đọc (MOD-08) | qua `model_service.resolve`, `predict` |
| Danh mục biển | Chỉ đọc (MOD-02) | qua `vntsr.catalog.get_sign` |

## 4. API

| Method | Path | Action quyền | BR | Trong docs/13 |
| --- | --- | --- | --- | --- |
| POST | `/api/v1/detect` (multipart: `image`, `model_id`, `conf`, `iou`, `kind`) | `detection:create` | BR-DET-01, 02, 03, 04⊕, 05, 07⊕ | Có (schema phản hồi rỗng — X-09) |
| PATCH | `/api/v1/history/{run_id}/items/{item_id}` | `detection:feedback` | BR-DET-06, BR-HIS-01 | Có |

Mã lỗi: `UNSUPPORTED_MEDIA`, `EMPTY_FILE`, `FILE_TOO_LARGE`, `INVALID_IMAGE`, `INVALID_IMAGE_SIZE`, `INVALID_THRESHOLD`, `MODEL_DISABLED` (đều 400); `NOT_FOUND` (404); `VALIDATION_ERROR` (422, kể cả `kind` sai — F-09 đã sửa); `MODEL_UNAVAILABLE`, `MODEL_LOAD_FAILED` (503); `INFERENCE_FAILED` (500); `FORBIDDEN` (403).
Endpoint phản hồi nằm trong `backend/app/routers/history.py:feedback` (không phải `detect.py`).

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/detect` | Tải ảnh, chọn model và ngưỡng, xem hộp + danh sách biển, đánh dấu "cần kiểm tra", bấm đúng / sai | `detection:create`, `detection:feedback`, `model:read` | Đã đăng nhập |

File hiện có: `frontend/src/features/detect/DetectPage.tsx`; `frontend/src/lib/hooks.ts` có gợi ý kiểm tra ảnh phía client cho BR-DET-01 (server vẫn là nơi quyết định). Chưa kiểm chứng mức hoàn thiện.

## 6. Quyền (trích PERMISSION_MATRIX)

`detection:create`: mọi tài khoản đã đăng nhập; lượt thuộc người gọi. `detection:feedback`: chủ lượt hoặc `admin` (`get_run`), lượt của người khác → 403.

## 7. Sự kiện và job

| Sự kiện | Ai tiêu thụ | Nội dung |
| --- | --- | --- |
| Lượt nhận diện được lưu | MOD-06 (lịch sử, thống kê) | Bản ghi `detection_runs` + `detection_items` |
| Dòng audit `detection.feedback` | Chưa có | `target = item:<id>`, `detail` = `correct` / `wrong` / `cleared` |

Suy luận chạy đồng bộ trong thread pool (`run_in_threadpool`); không có job nền.

## 8. AI

| Hạng mục | Hiện trạng |
| --- | --- |
| Cách gọi | Đồng bộ, một suy luận tại một thời điểm (`model_service.predict`) |
| Lưu vết | `model_id`, `model_version`, `conf`, `iou`, `latency_ms`, điểm từng biển |
| Ngưỡng nghiệp vụ | `score ≥ 0,60` → `trusted`; lượt có biển dưới ngưỡng → `needs_review` (BR-DET-05). Ngưỡng toàn cục — Q-01 |
| Người duyệt | Phản hồi `correct` / `wrong` từng biển; đủ phản hồi cho biển chưa tin cậy → `reviewed` (BR-DET-06). Chưa ghi nhãn đúng, chưa báo biển bỏ sót — Q-02 |
| Khi model lỗi | Trả `INFERENCE_FAILED` (500) hoặc `MODEL_LOAD_FAILED` (503); **không** ghi lượt, không lưu ảnh; không tự chuyển sang model khác |
| Chưa có | Timeout suy luận, hàng chờ (GAP-09); giám sát tỉ lệ `needs_review` theo model (có thể lấy từ RM-005 × RM-010) |

## 9. Test

| Loại | Phạm vi | Test hiện có (`tests/api/test_detection.py`) |
| --- | --- | --- |
| Integration | BP-002, BR-DET-04⊕ | `test_detect_happy_path_persists_run` |
| Integration | BR-DET-01 | `test_BR_DET_01_invalid_uploads` (4 ca), `test_BR_DET_01_image_too_small` |
| Integration | BR-DET-02 | `test_BR_DET_02_threshold_out_of_range` (4 ca), `test_BR_DET_02_threshold_boundaries_accepted` (2 ca) |
| Integration | BR-DET-03 | `test_BR_DET_03_unknown_model_404`, `test_BR_DET_03_disabled_model_rejected` |
| Integration | BR-DET-05, SM-001 | `test_BR_DET_05_trusted_flag_and_review_status` |
| Integration | BR-DET-06, SM-001 | `test_BR_DET_06_feedback_moves_run_to_reviewed` |
| Unit | Engine | `tests/unit/test_ml_core.py::test_engine_input_validation_and_factory` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_demo_detects_image_gives_feedback_and_finds_run_in_history`.

Cần thêm: BR-DET-01 cạnh > 4096 px và ca chấp nhận PNG / WebP / BMP; BR-DET-02 biên `iou` 0,1 và 0,9; BR-DET-03 `MODEL_UNAVAILABLE`; BR-DET-05 ảnh không có biển → `auto`, điểm đúng bằng 0,60; BR-DET-06 phản hồi trên lượt `auto` không đổi trạng thái, lượt có từ 2 biển chưa tin cậy, xoá phản hồi → quay về `needs_review`; BR-DET-07 `kind = snapshot` và `kind` sai; lỗi suy luận không để lại lượt / ảnh.

## 10. Rủi ro và câu hỏi mở

- Q-01, Q-02 (mức Cao). F-09 (`kind` sai trả 400 `VALIDATION_ERROR`), F-13 (thân `{}` xoá phản hồi), F-16 (thư mục ảnh theo giờ máy; đọc cả file vào bộ nhớ trước khi kiểm dung lượng; `trusted` so điểm chưa làm tròn).
- `review_status` được gán ở hai nơi (`detection_service.build_run`, `history.py:feedback`) — nên gom về service.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE, còn phát hiện | 03 | `backend/app/routers/detect.py:detect`, `backend/app/services/detection_service.py`, `routers/history.py:feedback`; 16 test ở mục 9 nằm trong `88 passed` |
| AI | IN PROGRESS (đã nối model, chưa rà theo prompt 04) | 04 | Bảng mục 8 |
| Frontend | IN PROGRESS | 05 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | Một phần | 5 / 7 BR; BR-DET-04, 07 chưa có mã; BR-DET-07 chưa có test |
| 2 | Ràng buộc DB cho BR loại CONSTRAINT | ✔ | CHECK `ck_runs_kind`, `ck_runs_review`, `ck_items_feedback` |
| 3 | Endpoint khớp docs/13, lỗi thống nhất | Một phần | Schema phản hồi rỗng; F-09 |
| 4 | Test 401 / 403 | Một phần | `POST /detect` có trong ma trận 401; `PATCH …/items/…` chưa có ca 401 |
| 5 | Chuyển trạng thái theo SM + test | Một phần | Hai chuyển chính có test; gán ở hai nơi |
| 6 | Audit log | Một phần | Có ghi phản hồi; chưa có test |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

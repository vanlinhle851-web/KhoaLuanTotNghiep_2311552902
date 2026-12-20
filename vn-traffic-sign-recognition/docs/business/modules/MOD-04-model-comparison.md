# MOD-04 · model-comparison — So sánh đa kiến trúc trên cùng ảnh

> Trạng thái: IN PROGRESS (backend đã có, frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: MOD-03, MOD-08 · Cập nhật 2026-12-06 (code lúc 01:23)

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: chạy 2–4 model khác nhau trên cùng một ảnh, trả kết quả từng model (số biển, độ trễ, hộp), lưu các lượt thành công chung một `compare_group` và chung một file ảnh, báo riêng model bị lỗi mà không làm mất kết quả của model khác.
Không thuộc trách nhiệm: kiểm tra ảnh, ngưỡng, cờ tin cậy (dùng lại của MOD-03); so sánh số đo nghiên cứu giữa các model trên tập test (MOD-07).
Actor: Người dùng, Quản trị viên, Engine suy luận.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-004 | So sánh đa kiến trúc trên cùng ảnh | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR | BR-CMP-01 | Cần 2–4 model khác nhau | [BUSINESS_RULES](../BUSINESS_RULES.md) |
| BR ⊕ | BR-CMP-02 | Các lượt của một lần so sánh chung `compare_group`, chung file ảnh, `kind = compare` | đề xuất bổ sung mã vào code và test |
| BR ⊕ | BR-CMP-03 | Cô lập lỗi từng model: model lỗi nằm trong `errors[]`, model thành công vẫn được lưu; mọi model đều lỗi → trả lỗi, không lưu gì | code có chú thích `FR-040` và có test, chưa ghi mã BR |
| SM | — | (mỗi lượt con theo SM-001 của MOD-03) | |
| RM | — | | |

Áp dụng lại của MOD-03: BR-DET-01, 02, 03, 05.

## 3. Dữ liệu

| Dữ liệu | Vai trò | Ghi chú |
| --- | --- | --- |
| `detection_runs`, `detection_items` | Ghi qua service của MOD-03 | `detection_service.run_compare` → `persist_runs`: suy luận xong mọi model rồi mới ghi; lượt của các model thành công nằm trong **một** transaction |
| File ảnh | Ghi qua service của MOD-03 | Một file dùng chung; chỉ bị xoá khi lượt cuối cùng tham chiếu bị xoá (BR-HIS-02) |

Module không sở hữu bảng riêng.

## 4. API

| Method | Path | Action quyền | BR | Trong docs/13 |
| --- | --- | --- | --- | --- |
| POST | `/api/v1/compare` (multipart: `image`, `model_ids` phân cách bằng dấu phẩy, `conf`, `iou`) | `detection:compare` | BR-CMP-01, 02⊕, 03⊕ | Có (schema phản hồi rỗng — X-09) |

Phản hồi 200: `{"compare_group": "<hex>", "runs": [<lượt như POST /detect>], "errors": [{"model_id", "code", "message"}]}`; `errors` rỗng khi mọi model đều chạy được.
Mã lỗi: `INVALID_MODEL_COUNT` (400) và mọi mã kiểm tra đầu vào của `POST /detect`; `INFERENCE_FAILED` (500) / `MODEL_LOAD_FAILED` (503) chỉ trả ở mức HTTP khi **mọi** model đều lỗi, còn lại nằm trong `errors[]`. Thứ tự kiểm: số model → model (registry, đang bật) → ngưỡng của **mọi** model → ảnh → suy luận lần lượt → lưu.

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/compare` | Chọn 2–4 model + ảnh, xem kết quả cạnh nhau | `detection:compare`, `model:read` | Đã đăng nhập |

File hiện có: `frontend/src/features/compare/ComparePage.tsx`; chưa kiểm chứng mức hoàn thiện.

## 6. Quyền (trích PERMISSION_MATRIX)

`detection:compare`: mọi tài khoản đã đăng nhập; mọi model được chọn phải đang bật; các lượt thuộc người gọi.

## 7. Sự kiện và job

Không ghi audit riêng (bản thân các lượt là dấu vết). Không có job nền; các model chạy **lần lượt** trong một yêu cầu.

## 8. AI

| Hạng mục | Hiện trạng |
| --- | --- |
| Cách gọi | Tuần tự từng model, đồng bộ; thời gian đáp ứng ≈ tổng độ trễ + thời gian nạp model chưa có trong bộ nhớ |
| Ngưỡng | Bỏ trống `conf` → mỗi model dùng `operating_conf` riêng, nên các lượt của một lần so sánh có thể khác `conf` |
| Khi một model lỗi | Model đó được ghi vào `errors[]`, các model còn lại vẫn chạy và được lưu (BR-CMP-03⊕). Mọi model đều lỗi → trả lỗi của model đầu tiên, không lưu gì. Chỉ cô lập `AppError` (nạp / suy luận) |
| Tài nguyên | Nạp tối đa 3 model, so sánh cho phép 4 → model thứ tư làm gỡ model dùng lâu nhất (GAP-07); VRAM khi phục vụ chưa đo |

## 9. Test

| Loại | Phạm vi | Test hiện có (`tests/api/test_detection.py`) |
| --- | --- | --- |
| Integration | BR-CMP-01 | `test_BR_CMP_01_model_count_must_be_2_to_4_distinct` (4 ca) |
| Integration | BR-CMP-02⊕, BR-HIS-02⊕ | `test_compare_runs_share_group_and_image` |
| Integration | BR-CMP-03⊕ | `test_compare_isolates_failing_model_FR_040` |
| Integration | Quyền | `tests/api/test_auth_rbac.py::test_matrix_anonymous_gets_401` (ca `POST /compare`) |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_compare_runs_models_side_by_side_or_explains_requirement`.

Cần thêm: ca hợp lệ với đúng 2 và đúng 4 model; một model bị tắt trong danh sách → `MODEL_DISABLED` và không lưu gì; ngưỡng sai → `INVALID_THRESHOLD` và không lưu gì; E2E so sánh.

## 10. Rủi ro và câu hỏi mở

- FR-040 đã được đáp ứng từ 01:16 (GAP-01 đóng trong docs/13). Còn lại: giao diện phải hiển thị `errors[]` cho người dùng; chú thích code và tên test đang ghi `FR-040`, chưa ghi `BR-CMP-03`.
- GAP-07 / F-17: 3 model nạp so với 4 model so sánh.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE | 03 | `backend/app/routers/detect.py:compare`, `backend/app/services/detection_service.py:run_compare`, `persist_runs`; 6 test ở mục 9 nằm trong `88 passed` |
| AI | IN PROGRESS (chưa đo VRAM, chưa rà theo prompt 04) | 04 | Bảng mục 8 |
| Frontend | IN PROGRESS | 05 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | Một phần | 1 / 3 BR; BR-CMP-02, 03 có test nhưng chưa có mã BR |
| 2 | Ràng buộc DB | ✔ | Dùng CHECK của MOD-03 |
| 3 | Endpoint khớp docs/13 | Một phần | Hành vi khớp docs/13 mục 3 (có `errors`); schema phản hồi trong OpenAPI còn rỗng |
| 4 | Test 401 / 403 | ✔ (backend) | Ma trận 401 |
| 5 | Chuyển trạng thái | NOT APPLICABLE | Dùng SM-001 của MOD-03 |
| 6 | Audit log | NOT APPLICABLE | Lượt nhận diện là dấu vết |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

# MOD-07 · experiment-results — Kết quả thực nghiệm

> Trạng thái: IN PROGRESS (backend đã có, frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: MOD-01, PIPE · Cách làm: PROMPT 06 (báo cáo chỉ đọc) · Cập nhật 2026-12-06

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: đưa số liệu nghiên cứu **thật** do pipeline sinh (bảng so sánh model, số đo theo lớp, đường cong huấn luyện, thống kê dữ liệu, hình) lên giao diện; báo "chưa sẵn sàng" khi chưa có file.
Không thuộc trách nhiệm: tính số liệu (PIPE — BP-012, BR-ML-01 … 07); thống kê sử dụng ứng dụng (MOD-06).
Actor: Người dùng, Quản trị viên; nguồn số: Pipeline nghiên cứu.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-009 | Xem kết quả nghiên cứu | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR ⊕ | BR-EXP-01 | Số liệu chỉ đọc từ file pipeline sinh; thiếu file → `REPORT_NOT_READY`, không trả số thay thế | đề xuất bổ sung mã vào code và test |
| SM | — | | |
| RM | RM-020 … RM-031 | Thống kê dữ liệu, mAP, AP theo cỡ, P / R / F1, theo lớp, ma trận nhầm lẫn, độ trễ, đường cong, khuyến nghị, triển khai, nghiên cứu hướng, nghiên cứu rò rỉ | [REPORTS_AND_METRICS](../REPORTS_AND_METRICS.md) phần B |

## 3. Dữ liệu

| Dữ liệu | Vai trò | Ghi chú |
| --- | --- | --- |
| `artifacts/reports/summary.json` | Chỉ đọc (PIPE) | Bản 01:03 ngày 2026-12-06: 3 model (E01, E02, X01), `recommended = E01_yolov8n_base`, chưa có số `test`, chưa có benchmark (`deployment = []`) |
| `artifacts/reports/data/dataset_stats.json` | Chỉ đọc (PIPE) | |
| `artifacts/reports/figures/*.png`, `tables/model_comparison.csv` | Chỉ đọc (PIPE) | Phục vụ tĩnh ở `/reports/…` |

Không có bảng CSDL.

## 4. API

| Method | Path | Action quyền | BR / RM | Trong docs/13 |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/experiments/summary` | `experiment:read` | BR-EXP-01⊕ · RM-021 … 031 | Có |
| GET | `/api/v1/experiments/dataset` | `experiment:read` | BR-EXP-01⊕ · RM-020 | Có |
| GET | `/reports/*` (file tĩnh, ngoài `/api/v1`) | `report_file:read` | — | Có (GAP-10) |

Mã lỗi: `REPORT_NOT_READY` (404), `UNAUTHENTICATED` (401).

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/experiments` | Bảng xếp hạng model, biểu đồ, số đo theo lớp, thống kê dữ liệu, hình | `experiment:read`, `report_file:read` | Đã đăng nhập |

File hiện có trong `frontend/src/features/experiments/` (`ExperimentsPage.tsx`, `Leaderboard.tsx`, `ModelCharts.tsx`, `PerClassSection.tsx`, `DatasetSection.tsx`, `Extras.tsx`); chưa kiểm chứng mức hoàn thiện.
Yêu cầu hiển thị: cảnh báo cạnh số của model `external` (`comparable = false`); ghi rõ `split` của từng con số (`val` hay `test`); khi `test = null` không được hiển thị số validation dưới nhãn "test".

## 6. Quyền (trích PERMISSION_MATRIX)

`experiment:read`: mọi tài khoản đã đăng nhập, không có điều kiện theo dòng. `report_file:read`: **công khai** (`StaticFiles`, không kiểm tra) — P-1, Q-07.

## 7. Sự kiện và job

Không có. Dữ liệu mới xuất hiện khi nhà nghiên cứu chạy `python -m ml.make_report` (hoặc chuỗi `python -m ml.finalize`).

## 8. AI

Không gọi model. Là nơi công bố số đo của model, nên áp dụng quy tắc trung thực của NFR-006: không số cứng trong giao diện, không điền số thay thế khi thiếu.

## 9. Test

| Loại | Phạm vi | Test hiện có |
| --- | --- | --- |
| Integration | BR-EXP-01⊕ | `tests/api/test_history_stats_models.py::test_experiments_endpoints` |
| Integration | Quyền | `tests/api/test_auth_rbac.py::test_matrix_anonymous_gets_401` (hai ca `experiments`) |
| Data | RM-020 | `tests/data/test_dataset.py` (5 test) |
| Unit | RM-023, RM-025 | `tests/unit/test_ml_core.py::test_iou_matrix`, `::test_match_same_class_greedy_by_score`, `::test_confusion_matrix_counts_misclass_miss_and_false_alarm` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_experiments_page_shows_leaderboard_from_real_report`.

Cần thêm: đổi tên test mang mã `BR_EXP_01`; file JSON hỏng → lỗi có envelope (F-14); test cho `ml.make_report.build` trên bộ file giả (chọn khuyến nghị, loại model `external`, `delta`).

## 10. Rủi ro và câu hỏi mở

- Q-07 / F-04: `/reports` công khai trong khi API yêu cầu đăng nhập.
- **F-06:** `ml/evaluate.py` có thể ghi `operating_point.source = "validation"` cho ngưỡng chọn trên chính tập test (khi thiếu `metrics_val.json`) — ảnh hưởng độ tin cậy của RM-023.
- Mốc thời gian trong file báo cáo là giờ máy cục bộ, khác quy ước UTC của CSDL.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE, còn phát hiện | 06 | `backend/app/routers/experiments.py`; `main.py` (mount `/reports`); test ở mục 9 nằm trong `88 passed` |
| AI | NOT APPLICABLE | — | Số liệu do step 05 sinh |
| Frontend | IN PROGRESS | 06 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | ☐ | BR-EXP-01 có test nhưng chưa có mã |
| 2 | Ràng buộc DB | NOT APPLICABLE | Không có bảng |
| 3 | Endpoint khớp docs/13 | ✔ | 2 thao tác trong `docs/api/openapi.json` |
| 4 | Test 401 / 403 | Một phần | API có; `/reports` không kiểm quyền |
| 5 | Chuyển trạng thái | NOT APPLICABLE | |
| 6 | Audit log | NOT APPLICABLE | Chỉ đọc |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

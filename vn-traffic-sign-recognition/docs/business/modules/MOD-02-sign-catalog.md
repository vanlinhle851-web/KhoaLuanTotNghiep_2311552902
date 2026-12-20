# MOD-02 · sign-catalog — Danh mục biển báo

> Trạng thái: IN PROGRESS (backend đã có, frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: — · Cập nhật 2026-12-06

## 1. Trách nhiệm

Chịu trách nhiệm: cung cấp danh mục 52 lớp biển báo (mã, tên Việt / Anh, nhóm, mô tả), lọc theo nhóm, tìm theo mã hoặc tên, xem chi tiết một lớp. Là dữ liệu nền cho mọi module hiển thị tên biển.
Không thuộc trách nhiệm: số mẫu theo lớp (do PIPE sinh trong `dataset_stats.json`, giao diện ghép từ MOD-07 — GAP-03); chỉnh sửa danh mục (không có API ghi).
Actor: Khách, Người dùng, Quản trị viên.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-006 | Tra cứu danh mục biển báo | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR ⊕ | BR-CAT-01 | Danh mục đúng 52 lớp, `id` 0–51 trùng chỉ số lớp của dữ liệu; `class_id` ngoài phạm vi → 404 | đề xuất bổ sung mã vào code và test |
| SM | — | | |
| RM | — | | |

## 3. Dữ liệu

| Dữ liệu | Vai trò | Ghi chú |
| --- | --- | --- |
| `vntsr/data/signs.json` | Chủ sở hữu | 52 lớp: cấm 23, nguy hiểm 18, hiệu lệnh 4, chỉ dẫn 3, phụ 3, khác 1. Đọc qua `vntsr/catalog.py:load_catalog`, `get_sign` |
| `artifacts/reports/data/dataset_stats.json` | Chỉ đọc (PIPE) | Số mẫu theo lớp, ghép ở giao diện qua `GET /experiments/dataset` (cần đăng nhập) |

Không có bảng CSDL.

## 4. API

| Method | Path | Action quyền | BR | Trong docs/13 |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/signs` (`group`, `q`) | `sign:read` | BR-CAT-01⊕ | Có |
| GET | `/api/v1/signs/{class_id}` | `sign:read` | BR-CAT-01⊕ | Có |

Mã lỗi: `NOT_FOUND` (404) khi `class_id` ngoài 0–51.

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/catalog` | Danh mục và chi tiết biển báo | `sign:read` | Công khai |

File hiện có: `frontend/src/features/catalog/CatalogPage.tsx`; chưa kiểm chứng mức hoàn thiện.

## 6. Quyền (trích PERMISSION_MATRIX)

`sign:read` công khai cho mọi actor (router không gắn dependency). `docs/01` UC-02 ghi actor "User" — xem X-04.

## 7. Sự kiện và job

Không có.

## 8. AI

Không gọi model. `id` của danh mục là chỉ số lớp mà mọi engine trả về, nên danh mục và dữ liệu huấn luyện phải khớp nhau (pipeline `ml/prepare_data.py` dừng nếu lệch).

## 9. Test

| Loại | Phạm vi | Test hiện có |
| --- | --- | --- |
| Integration | Danh sách, lọc, tìm, 404 | `tests/api/test_history_stats_models.py::test_catalog_52_signs_filter_and_search` |
| Integration | Công khai | `tests/api/test_auth_rbac.py::test_public_endpoints_need_no_token` |
| Unit | Tính toàn vẹn danh mục | `tests/unit/test_ml_core.py::test_catalog_integrity`, `::test_class_map_accepts_code_raw_and_vietnamese_names` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_catalog_is_public_and_lists_52_signs`.

Cần thêm: đổi tên test để mang mã `BR_CAT_01`.

## 10. Rủi ro và câu hỏi mở

- X-06 / GAP-03: khách không thấy số mẫu vì endpoint dữ liệu yêu cầu đăng nhập.
- Tìm kiếm là so khớp chuỗi con, không phân biệt hoa thường, trên `code`, `name_vi`, `name_en` (`catalog.py:signs`); **có phân biệt dấu** (từ khoá không dấu không khớp tên có dấu). Chưa có yêu cầu tìm không dấu.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE | 03 | `backend/app/routers/catalog.py:signs`, `sign`; test ở mục 9 nằm trong `88 passed` |
| AI | NOT APPLICABLE | — | |
| Frontend | IN PROGRESS | 05 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | ☐ | BR-CAT-01 có test nhưng chưa có mã trong code / tên test |
| 2 | Ràng buộc DB | NOT APPLICABLE | Không có bảng |
| 3 | Endpoint khớp docs/13 | ✔ | 2 thao tác trong `docs/api/openapi.json` |
| 4 | Test quyền | ✔ | Công khai, có test |
| 5 | Chuyển trạng thái | NOT APPLICABLE | Không có SM |
| 6 | Audit log | NOT APPLICABLE | Chỉ đọc |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

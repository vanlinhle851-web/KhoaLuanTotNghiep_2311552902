# MOD-06 · history-stats — Lịch sử và thống kê

> Trạng thái: IN PROGRESS (backend đã có và còn phát hiện F-03, F-08, F-11; frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: MOD-01, MOD-02, MOD-03 · Cập nhật 2026-12-06 (code lúc 01:23)

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: liệt kê lượt nhận diện có phân trang và bộ lọc, xem chi tiết, trả ảnh gốc, xoá lượt, xuất CSV, thống kê sử dụng — tất cả trong phạm vi quyền theo dòng (người dùng thấy của mình, admin thấy tất cả).
Không thuộc trách nhiệm: tạo lượt và phản hồi đúng / sai (MOD-03; endpoint phản hồi nằm chung file `routers/history.py`); số liệu nghiên cứu của model (MOD-07).
Actor: Người dùng, Quản trị viên.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-007 | Xem lịch sử, xoá và xuất CSV | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BP | BP-008 | Xem thống kê sử dụng | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR | BR-HIS-01 | Người dùng chỉ thấy dữ liệu của mình; admin thấy tất cả | [BUSINESS_RULES](../BUSINESS_RULES.md) |
| BR ⊕ | BR-HIS-02, 03 | Xoá cứng, ảnh chỉ xoá khi không còn lượt tham chiếu; CSV theo bộ lọc + phạm vi, UTF-8 có BOM | đề xuất bổ sung mã vào code và test |
| SM | — | (đọc SM-001) | |
| RM | RM-001 … RM-011 | Các chỉ số của `GET /stats/overview` | [REPORTS_AND_METRICS](../REPORTS_AND_METRICS.md) phần A |
| RM | RM-012 | File xuất lịch sử | [REPORTS_AND_METRICS](../REPORTS_AND_METRICS.md) phần A |

## 3. Dữ liệu

| Dữ liệu | Vai trò | Ghi chú |
| --- | --- | --- |
| `detection_runs`, `detection_items` | Chỉ đọc (MOD-03) — **ngoại lệ: xoá** | `history.py:delete_run` xoá lượt (cascade xuống `detection_items`) |
| File ảnh trong `storage/uploads/` | Đọc; xoá khi mồ côi | Xoá file **sau** khi COMMIT, và chỉ khi không còn lượt nào trỏ tới cùng `image_path` |
| `users` | Chỉ đọc (MOD-01) | Tên người dùng trong danh sách / CSV; đếm RM-007 |
| Danh mục biển | Chỉ đọc (MOD-02) | Tên, nhóm, màu nhóm |

Module không sở hữu bảng riêng; không có bảng tổng hợp — thống kê tính bằng SQL ở mỗi yêu cầu.

## 4. API

| Method | Path | Action quyền | BR / RM | Trong docs/13 |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/history` (`page`, `page_size` ≤ 100, `model_id`, `kind`, `review_status`, `class_id`, `date_from`, `date_to`, `mine`) | `history:list` | BR-HIS-01 | Có (schema phản hồi rỗng — X-09) |
| GET | `/api/v1/history/export.csv` (cùng bộ lọc, không có `mine`) | `history:export` | BR-HIS-01, 03⊕ · RM-012 | Có |
| GET | `/api/v1/history/{run_id}` | `history:read` | BR-HIS-01 | Có |
| GET | `/api/v1/history/{run_id}/image?token=` | `history:image` | BR-HIS-01 | Có |
| DELETE | `/api/v1/history/{run_id}` | `history:delete` | BR-HIS-01, 02⊕ | Có |
| GET | `/api/v1/stats/overview` (`days` 1–90, `mine`) | `stats:read` | BR-HIS-01 · RM-001 … 011 | Có (schema phản hồi rỗng) |

Mã lỗi: `UNAUTHENTICATED` (401), `FORBIDDEN` (403, lượt của người khác), `NOT_FOUND` (404, lượt hoặc file ảnh không tồn tại), `VALIDATION_ERROR` (422, tham số sai kiểu / ngoài khoảng).

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/history` | Danh sách có lọc + phân trang, chi tiết lượt, xoá, xuất CSV | `history:list`, `history:read`, `history:image`, `history:delete`, `history:export` | Đã đăng nhập |
| `/stats` | Thẻ tổng, biểu đồ theo lớp / nhóm / model / ngày | `stats:read` | Đã đăng nhập |

File hiện có: `frontend/src/features/history/HistoryPage.tsx`, `frontend/src/features/stats/StatsPage.tsx`; chưa kiểm chứng mức hoàn thiện.
Lưu ý cho giao diện: thẻ tổng là **toàn thời gian**, chỉ biểu đồ theo ngày theo `days`; ngày tính theo UTC (Q-06). "Tỉ lệ xác nhận đúng" (RM-006) không phải precision của model.

## 6. Quyền (trích PERMISSION_MATRIX)

Hai cơ chế trong `routers/history.py`: `scoped()` lọc truy vấn cho danh sách / CSV / thống kê; `get_run()` kiểm từng bản ghi cho chi tiết / ảnh / xoá (404 nếu không tồn tại, 403 nếu của người khác — Q-04). Admin dùng `mine = true` để thu hẹp về dữ liệu của mình (trừ CSV — P-5).

## 7. Sự kiện và job

| Sự kiện (dòng audit) | Ai tiêu thụ | Nội dung |
| --- | --- | --- |
| `history.delete` | Chưa có | `target = run:<id>` |
| `history.export` | Chưa có | `detail = runs=<số lượt>` |

Không có job nền; CSV dựng toàn bộ trong bộ nhớ rồi trả về (Q-15).

## 8. AI

Không gọi model. Cung cấp dữ liệu giám sát việc dùng AI: tỉ lệ lượt `needs_review` (RM-005), số biển điểm thấp (RM-004), phản hồi người dùng (RM-006), độ trễ theo model (RM-010).

## 9. Test

| Loại | Phạm vi | Test hiện có (`tests/api/test_history_stats_models.py`) |
| --- | --- | --- |
| Integration | BR-HIS-01 (danh sách, chi tiết, xoá, phản hồi, ảnh) | `test_BR_HIS_01_user_sees_only_own_runs_admin_sees_all` |
| Integration | Phân trang, bộ lọc | `test_history_pagination_and_filters` |
| Integration | RM-001, 002, 004, 005, 006, 008 … 011 | `test_RM_stats_reconcile_with_known_data` |
| Integration | Phạm vi thống kê | `test_admin_stats_scope_all_vs_mine` |
| Integration | RM-001 … 006, 008, 010 (số lượt) đối soát với phép tính độc lập trên toàn bộ bản ghi | `test_admin_stats_reconcile_with_independent_computation` |
| Integration | BR-HIS-03⊕, RM-012 | `test_export_csv_respects_scope_and_has_bom` |
| Integration | BR-HIS-02⊕ | `test_delete_own_run`; `tests/api/test_detection.py::test_compare_runs_share_group_and_image` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_stats_page_renders_real_numbers`, `::test_demo_detects_image_gives_feedback_and_finds_run_in_history` (phần lịch sử).

Cần thêm: admin xoá lượt của người khác; CSV — số dòng, bộ lọc, dòng "(không phát hiện biển)", ô bắt đầu bằng `=` `+` `-` `@` được vô hiệu hoá (F-03); thống kê — hai giá trị trung bình của RM-010, RM-007 bằng đúng tổng tài khoản, lượt ngoài cửa sổ `days`, đối soát sau khi xoá; ma trận 401 cho `GET` / `DELETE /history/{id}` và ảnh; ảnh với header `Authorization` (F-08).

## 10. Rủi ro và câu hỏi mở

- **F-03 (Trung bình):** chèn công thức vào CSV qua tên file ảnh. **F-08:** ảnh chỉ nhận token ở query. **F-11:** `days` chỉ áp cho `by_day`; admin + `mine` vẫn trả `users`; `datetime.utcnow()` đã bị đánh dấu lỗi thời; `func.date` chỉ chạy trên SQLite; CSV thiếu `mine`.
- Q-04, Q-05, Q-06, Q-09, Q-15.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE, còn phát hiện | 03 / 06 | `backend/app/routers/history.py`; 7 test ở mục 9 nằm trong `88 passed` |
| AI | NOT APPLICABLE | — | |
| Frontend | IN PROGRESS | 05 / 06 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | Một phần | 1 / 3 BR; BR-HIS-02, 03 có test nhưng chưa có mã |
| 2 | Ràng buộc DB | NOT APPLICABLE | Không có bảng riêng |
| 3 | Endpoint khớp docs/13 | Một phần | Schema phản hồi rỗng |
| 4 | Test 401 / 403 | Một phần | 403 có; 401 thiếu ba thao tác theo `run_id` |
| 5 | Chuyển trạng thái | NOT APPLICABLE | |
| 6 | Audit log | Một phần | Có ghi xoá, xuất; chưa có test |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11; đối soát RM trong REPORTS_AND_METRICS |

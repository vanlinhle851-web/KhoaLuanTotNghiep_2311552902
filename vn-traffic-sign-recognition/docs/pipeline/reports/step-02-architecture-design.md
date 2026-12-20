# Báo cáo step 02 · Architecture & Design

- Ngày: 2026-12-06 · Chế độ: (b) dự án đã có code · Người thực hiện: Claude (điều phối viên autopilot)
- Prompt đã chạy: `01-system-diagrams.md`, `02-database-architecture.md`
- Skill dùng: `engineering-guardrails` (suốt phiên), `architecture-diagramming` (sơ đồ, khung 9 mục, Existing/Partial/Proposed, kiểm tra render), `architecture-decision-records` (ADR-020…023), `docs-consistency-review` (đối chiếu `docs/01`, `04`, `13` sau khi sửa GAP-01). Skill `relational-data-modeling` không được nạp riêng — các tiêu chí của prompt 02 được kiểm trực tiếp ở bảng nghiệm thu `docs/database/README.md`.

## 1. Sản phẩm

| Nhóm | File |
|---|---|
| Kiến trúc | `docs/architecture/README.md` (kiểm kê 13 thành phần, danh mục sơ đồ, báo cáo kiểm tra, quyết định mở) + 12 file sơ đồ D01–D12 (31 sơ đồ) + `docs/architecture/diagrams/*.mmd` (31 file nguồn) |
| CSDL | `docs/database/` — README (bảo mật, nghiệm thu, giới hạn), DATABASE_SELECTION, DATA_MODEL, TABLE_DICTIONARY (sinh từ metadata ORM + DDL), QUERY_OPTIMIZATION (số đo trước/sau), DATA_MIGRATION, BACKUP_AND_RECOVERY (đã diễn tập), SCALABILITY_ROADMAP, `perf_*.json` |
| ADR | `docs/16_architecture_decision_records.md`: ADR-020 không tách repository · ADR-021 `create_all` · ADR-022 cô lập lỗi so sánh đa model · ADR-023 thứ tự ghi CSDL/file |
| Công cụ | `scripts/bench_db.py` (đo truy vấn qua API thật trên dữ liệu tổng hợp), `scripts/backup_db.py` (backup / verify / restore) |
| Test mới | `tests/unit/test_schema.py` (8), `tests/api/test_detection.py::test_compare_isolates_failing_model_FR_040`, `tests/api/test_history_stats_models.py::test_admin_stats_reconcile_with_independent_computation` |

## 2. Thay đổi code phát sinh từ việc đối chiếu sơ đồ với code

| # | Lệch phát hiện | Sửa | Bằng chứng |
|---|---|---|---|
| 1 | `DELETE /history/{id}` xoá file ảnh trước COMMIT (COMMIT lỗi → mất ảnh, còn bản ghi) | Xoá file sau COMMIT | `backend/app/routers/history.py::delete_run`, ADR-023 |
| 2 | `POST /compare` ghi từng lượt ngay sau mỗi model; một model lỗi làm cả yêu cầu lỗi mà các lượt trước vẫn bị ghi (GAP-01, FR-040 chưa đạt) | `detection_service.run_compare`: suy luận hết trước, model lỗi vào `errors[]`, model thành công ghi trong một transaction; COMMIT lỗi → ROLLBACK + xoá ảnh | test FR-040; `docs/13` GAP-01 đóng; ADR-022 |
| 3 | `/stats/overview` quét bảng join 4 lần (admin 1.026 ms ở 50k lượt) | Một lượt quét mỗi bảng; admin không join | 573 ms (−44%); user 76 → 37 ms; test đối chiếu số liệu độc lập |

## 3. Kiểm tra

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Render Mermaid (mọi tài liệu) | trích khối ```mermaid → `mmdc` 11 + Edge headless | 37/37 đạt (31 step 02 + 6 step 01) |
| Test toàn bộ | `python -X utf8 -m pytest` | 88 passed, 11 deselected (E2E/slow) |
| Lint các file đã sửa | `ruff check tests scripts backend/app/routers backend/app/services` | All checks passed |
| Hiệu năng CSDL | `python -X utf8 scripts/bench_db.py --runs 50000` | `docs/database/perf_results.json` |
| Sao lưu/khôi phục | `scripts/backup_db.py backup/verify/restore` | Đạt; ứng dụng đọc được dữ liệu khôi phục (history 3 lượt, ảnh 200) |

## 4. Cổng chuyển step 02 → 03

| Tiêu chí | Đạt? | Ghi chú |
|---|---|---|
| Sơ đồ đủ 12 loại, phân biệt Existing/Proposed | Đạt | |
| ERD khớp lược đồ thật | Đạt | |
| ADR cho quyết định mới | Đạt | ADR-020…023 |
| Sơ đồ hợp lệ cú pháp | Đạt | 37/37 render |
| Migration có phiên bản | Chưa (có chủ đích) | ADR-021; kế hoạch ở `docs/database/DATA_MIGRATION.md` |

Step 03 (bootstrap) phần lớn đã làm từ trước (git, cấu trúc, cấu hình, test fixtures); việc còn lại của step 03 được ghi ở PIPELINE_STATE.

## 5. Còn mở

- GAP-05 secret/mật khẩu mặc định, GAP-06 log có request_id, GAP-10 token trong query string và `/reports` công khai — xử lý ở step 06/07.
- Frontend (C01) đang được hoàn thiện; sơ đồ D03a ghi các trang lịch sử, danh mục, quản trị là “các feature còn lại” — cập nhật tên thư mục thật khi agent frontend bàn giao.

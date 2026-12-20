# Báo cáo bàn giao — Step 06 · 02-module-slicing-plan (VN-TSR)

**Trạng thái tổng:** IN PROGRESS — kế hoạch module và 8 spec đã soạn xong; chưa module nào qua cổng module; không tạo epic / issue vì chưa có quyền GitHub.

- Ngày lập: 2026-12-06. Ảnh chụp code và test: **01:23**.
- Đặc thù: backend của cả 8 module đã có trước khi lập kế hoạch, nên kế hoạch ghi **hiện trạng và phần còn lại**. Frontend đang được một agent khác dựng; báo cáo này không khẳng định màn hình nào đã xong.

## 1. Bảng hạng mục

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| `docs/business/MODULE_PLAN.md` | DONE | 8 module theo thứ tự MOD-01 → 02 → 08 → 03 → 06 → 07 → 04 → 05 (trùng `docs/10` mục M6); bảng sở hữu dữ liệu; đồ thị Mermaid; bảng phủ |
| 8 spec `docs/business/modules/MOD-0x-*.md` | DONE | Mỗi file đủ 12 mục của mẫu `module-vertical-slicing`, có Module DoD kèm bằng chứng |
| Đồ thị phụ thuộc không vòng | DONE | Thứ tự tô-pô `MOD-02, MOD-01, PIPE, MOD-08, MOD-03, MOD-04, MOD-05, MOD-06, MOD-07` thoả 16 cạnh trong `MODULE_PLAN.md` mục 3 |
| Không BP / BR / SM / RM mồ côi, không bảng vô chủ | DONE | Bảng phủ `MODULE_PLAN.md` mục 7: BP 12 / 12, BR 35 / 35, SM 3 / 3, RM 24 / 24, bảng 5 / 5, FR Must 23 / 23 |
| Backend 8 module | DONE, còn 17 phát hiện | `88 passed, 11 deselected in 7.00s`; phát hiện ở `BR_COVERAGE.md` mục 4 |
| Frontend 8 module | IN PROGRESS | Agent khác; có file trong `frontend/src/features/*`, chưa kiểm chứng |
| E2E | IN PROGRESS | `tests/e2e/test_ui_smoke.py` có 11 test (thu thập được), chưa có bằng chứng chạy |
| Cổng module (Module DoD) | IN PROGRESS — chưa module nào đạt | Mục 1, 7, 8 của DoD chưa đủ bằng chứng (bảng DoD trong từng spec) |
| Epic / issue cho từng module | BLOCKED | Quyền GitHub `TỪ CHỐI` trong `PIPELINE_STATE.md`; thư mục `issue-drafts/` chưa tồn tại |
| ADR cho quyết định tách / gộp | NOT APPLICABLE | Không tách, gộp hay đổi chiều phụ thuộc so với 8 module đã chốt trong `PIPELINE_STATE.md` |

## 2. Tóm tắt module

| Mã | Slug | BP | BR (trong code / đề xuất) | SM | Endpoint | Test hiện có (không tính E2E) | Phát hiện liên quan |
| --- | --- | --- | --- | --- | :-: | :-: | --- |
| MOD-01 | `iam` | BP-001, 011 | 4 / 3 | SM-003 | 5 | 28 | F-10, F-12, F-13 |
| MOD-02 | `sign-catalog` | BP-006 | 0 / 1 | — | 2 | 3 | — |
| MOD-08 | `model-admin` | BP-010 | 3 / 2 | SM-002 | 2 | 5 | F-01, F-10, F-17 |
| MOD-03 | `image-detection` | BP-002, 003 | 5 / 2 | SM-001 | 2 | 17 | F-09, F-13, F-16 |
| MOD-06 | `history-stats` | BP-007, 008 | 1 / 2 | — | 6 | 7 | F-03, F-08, F-11 |
| MOD-07 | `experiment-results` | BP-009 | 0 / 1 | — | 2 | 1 | F-04, F-06, F-14 |
| MOD-04 | `model-comparison` | BP-004 | 1 / 2 | — | 1 | 6 | F-17 |
| MOD-05 | `realtime-detection` | BP-005 | 1 / 0 | — | 1 WS | 2 | F-02, F-07 |
| PIPE | pipeline `ml/` | BP-012 | 0 / 7 | — | — | 11 (5 data + 6 unit) | F-06 |

Chung cho mọi module: F-05 (SPA fallback trả HTML cho đường dẫn API lạ), F-15 (schema phản hồi OpenAPI rỗng). 8 test `tests/unit/test_schema.py` (ràng buộc CSDL, thêm lúc 01:22) chưa được gán vào module nào trong các spec.

## 3. Bàn giao

- **File đã tạo:** `docs/business/MODULE_PLAN.md`; `docs/business/modules/MOD-01-iam.md`, `MOD-02-sign-catalog.md`, `MOD-03-image-detection.md`, `MOD-04-model-comparison.md`, `MOD-05-realtime-detection.md`, `MOD-06-history-stats.md`, `MOD-07-experiment-results.md`, `MOD-08-model-admin.md`; báo cáo này.
- **Lệnh để tự kiểm tra lại:** `python -X utf8 -m pytest -o addopts="" -m "not e2e and not slow" -q`; `python -X utf8 -m pytest --collect-only -q -o addopts=""`; `grep -rnoE "BR-[A-Z]+-[0-9]{2}" backend vntsr ml --include=*.py`.
- **Giả định còn mở:** `[GIẢ ĐỊNH]` ước lượng T-shirt chỉ tính phần còn lại và giả định không thêm bảng mới; `[GIẢ ĐỊNH]` demo một người dùng trên máy cục bộ.
- **Rủi ro / vấn đề chưa giải quyết:** `[CHƯA GIẢI QUYẾT]` F-01 chặn việc đặt model mới làm mặc định khi server đang chạy; `[CHƯA GIẢI QUYẾT]` MOD-06 và MOD-07 tham chiếu `REPORTS_AND_METRICS.md` chưa có trên đĩa (xem báo cáo `step-06-business-analysis.md`); `[CHƯA GIẢI QUYẾT]` chưa đối chiếu với `docs/database/TABLE_DICTIONARY.md` (xuất hiện lúc 01:22); spec module cần rà lại khi frontend ổn định.
- **Skills đã dùng:** `engineering-guardrails` (toàn phiên), `module-vertical-slicing` (mẫu `MODULE_PLAN.md`, mẫu spec 12 mục, Module DoD — đọc lại trong phiên này).
- **Bước tiếp theo đề xuất:** vòng module bắt đầu từ MOD-01 theo `MODULE_PLAN.md` mục 4; sửa F-01 trước khi làm màn hình quản trị model; chạy E2E khi giao diện ổn định và dán kết quả vào mục 12 của từng spec.

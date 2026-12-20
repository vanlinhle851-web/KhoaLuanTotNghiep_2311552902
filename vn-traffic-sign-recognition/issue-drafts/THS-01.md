# THS-01 · [Thesis] Gói nộp: dataset gốc + split + manifest + bảng/hình cho khóa luận

- **Nhãn:** type:documentation,area:data,priority:medium
- **Milestone:** M8 · **Trạng thái:** DONE (script + nghiệm thu); cần chạy lại script sau khi hàng đợi huấn luyện xong để gói có đủ mọi run
- **Yêu cầu liên quan:** NFR-006, NFR-013

## 1. Context
Người dùng yêu cầu giữ dataset để nộp thầy.

## 2. Objective
Một thư mục nộp đủ để thầy kiểm chứng số liệu.

## 3. Source of Truth
Yêu cầu người dùng 2026-12-05

## 4. Scope
### In Scope
Nén `data/raw/vnts` + `data/processed/*/manifest.json`, `dataset_stats.json`, `artifacts/reports/` (bảng, hình), danh sách lệnh tái lập.
### Out of Scope
Viết khóa luận (làm sau theo yêu cầu người dùng).

## 5. Technical Requirements
Ghi giấy phép CC BY-SA 4.0 trong gói.

## 6. Implementation Plan
1. Script đóng gói. 2. Kiểm tra SHA-1 theo manifest.

## 7. Deliverables
`submission/` (không commit)

## 8. Acceptance Criteria
Giải nén ở máy khác, `python -m ml.prepare_data` cho cùng `data_hash`.

## 9. Verification and Testing
So `data_hash`.

## 10. Dependencies
ML-02

## 11. Risks and Edge Cases
Dung lượng lớn (~800 MB).

## 12. Documentation Requirements
`docs/ai/DATA_CARD.md`

## 13. Definition of Done
- [x] Tiêu chí chấp nhận đạt, có bằng chứng ở mục 14
- [x] Test liên quan đạt (`pytest`), không làm giảm số test đang đạt
- [x] Tài liệu ở mục 12 cập nhật; số liệu truy vết được về `artifacts/`
- [x] Commit cục bộ có tham chiếu `THS-01`

## 14. Completion Evidence
- **Script:** `scripts/package_submission.py` (`--skip-raw` để kiểm nhanh, `--with-weights` để kèm trọng số). Đầu ra `submission/VN-TSR_goi_nop_<ngày-giờ>/` (đã thêm `/submission/` vào `.gitignore`):
  - `01_du_lieu/`: `vnts_goc.zip` (nguyên `data/raw/vnts`, 6.437 file; ảnh và nhãn được nén kiểu lưu nguyên), cách chia (`chia_tap/`: CSV từng ảnh gồm stem/split/scene/sha1, danh sách train/val/test, manifest, hai file cấu hình chia), `dataset_stats.json`, `DATA_CARD.md`, ghi công CC BY-SA 4.0;
  - `02_ket_qua/`: toàn bộ `artifacts/reports` (trừ file dự đoán thô), `EXPERIMENT_LOG.md`, `ERROR_ANALYSIS.md`, `experiments.yaml`, `run_meta.json`/`results.csv`/`args.yaml` của các run **đã xong** (run đang chạy được liệt kê là chưa hoàn tất, không đóng gói log dở dang);
  - `03_tai_lap/HUONG_DAN_TAI_LAP.md`: lệnh tái lập, môi trường lấy từ `summary.json`;
  - `README.md`, `goi_nop_info.json`, `CHECKSUMS.sha256`.
- **Lần chạy đầy đủ (2026-12-06):** 151 file, 775,9 MB. Script tự mở lại zip: 6.437 file, **6.432 ảnh + nhãn khớp SHA-1 trong manifest**. `sha256sum -c CHECKSUMS.sha256` → OK cho cả 151 file. Lần đầu kiểm checksum thất bại vì file được ghi CRLF trên Windows; đã sửa để ghi LF.
- **Tiêu chí chấp nhận:** giải nén `vnts_goc.zip` vào thư mục mới trong scratchpad, chạy `ml.prepare_data` cho cả hai cấu hình → `data_hash` **83fba4093c34… và ec725bff648f…, trùng gói**; cùng split và cùng cảnh cho cả 3.216 ảnh.
- **Lỗi phát hiện khi nghiệm thu:** cách chia phụ thuộc thứ tự khoá `ratios` trong YAML (cấu hình ghi bằng `yaml.safe_dump` có khoá sắp ABC → 6 ảnh đổi tập val ↔ test, ra hash `027da54a…`). Đã sửa bằng `ordered_splits` trong `ml/prepare_data.py`; dữ liệu đang dùng không đổi. Test `tests/unit/test_prepare_split_order.py` thất bại trên code cũ và đạt trên code mới. Nghiệm thu ở trên được chạy lại **với chính cấu hình bị sắp khoá ABC** và vẫn ra đúng hash.
- **Test:** `tests/unit/test_package_submission.py` (3: danh sách chia lấy từ manifest; zip đúng thì qua; ảnh bị sửa thì bị chặn) và `tests/unit/test_prepare_split_order.py` (2). `pytest tests/data tests/unit` → 40 passed; toàn bộ `pytest` → 132 passed, 14 deselected (trước là 127).
- **Còn lại:** chạy lại `python scripts/package_submission.py` sau khi hàng đợi xong (và sau `ml.finalize`) để gói có mọi run và số đo trên test; thêm `--with-weights` nếu thầy cần trọng số.

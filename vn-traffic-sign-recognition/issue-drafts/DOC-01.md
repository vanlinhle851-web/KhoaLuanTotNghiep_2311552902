# DOC-01 · [Docs] README, LICENSE, ghi công dữ liệu và model bên thứ ba

- **Nhãn:** type:documentation,area:documentation,priority:medium
- **Milestone:** M8 · **Trạng thái:** IN PROGRESS — README/LICENSE/ghi công xong cục bộ 2026-12-06; còn cập nhật số liệu sau `ml.finalize` và đẩy GitHub (chờ quyền)
- **Yêu cầu liên quan:** NFR-013

## 1. Context
Chưa có README gốc.

## 2. Objective
Người chấm chạy được dự án và hiểu kết quả trong 10 phút.

## 3. Source of Truth
Step 08 prompts, skill `author-brand-kit`

## 4. Scope
### In Scope
README (giới thiệu, kết quả thật, cài đặt, chạy, cấu trúc, ghi công VNTS CC BY-SA 4.0, Ultralytics AGPL-3.0, torchvision BSD, X01), LICENSE.
### Out of Scope
Push GitHub (chưa có quyền).

## 5. Technical Requirements
Số liệu trong README lấy từ `summary.json`.

## 6. Implementation Plan
Theo prompt step 08.

## 7. Deliverables
`README.md`, `LICENSE`, `assets/`

## 8. Acceptance Criteria
Làm theo README trên máy sạch chạy được backend + giao diện.

## 9. Verification and Testing
Thử theo README.

## 10. Dependencies
ML-02, FE-01

## 11. Risks and Edge Cases
Giấy phép AGPL-3.0 của Ultralytics ảnh hưởng phân phối → ghi rõ.

## 12. Documentation Requirements
Chính issue này.

## 13. Definition of Done
- [ ] Tiêu chí chấp nhận đạt, có bằng chứng ở mục 14
- [ ] Test liên quan đạt (`pytest`), không làm giảm số test đang đạt
- [ ] Tài liệu ở mục 12 cập nhật; số liệu truy vết được về `artifacts/`
- [ ] Commit cục bộ có tham chiếu `DOC-01`

## 14. Completion Evidence
**2026-12-06 (step 08, chưa đóng):**
- File: `README.md`, `LICENSE`, `assets/banner.svg`, `assets/workflow.svg`, `assets/signature.svg`, `assets/brand/logo.jpeg` (bản sao nguyên vẹn logo của bộ prompt). Ghi công trong ứng dụng: chân trang `data-testid="attribution"` (c790ea1), kiểm bằng `tests/e2e/test_ui_smoke.py`.
- Số liệu README lấy từ `artifacts/reports/summary.json` (E01, E02, E04, E11, X01; tập val). Tập test chưa chấm (chờ `ml.finalize`).
- SVG: render bằng Chrome headless (`--virtual-time-budget=6000`; chữ ký ở `--force-device-scale-factor=2.5`), xem ảnh 1 vòng: không chữ đè, không tràn mép, dấu tiếng Việt đúng.
- Mermaid: 5 khối trong README render bằng `@mermaid-js/mermaid-cli` 11 (Edge headless) 5/5 thành công; sửa 1 vòng cho mindmap (gốc và nhánh thứ 4 dùng màu ngoài bảng màu → thêm `git0`, `cScale4`).
- Liên kết: 27 đường dẫn tương đối trong README đều trỏ tới file có thật; neo mục lục khớp quy tắc slug của GitHub.
- Thử theo README bước 5: `npm run build` đạt; `uvicorn backend.app.main:app --port 8767` (CSDL tạm, CPU) → `/api/v1/health` `status=ok, models=4`; `/` trả bản build React; trang `/catalog` hiển thị đúng; đăng nhập `demo` → `POST /detect` với E04 trên ảnh val `0104.jpg` → 2 biển (W.224 0,8236; P.127-40 0,3719), `needs_review`.
- Chưa kiểm: cài từ đầu trên máy sạch (bước 1, tải lại PyTorch cu124 khoảng 2,5 GB) và bước 4 huấn luyện (GPU đang chạy hàng đợi).
- Chưa đẩy GitHub: chưa có quyền (bước 6 của step 08).

---
name: run-step
description: Lệnh chạy riêng một step của quy trình (01 → 09) cho dự án hiện tại, dùng khi muốn tự điều khiển từng bước thay vì để autopilot chạy liền. Gõ "/run-step 04" để chạy step 04. Thuộc step 00 · Foundation.
argument-hint: "<số step 00-09>"
disable-model-invocation: true
---

# /run-step

Step người dùng chọn: $ARGUMENTS

Thực hiện theo thứ tự:

1. Chuẩn hoá số step thành 2 chữ số (ví dụ `4` → `04`). Trống hoặc không hợp lệ → liệt kê các step có sẵn và hỏi lại.
2. Tìm thư mục `step-NN-*` trong `.claude/pipeline/` của dự án, nếu không có thì trong `~/.claude/pipeline/`. Không tìm thấy → báo lệnh cài `scripts/install.ps1 -Target "<thư mục dự án này>"` và dừng.
3. Nạp skill `engineering-guardrails` và `pipeline-autopilot`.
4. Đọc `README.md` của step: kiểm tra **đầu vào bắt buộc**. Thiếu → báo step nào cần chạy trước, hỏi có tiếp tục không.
5. Đọc **toàn văn** từng prompt trong `prompts/` của step theo thứ tự số và thực hiện đầy đủ, nạp skill theo mục 0 của từng prompt. Placeholder chưa có thông tin → hỏi người dùng (tối đa 5 câu, mỗi câu có mặc định).
   - **Step 06** không chạy thẳng 01 → 08: chạy 01 → 02, rồi **vòng module** (03 → 04 nếu module dùng AI → 05 → cổng module) cho từng module theo `docs/business/MODULE_PLAN.md`, sau đó 06 → 07 → 08 — đúng như sơ đồ trong `README.md` của step 06 và mục "Vòng module" của skill `pipeline-autopilot`.
6. Kiểm "Tiêu chí qua step" trong `README.md` của step, ghi bằng chứng.
7. Nếu dự án có `docs/pipeline/PIPELINE_STATE.md` → cập nhật tiến độ step này và lưu báo cáo vào `docs/pipeline/reports/`.
8. Kết thúc bằng báo cáo bàn giao và đề xuất step tiếp theo.

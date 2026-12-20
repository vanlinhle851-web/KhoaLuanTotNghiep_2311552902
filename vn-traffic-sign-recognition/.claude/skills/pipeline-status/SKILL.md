---
name: pipeline-status
description: Lệnh xem dự án hiện tại đang ở step nào trong quy trình 01 → 09, cổng nào đã đạt, còn thiếu gì và nên chạy gì tiếp — chỉ đọc, không sửa gì. Gõ "/pipeline-status". Thuộc step 00 · Foundation.
disable-model-invocation: true
---

# /pipeline-status

Thực hiện theo thứ tự:

1. Tìm file `step-00-foundation/prompts/01-project-navigator.md` trong `.claude/pipeline/` của dự án, nếu không có thì trong `~/.claude/pipeline/`. Không tìm thấy → báo lệnh cài `scripts/install.ps1 -Target "<thư mục dự án này>"` và dừng.
2. Đọc **toàn văn** file đó và làm đúng theo nó, ở chế độ **chỉ đọc**: không tạo, sửa, xoá file; không cài đặt; không push.
3. Nếu dự án có `docs/pipeline/PIPELINE_STATE.md` → đọc trước, rồi đối chiếu với bằng chứng thật và chỉ ra chỗ lệch (nếu có).
4. Kết thúc bằng bảng trạng thái step 01 → 09 và **một** lệnh đề xuất chạy tiếp (`/autopilot`, `/run-step NN` hoặc `/do-issue N`).

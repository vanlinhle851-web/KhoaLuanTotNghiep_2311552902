---
name: autopilot
description: Lệnh khởi động quy trình tự động step 01 → 09 chỉ từ tên và ý tưởng dự án, hoặc chạy tiếp dự án đang dở. Gõ "/autopilot Tên dự án - ý tưởng" để bắt đầu, gõ "/autopilot" không kèm chữ để tiếp tục. Thuộc step 00 · Foundation.
argument-hint: "<tên dự án> - <ý tưởng dự án>"
disable-model-invocation: true
---

# /autopilot

Đầu vào của người dùng: $ARGUMENTS

Thực hiện theo thứ tự:

1. Tìm file prompt khởi động, lấy file đầu tiên tồn tại:
   - `.claude/pipeline/step-00-foundation/prompts/00-autopilot.md` (trong dự án hiện tại)
   - `~/.claude/pipeline/step-00-foundation/prompts/00-autopilot.md` (cài toàn cục)

   Không tìm thấy → dừng và báo người dùng chạy lệnh cài từ repo bộ prompt:
   `.\scripts\install.ps1 -Target "<thư mục dự án này>"` (Windows) hoặc `./scripts/install.sh --target <thư mục dự án này>`.
2. Đọc **toàn văn** file đó bằng công cụ đọc file và làm đúng theo nó.
3. Dùng đầu vào ở trên làm `[PROJECT_NAME]` và `[PROJECT_IDEA]`. Đầu vào trống → chế độ tiếp tục từ `docs/pipeline/PIPELINE_STATE.md`.
4. Nạp skill `engineering-guardrails` và `pipeline-autopilot` trước khi làm bất cứ việc gì khác.

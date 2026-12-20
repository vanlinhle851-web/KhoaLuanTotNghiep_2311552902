---
name: do-issue
description: Lệnh code trọn vẹn một GitHub issue (hoặc một bản nháp issue cục bộ) đến commit và pull request có bằng chứng, theo vòng issue-driven-development. Gõ "/do-issue 12" để làm issue #12, hoặc "/do-issue" để AI đề xuất issue Ready ưu tiên cao nhất. Thuộc step 00 · Foundation.
argument-hint: "<số issue, có thể bỏ trống>"
disable-model-invocation: true
---

# /do-issue

Issue người dùng chọn: $ARGUMENTS

Thực hiện theo thứ tự:

1. Tìm file `step-00-foundation/prompts/02-issue-implementation-loop.md` trong `.claude/pipeline/` của dự án, nếu không có thì trong `~/.claude/pipeline/`. Không tìm thấy → báo lệnh cài `scripts/install.ps1 -Target "<thư mục dự án này>"` và dừng.
2. Đọc **toàn văn** file đó và làm đúng theo nó, với `[ISSUE_NUMBER]` = số issue ở trên (bỏ dấu `#` nếu có). Trống → đề xuất issue Ready ưu tiên cao nhất và chờ xác nhận.
3. Quyền push và mở PR: lấy theo mục "Quyền đã cấp" trong `docs/pipeline/PIPELINE_STATE.md` nếu có; không có file → mặc định **không push**, chỉ commit cục bộ và soạn sẵn nội dung PR.
4. Nạp skill `engineering-guardrails`, `issue-driven-development` và skill chuyên môn phù hợp với nhãn `area:*` của issue.

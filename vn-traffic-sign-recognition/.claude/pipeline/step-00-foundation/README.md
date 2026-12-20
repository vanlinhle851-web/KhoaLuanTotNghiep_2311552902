# Step 00 · Nền tảng & Autopilot (Foundation)

> Điểm khởi động của cả quy trình. Đưa **tên + ý tưởng** cho `/autopilot`, AI tự chạy step 01 → 09. Ngoài ra step này chứa luật làm việc chung, công cụ điều hướng và vòng code theo issue.

| | |
|---|---|
| **Khi nào chạy** | Bắt đầu dự án mới (`/autopilot`), đầu mỗi phiên làm việc (`/pipeline-status`), mỗi lần code một issue (`/do-issue`) |
| **Đầu vào bắt buộc** | Chỉ cần tên dự án + ý tưởng (với `/autopilot`) |
| **Đầu ra** | `docs/pipeline/PIPELINE_STATE.md` (tiến độ), báo cáo từng prompt trong `docs/pipeline/reports/`, pull request cho từng issue |
| **Step trước · sau** | — · [`step-01-discovery-documentation`](../step-01-discovery-documentation/) → |

## ⌨️ Lệnh dùng trong Claude Code

| Lệnh | Làm gì |
|---|---|
| `/autopilot Tên dự án - ý tưởng` | Khởi động và tự chạy step 01 → 09 |
| `/autopilot` | Chạy tiếp từ chỗ đang dở (đọc `PIPELINE_STATE.md`) |
| `/pipeline-status` | Xem dự án đang ở step nào, còn thiếu gì (chỉ đọc) |
| `/run-step 04` | Chạy riêng một step |
| `/do-issue 12` | Code trọn vẹn issue #12 đến pull request |

## 🧠 Prompts

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 0 | [`00-autopilot.md`](prompts/00-autopilot.md) | Từ tên + ý tưởng, tự chạy toàn bộ step 01 → 09, chỉ dừng ở chốt cần con người | `engineering-guardrails`, `pipeline-autopilot`, `project-step-navigator` + skills của từng step |
| 1 | [`01-project-navigator.md`](prompts/01-project-navigator.md) | Khảo sát chỉ đọc, chấm cổng step 01 → 09, đề xuất prompt tiếp theo | `engineering-guardrails`, `project-step-navigator`, `docs-consistency-review` *(tuỳ chọn)* |
| 2 | [`02-issue-implementation-loop.md`](prompts/02-issue-implementation-loop.md) | Code trọn vẹn một issue: test → implement → kiểm tra → commit → PR | `engineering-guardrails`, `issue-driven-development` + skill chuyên môn của step đang chạy |

## 🧩 Skills của step

**Skills chuyên môn** (AI tự nạp khi cần):

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`engineering-guardrails`](skills/engineering-guardrails/SKILL.md) | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong, bảo vệ secrets | **Mọi prompt** trong các thư mục `step-*` và `tracks/` |
| [`pipeline-autopilot`](skills/pipeline-autopilot/SKILL.md) | Điều phối step 01 → 09: file trạng thái, điền placeholder, chốt dừng, tiếp tục phiên | Prompt 0, `/autopilot`, `/run-step` |
| [`project-step-navigator`](skills/project-step-navigator/SKILL.md) | Chấm cổng từng step bằng bằng chứng, chọn điểm vào cho dự án có sẵn | Prompt 0, prompt 1 |
| [`issue-driven-development`](skills/issue-driven-development/SKILL.md) | Vòng một issue → một nhánh → một PR có bằng chứng | Prompt 2, step 05, step 06, sửa lỗi sau step 07 |

**Skills dạng lệnh** (chỉ chạy khi người dùng gõ, có `disable-model-invocation: true`):

| Skill | Lệnh | Gọi prompt |
|---|---|---|
| [`autopilot`](skills/autopilot/SKILL.md) | `/autopilot` | `00-autopilot.md` |
| [`pipeline-status`](skills/pipeline-status/SKILL.md) | `/pipeline-status` | `01-project-navigator.md` |
| [`run-step`](skills/run-step/SKILL.md) | `/run-step NN` | Toàn bộ prompt của step NN |
| [`do-issue`](skills/do-issue/SKILL.md) | `/do-issue N` | `02-issue-implementation-loop.md` |

## 🛑 Autopilot chỉ dừng ở các chốt này

| Chốt | Khi nào |
|---|---|
| **C1 · Khởi động** | Một lượt hỏi duy nhất (≤ 5 câu + cấu hình quyền). Trả lời "OK" là dùng mặc định |
| **C2 · Duyệt** | Chỉ khi chọn chế độ `REVIEW`: dừng sau mỗi step |
| **C3 · Ra bên ngoài** | Cần tạo repo / issue / push mà chưa được cấp quyền |
| **C4 · Tài nguyên lớn** | Tải dữ liệu/model lớn, huấn luyện dài, dịch vụ trả phí |
| **C5 · Deploy** | Đầu step 09, cần thông tin VPS |
| **C6 · Bế tắc** | Cổng step không đạt sau 2 vòng tự sửa |

## 🚀 Cách chạy

1. Cài vào dự án (chạy từ thư mục gốc repo này; thư mục dự án chưa có sẽ được tạo):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an\ten-du-an"
   ```
2. Mở dự án bằng Claude Code:
   ```powershell
   cd "D:\du-an\ten-du-an"
   claude
   ```
3. Gõ `/autopilot Tên dự án - ý tưởng dự án`, trả lời lượt hỏi đầu tiên (hoặc "OK").
4. Phiên bị ngắt hoặc hết bối cảnh → mở lại Claude Code, gõ `/autopilot` để chạy tiếp.

## ✅ Tiêu chí đạt

- [ ] `docs/pipeline/PIPELINE_STATE.md` phản ánh đúng tiến độ, mỗi step có trạng thái cuối và bằng chứng.
- [ ] Bản đồ trạng thái có bằng chứng cho từng step, có đề xuất bước tiếp theo.
- [ ] Mỗi issue hoàn thành có nhánh riêng, PR có `Closes #N` và bảng bằng chứng.

## ⚠️ Lưu ý

- `/pipeline-status` chạy ở chế độ **chỉ đọc**: không sửa file, không cài đặt, không push.
- Không có quyền GitHub thì autopilot vẫn chạy được: issue lưu thành bản nháp trong `issue-drafts/`, lệnh push được ghi sẵn để người dùng tự chạy.
- File [`templates/CLAUDE.pipeline.md`](templates/CLAUDE.pipeline.md) được script cài đặt chèn vào `CLAUDE.md` của dự án, để mỗi phiên Claude Code mới tự biết đọc file trạng thái.

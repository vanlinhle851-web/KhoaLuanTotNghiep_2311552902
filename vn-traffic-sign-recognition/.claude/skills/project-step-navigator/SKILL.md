---
name: project-step-navigator
description: Xác định dự án phần mềm/AI đang ở step nào trong quy trình 01 → 09 dựa trên bằng chứng thực tế (tài liệu docs/, mã nguồn, test, GitHub issue, báo cáo quality gate, tài liệu deploy), chấm từng cổng chuyển step đạt hay chưa, rồi đề xuất đúng prompt và lệnh cài skill tiếp theo. Dùng khi bắt đầu phiên làm việc với một dự án, khi người dùng hỏi "dự án đang tới đâu", "làm gì tiếp", "nên chạy prompt nào", hoặc khi tiếp nhận một dự án đã có sẵn. Thuộc step 00 · Foundation.
---

# Project Step Navigator

> **Step 00 · Foundation** · Dùng trong: `step-00-foundation/prompts/01-project-navigator.md` · Skill liên quan: `engineering-guardrails`, `docs-consistency-review` (step 01)

Trả lời ba câu: **Đang ở đâu? Còn thiếu gì để qua cổng? Chạy prompt nào tiếp theo?** — chỉ dựa trên thứ kiểm tra được, không dựa vào lời kể.

## Khi nào dùng

- Phiên làm việc mới với một dự án (đặc biệt khi AI không nhớ phiên trước).
- Tiếp nhận dự án đã có sẵn (brownfield) để chọn điểm vào phù hợp.
- Trước khi chuyển step, để xác nhận cổng đã đạt.

## Quy trình

0. **Đọc file trạng thái** `docs/pipeline/PIPELINE_STATE.md` nếu có (do `/autopilot` tạo) để biết tiến độ đã ghi. Vẫn phải kiểm chứng bằng bằng chứng ở các bước sau; lệch thì tin bằng chứng và ghi rõ chỗ lệch.
1. **Thu thập bằng chứng — chỉ đọc**, không sửa gì (bash; PowerShell dùng lệnh tương đương):
   ```bash
   git status --short && git log --oneline -10 && git remote -v
   ls docs docs/architecture docs/database docs/reports docs/deployment 2>/dev/null
   ls pyproject.toml requirements*.txt package.json Dockerfile docker-compose*.yml .env.example 2>/dev/null
   ls src app backend frontend tests notebooks configs 2>/dev/null
   gh issue list --state all --limit 200 --json number,state,labels,milestone 2>/dev/null | head -c 2000
   grep -rniE "mock|fake|dummy|hardcode" --include=*.{py,ts,tsx,js} src app backend frontend 2>/dev/null | head -20
   ```
2. **Chấm cổng** từng step theo bảng bên dưới: `ĐẠT` / `MỘT PHẦN` / `CHƯA` / `KHÔNG ÁP DỤNG`, mỗi ô kèm bằng chứng (đường dẫn file, output lệnh).
3. **Xác định step hiện tại** = step thấp nhất có cổng chưa đạt (trừ step `KHÔNG ÁP DỤNG`). Step 05 và 06 có thể song song.
4. **Đề xuất hành động**: prompt cụ thể, lệnh cài skill, đầu vào người dùng cần chuẩn bị, và những việc nhỏ cần làm cho xong cổng hiện tại.
5. **Không tự chạy step tiếp theo** — trình bày đề xuất, chờ người dùng chọn.

## Cổng chuyển step (exit gate rút gọn)

| Step | Cổng đạt khi | Bằng chứng tìm ở |
|---|---|---|
| 01 Discovery & Documentation | Đủ 18 file `docs/00`–`17`, không placeholder, không lỗi Critical mở, người dùng đã duyệt | `docs/`, bảng lỗi kiểm tra chéo |
| 02 Architecture & Design | Sơ đồ cần thiết trong `docs/architecture/`, thiết kế DB trong `docs/database/` (nếu có DB), ADR ghi vào `docs/16` | `docs/architecture/`, `docs/database/`, `docs/16` |
| 03 Project Bootstrap | Cây thư mục khớp `docs/09`, cài đặt được, smoke test + unit test nền pass, `.env.example`, `.gitignore` | `pyproject.toml`/`package.json`, `tests/`, output test |
| 04 Issue Planning | Labels, milestones, issues có truy vết `FR`/`NFR`, không trùng lặp | `gh issue list`, `gh label list` |
| 05 AI Model Development | Baseline + model chọn có kết quả thật, model card, inference interface theo `docs/13` | `docs/07` (kết quả thực tế), model card, thư mục experiments |
| 06 Business Implementation | `docs/business/` đầy đủ; mọi module trong `MODULE_PLAN.md` đạt cổng module; mọi `FR` Must chạy end-to-end với dữ liệu thật; `UAT_REPORT.md` ĐẠT hoặc ĐẠT CÓ ĐIỀU KIỆN | `docs/business/MODULE_PLAN.md`, `modules/MOD-xx-*.md`, `BR_COVERAGE.md`, `UAT_REPORT.md`, test integration/E2E, grep mock |
| 07 Testing & Quality | Báo cáo quality gate kết luận GO hoặc GO có điều kiện | `docs/reports/quality-gate-*.md` |
| 08 README & Publishing | README phản ánh đúng dự án, LICENSE, repo trên GitHub đúng visibility | `README.md`, `gh repo view --json visibility,url` |
| 09 Deployment & Operations | Ứng dụng chạy trên server, health check pass, rollback đã thử, runbook đầy đủ | `docs/deployment/VPS_OPERATIONS.md`, `docs/15` |

## Điểm vào cho dự án đã có sẵn

| Tình trạng dự án | Bắt đầu từ |
|---|---|
| Chỉ có ý tưởng | Step 01 |
| Có code nhưng không có tài liệu | Step 01 (ở chế độ tài liệu hoá hiện trạng) → 02 |
| Có UI đẹp nhưng nút chưa chạy, dữ liệu giả | Step 02 → step 06 (prompt `01-business-analysis` → `02-module-slicing-plan` → `07-business-logic-end-to-end` để audit, rồi vòng module lấp khoảng trống) |
| Có code, có tài liệu, chưa có issue | Step 04 |
| Chạy được, sắp đưa lên server | Step 07 → 08 → 09 |

## Mẫu báo cáo

```markdown
## Bản đồ trạng thái dự án — <tên> — <YYYY-MM-DD>

| Step | Cổng | Bằng chứng | Còn thiếu |
|---|---|---|---|
| 01 | ĐẠT | docs/ đủ 18 file, bảng lỗi không còn Critical | — |
| 02 | MỘT PHẦN | Có docs/architecture/, chưa có docs/database/ | Thiết kế DB |
| 03 | CHƯA | Chưa có pyproject.toml | Toàn bộ |

**Step hiện tại:** 02 · Architecture & Design
**Prompt đề xuất:** `step-02-architecture-design/prompts/02-database-architecture.md`
**Cài skill:** `.\scripts\install.ps1 -Target "<đường dẫn dự án>" -Steps 01,02`
**Người dùng cần chuẩn bị:** <...>
**Rủi ro nếu bỏ qua cổng:** <...>
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Tin README ghi "đã xong" | Kiểm tra file, chạy lệnh, xem issue thật |
| Nhảy thẳng sang code vì người dùng sốt ruột | Nêu rủi ro bỏ cổng, để người dùng quyết |
| Đánh `ĐẠT` cho step có tài liệu nhưng toàn placeholder | Kiểm tra nội dung, không chỉ kiểm tra file tồn tại |
| Bắt dự án không có AI đi qua step 05 | Đánh `KHÔNG ÁP DỤNG` kèm lý do |

## Đầu ra & tiêu chí đạt

- [ ] Bảng trạng thái 01 → 09, mỗi ô có bằng chứng.
- [ ] Xác định đúng một step hiện tại (hoặc 05 ∥ 06).
- [ ] Đề xuất prompt + lệnh cài skill + đầu vào cần chuẩn bị.
- [ ] Không có thay đổi nào trên dự án trong quá trình đánh giá.

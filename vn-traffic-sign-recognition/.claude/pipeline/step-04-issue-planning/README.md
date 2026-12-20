# Step 04 · Lập kế hoạch GitHub Issues (Issue Planning)

> Biến bộ tài liệu đã duyệt thành hệ thống GitHub Issues có truy vết, dependency và tiêu chí nghiệm thu đo được — mỗi issue là một đơn vị việc có thể làm, kiểm chứng và review độc lập.

| | |
|---|---|
| **Khi nào chạy** | Sau khi tài liệu (step 01–02) đã duyệt và codebase đã có khung (step 03); trước khi bắt đầu code tính năng |
| **Đầu vào bắt buộc** | `docs/00` → `docs/17` (nhất là `FR`/`NFR` trong `docs/01`, milestone M0 → M8 trong `docs/10`), repository GitHub đã tồn tại, `gh` đã đăng nhập nếu muốn tạo issue thật |
| **Đầu ra** | `docs/project-management/*` (truy vết, milestone, governance), `issue-drafts/` (snapshot, bản nháp, plan, execution report), label + milestone + issue trên GitHub, `.github/ISSUE_TEMPLATE/*` khi hữu ích |
| **Step trước · sau** | ← [`step-03-project-bootstrap`](../step-03-project-bootstrap/) · [`step-05-ai-model-development`](../step-05-ai-model-development/) và [`step-06-business-implementation`](../step-06-business-implementation/) → |

## 🗺️ Luồng làm việc

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    A([📚 docs/ đã duyệt]) --> B[🔗 Ma trận truy vết<br/>work-breakdown-structure]
    B --> C[🧱 WBS: workstream → epic → issue<br/>dependency · critical path]
    C --> D[📝 Bản nháp issue 14 mục<br/>github-issue-authoring]
    D --> E[🧪 Dry-run plan.md + lint]
    E --> F{👤 Duyệt?}
    F -- Sửa --> D
    F -- Đồng ý --> G[🚀 Tạo label → milestone → issue<br/>idempotent]
    G --> H([✅ Đối chiếu + execution report])

    classDef start fill:#3BB8C3,stroke:#0E4A63,stroke-width:2px,color:#0E4A63
    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    classDef ask fill:#FFE2B3,stroke:#F28C1B,color:#0E4A63
    class A start
    class H done
    class F ask
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-github-issue-engineering.md`](prompts/01-github-issue-engineering.md) | Kiểm kê tài liệu → truy vết → WBS → taxonomy, label, milestone → soạn issue → QA → tạo trên GitHub → báo cáo bàn giao | `engineering-guardrails`, `work-breakdown-structure`, `github-issue-authoring` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`work-breakdown-structure`](skills/work-breakdown-structure/SKILL.md) | `FR`/`NFR` + milestone `docs/10` → workstream → epic → issue; độ hạt; dependency; ma trận truy vết; chống trùng; định tuyến issue sang step thực thi | Section 4, 5, 10, 11 của prompt |
| [`github-issue-authoring`](skills/github-issue-authoring/SKILL.md) | Điều kiện tiên quyết `gh`, snapshot, bản nháp đúng 14 mục, dry-run, duyệt, lệnh `gh` idempotent, đối chiếu | Section 3, 6–9, 12–15, 18–19 của prompt |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 04`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 04
   ```
   `step-00-foundation` luôn được cài kèm.
2. Ở dự án đích, kiểm tra GitHub CLI:
   ```powershell
   gh auth status
   gh repo view --json nameWithOwner,visibility,hasIssuesEnabled
   ```
   Chưa có repo trên GitHub → tạo trước (ví dụ `gh repo create <ten-repo> --private --source=. --push`) hoặc chạy prompt ở chế độ **A/B** để chỉ tạo bản nháp.
3. Mở dự án đích bằng Claude Code, copy toàn bộ [`01-github-issue-engineering.md`](prompts/01-github-issue-engineering.md) và dán vào.
4. Đọc báo cáo kiểm kê, ma trận truy vết và `issue-drafts/plan.md`. **Duyệt rõ ràng** trước khi AI tạo hàng loạt issue.
5. Sau khi tạo xong: kiểm tra `issue-drafts/execution-report.md`, bắt đầu từ issue được đề xuất làm đầu tiên bằng prompt [`02-issue-implementation-loop.md`](../step-00-foundation/prompts/02-issue-implementation-loop.md) của step 00.

> [!TIP]
> Chạy lại prompt sau khi tài liệu thay đổi là an toàn: skill `github-issue-authoring` kiểm tra label, milestone, issue đã có trước khi tạo nên không sinh bản trùng.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Ma trận truy vết: mọi requirement Must có ít nhất một issue; requirement còn lại có trạng thái rõ (hoãn / cần quyết định).
- [ ] Milestone trên GitHub khớp `docs/10`, không có bộ milestone song song.
- [ ] Mọi issue qua checklist Definition of Ready (14 mục, nguồn requirement, nghiệm thu đo được, dependency thật).
- [ ] Đồ thị dependency không có vòng; critical path và việc song song được chỉ ra.
- [ ] `execution-report.md` khớp với GitHub (bảng `D-xxx → #N → URL`), hoặc nêu rõ là mới ở dạng bản nháp.
- [ ] Đã xác định issue đầu tiên cần làm và lý do.

## ⚠️ Lưu ý

- Prompt **cấm** đóng, xoá hay sửa issue không liên quan, và cấm báo "đã tạo" khi mới có bản nháp.
- Không đưa secrets, dữ liệu cá nhân vào body issue.
- Issue được định tuyến sang step thực thi theo label: `area:data`/`area:model` → step 05 · `area:frontend`/`area:backend`/`area:api` → step 06 · `area:testing` → step 07 · `area:deployment` → step 09.

# Step 03 · Dựng khung dự án (Project Bootstrap)

> Chuyển tài liệu đã duyệt thành một codebase tối giản nhưng chạy được, có môi trường tái lập và test nền tảng pass — nền móng cho mọi issue phía sau.

| | |
|---|---|
| **Khi nào chạy** | Sau khi `docs/` (step 01) và kiến trúc/database (step 02) đã được duyệt; hoặc khi repo hiện có lộn xộn, cần chuẩn hoá lại khung |
| **Đầu vào bắt buộc** | `README.md`, `docs/08_environment_and_setup.md`, `docs/09_codebase_structure.md`, `docs/10_implementation_roadmap.md` (milestone M1); `docs/architecture/`, `docs/database/` nếu có |
| **Đầu ra** | Cây thư mục khớp `docs/09`, `pyproject.toml`/`package.json`, `.gitignore`, `.env.example`, module config/logging/paths/errors, entry point, `scripts/check_env.py`, `tests/` pass, `docs/08` cập nhật phiên bản thật |
| **Step trước · sau** | ← [`step-02-architecture-design`](../step-02-architecture-design/) · [`step-04-issue-planning`](../step-04-issue-planning/) → |

## 🗺️ Luồng bên trong step

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    A[🔎 A · Kiểm tra repo<br/>environment-verification] --> B[🏗️ B · Skeleton<br/>project-scaffolding]
    B --> C[🐍 C · Môi trường<br/>environment-verification]
    C --> D[🧱 D · Module nền tảng<br/>project-scaffolding]
    D --> E{🧪 E · Kiểm thử}
    E -- Lỗi --> D
    E -- Pass --> F([📦 F · Bàn giao])

    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    class F done
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-implementation-bootstrap.md`](prompts/01-implementation-bootstrap.md) | Giai đoạn A → F: kiểm tra repo, tạo skeleton, chuẩn bị môi trường, module nền tảng, kiểm thử, bàn giao | `engineering-guardrails`, `environment-verification`, `project-scaffolding` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`project-scaffolding`](skills/project-scaffolding/SKILL.md) | Cây thư mục theo `docs/09`, src layout, config/logging/paths/errors, `.gitignore`, `.env.example`; khuôn cho AI pipeline / API / web; không tạo module rỗng | Giai đoạn B, D |
| [`environment-verification`](skills/environment-verification/SKILL.md) | Nhận diện OS/shell, venv (PowerShell + bash), GPU/CUDA, import check, `pip check`, smoke test, ghi phiên bản vào `docs/08` | Giai đoạn A, C, E; dùng lại ở step 05–07 |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 03`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 03
   ```
   `step-00-foundation` luôn được cài kèm.
2. Mở dự án đích bằng Claude Code, dán [`01-implementation-bootstrap.md`](prompts/01-implementation-bootstrap.md). Không cần điền placeholder — prompt đọc `README.md` và `docs/`.
3. Cho phép AI chạy lệnh tạo `.venv` và cài dependency khi được hỏi (hoặc tự chạy lệnh AI đưa ra).
4. Đọc báo cáo bàn giao: file đã tạo/sửa, lệnh setup, lệnh chạy, lệnh test, **kết quả test thật**, phần còn thiếu.
5. Đưa repo lên GitHub ở chế độ **private** để step 04 tạo issue:
   ```powershell
   git init -b main; git add -A; git status --short   # rà lại, không có .env / dữ liệu
   git commit -m "🏗️ Bootstrap skeleton theo docs/09"
   gh repo create <ten-repo> --private --source=. --remote=origin --push
   ```
   Nếu repo đã có remote, chỉ commit và push. Quy trình đẩy an toàn đầy đủ (rà secrets, xác minh visibility) nằm trong skill [`github-publishing`](../step-08-readme-publishing/skills/github-publishing/SKILL.md) của step 08.

> [!TIP]
> Máy không có GPU vẫn bootstrap được: skill `environment-verification` ghi "CPU only" và đánh dấu phần GPU trong `docs/08` là cần xác minh trên máy huấn luyện.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Cấu trúc thư mục khớp `docs/09`; mọi chỗ lệch đã được giải thích hoặc ghi ADR.
- [ ] `.venv` tạo được, dependency cài từ file khai báo, `pip check` sạch.
- [ ] Import package, unit test, smoke test pass — có output làm bằng chứng.
- [ ] Không có secrets, đường dẫn máy cá nhân, dữ liệu hay model weights trong Git.
- [ ] Không có module rỗng / `pass` / TODO không gắn issue hoặc lý do.
- [ ] `docs/08` có bảng môi trường đã xác minh, lệnh cho cả PowerShell và bash.
- [ ] Repo đã có trên GitHub (private) để step 04 tạo issue.

## ⚠️ Lưu ý

- Step này **chỉ** dựng nền tảng (milestone M1). Không triển khai pipeline training, giao diện hoàn chỉnh hay deployment phức tạp — đó là việc của step 05, 06, 09.
- Không cho AI tải model/dataset dung lượng lớn hoặc nâng cấp package hàng loạt khi chưa đồng ý.

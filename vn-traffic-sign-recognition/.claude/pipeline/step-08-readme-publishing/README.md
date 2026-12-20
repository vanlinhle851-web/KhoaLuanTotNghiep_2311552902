# Step 08 · README & Xuất bản GitHub (README & Publishing)

> Đóng gói "bộ mặt" của dự án: README đẹp, có hình động, sơ đồ, thương hiệu và chữ ký tác giả, rồi đưa lên GitHub an toàn, có xác minh.

| | |
|---|---|
| **Khi nào chạy** | Sau khi dự án qua quality gate ở step 07; hoặc bất cứ lúc nào cần làm mới README và đẩy thay đổi lên GitHub |
| **Đầu vào bắt buộc** | Dự án có nội dung thật (code, `docs/`), file logo tác giả, `gh` đã đăng nhập, tên repo, visibility, ngôn ngữ README, giấy phép (để trống thì dùng mặc định: PRIVATE, Tiếng Việt, All Rights Reserved) |
| **Đầu ra** | `README.md`, `assets/banner.svg`, `assets/workflow.svg`, `assets/signature.svg`, `LICENSE`, `.gitignore`, repository GitHub đã xác minh visibility và topics |
| **Step trước · sau** | ← [`step-07-testing-quality`](../step-07-testing-quality/) · [`step-09-deployment-operations`](../step-09-deployment-operations/) → |

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-readme-generator.md`](prompts/01-readme-generator.md) | Khảo sát dự án → tạo 3 SVG động → render kiểm tra → viết README → LICENSE, `.gitignore` → đẩy lên GitHub | `engineering-guardrails`, `author-brand-kit`, `animated-svg-assets`, `github-publishing` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`author-brand-kit`](skills/author-brand-kit/SKILL.md) | Thông tin tác giả, bảng màu, logo, badge, theme Mermaid, khối Tác giả, mẫu [LICENSE](skills/author-brand-kit/templates/LICENSE-all-rights-reserved.md) song ngữ | Mục 2, bước 4–5 |
| [`animated-svg-assets`](skills/animated-svg-assets/SKILL.md) | SVG động chỉ dùng SMIL, ước lượng độ rộng chữ, render PNG bằng Chrome/Edge headless để soi | Bước 2–3 |
| [`github-publishing`](skills/github-publishing/SKILL.md) | Kiểm tra `gh`/`git config`, rà secrets và file lớn, commit, tạo repo hoặc push remote có sẵn, xác minh visibility | Bước 1, 5–6; dùng lại khi step 04 cần repo trên GitHub |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 08`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 08
   ```
   `step-00-foundation` luôn được cài kèm.
2. Kiểm tra trước trên máy: `gh auth status` đã đăng nhập; có Chrome hoặc Edge để render SVG kiểm tra.
3. Mở dự án đích bằng Claude Code, copy toàn bộ [`01-readme-generator.md`](prompts/01-readme-generator.md), điền mục **3. THÔNG TIN DỰ ÁN** rồi dán vào.
4. Xem danh sách file nhạy cảm / file rỗng AI báo trước khi commit, xác nhận rồi mới cho đẩy lên GitHub.
5. Đọc báo cáo cuối: link repo, visibility đã xác minh, danh sách file, các hình và sơ đồ trong README.

> [!TIP]
> Repo đã có trên GitHub từ step 04: prompt tự nhận ra remote có sẵn và chỉ commit + push, không tạo repo mới.

## ✅ Tiêu chí qua step (exit gate)

- [ ] README chỉ chứa thông tin có thật; phần chưa xong ghi "Đang phát triển".
- [ ] Mọi link nội bộ trỏ đúng file tồn tại; số liệu trong biểu đồ đếm từ dự án thật.
- [ ] 3 SVG đã render PNG và soi: không chữ đè, không tràn mép, đủ dấu tiếng Việt.
- [ ] Màu, badge, khối Tác giả đúng `author-brand-kit`; `LICENSE` khớp giấy phép đã chọn.
- [ ] Không có secret hay file > 50 MB trong commit; không dùng `--force`.
- [ ] Link repository và visibility đã xác minh bằng `gh repo view`.

## ⚠️ Lưu ý

- Font hệ thống hiển thị khác nhau giữa Windows, macOS, Linux; chữ ký viết tay có thể đổi kiểu chữ theo máy người xem.
- GitHub bỏ thuộc tính `style` trong HTML của README, nên logo bo góc phải được làm sẵn trong file ảnh.
- Đổi visibility sang public là thao tác ra bên ngoài: AI phải hỏi trước, kể cả khi đã được giao "đẩy lên GitHub".

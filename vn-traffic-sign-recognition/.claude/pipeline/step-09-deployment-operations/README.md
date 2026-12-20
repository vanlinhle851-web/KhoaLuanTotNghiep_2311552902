# Step 09 · Triển khai & Vận hành (Deployment & Operations)

> Đưa dự án lên VPS Ubuntu an toàn, chạy ổn định, có health check, rollback và backup **đã thử**, kèm tài liệu vận hành mà người khác làm theo được.

| | |
|---|---|
| **Khi nào chạy** | Sau khi dự án qua quality gate (step 07) và đã có trên GitHub (step 08); mỗi lần cập nhật phiên bản lên server |
| **Đầu vào bắt buộc** | `docs/08`, `docs/12`, `docs/15`, `.env.example`, lệnh khởi chạy thật, thông tin VPS (IP/domain, user SSH, thư mục, cổng), quyền SSH bằng key |
| **Đầu ra** | Ứng dụng chạy bằng systemd / Docker / tmux, `docs/deployment/VPS_OPERATIONS.md`, `docs/12`, `docs/15`, `docs/17` cập nhật, bản ghi phát hành |
| **Step trước · sau** | ← [`step-08-readme-publishing`](../step-08-readme-publishing/) · tính năng mới: quay lại [`step-00-foundation`](../step-00-foundation/) → [`step-06-business-implementation`](../step-06-business-implementation/) |

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-vps-deployment.md`](prompts/01-vps-deployment.md) | Khảo sát server chỉ đọc → kế hoạch (chờ duyệt) → chuẩn bị → triển khai → systemd/tmux → firewall, proxy, HTTPS → health check + thử rollback → tài liệu vận hành | `engineering-guardrails`, `vps-ubuntu-deployment`, `operations-runbook` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`vps-ubuntu-deployment`](skills/vps-ubuntu-deployment/SKILL.md) | Khảo sát, chuẩn bị user/runtime/env, triển khai theo commit, systemd unit mẫu, SSH/ufw đúng thứ tự, Nginx + HTTPS, điền [template vận hành](skills/vps-ubuntu-deployment/templates/vps-ubuntu-deployment-guide.md) | Giai đoạn A → F, H |
| [`operations-runbook`](skills/operations-runbook/SKILL.md) | Health check 4 tầng, log, giám sát tài nguyên, backup + thử restore, rollback, xử lý sự cố theo khuôn `docs/15` | Giai đoạn G, H; dùng tiếp khi vận hành |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 09`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 09
   ```
   `step-00-foundation` luôn được cài kèm. Template vận hành nằm sẵn trong skill `vps-ubuntu-deployment`.
2. Kiểm tra SSH bằng key từ máy cá nhân: `ssh <SSH_USER>@<VPS_IP_OR_DOMAIN>`.
3. Mở dự án đích bằng Claude Code, copy toàn bộ [`01-vps-deployment.md`](prompts/01-vps-deployment.md), điền mục **2. THÔNG TIN ĐẦU VÀO** (không điền mật khẩu, token) rồi dán vào.
4. AI khảo sát server chỉ đọc và dừng ở **kế hoạch triển khai**. Đọc kỹ danh sách lệnh thay đổi server rồi mới duyệt.
5. Nếu AI không có quyền SSH trực tiếp: chạy từng nhóm lệnh AI soạn và dán output lại.
6. Tự điền giá trị secrets vào file `.env` trên server khi được hướng dẫn.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Kế hoạch triển khai được duyệt trước mọi thay đổi trên server.
- [ ] Health check nội bộ, bên ngoài và một request chức năng thật đều đạt.
- [ ] Dịch vụ tự chạy lại sau `restart` (và sau reboot nếu yêu cầu); không có tiến trình trùng.
- [ ] Firewall chỉ mở cổng cần thiết, SSH vẫn đăng nhập được.
- [ ] Rollback đã thử thật; backup đã thử restore.
- [ ] `docs/deployment/VPS_OPERATIONS.md` không còn placeholder; không chứa secret.

## ⚠️ Lưu ý

- Luôn `ufw allow OpenSSH` **trước** `ufw enable`, và thử đăng nhập bằng key ở phiên thứ hai trước khi tắt đăng nhập bằng mật khẩu, để không tự khoá mình khỏi server.
- `tmux` chỉ hợp cho demo: không tự chạy lại sau reboot hay khi crash. Production dùng `systemd` hoặc Docker Compose có restart policy.
- Dự án có migration database: rollback code chưa đủ nếu schema đã đổi; cần migration down hoặc backup chụp ngay trước khi deploy.

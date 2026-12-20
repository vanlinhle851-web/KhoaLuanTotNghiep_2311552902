---
name: vps-ubuntu-deployment
description: Triển khai ứng dụng (Python, Node, Docker, dịch vụ AI) lên VPS Ubuntu an toàn và tái lập được — khảo sát server chỉ đọc, chuẩn bị user/thư mục/runtime/biến môi trường, git clone hoặc cập nhật theo commit, chạy bằng systemd hoặc tmux, khoá SSH và ufw đúng thứ tự, reverse proxy + HTTPS, rồi điền template hướng dẫn vận hành có sẵn thành docs/deployment/VPS_OPERATIONS.md. Dùng khi đưa dự án lên VPS, cập nhật phiên bản trên server, viết systemd unit, cấu hình firewall/Nginx, hoặc viết tài liệu vận hành VPS. Thuộc step 09 · Deployment & Operations.
---

# VPS Ubuntu Deployment

> **Step 09 · Deployment & Operations** · Dùng trong: `prompts/01-vps-deployment.md` (giai đoạn A → F và H) · Skill liên quan: `engineering-guardrails`, `operations-runbook`

Template gốc: [`templates/vps-ubuntu-deployment-guide.md`](templates/vps-ubuntu-deployment-guide.md) — hướng dẫn vận hành tổng quát (SSH, môi trường, tmux, systemd, log, mạng, backup, checklist). Skill này hướng dẫn **cách triển khai** và **cách điền template** cho từng dự án.

## Khi nào dùng

- Lần đầu đưa dự án lên VPS Ubuntu.
- Cập nhật phiên bản mới lên server đang chạy.
- Viết systemd unit, cấu hình ufw, Nginx, HTTPS.
- Tạo tài liệu vận hành `docs/deployment/VPS_OPERATIONS.md`.

## Đầu vào cần có

`docs/08_environment_and_setup.md` (runtime, phiên bản), `docs/12_deployment_and_mlops.md` (cách đóng gói, nơi lưu model/dữ liệu), `.env.example`, lệnh khởi chạy thật, thông tin VPS (bảng mục 1 của template).

## Quy trình

1. **Khảo sát chỉ đọc** (dùng mục 3, 6, 9, 10 của template):
   ```bash
   hostname; lsb_release -a; nproc; free -h; df -h; uptime
   python3 --version; node --version; docker --version; nginx -v   # lệnh nào lỗi = chưa cài
   sudo ss -lntup; systemctl --failed --no-pager; sudo ufw status verbose
   nvidia-smi                                                        # chỉ khi dự án cần GPU
   ```
2. **Lập kế hoạch và xin duyệt**: danh sách lệnh thay đổi server, commit sẽ triển khai, commit hiện tại, backup, rollback.
3. **Chuẩn bị**:
   ```bash
   sudo adduser --system --group --home <PROJECT_DIR> <SERVICE_USER>
   sudo mkdir -p <PROJECT_DIR> && sudo chown <SERVICE_USER>:<SERVICE_USER> <PROJECT_DIR>
   ```
   File biến môi trường: tạo từ `.env.example`, người dùng tự điền giá trị trên server.
   ```bash
   sudo install -o <SERVICE_USER> -g <SERVICE_USER> -m 600 /dev/null <PROJECT_DIR>/.env
   ```
4. **Triển khai mã nguồn**:
   - Lần đầu: `sudo -u <SERVICE_USER> git clone --branch <BRANCH_OR_TAG> <REPO_URL> <PROJECT_DIR>/app`
   - Cập nhật: `git -C <PROJECT_DIR>/app rev-parse HEAD` (ghi lại để rollback) → `git fetch --tags` → `git checkout <COMMIT_OR_TAG>`.
   - Repo private: dùng deploy key chỉ đọc cho riêng repo đó, không dùng token cá nhân của tác giả trên server.
   - Dependency theo đúng công cụ dự án (mục 5 của template): Python `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` (hoặc uv/Poetry), Node `npm ci`, Docker `docker compose config` rồi `docker compose up -d --build`.
5. **Quản lý tiến trình** (mục 7–8 của template): production dùng systemd (mẫu bên dưới); demo dùng tmux.
6. **Mạng và bảo mật**: checklist SSH/ufw bên dưới; reverse proxy khi có web/API công khai.
7. **Kiểm tra** bằng `operations-runbook` (health check, restart, rollback).
8. **Điền template** thành `docs/deployment/VPS_OPERATIONS.md` (hướng dẫn bên dưới).

## Mẫu systemd unit

```ini
# /etc/systemd/system/<SERVICE_NAME>.service
[Unit]
Description=<PROJECT_NAME> service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=<SERVICE_USER>
Group=<SERVICE_USER>
WorkingDirectory=<PROJECT_DIR>/app
EnvironmentFile=<PROJECT_DIR>/.env
ExecStart=<PROJECT_DIR>/app/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port <APP_PORT>
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full

[Install]
WantedBy=multi-user.target
```

`ExecStart` ở trên là **ví dụ** cho FastAPI; thay bằng lệnh khởi chạy thật của dự án, luôn dùng đường dẫn tuyệt đối tới executable trong venv. Kiểm tra: `sudo systemd-analyze verify /etc/systemd/system/<SERVICE_NAME>.service` → `daemon-reload` → `enable --now`.

## Checklist bảo mật SSH và firewall (đúng thứ tự)

- [ ] Đăng nhập được bằng SSH key (`ssh -i <key> <SSH_USER>@<VPS>`), đã thử ở **phiên thứ hai** trong khi phiên cũ vẫn mở.
- [ ] Chỉ sau đó mới cân nhắc `PasswordAuthentication no`, `PermitRootLogin no` trong `/etc/ssh/sshd_config`; kiểm tra `sudo sshd -t` trước `sudo systemctl reload ssh`.
- [ ] `sudo ufw allow OpenSSH` **trước** `sudo ufw enable`.
- [ ] Chỉ mở cổng cần: `sudo ufw allow 80/tcp`, `sudo ufw allow 443/tcp` khi có reverse proxy. Cổng ứng dụng nội bộ và database **không** mở ra Internet.
- [ ] Kiểm tra cả firewall/security group của nhà cung cấp VPS.
- [ ] Ứng dụng chạy bằng user dịch vụ, không phải `root`; file `.env` quyền `600`.

## Reverse proxy Nginx (khi có web/API công khai)

```nginx
# /etc/nginx/sites-available/<PROJECT_NAME>
server {
    listen 80;
    server_name <DOMAIN>;
    client_max_body_size 20M;   # chỉnh theo kích thước upload thật trong docs/13
    location / {
        proxy_pass http://127.0.0.1:<APP_PORT>;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

`sudo ln -s /etc/nginx/sites-available/<PROJECT_NAME> /etc/nginx/sites-enabled/` → `sudo nginx -t` → `sudo systemctl reload nginx`. HTTPS: kiểm tra DNS trỏ đúng IP (`dig +short <DOMAIN>`), rồi cài chứng chỉ theo hướng dẫn chính thức của Certbot cho Nginx trên Ubuntu (xác minh lệnh cài tại trang chính thức trước khi chạy); kiểm tra gia hạn tự động bằng `sudo certbot renew --dry-run`.

## Điền template thành `docs/deployment/VPS_OPERATIONS.md`

1. Copy template vào dự án đích, đổi tiêu đề thành "Hướng dẫn vận hành <PROJECT_NAME> trên VPS".
2. Mục 1: điền giá trị thật cho mọi dòng. Secrets → ghi **vị trí** file (`<PROJECT_DIR>/.env`, quyền 600), không ghi giá trị.
3. Mục 5: giữ đúng **một** công nghệ dự án dùng, xoá các mục không áp dụng.
4. Mục 7–8: giữ cơ chế đã chọn; dán unit file thật (không chứa secret).
5. Thêm mục "Cập nhật phiên bản" và "Rollback" với lệnh thật (lấy từ `operations-runbook`).
6. Mục 12: đánh dấu checklist theo bằng chứng thật.
7. Rà lại: `grep -n '<[A-Z_]*>' docs/deployment/VPS_OPERATIONS.md` không còn placeholder.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `ufw enable` trước khi allow SSH → mất kết nối | `ufw allow OpenSSH` trước, kiểm tra `ufw status` |
| Tắt mật khẩu SSH khi key chưa thử | Thử key ở phiên thứ hai trước |
| `ExecStart=source .venv/bin/activate && python …` | Gọi thẳng `<PROJECT_DIR>/app/.venv/bin/python` |
| Bật systemd khi bản tmux vẫn đang chạy | Dừng bản cũ, kiểm tra `pgrep`/`ss` trước |
| App lắng nghe `0.0.0.0` và mở cổng app ra ngoài | Lắng nghe `127.0.0.1`, đi qua reverse proxy |
| Token GitHub cá nhân lưu trên server | Deploy key chỉ đọc cho riêng repo |
| Ghi mật khẩu DB vào VPS_OPERATIONS.md | Ghi vị trí file env và người giữ secret |

## Đầu ra & tiêu chí đạt

- [ ] Bảng khảo sát server và kế hoạch đã duyệt.
- [ ] Ứng dụng chạy bằng user dịch vụ, qua systemd/Docker (production) hoặc tmux (demo, có ghi hạn chế).
- [ ] SSH và firewall cấu hình đúng thứ tự, vẫn đăng nhập được.
- [ ] Không secret trong Git, unit file, tài liệu.
- [ ] `docs/deployment/VPS_OPERATIONS.md` điền đầy đủ, không còn placeholder.

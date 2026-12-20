# Hướng dẫn vận hành VN-TSR (demo Windows và VPS Ubuntu)

> Step 09 · OPS-01 · Cập nhật: 2026-12-06 · Liên quan: [docs/08](../08_environment_and_setup.md), [docs/12](../12_deployment_and_mlops.md), [docs/15](../15_troubleshooting_and_operations.md), [docs/16 ADR-026](../16_architecture_decision_records.md)
>
> **Hai phần, hai mức độ:**
> - **Phần A, demo trên laptop Windows:** đã chạy thật, có số đo (`[ĐÃ XÁC MINH]`).
> - **Phần B, VPS Ubuntu:** là **đề xuất** (`[ĐỀ XUẤT]`). Chưa có VPS, domain hay quyền truy cập, nên **chưa có lệnh nào chạy trên server**. Các giá trị còn để dạng `<...>` (IP, domain, repo) sẽ điền khi được cấp.

---

## Phần A · Demo trên Windows `[ĐÃ XÁC MINH]`

### A1. Cấu hình

| Mục | Giá trị |
|---|---|
| Máy | Laptop Windows 11, NVIDIA GeForce RTX 3050 Laptop GPU 4 GB, Python 3.11.9 |
| Thư mục dự án | thư mục gốc của repo (chứa `scripts/start.cmd`) |
| Lệnh khởi chạy | `scripts\start.cmd` (bọc `scripts/start.ps1`) |
| Cổng | `127.0.0.1:8000` (đổi bằng `-Port`) |
| Cấu hình | `.env` ở gốc repo (tạo từ `.env.example`, không commit) |
| Dữ liệu ứng dụng | `backend/storage/` (SQLite `vntsr.db` + `uploads/`) |
| Cách quản lý tiến trình | Một tiến trình trong cửa sổ dòng lệnh; dừng bằng Ctrl+C |

### A2. Khởi động một lệnh (NFR-009)

```powershell
scripts\start.cmd                   # mở trình duyệt khi sẵn sàng
scripts\start.cmd -Device cpu       # ép CPU, ví dụ khi GPU đang huấn luyện
scripts\start.cmd -Port 8080 -NoBrowser
scripts\start.cmd -Rebuild          # build lại giao diện trước (cần frontend\node_modules)
```

Script làm theo thứ tự:
1. Tìm Python: ưu tiên `.venv`, sau đó `python` trên PATH. Kiểm tra phiên bản ≥ 3.11 và đã có `uvicorn`, `fastapi`.
2. Nếu cổng đã có VN-TSR chạy (health trả `ok`), chỉ mở trình duyệt và **không chạy bản thứ hai**. Nếu cổng bị chương trình khác chiếm, báo PID rồi dừng.
3. Cảnh báo nếu thiếu `.env`, `frontend/dist` hoặc `registry.json`.
4. Chạy `uvicorn backend.app.main:app` (một worker), chờ `/api/v1/health` tối đa 60 giây, in thời gian sẵn sàng và mở trình duyệt.

Script không tải gì từ Internet, nên dùng được khi demo không có mạng.

**Số đo ngày 2026-12-06** (CPU, trong lúc GPU và CPU đang huấn luyện E03, mỗi lần dùng CSDL mới):

| Lần | Script tự đo (từ lúc bật uvicorn tới health `ok`) | Đo từ ngoài (từ lúc gõ lệnh tới health 200) |
|---|---:|---:|
| 1 | 10,15 s | 15,82 s |
| 2 | 10,50 s | 15,84 s |
| 3 | 10,06 s | 14,94 s |

Tất cả dưới ngưỡng 60 s của NFR-009. Chạy lại khi VN-TSR đang chạy: script in "đã chạy sẵn", thoát mã 0, vẫn chỉ có một tiến trình lắng nghe cổng.

### A3. Vận hành hằng ngày

| Việc | Lệnh |
|---|---|
| Xem trạng thái | `curl http://127.0.0.1:8000/api/v1/health` (trả `status`, `db`, `device`, `models`, `models_loaded`) |
| Xem log | Log hiện ngay trong cửa sổ chạy script; mỗi request `/api/*` có một dòng JSON `vntsr.access` kèm `request_id` |
| Dừng | Ctrl+C trong cửa sổ chạy script |
| Sao lưu | `python scripts/backup_db.py backup` → `backups/<thời điểm>/` |
| Kiểm tra bản sao lưu | `python scripts/backup_db.py verify backups/<thư mục>` |
| Khôi phục | Dừng backend → `python scripts/backup_db.py restore backups/<thư mục>` |
| Rollback model | Trang Quản trị (MOD-08): đặt lại model mặc định trước đó |
| Rollback mã | Xem A4 |

### A4. Diễn tập rollback và khôi phục (2026-12-06)

**Rollback mã nguồn.** Dùng `git worktree` nên không đụng thư mục đang chạy hàng đợi huấn luyện.

| Bước | Kết quả |
|---|---|
| `git worktree add --detach <thư mục tạm> 6d40ae8^` (bản `fe97b09`, trước middleware giới hạn kích thước) | 2,33 s |
| Chạy bản cũ (CSDL tạm, CPU) | health `ok` sau 10,52 s; đăng nhập `demo` được; POST 12 MB không token → **400** (bản cũ phân tích body trước khi xác thực) |
| Quay lại bản hiện tại (HEAD) | health `ok` sau 10,09 s; cùng request → **413** (middleware có hiệu lực) |
| `git worktree remove` | Sạch, `git worktree list` chỉ còn thư mục chính |

Hai mã trạng thái khác nhau chứng minh tiến trình thật sự chạy mã của phiên bản được chọn. Rollback trên máy demo là: `git checkout <commit trước>` → `npm run build` (nếu giao diện đổi) → chạy lại `scripts\start.cmd`. **Không** checkout khi hàng đợi huấn luyện đang chạy, vì run kế tiếp sẽ nạp mã cũ.

**Sao lưu và khôi phục.** CSDL tạm có 2 tài khoản.

| Bước | Kết quả |
|---|---|
| `backup_db.py backup` | `integrity: ok`, kèm `db_sha256` |
| `backup_db.py verify` | `moi_luot_co_anh: true`, `thieu_anh: []` |
| Xoá tài khoản `demo` để giả lập mất dữ liệu | còn 1 tài khoản |
| `backup_db.py restore` | `users: 2`; dữ liệu trước khi khôi phục được giữ ở `storage/_before_restore_<thời điểm>` |

### A5. Tài nguyên đo được (CPU, 2026-12-06)

| Trạng thái | RAM của tiến trình backend |
|---|---:|
| Vừa khởi động (chưa nạp model) | 453 MB |
| Sau `/compare` 4 model (E01, E02, E04, X01 đều nạp vào bộ nhớ) | 848 MB (đỉnh 850 MB) |

Lượt `/compare` 4 model đầu tiên, gồm cả thời gian nạp model, mất 11,8 s trên CPU đang bận huấn luyện. Các lượt sau không phải nạp lại model (bộ đệm giữ tối đa `VNTSR_MAX_LOADED_MODELS` = 4 model); chưa đo riêng thời gian của lượt sau.

---

## Phần B · VPS Ubuntu `[ĐỀ XUẤT — chưa triển khai]`

> [!WARNING]
> **Chặn trước khi đưa lên mạng:** ứng dụng dùng Ultralytics (AGPL-3.0). Cho người khác dùng qua mạng là kích hoạt điều 13 của AGPL-3.0: phải cung cấp mã nguồn tương ứng cho người dùng, hoặc mua giấy phép doanh nghiệp của Ultralytics. Người dùng cần chốt giấy phép trước (xem [LICENSE](../../LICENSE), [docs/17](../17_project_readiness_checklist.md) mục 14).

### B1. Cấu hình dự án

| Trường | Giá trị |
|---|---|
| Tên dự án | VN-TSR |
| Địa chỉ VPS | `<VPS_IP>`: chưa có |
| Tài khoản SSH | `<SSH_USER>`: tài khoản quản trị có sudo; user dịch vụ `vntsr` không đăng nhập SSH |
| Hệ điều hành | Ubuntu 22.04 LTS `[GIẢ ĐỊNH]` (xem B3 về Python 3.11) |
| Thư mục dự án | `/opt/vntsr` (`app/` là mã nguồn, `data/` là CSDL + ảnh, `backups/`, `.env`) |
| Lệnh khởi chạy | `/opt/vntsr/app/.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips 127.0.0.1` |
| Môi trường ảo | `/opt/vntsr/app/.venv` |
| Cổng ứng dụng | `8000`, chỉ trên `127.0.0.1` |
| Biến môi trường | `/opt/vntsr/.env`, quyền `600`, chủ sở hữu `vntsr`. Secret do người vận hành tự điền trên server |
| Quản lý tiến trình | systemd (`vntsr.service`), lịch sao lưu `vntsr-backup.timer` (ADR-026) |
| Domain và HTTPS | `<DOMAIN>`: chưa có. Nginx + Certbot |
| Repository và nhánh | `<REPO_URL>`: chưa đẩy GitHub (chưa có quyền) · `<TAG>` |

### B2. Kiến trúc

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    U["Trình duyệt"] -- "HTTPS 443" --> N["Nginx<br/>TLS · WebSocket · 12 MB"]
    N -- "127.0.0.1:8000" --> A["vntsr.service<br/>uvicorn · 1 worker · CPU"]
    A --> D[("/opt/vntsr/data<br/>SQLite + uploads")]
    A --> M["/opt/vntsr/app/artifacts/models<br/>best.pt + registry.json"]
    T["vntsr-backup.timer<br/>02:30 hằng ngày"] --> B[("/opt/vntsr/backups")]
    B -. "chép ra ngoài server" .-> O["Lưu trữ ngoài"]
```

- Dữ liệu (`data/`) nằm **ngoài** thư mục mã nguồn (`app/`), nên `git checkout` khi rollback không đụng tới dữ liệu.
- Trọng số model và `frontend/dist` không có trong Git: chép từ máy phát triển (bước 6 của script).
- Server không có GPU: đặt `VNTSR_DEVICE=cpu` và dùng PyTorch bản CPU.

### B3. Yêu cầu máy `[GIẢ ĐỊNH]`

| Tài nguyên | Đề xuất | Căn cứ |
|---|---|---|
| RAM | ≥ 4 GB | Backend đo được 848 MB khi nạp 4 model (A5); còn dư cho hệ điều hành, Nginx và lúc `pip install` |
| CPU | ≥ 2 vCPU | Suy luận chạy trên CPU; một worker |
| Đĩa | ≥ 20 GB | Chưa đo dung lượng venv bản CPU trên Linux; `requirements.txt` gồm cả `onnxruntime-gpu`, `openvino`, `playwright` |
| Python | 3.11 | docs/08 chỉ kiểm chứng 3.11. Trên Ubuntu 24.04 mặc định là 3.12; dùng `PY=python3.12` thì phải chạy lại toàn bộ test trước |

### B4. Cài đặt bằng script (dry-run mặc định)

```bash
# 1) Xem kế hoạch, không thay đổi gì:
DOMAIN=<DOMAIN> REPO_URL=<REPO_URL> REF=<TAG> bash deploy/install_ubuntu.sh
# 2) Sau khi kế hoạch được duyệt, thực thi:
sudo -E DOMAIN=<DOMAIN> REPO_URL=<REPO_URL> REF=<TAG> bash deploy/install_ubuntu.sh --apply
# 3) Bật firewall trong cùng lượt (OpenSSH được mở TRƯỚC):  thêm UFW=1
```

| Bước | Nội dung | Thay đổi server? |
|---|---|---|
| 0 | Khảo sát: hostname, phiên bản, CPU, RAM, đĩa, cổng | Không |
| 1 | `apt-get install git nginx sqlite3 python3.11 python3.11-venv` (không `apt upgrade`) | Có |
| 2 | User dịch vụ `vntsr`, thư mục `/opt/vntsr/{data,data/storage,backups}` quyền 750 | Có |
| 3 | `git clone` + `checkout <TAG>`, ghi commit vào `/opt/vntsr/DEPLOYED_COMMIT` | Có |
| 4 | venv; PyTorch 2.6.0 bản CPU; `pip install -r requirements.txt` | Có |
| 5 | `/opt/vntsr/.env` khung, quyền 600. Các dòng secret để dạng chú thích | Có |
| 6 | In lệnh `rsync` chép model + `frontend/dist` từ máy phát triển | Không (chạy tay) |
| 7 | Cài 3 file systemd, `systemd-analyze verify`, `enable`. Chỉ khởi động khi `.env` đã có secret | Có |
| 8 | Cài site Nginx, `nginx -t`, `reload` | Có |
| 9 | ufw (chỉ khi `UFW=1`) | Có |
| 10 | HTTPS: không tự động, in hướng dẫn | Không |
| 11 | Health check nội bộ | Không |

Đã kiểm tra trên máy phát triển: `bash -n deploy/install_ubuntu.sh` không lỗi cú pháp; dry-run in đủ 11 bước với giá trị đã thay. `--apply` khi không có quyền root bị từ chối ("--apply cần chạy bằng sudo."). **Chưa chạy**: `systemd-analyze verify`, `nginx -t` (máy phát triển là Windows).

### B5. Biến môi trường (`/opt/vntsr/.env`, quyền 600)

Script tạo sẵn phần không bí mật: `VNTSR_ENV=production`, `VNTSR_DEVICE=cpu`, `VNTSR_DATABASE_URL=sqlite:////opt/vntsr/data/vntsr.db`, `VNTSR_STORAGE_DIR=/opt/vntsr/data/storage`, `VNTSR_CORS_ORIGINS=https://<DOMAIN>`, `VNTSR_LOG_LEVEL=INFO`.

Người vận hành **tự điền trên server** (không commit, không gửi qua chat):
- `VNTSR_SECRET_KEY`: từ 32 ký tự, ví dụ kết quả của `openssl rand -hex 32`;
- `VNTSR_ADMIN_PASSWORD`, `VNTSR_DEMO_PASSWORD`: từ 8 ký tự.

Khi `VNTSR_ENV=production`, backend **từ chối khởi động** nếu còn giá trị mặc định, khoá dưới 32 ký tự, hoặc mật khẩu seed dưới 8 ký tự (BE-01, S-15; test `tests/api/test_ops.py`).

```bash
sudoedit /opt/vntsr/.env                       # điền 3 dòng secret
sudo stat -c '%a %U' /opt/vntsr/.env           # phải là: 600 vntsr
sudo systemctl restart vntsr && sudo systemctl is-active vntsr
```

### B6. systemd

File mẫu nằm ở `deploy/systemd/` (script thay `__APP_ROOT__`, `__SVC_USER__`, `__PORT__`):
- `vntsr.service`: `User=vntsr`, `WorkingDirectory=/opt/vntsr/app`, `EnvironmentFile=/opt/vntsr/.env`, `ExecStart` dùng đường dẫn tuyệt đối tới python của venv, `Restart=on-failure`, `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=full`, `ProtectHome`.
- `vntsr-backup.service` + `vntsr-backup.timer`: `scripts/backup_db.py backup /opt/vntsr/backups` lúc 02:30 hằng ngày (`Persistent=true`, nên lần lỡ vì máy tắt sẽ chạy bù).

Cờ `--proxy-headers` và `--forwarded-allow-ips` đã kiểm có trong uvicorn 0.34.0 (`uvicorn --help`).

```bash
sudo systemctl status vntsr --no-pager
sudo journalctl -u vntsr -n 100 --no-pager
sudo journalctl -u vntsr --since "30 min ago" -p warning
sudo systemctl restart vntsr
systemctl list-timers vntsr-backup.timer
```

### B7. Nginx, firewall, HTTPS

File mẫu là `deploy/nginx/vntsr.conf`:
- `client_max_body_size 12m`: backend tự chặn ở 11 MiB và trả JSON 413, nên Nginx để rộng hơn một chút;
- một `location` riêng cho WebSocket `/api/v1/realtime` (`Upgrade`, `Connection`, `proxy_read_timeout 1h`);
- `proxy_read_timeout 120s` cho `/compare`;
- log truy cập dùng định dạng **không ghi query string**, vì token đi qua `?token=` ở WebSocket và ở ảnh lịch sử (S-10).

Thứ tự bắt buộc:
1. Đăng nhập được bằng SSH key ở **phiên thứ hai** rồi mới cân nhắc tắt đăng nhập bằng mật khẩu (`sudo sshd -t` trước `reload`).
2. `sudo ufw allow OpenSSH` **trước** `sudo ufw enable`; chỉ mở thêm `'Nginx Full'` (80, 443). Cổng 8000 **không** mở ra ngoài. Kiểm tra cả firewall của nhà cung cấp VPS.
3. HTTPS: `dig +short <DOMAIN>` phải trả đúng IP của VPS, rồi cài Certbot cho Nginx theo hướng dẫn chính thức (xác minh lệnh tại trang Certbot trước khi chạy). Kiểm tra gia hạn: `sudo certbot renew --dry-run`.

### B8. Health check sau triển khai

| Tầng | Lệnh | Đạt khi |
|---|---|---|
| Tiến trình | `sudo systemctl is-active vntsr` | `active` |
| Nội bộ | `curl -fsS http://127.0.0.1:8000/api/v1/health` | `"status":"ok"`, `"db":"ok"`, `"models"` ≥ 1 |
| Bên ngoài | `curl -fsSI https://<DOMAIN>/` (từ máy khác) | 200, chứng chỉ hợp lệ |
| Chức năng | Đăng nhập rồi `POST /api/v1/detect` với một ảnh val (như mục A4 / README) | Có danh sách biển, lượt lưu vào lịch sử |
| Tự khởi động lại | `sudo systemctl restart vntsr` rồi health; reboot nếu được phép | health `ok` |

### B9. Cập nhật phiên bản và rollback

Ghi một dòng vào bảng phát hiện hành **trước** mỗi lần cập nhật:

| Thời điểm | Phiên bản mới | Phiên bản trước | Đổi lược đồ CSDL? | Backup | Người thực hiện | Kết quả |
|---|---|---|---|---|---|---|
| _chưa có_ | | | | | | |

```bash
cd /opt/vntsr/app
PREV=$(git rev-parse HEAD)                                   # ghi vào bảng phát hành
sudo -u vntsr /opt/vntsr/app/.venv/bin/python scripts/backup_db.py backup /opt/vntsr/backups
sudo -u vntsr git fetch --tags && sudo -u vntsr git checkout <TAG_MOI>
sudo -u vntsr .venv/bin/pip install -r requirements.txt     # chỉ khi requirements.txt đổi
# chép frontend/dist và model mới nếu đổi (B4 bước 6)
sudo systemctl restart vntsr && curl -fsS http://127.0.0.1:8000/api/v1/health

# Rollback:
sudo -u vntsr git checkout "$PREV" && sudo systemctl restart vntsr && curl -fsS http://127.0.0.1:8000/api/v1/health
```

Lược đồ CSDL được tạo bằng `create_all` (ADR-021), không có migration down. Nếu một phiên bản đổi lược đồ không tương thích ngược, rollback mã **chưa đủ**: phải khôi phục bản sao lưu chụp ngay trước khi cập nhật (`backup_db.py restore`, sau khi dừng dịch vụ). Cách rollback mã đã được diễn tập ở máy demo (mục A4); trên VPS chưa thử.

### B10. Sao lưu

| Đối tượng | Cách | Lưu ở |
|---|---|---|
| SQLite + ảnh tải lên | `vntsr-backup.timer` → `/opt/vntsr/backups/<thời điểm>/` | Trên server, **phải** chép ra ngoài: `rsync -av <SSH_USER>@<DOMAIN>:/opt/vntsr/backups/ <nơi lưu ngoài>/` |
| `/opt/vntsr/.env` | Chép tay, có mã hoá | Nơi chỉ người giữ secret truy cập |
| Model (`best.pt`, `registry.json`) | Đã có bản gốc ở máy phát triển (`artifacts/models/`) | Máy phát triển + ổ ngoài |

Bản sao lưu chưa từng khôi phục thử thì chưa được tính là có backup. Khôi phục đã diễn tập ở máy demo (A4); trên VPS phải diễn tập lại một lần trên thư mục thử.

### B11. Sự cố thường gặp

| Triệu chứng | Kiểm tra đầu tiên | Nguyên nhân hay gặp |
|---|---|---|
| Nginx trả 502 | `systemctl status vntsr`; `ss -lntp \| grep 8000` | Dịch vụ dừng; chưa điền secret nên production từ chối khởi động (`journalctl` có `InsecureConfigError`) |
| Dịch vụ khởi động lại liên tục | `journalctl -u vntsr -n 100` | Thiếu biến trong `.env`, sai đường dẫn venv, thiếu gói |
| Không nhận diện được, `/health` có `"models": 0` | `ls /opt/vntsr/app/artifacts/models/*/best.pt` | Chưa chép trọng số (B4 bước 6) |
| Camera thời gian thực không kết nối | `tail /var/log/nginx/vntsr.error.log` | Thiếu header `Upgrade` ở `location /api/v1/realtime` |
| Upload báo 413 dạng trang HTML | `client_max_body_size` | Ảnh trên 12 MB bị Nginx chặn trước backend (đúng thiết kế; giới hạn của ứng dụng là 10 MB) |
| Bị kill đột ngột | `journalctl -k \| grep -i oom` | Thiếu RAM khi nạp nhiều model; giảm `VNTSR_MAX_LOADED_MODELS` |

### B12. Checklist sau triển khai (VPS)

Chưa triển khai, nên tất cả còn mở. Tick khi có bằng chứng thật trên server.

- [ ] Kế hoạch (B4 dry-run trên đúng server) được người dùng duyệt.
- [ ] Giấy phép AGPL-3.0 đã được chốt trước khi cho người khác dùng qua mạng.
- [ ] `vntsr.service` `active`, không có tiến trình uvicorn chạy tay trùng.
- [ ] Health nội bộ + bên ngoài + một lượt `/detect` thật đạt.
- [ ] `systemctl restart` (và reboot nếu được phép) → health `ok`.
- [ ] ufw chỉ mở OpenSSH, 80, 443; SSH vẫn vào được.
- [ ] `.env` quyền 600, chủ sở hữu `vntsr`; không secret nào trong Git, unit file hay tài liệu.
- [ ] Rollback đã thử trên VPS; khôi phục backup đã thử trên thư mục thử.
- [ ] Bản sao lưu được chép ra ngoài server theo lịch.
- [ ] Gia hạn chứng chỉ: `certbot renew --dry-run` đạt.

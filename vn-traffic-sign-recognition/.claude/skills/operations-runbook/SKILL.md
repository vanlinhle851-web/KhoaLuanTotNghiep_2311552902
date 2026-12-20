---
name: operations-runbook
description: Vận hành ứng dụng sau khi triển khai — health check nội bộ và bên ngoài, đọc log, giám sát CPU/RAM/đĩa/GPU, log rotation, backup và thử restore định kỳ, quy trình rollback về phiên bản trước, và xử lý sự cố theo khuôn triệu chứng → nguyên nhân → khắc phục → xác minh khớp docs/15_troubleshooting_and_operations.md. Dùng khi kiểm tra ứng dụng sau deploy, viết runbook vận hành, thiết lập backup, chuẩn bị hoặc thực hiện rollback, hay điều tra sự cố trên server. Thuộc step 09 · Deployment & Operations.
---

# Operations Runbook

> **Step 09 · Deployment & Operations** · Dùng trong: `prompts/01-vps-deployment.md` (giai đoạn G health check & rollback, giai đoạn H tài liệu) · Skill liên quan: `engineering-guardrails`, `vps-ubuntu-deployment`

Triển khai xong mới là một nửa. Nửa còn lại: **biết khi nào hỏng, sửa thế nào, quay lại ra sao** — và đã **thử** những việc đó trước khi cần.

## Khi nào dùng

- Ngay sau khi triển khai hoặc cập nhật phiên bản.
- Thiết lập backup, log rotation, giám sát.
- Chuẩn bị hoặc thực hiện rollback.
- Có sự cố: dịch vụ chết, lỗi 502, chậm, đầy đĩa, hết RAM.

## 1. Health check

| Tầng | Lệnh | Đạt khi |
|---|---|---|
| Tiến trình | `sudo systemctl is-active <SERVICE_NAME>` | `active` |
| Nội bộ | `curl -fsS http://127.0.0.1:<APP_PORT>/health` (endpoint theo `docs/13`) | HTTP 2xx, nội dung đúng |
| Bên ngoài | `curl -fsSI https://<DOMAIN>/` (chạy từ máy khác) | HTTP 2xx/3xx, chứng chỉ hợp lệ |
| Chức năng | Một request mẫu thật của use case chính (`docs/01`, `docs/13`) | Kết quả đúng nghiệp vụ |
| Phụ thuộc | Kết nối database, model đã nạp, dung lượng đĩa | Không lỗi trong log |

Dự án chưa có endpoint health → đề xuất thêm (issue cho step 06), tạm thời kiểm tra bằng request chức năng.

## 2. Log

```bash
sudo journalctl -u <SERVICE_NAME> -n 100 --no-pager      # systemd
sudo journalctl -u <SERVICE_NAME> --since "30 min ago" -p warning
docker compose logs --tail=100 <SERVICE>                  # Docker
sudo tail -n 100 /var/log/nginx/error.log                 # Nginx
```

Log rotation: journald giới hạn dung lượng bằng `SystemMaxUse=` trong `/etc/systemd/journald.conf`; log file riêng của ứng dụng dùng `logrotate`. Trước khi xoá log, xác nhận yêu cầu lưu giữ.

## 3. Giám sát tài nguyên

```bash
uptime; free -h; df -h; du -sh <PROJECT_DIR>/* | sort -h | tail
top -o %MEM            # hoặc htop nếu đã cài
systemctl --failed --no-pager
nvidia-smi             # dịch vụ AI dùng GPU
```

Ngưỡng cảnh báo gợi ý `[ĐỀ XUẤT]`: đĩa > 80%, RAM > 90% kéo dài, swap tăng liên tục, dịch vụ restart > 3 lần/giờ. Ghi ngưỡng đã chọn vào `docs/12`.

## 4. Backup và thử restore

| Cần backup | Cách | Lưu ở |
|---|---|---|
| Database PostgreSQL | `pg_dump -Fc -d <DB_NAME> -f <BACKUP_DIR>/<DB_NAME>-$(date +%F).dump` | Ngoài server (object storage / máy khác) |
| File người dùng tải lên, dữ liệu | `tar -czf` hoặc `rsync` thư mục dữ liệu | Ngoài server |
| Cấu hình (unit file, Nginx, `.env`) | Sao chép có mã hoá / kho secret | Nơi chỉ người có quyền truy cập |
| Model weights đang chạy | Theo nơi lưu artifact ở `docs/12` | Kho artifact có phiên bản |

**Thử restore** ít nhất một lần, trên database/thư mục thử, ví dụ: `createdb <DB_NAME>_restore_test && pg_restore -d <DB_NAME>_restore_test <file>.dump`, rồi kiểm tra số bản ghi các bảng chính. Có file backup nhưng chưa thử restore = **chưa có backup**.

## 5. Rollback

Trước mỗi lần cập nhật, ghi **bản ghi phát hành**:

```markdown
| Thời điểm | Phiên bản mới (commit/tag) | Phiên bản trước | Migration DB? | Backup | Người thực hiện | Kết quả |
```

Quy trình rollback mã nguồn (systemd + git):

```bash
cd <PROJECT_DIR>/app
git checkout <PREVIOUS_COMMIT_OR_TAG>
.venv/bin/pip install -r requirements.txt       # hoặc công cụ dependency của dự án
sudo systemctl restart <SERVICE_NAME>
sudo systemctl is-active <SERVICE_NAME> && curl -fsS http://127.0.0.1:<APP_PORT>/health
```

- Docker: chạy lại image tag trước (`docker compose` với tag cũ), không build lại từ code mới.
- Có migration database: rollback code **chưa đủ** nếu schema đã đổi không tương thích ngược. Dùng migration down đã test, hoặc restore backup chụp ngay trước khi deploy. Ghi rõ trong bản ghi phát hành.
- Rollback phải được **thử thật** ít nhất một lần (môi trường thử hoặc khung giờ bảo trì) và ghi thời gian thực hiện.

## 6. Xử lý sự cố

Khuôn ghi vào `docs/15_troubleshooting_and_operations.md`:

```markdown
### <Mã> — <Triệu chứng ngắn>
- **Triệu chứng:** điều người dùng / giám sát thấy
- **Kiểm tra:** lệnh chẩn đoán đã chạy và kết quả
- **Nguyên nhân:** nguyên nhân gốc đã xác minh (hoặc `[GIẢ ĐỊNH]`)
- **Khắc phục:** lệnh/thay đổi đã làm
- **Xác minh:** bằng chứng đã hết lỗi
- **Phòng ngừa:** thay đổi để không lặp lại (issue, cảnh báo, test)
```

| Triệu chứng | Kiểm tra đầu tiên | Nguyên nhân hay gặp |
|---|---|---|
| Nginx trả 502 | `systemctl status <SERVICE>`, `ss -lntp \| grep <APP_PORT>` | App chết, sai cổng, app lắng nghe khác `127.0.0.1` |
| Dịch vụ restart liên tục | `journalctl -u <SERVICE> -n 100` | Thiếu biến môi trường, sai đường dẫn, lỗi import |
| `Address already in use` | `sudo ss -lntup \| grep <APP_PORT>` | Bản tmux/thủ công cũ vẫn chạy |
| Đầy đĩa | `df -h`, `du -sh /var/log/* <PROJECT_DIR>/*` | Log không rotation, artifact/model cũ, Docker image cũ |
| Bị kill đột ngột | `journalctl -k \| grep -i oom` | Hết RAM khi nạp model, batch quá lớn |
| `Permission denied` | `ls -l`, `namei -l <path>` | Sai chủ sở hữu file với user dịch vụ |
| HTTPS lỗi chứng chỉ | `sudo certbot certificates` | Chứng chỉ hết hạn, DNS sai |

Nguyên tắc: chẩn đoán bằng lệnh chỉ đọc trước; mọi thay đổi trên production phải được xác nhận; sau khi sửa luôn chạy lại health check.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| "Service active" = ứng dụng chạy đúng | Kiểm tra health endpoint và một request chức năng thật |
| Backup nằm cùng ổ đĩa với server | Lưu ngoài server |
| Rollback chỉ đổi code khi đã chạy migration | Có migration down hoặc restore backup trước deploy |
| Sửa sự cố xong không ghi lại | Ghi vào `docs/15` theo khuôn |
| Xoá log để giải phóng đĩa ngay | Xác nhận yêu cầu lưu giữ, cấu hình rotation |

## Đầu ra & tiêu chí đạt

- [ ] Health check 4 tầng (tiến trình, nội bộ, bên ngoài, chức năng) đều đạt và có output.
- [ ] Biết vị trí log và đã cấu hình rotation.
- [ ] Ngưỡng giám sát tài nguyên ghi trong `docs/12`.
- [ ] Backup đặt ngoài server và **đã thử restore**.
- [ ] Rollback **đã thử**, có bản ghi phát hành và thời gian thực hiện.
- [ ] `docs/15` có các sự cố đã gặp theo khuôn triệu chứng → nguyên nhân → khắc phục → xác minh.

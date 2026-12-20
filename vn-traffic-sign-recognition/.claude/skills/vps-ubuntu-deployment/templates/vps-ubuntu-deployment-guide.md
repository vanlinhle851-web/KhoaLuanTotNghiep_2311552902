# README — Hướng dẫn vận hành dự án trên VPS Ubuntu

Tài liệu mẫu tổng quát để tái sử dụng cho **nhiều dự án khác nhau** khi triển khai ứng dụng lên VPS Ubuntu. Thay các giá trị trong phần **Cấu hình dự án** cho phù hợp với từng dự án; không cần viết lại toàn bộ hướng dẫn.

---

## 1. Cấu hình dự án

Điền thông tin cho mỗi dự án trước khi triển khai.

| Thông tin | Giá trị cần điền |
|---|---|
| Tên dự án | `<PROJECT_NAME>` |
| Địa chỉ VPS | `<VPS_IP_OR_DOMAIN>` |
| Tài khoản SSH | `<SSH_USER>` |
| Hệ điều hành | `<UBUNTU_VERSION>` |
| Thư mục dự án | `<PROJECT_DIR>` |
| Lệnh khởi chạy | `<START_COMMAND>` |
| Môi trường ảo (nếu có) | `<VENV_DIR>` |
| Cổng ứng dụng (nếu có) | `<APP_PORT>` |
| Tệp cấu hình / biến môi trường | `<CONFIG_OR_ENV_FILE>` |
| Cách quản lý tiến trình | `tmux` hoặc `systemd` |

**Bảo mật:** Không ghi mật khẩu, khóa riêng tư, token API, thông tin xác thực cơ sở dữ liệu hoặc thông tin đăng nhập RTSP vào README công khai. Dùng biến môi trường hoặc tệp bí mật có quyền truy cập giới hạn.

---

## 2. Kết nối SSH từ máy cá nhân

Trên Windows CMD hoặc PowerShell:

```powershell
ssh <SSH_USER>@<VPS_IP_OR_DOMAIN>
```

Nếu `ssh` không được nhận diện, mở PowerShell bằng quyền Administrator:

```powershell
Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0
```

Mở terminal mới rồi kiểm tra:

```powershell
ssh -V
```

Lần đầu kết nối, xác minh fingerprint SSH với nhà cung cấp máy chủ trước khi chấp nhận. Khi nhập mật khẩu SSH, terminal thường không hiển thị ký tự hoặc dấu `*`.

### Kiểm tra kết nối mạng

Trên Windows:

```cmd
ping <VPS_IP_OR_DOMAIN>
```

Ping chỉ kiểm tra khả năng phản hồi ICMP; không xác nhận cổng SSH, ứng dụng hoặc dịch vụ bên trong VPS đang hoạt động.

---

## 3. Kiểm tra máy chủ sau khi đăng nhập

Các lệnh dưới đây chạy trên VPS:

```bash
# Hệ điều hành
lsb_release -a

# CPU
nproc
lscpu

# RAM
free -h

# Dung lượng đĩa
df -h

# Địa chỉ IP
hostname -I

# Thời gian hoạt động
uptime
```

Chỉ cập nhật hệ điều hành sau khi cân nhắc ảnh hưởng tới dịch vụ đang chạy, khả năng tương thích và kế hoạch sao lưu:

```bash
apt update
apt list --upgradable
```

Khi sẵn sàng cập nhật, có thể dùng `apt upgrade`, nhưng nên thực hiện trong cửa sổ bảo trì nếu VPS đang phục vụ người dùng thật.

---

## 4. Đi đến thư mục dự án

Thay `<PROJECT_DIR>` bằng đường dẫn thực tế, ví dụ `/opt/my-project`:

```bash
cd <PROJECT_DIR>
pwd
ls -la
```

Kiểm tra tài liệu dự án trước khi chạy:

```bash
ls -la
```

Tìm và đọc `README.md`, `requirements.txt`, `pyproject.toml`, `package.json`, `Dockerfile`, `docker-compose.yml` hoặc các tệp cấu hình tương ứng. Không giả định tất cả dự án đều dùng Python hay có cùng lệnh khởi chạy.

---

## 5. Kích hoạt môi trường theo công nghệ

### 5.1 Python với virtual environment

Nếu dự án đã có môi trường ảo:

```bash
source <VENV_DIR>/bin/activate
which python
python --version
python -m pip --version
```

Trên Windows, đường dẫn kích hoạt khác; phần này dành cho VPS Linux.

Nếu chưa có môi trường ảo, trước tiên đọc hướng dẫn dự án và kiểm tra phiên bản Python tương thích. Với dự án Python thông thường, có thể tạo môi trường mới bằng:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Cài dependency theo tệp mà dự án quy định, ví dụ:

```bash
python -m pip install -r requirements.txt
```

Không chạy lệnh cài đặt này một cách máy móc nếu dự án dùng Poetry, uv, Conda, Docker hoặc công cụ quản lý phụ thuộc khác.

### 5.2 Node.js

Kiểm tra:

```bash
node --version
npm --version
```

Đọc `package.json` để xác định script thực tế. Ví dụ:

```bash
npm install
npm run
```

Chỉ chạy đúng script đã được định nghĩa trong dự án; lệnh phát triển như `npm run dev` không phải lúc nào cũng phù hợp để vận hành production.

### 5.3 Docker

Nếu dự án đã cung cấp Dockerfile hoặc Compose file, đọc hướng dẫn và kiểm tra phiên bản Docker trước khi build/chạy. Ví dụ với Docker Compose:

```bash
docker --version
docker compose version
docker compose config
```

Chỉ chạy `docker compose up -d --build` sau khi đã xác nhận tệp Compose, biến môi trường, cổng và volume là đúng.

### 5.4 Các công nghệ khác

Với Java, Go, PHP, ứng dụng .NET hoặc các hệ thống khác, sử dụng công cụ build và lệnh khởi chạy chính thức của dự án. Không dùng lệnh dành cho Python/Node.js nếu không phù hợp.

---

## 6. Xác định ứng dụng đã chạy hay chưa

Trước khi khởi chạy, kiểm tra trạng thái hiện tại để tránh tạo tiến trình trùng lặp.

```bash
ps aux
```

Tìm tiến trình theo tên ứng dụng hoặc lệnh khởi chạy cụ thể. Ví dụ cho ứng dụng Python:

```bash
pgrep -af 'python.*main.py'
```

Lệnh này chỉ phù hợp nếu ứng dụng thực sự được khởi chạy bằng `main.py`. Với ứng dụng khác, thay bằng tên tiến trình hoặc kiểm tra bằng trình quản lý dịch vụ.

Nếu ứng dụng đang chạy, hãy xác định nó được quản lý bởi `systemd`, Docker, `tmux`, `screen` hay tiến trình shell trước khi khởi chạy lại hoặc dừng nó.

---

## 7. Chạy nền bằng tmux

`tmux` hữu ích cho các ứng dụng cần tiếp tục chạy sau khi ngắt SSH. Nó **không** tự khởi động lại tiến trình sau khi VPS reboot và không tự phục hồi ứng dụng bị crash.

Cài đặt trên Ubuntu nếu chưa có:

```bash
sudo apt update
sudo apt install tmux
```

Tạo phiên:

```bash
tmux new -s <SESSION_NAME>
```

Trong phiên `tmux`, vào thư mục dự án và chạy **lệnh khởi chạy thật của dự án**:

```bash
cd <PROJECT_DIR>
<START_COMMAND>
```

Ví dụ minh họa cho ứng dụng Python:

```bash
source .venv/bin/activate
python main.py
```

Ví dụ trên chỉ là minh họa; hãy thay bằng lệnh phù hợp với dự án của bạn.

### Tách phiên mà không dừng ứng dụng

Nhấn `Ctrl+B`, thả phím, rồi nhấn `D`.

### Liệt kê phiên

```bash
tmux ls
```

### Kết nối lại

```bash
tmux attach -t <SESSION_NAME>
```

### Dừng ứng dụng

Kết nối lại phiên và dùng cách dừng bình thường của ứng dụng, thường là `Ctrl+C`. Sau đó thoát shell khi phù hợp. Tránh `kill -9` nếu chưa xác định rõ tiến trình bị treo.

---

## 8. Quản lý dịch vụ bằng systemd

Đối với ứng dụng production, `systemd` thường phù hợp hơn `tmux` vì có thể tự khởi động khi máy chủ khởi động và khởi động lại dịch vụ khi lỗi theo cấu hình.

**Không cấu hình và bật `systemd` trong khi cùng ứng dụng vẫn đang chạy thủ công, trong tmux hoặc qua một trình quản lý khác**, trừ khi đã chủ động thiết kế để tránh xung đột.

### 8.1 Tạo file service

```bash
sudo nano /etc/systemd/system/<SERVICE_NAME>.service
```

Mẫu tối thiểu:

```ini
[Unit]
Description=<SERVICE_DESCRIPTION>
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=<PROJECT_DIR>
ExecStart=<ABSOLUTE_START_COMMAND>
Restart=on-failure
RestartSec=5
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

Thay toàn bộ giá trị trong dấu `<...>` bằng thông tin thật. `ExecStart` phải là đường dẫn tuyệt đối và không nên dựa vào lệnh kích hoạt shell như `source venv/bin/activate`; hãy gọi trực tiếp executable trong môi trường ảo nếu là Python. Nếu ứng dụng cần biến môi trường, hãy khai báo bằng cách phù hợp và bảo vệ tệp chứa bí mật.

Với production, ưu tiên tạo tài khoản dịch vụ riêng và cấp quyền tối thiểu. Không dùng `root` nếu ứng dụng không cần quyền quản trị.

### 8.2 Kiểm tra và kích hoạt

```bash
sudo systemd-analyze verify /etc/systemd/system/<SERVICE_NAME>.service
sudo systemctl daemon-reload
sudo systemctl enable --now <SERVICE_NAME>
```

Chỉ bật sau khi đã xác nhận cấu hình đúng và không còn một tiến trình trùng lặp.

### 8.3 Kiểm tra trạng thái và log

```bash
sudo systemctl status <SERVICE_NAME> --no-pager
sudo journalctl -u <SERVICE_NAME> -n 100 --no-pager
sudo journalctl -u <SERVICE_NAME> -f
```

### 8.4 Các thao tác thường dùng

```bash
sudo systemctl restart <SERVICE_NAME>
sudo systemctl stop <SERVICE_NAME>
sudo systemctl start <SERVICE_NAME>
sudo systemctl disable <SERVICE_NAME>
```

`Restart=on-failure` không bảo đảm sửa được lỗi cấu hình, dependency hoặc kết nối bên ngoài. Luôn đọc log sau khi dịch vụ khởi động lại.

---

## 9. Log, tài nguyên và lưu trữ

```bash
# Tài nguyên CPU/RAM theo thời gian thực
top

# RAM và swap
free -h

# Dung lượng filesystem
df -h

# Dung lượng một thư mục cụ thể
du -sh <PATH_TO_DATA>

# Các tiến trình đang chạy
ps aux
```

Xác định vị trí log theo công nghệ: `journalctl` cho `systemd`, `docker logs` cho Docker, hoặc tệp log mà ứng dụng cấu hình. Không giả định tất cả ứng dụng đều ghi log vào cùng một vị trí.

Thiết lập chính sách log rotation và lưu trữ phù hợp. Trước khi xóa log hoặc dữ liệu, xác nhận yêu cầu kiểm toán, điều tra, sao lưu và thời hạn lưu giữ.

---

## 10. Mạng, cổng và domain

Nếu ứng dụng cung cấp web/API:

1. Xác định cổng mà ứng dụng thực sự lắng nghe.
2. Kiểm tra firewall của VPS và firewall từ nhà cung cấp.
3. Chỉ mở những cổng cần thiết.
4. Không công khai cổng quản trị hoặc cơ sở dữ liệu nếu không cần.
5. Với website production, cân nhắc reverse proxy như Nginx/Caddy và HTTPS.
6. Nếu dùng domain, cấu hình DNS trỏ đúng IP rồi kiểm tra HTTPS và gia hạn chứng chỉ.

Lệnh kiểm tra cổng lắng nghe trên Ubuntu:

```bash
sudo ss -lntup
```

Không mở cổng tùy ý chỉ vì thấy một ví dụ trên mạng. Cấu hình phụ thuộc vào kiến trúc và nhu cầu thực tế của ứng dụng.

---

## 11. Sao lưu và bảo mật

Trước khi cập nhật code, thay đổi dependency, cấu hình dịch vụ hoặc nâng cấp hệ điều hành:

- Sao lưu cấu hình quan trọng, dữ liệu và cơ sở dữ liệu theo cách phù hợp.
- Không lưu `.env`, API key, mật khẩu, private key hoặc thông tin RTSP vào Git.
- Giới hạn quyền truy cập với tệp bí mật; chỉ cấp cho user cần thiết.
- Sử dụng SSH key khi phù hợp và bảo vệ private key.
- Cân nhắc user dịch vụ riêng thay vì chạy ứng dụng bằng `root`.
- Cập nhật hệ điều hành có kế hoạch; không nâng cấp mù quáng trên máy production.
- Kiểm tra khôi phục bản sao lưu định kỳ; có file backup nhưng chưa thử restore chưa đủ đảm bảo an toàn.

---

## 12. Checklist sau triển khai

- [ ] Đăng nhập SSH thành công.
- [ ] Đúng thư mục, phiên bản runtime và dependency.
- [ ] Cấu hình/biến môi trường được nạp đúng và không lộ bí mật.
- [ ] Ứng dụng khởi chạy không có lỗi nghiêm trọng.
- [ ] Không có tiến trình trùng ngoài ý muốn.
- [ ] Đã kiểm tra log, CPU, RAM và dung lượng đĩa.
- [ ] Đã kiểm tra chức năng thực tế, không chỉ dựa vào thông báo “đã chạy”.
- [ ] Đã kiểm tra quyền truy cập, cổng mạng và HTTPS nếu có.
- [ ] Đã cấu hình cách chạy nền phù hợp (`tmux`, `systemd`, Docker hoặc trình quản lý khác).
- [ ] Đã kiểm tra khả năng khởi động lại sau reboot nếu yêu cầu.
- [ ] Có phương án sao lưu và khôi phục.
- [ ] Có tài liệu lệnh dừng, khởi động lại và xem log.

---

## 13. Bảng lệnh nhanh

| Nhu cầu | Lệnh mẫu |
|---|---|
| Kết nối VPS | `ssh <SSH_USER>@<VPS_IP_OR_DOMAIN>` |
| Xem thư mục hiện tại | `pwd` |
| Liệt kê file | `ls -la` |
| Kiểm tra RAM | `free -h` |
| Kiểm tra đĩa | `df -h` |
| Xem cổng lắng nghe | `sudo ss -lntup` |
| Liệt kê phiên tmux | `tmux ls` |
| Mở phiên tmux | `tmux attach -t <SESSION_NAME>` |
| Xem trạng thái systemd | `sudo systemctl status <SERVICE_NAME>` |
| Xem log systemd | `sudo journalctl -u <SERVICE_NAME> -n 100 --no-pager` |
| Theo dõi log systemd | `sudo journalctl -u <SERVICE_NAME> -f` |

---

## Nguyên tắc quan trọng

Đóng terminal SSH **không tự động đảm bảo** ứng dụng tiếp tục chạy. Chọn cơ chế quản lý tiến trình phù hợp và xác minh bằng trạng thái/log:

- **`tmux`:** tiện cho chạy thủ công và giữ phiên sau khi ngắt SSH.
- **`systemd`:** phù hợp để quản lý dịch vụ, tự khởi động khi reboot và restart theo cấu hình.
- **Docker/Compose:** phù hợp khi dự án đã được đóng gói container; cần cấu hình restart policy, volume, secrets và log đúng cách.

Mỗi dự án có runtime, dependency, cổng, dữ liệu và yêu cầu bảo mật khác nhau. Dùng tài liệu này làm khung chuẩn, nhưng luôn xác minh lệnh chạy và cấu hình thực tế trước khi áp dụng.

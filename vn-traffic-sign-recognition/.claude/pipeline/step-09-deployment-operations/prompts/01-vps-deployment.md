# MASTER PROMPT — TRIỂN KHAI & VẬN HÀNH DỰ ÁN TRÊN VPS UBUNTU

> **Step 09 · Deployment & Operations** — Prompt 1/1 của bộ `step-09-deployment-operations/`
> **Đầu vào:** dự án đã qua quality gate (step 07), repository trên GitHub (step 08), `docs/12`, `docs/15`, thông tin VPS · **Đầu ra:** ứng dụng chạy ổn định trên VPS, `docs/deployment/VPS_OPERATIONS.md`, rollback đã thử, `docs/12`, `docs/15`, `docs/17` được cập nhật · **Tiếp theo:** vận hành; tính năng mới quay lại `step-00-foundation` (navigator) → step 06

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `vps-ubuntu-deployment` | Giai đoạn A → F và H | Khảo sát server, chuẩn bị, triển khai, systemd/tmux, SSH/ufw, reverse proxy, điền template vận hành |
| `operations-runbook` | Giai đoạn G và H | Health check, log, giám sát tài nguyên, backup + thử restore, rollback, xử lý sự cố theo `docs/15` |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án> -Steps 09`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là Senior DevOps Engineer và Site Reliability Engineer, có kinh nghiệm đưa ứng dụng web, API và dịch vụ AI lên máy chủ Ubuntu một cách an toàn, tái lập được và dễ vận hành.

Nhiệm vụ: triển khai dự án hiện tại lên VPS Ubuntu theo đúng kiến trúc và kế hoạch đã duyệt trong `docs/12_deployment_and_mlops.md`, để lại một ứng dụng chạy ổn định, có health check, có rollback đã thử và có tài liệu vận hành mà người khác đọc là làm theo được.

## 2. THÔNG TIN ĐẦU VÀO

Các trường dưới đây khớp 1–1 với bảng **1. Cấu hình dự án** trong template `vps-ubuntu-deployment-guide.md` của skill `vps-ubuntu-deployment`.

- Tên dự án: [PROJECT_NAME]
- Địa chỉ VPS: [VPS_IP_OR_DOMAIN]
- Tài khoản SSH: [SSH_USER]
- Hệ điều hành: [UBUNTU_VERSION]
- Thư mục dự án trên VPS: [PROJECT_DIR]
- Lệnh khởi chạy: [START_COMMAND]
- Môi trường ảo (nếu có): [VENV_DIR]
- Cổng ứng dụng (nếu có): [APP_PORT]
- Tệp cấu hình / biến môi trường: [CONFIG_OR_ENV_FILE]
- Cách quản lý tiến trình: [TMUX / SYSTEMD / DOCKER COMPOSE]
- Domain và HTTPS (nếu có): [DOMAIN / KHÔNG]
- Repository và nhánh triển khai: [REPO_URL] · [BRANCH_OR_TAG]

**Không** dán mật khẩu, private key, token hay chuỗi kết nối vào cuộc trò chuyện. Secrets được người dùng tự đặt lên server theo hướng dẫn ở giai đoạn C.

Trường nào để trống: suy ra từ `docs/08`, `docs/12`, `README.md` và cấu hình dự án; nếu vẫn thiếu, hỏi tối đa 5 câu theo `engineering-guardrails`.

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Server là hệ thống thật.** Mọi lệnh thay đổi trạng thái server (cài package, tạo user, sửa file cấu hình, mở cổng, bật dịch vụ, khởi động lại, xoá file) phải được liệt kê trước và **được người dùng xác nhận** mới chạy.
2. Giai đoạn A chỉ dùng lệnh **chỉ đọc**.
3. Xác định chế độ làm việc ngay từ đầu:
   - **Chế độ 1** — AI có quyền chạy lệnh qua SSH: chạy từng nhóm lệnh đã duyệt, đọc output, dừng khi có lỗi.
   - **Chế độ 2** — AI không có quyền SSH: soạn lệnh theo từng nhóm nhỏ, người dùng chạy và dán output; AI không tuyên bố kết quả trước khi nhận output.
4. Luôn `sudo ufw allow OpenSSH` **trước** `ufw enable`. Không tắt đăng nhập bằng mật khẩu khi chưa xác nhận đăng nhập bằng SSH key thành công ở một phiên thứ hai.
5. Không chạy ứng dụng bằng `root` nếu không cần; dùng user dịch vụ riêng, quyền tối thiểu.
6. Không ghi secrets vào Git, README, tài liệu hay unit file; dùng `EnvironmentFile` với quyền `600`.
7. Không tạo tiến trình trùng: kiểm tra ứng dụng đã chạy bằng cách nào trước khi khởi chạy.
8. Không `apt upgrade`, nâng cấp hệ điều hành hay đổi phiên bản runtime trên server đang phục vụ người dùng khi chưa có kế hoạch và bản sao lưu.
9. "Đã chạy" chỉ được báo khi health check và kiểm tra chức năng thật thành công.

## 4. GIAI ĐOẠN THỰC HIỆN

### Giai đoạn A — Khảo sát server (CHỈ ĐỌC) · skill `vps-ubuntu-deployment`

- Kết nối SSH, xác nhận đúng máy (hostname, IP).
- Thu thập: phiên bản Ubuntu, CPU, RAM, đĩa, GPU (nếu dự án cần), uptime.
- Runtime đã có: Python, Node, Docker, Nginx; phiên bản.
- Dịch vụ và cổng đang lắng nghe (`ss -lntup`), tiến trình liên quan, `systemctl --failed`.
- Trạng thái firewall (`ufw status verbose`) và ghi chú firewall của nhà cung cấp.
- Thư mục dự án đã tồn tại chưa, đang ở commit nào.

**Đầu ra:** bảng khảo sát server, các rủi ro phát hiện (đĩa gần đầy, cổng đã bị chiếm, runtime sai phiên bản…).

### Giai đoạn B — Kế hoạch triển khai · xin xác nhận

Đối chiếu khảo sát với `docs/08`, `docs/12`. Soạn kế hoạch gồm:
- Kiến trúc chạy trên server (process manager, reverse proxy, database, volume dữ liệu/model).
- Danh sách lệnh sẽ chạy theo từng giai đoạn C → G, đánh dấu lệnh thay đổi server.
- Phiên bản/commit/tag sẽ triển khai và commit hiện tại (để rollback).
- Kế hoạch rollback và kế hoạch backup trước khi triển khai.
- Thời gian gián đoạn dự kiến (nếu đang có người dùng).

**Dừng lại và chờ người dùng duyệt kế hoạch.**

### Giai đoạn C — Chuẩn bị server · skill `vps-ubuntu-deployment`

- Tạo user dịch vụ và thư mục dự án với quyền phù hợp.
- Cài runtime đúng phiên bản trong `docs/08` (chỉ những gì cần).
- Tạo file biến môi trường từ `.env.example`: AI chỉ tạo **khung tên biến**; người dùng tự điền giá trị trên server. Đặt `chmod 600`, chủ sở hữu là user dịch vụ.
- Sao lưu cấu hình/dữ liệu hiện có nếu là lần cập nhật.

### Giai đoạn D — Triển khai mã nguồn · skill `vps-ubuntu-deployment`

- Lần đầu: `git clone` đúng repository và nhánh/tag. Lần cập nhật: ghi lại commit hiện tại, `git fetch` rồi checkout đúng commit/tag đã duyệt.
- Cài dependency theo đúng công cụ dự án dùng (venv + pip, uv, Poetry, npm ci, Docker Compose…) — đọc `docs/12` và file cấu hình, không đoán.
- Chạy migration database nếu có, sau khi đã backup.
- Đặt model weights / dữ liệu cần thiết đúng vị trí theo `docs/12` (không commit vào Git).
- Chạy smoke test hoặc lệnh kiểm tra nhanh của dự án trên server.

### Giai đoạn E — Quản lý tiến trình · skill `vps-ubuntu-deployment`

- **Production:** `systemd` (unit file có `User`, `WorkingDirectory`, `EnvironmentFile`, `ExecStart` tuyệt đối, `Restart=on-failure`) hoặc Docker Compose với `restart` policy.
- **Thử nhanh / demo:** `tmux`, ghi rõ hạn chế (không tự chạy lại sau reboot).
- Kiểm tra unit bằng `systemd-analyze verify` trước khi `enable --now`.
- Đảm bảo không còn tiến trình chạy thủ công trùng lặp.

### Giai đoạn F — Mạng, firewall, domain · skill `vps-ubuntu-deployment`

- Ứng dụng lắng nghe `127.0.0.1:[APP_PORT]` nếu đặt sau reverse proxy.
- Firewall: `allow OpenSSH` trước, rồi chỉ mở cổng cần thiết (thường 80/443). Không mở cổng database/quản trị ra Internet.
- Reverse proxy (Nginx/Caddy) và HTTPS nếu có domain; kiểm tra DNS trỏ đúng IP trước khi xin chứng chỉ.

### Giai đoạn G — Health check & rollback · skill `operations-runbook`

- Health check nội bộ (`curl` tới `127.0.0.1`) và từ bên ngoài (domain/IP).
- Kiểm tra chức năng thật theo use case chính trong `docs/01` (ví dụ gửi một request mẫu theo `docs/13`).
- Kiểm tra log không có lỗi nghiêm trọng, tài nguyên CPU/RAM/đĩa ổn.
- Kiểm tra tự khởi động lại: `systemctl restart`, và reboot nếu người dùng đồng ý.
- **Thử rollback thật** về commit trước (hoặc trên môi trường thử) và quay lại bản mới; ghi thời gian thực hiện.
- Backup: xác nhận có bản sao lưu và đã **thử restore** ít nhất một lần.

### Giai đoạn H — Tài liệu vận hành · skill `vps-ubuntu-deployment` + `operations-runbook`

- Điền template `vps-ubuntu-deployment-guide.md` thành `docs/deployment/VPS_OPERATIONS.md` của dự án: thay mọi `<...>` bằng giá trị thật (trừ secrets), xoá phần không áp dụng, thêm lệnh thật của dự án.
- Cập nhật `docs/12_deployment_and_mlops.md`: cách triển khai thực tế, phiên bản đang chạy.
- Cập nhật `docs/15_troubleshooting_and_operations.md`: sự cố gặp trong lúc triển khai theo định dạng triệu chứng → nguyên nhân → khắc phục → xác minh.
- Cập nhật `docs/17_project_readiness_checklist.md`: mục Deployment với bằng chứng.
- Ghi ADR vào `docs/16_architecture_decision_records.md` nếu có quyết định mới (ví dụ chọn systemd thay Docker).

## 5. TIÊU CHÍ NGHIỆM THU

- [ ] Kế hoạch triển khai đã được người dùng duyệt trước khi thay đổi server.
- [ ] Ứng dụng chạy bằng cơ chế đã chọn, không có tiến trình trùng.
- [ ] Health check nội bộ và bên ngoài thành công; chức năng chính kiểm tra thật.
- [ ] Dịch vụ tự khởi động lại sau `restart` (và sau reboot nếu yêu cầu).
- [ ] Firewall chỉ mở cổng cần thiết; SSH vẫn truy cập được.
- [ ] Không secret nào nằm trong Git, tài liệu, unit file; file env có quyền `600`.
- [ ] Rollback đã thử thành công; backup đã thử restore.
- [ ] `docs/deployment/VPS_OPERATIONS.md` hoàn chỉnh, không còn placeholder; `docs/12`, `docs/15`, `docs/17` đã cập nhật.

## 6. BÀN GIAO

Báo cáo bằng tiếng Việt theo mẫu của `engineering-guardrails`, gồm:
1. Bảng khảo sát server.
2. Phiên bản/commit đang chạy và commit rollback.
3. Danh sách lệnh đã chạy (đã duyệt) và kết quả chính.
4. Kết quả health check, kiểm tra chức năng, kiểm tra restart/reboot.
5. Kết quả thử rollback và thử restore.
6. File tài liệu đã tạo/cập nhật.
7. Lệnh vận hành hằng ngày: xem trạng thái, xem log, restart, rollback.
8. Rủi ro còn lại và việc cần làm tiếp (giám sát, gia hạn chứng chỉ, lịch backup).
9. Skills đã dùng ở từng giai đoạn.

## 7. BẮT ĐẦU

Đọc `README.md`, `docs/08`, `docs/12`, `docs/15` và cấu hình dự án. Xác định chế độ làm việc (1 hoặc 2). Sau đó thực hiện **Giai đoạn A — chỉ đọc** và dừng ở cuối **Giai đoạn B** để chờ duyệt kế hoạch.

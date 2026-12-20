---
name: security-privacy-audit
description: Audit bảo mật và quyền riêng tư cho ứng dụng phần mềm/AI trước khi phát hành — quét secrets trong code và lịch sử git, lỗ hổng dependency, rà API theo OWASP API Security Top 10, xác thực/phân quyền theo tài nguyên, input validation, upload file, cấu hình CORS/header/cookie, prompt injection cho LLM/RAG/Agent, PII trong log và dữ liệu, license của code/weights/dataset; trả về bảng phát hiện có mức độ và hướng xử lý. Dùng trong quality gate, trước khi public repo hoặc deploy, khi thêm tính năng đụng tới dữ liệu cá nhân, upload, LLM, hoặc khi nghi rò rỉ secrets. Thuộc step 07 · Testing & Quality.
---

# Security & Privacy Audit

> **Step 07 · Testing & Quality** · Dùng trong: `prompts/01-quality-gate-audit.md` (giai đoạn D) · Cũng nên chạy trước step 08 (public repo) và step 09 (deploy) · Skill liên quan: `engineering-guardrails`, `test-suite-hardening`, `business-flow-implementation` (step 06)

Phạm vi là **kiểm tra phòng thủ trên chính dự án của người dùng**, ở môi trường local/staging. Không quét, không tấn công hệ thống bên ngoài hay production khi chưa được cho phép rõ ràng.

## Khi nào dùng

- Quality gate trước phát hành.
- Trước khi chuyển repo sang public hoặc deploy lần đầu.
- Khi thêm: đăng nhập, phân quyền, upload file, thanh toán, dữ liệu cá nhân, tính năng LLM/RAG/Agent.
- Khi nghi đã commit secrets.

## Đầu vào cần có

`docs/14_security_privacy_and_responsible_ai.md`, `docs/13` (endpoint, quyền), đặc tả nghiệp vụ, codebase + lịch sử git, file lock dependency, cấu hình deploy (nếu có).

## Quy trình

1. **Secrets**: quét working tree **và toàn bộ lịch sử git**. Tìm thấy secret thật → coi như đã lộ: báo người dùng **thu hồi/xoay khoá ngay**; xoá khỏi code là chưa đủ. Không chép giá trị secret vào báo cáo.
2. **Dependency**: quét lỗ hổng đã biết theo lock file; ghi package, phiên bản, mức độ, bản sửa.
3. **API theo OWASP API Security Top 10** (bảng bên dưới), ưu tiên phân quyền theo tài nguyên.
4. **Input & file**: validation ở biên, giới hạn kích thước, loại file theo nội dung (không chỉ đuôi), lưu ngoài thư mục public, tên file ngẫu nhiên.
5. **Cấu hình**: CORS không `*` khi có credential, header bảo mật, cookie `HttpOnly`/`Secure`/`SameSite`, chế độ debug tắt, không lộ stack trace.
6. **LLM / RAG / Agent** (nếu có): checklist riêng bên dưới.
7. **Quyền riêng tư**: bản đồ dữ liệu cá nhân (thu gì, lưu đâu, ai truy cập, giữ bao lâu), PII trong log, xoá/ẩn danh theo `docs/14`.
8. **License**: dependency, model weights, dataset — đối chiếu mục đích sử dụng (thương mại?).
9. **Tổng hợp** bảng phát hiện, đề xuất issue cho từng phát hiện còn mở.

## Lệnh tham khảo (ví dụ — kiểm tra công cụ đã có, hỏi trước khi cài)

```bash
# Secrets trong working tree + lịch sử
gitleaks detect --source . --redact          # hoặc: trufflehog git file://. --only-verified
git log -p | grep -nE '(api[_-]?key|secret|password|token)\s*[:=]' | head   # thô, chỉ để gợi ý

# Dependency
pip-audit                    # Python
npm audit --omit=dev         # Node
osv-scanner -r .             # đa ngôn ngữ

# File nhạy cảm đang được Git theo dõi
git ls-files | grep -E '\.env$|\.pem$|\.key$|id_rsa|\.sqlite$|\.db$'
```

## OWASP API Security Top 10 — checklist

| Mục | Câu hỏi kiểm tra | Cách kiểm |
|---|---|---|
| Object level authz | User A đọc/sửa được tài nguyên của user B bằng cách đổi ID? | Test integration với 2 user |
| Authentication | Token hết hạn, sai chữ ký, thiếu token có bị từ chối? Có chống brute-force đăng nhập? | Test + rà cấu hình |
| Property level authz | Response có trả trường thừa (hash mật khẩu, trường nội bộ)? Client gửi trường `role` có được ghi? | Rà schema response/request |
| Resource consumption | Có rate limit, giới hạn page size, kích thước upload, timeout? | Rà cấu hình + thử giá trị lớn |
| Function level authz | Endpoint quản trị có kiểm tra vai trò ở backend? | Gọi bằng user thường |
| Business flow abuse | Luồng nhạy cảm (tạo tài khoản, đặt hàng) có bị lạm dụng hàng loạt? | Rà rate limit + idempotency |
| SSRF | Có endpoint nhận URL rồi server tự tải về? Có chặn địa chỉ nội bộ? | Rà code |
| Misconfiguration | Debug, CORS, header, thông báo lỗi chi tiết | Rà cấu hình |
| Inventory | Có endpoint cũ, endpoint test còn mở? | So route thực tế với `docs/13` |
| Unsafe consumption | Dữ liệu từ API bên thứ ba có được validate trước khi dùng? | Rà adapter |

## LLM / RAG / Agent — checklist

- [ ] Prompt injection trực tiếp (người dùng) và gián tiếp (tài liệu RAG, web, file upload) — có test với chuỗi tấn công mẫu.
- [ ] System prompt và dữ liệu nội bộ không bị lộ qua câu trả lời.
- [ ] Output của model được coi là **không tin cậy**: escape trước khi render HTML, không thực thi trực tiếp như SQL/shell.
- [ ] Công cụ (tool) của agent có quyền tối thiểu; thao tác ghi/xoá/gửi ra ngoài cần xác nhận.
- [ ] RAG lọc tài liệu theo quyền người hỏi (không trả tài liệu người đó không được xem).
- [ ] Giới hạn token/chi phí theo người dùng; log không chứa PII của prompt.

## Mẫu bảng phát hiện

| ID | Hạng mục | Vị trí | Mô tả | Mức độ | Hướng xử lý | Trạng thái |
|---|---|---|---|---|---|---|
| S-01 | Secrets | `config.py` (commit `abc123`) | API key thật trong lịch sử git | Critical | Thu hồi key, chuyển sang env, cân nhắc làm sạch lịch sử | OPEN |
| S-02 | Object authz | `GET /reports/{id}` | Không kiểm tra chủ sở hữu | High | Kiểm tra `owner_id` ở service + test | FIXED |

Mức độ: **Critical** (khai thác được ngay, lộ dữ liệu/khoá) · **High** (vượt quyền, lộ dữ liệu có điều kiện) · **Medium** (thiếu lớp phòng thủ) · **Low** (cấu hình chưa tối ưu, thông tin).

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Xoá secret khỏi file rồi coi như xong | Thu hồi/xoay khoá; secret đã nằm trong lịch sử git |
| Chỉ kiểm tra quyền ở frontend | Kiểm tra ở backend cho từng tài nguyên |
| Chép giá trị secret vào báo cáo | Chỉ ghi vị trí và loại |
| Kiểm loại file bằng đuôi | Kiểm theo nội dung + giới hạn kích thước |
| Tin output LLM như dữ liệu sạch | Coi là input không tin cậy |
| Quét lỗ hổng trên server production không xin phép | Chỉ local/staging trừ khi được cho phép |

## Đầu ra & tiêu chí đạt

- [ ] Đã quét secrets cả working tree và lịch sử git; secret thật (nếu có) đã được báo để thu hồi.
- [ ] Đã quét dependency, có danh sách lỗ hổng và bản sửa.
- [ ] Checklist OWASP API (và LLM nếu có) đã đi hết, mỗi dòng có kết quả.
- [ ] Bản đồ dữ liệu cá nhân và kiểm tra PII trong log khớp `docs/14`.
- [ ] License code / weights / dataset đã đối chiếu.
- [ ] Bảng phát hiện theo mẫu; không còn Critical/High OPEN nếu muốn kết luận GO.

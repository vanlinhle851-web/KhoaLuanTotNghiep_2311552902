# MASTER PROMPT — TÍNH NĂNG XUYÊN SUỐT: JOB, THÔNG BÁO, FILE, IMPORT/EXPORT, TÌM KIẾM, AUDIT, DASHBOARD, CẤU HÌNH

> **Step 06 · Triển khai nghiệp vụ** — Prompt 6/8 của bộ `step-06-business-implementation/` (chạy **1 lần**, sau khi vòng module 03 → 04 → 05 đã xong)
> **Đầu vào:** `docs/business/*` (BP, BR, RM, PERMISSION_MATRIX), `docs/business/MODULE_PLAN.md` với các module đã qua cổng, `docs/13_api_and_interface_contracts.md`, `docs/08`, `docs/12`, `docs/14`, codebase đã có module · **Đầu ra:** job nền & lịch, thông báo, file, import/export, tìm kiếm, màn hình nhật ký audit, dashboard & báo cáo `RM-xxx` từ dữ liệu thật, cấu hình nghiệp vụ có hiệu lực theo thời gian, `docs/business/CROSS_CUTTING.md` · **Tiếp theo:** prompt `07-business-logic-end-to-end.md`

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `issue-driven-development` *(step 00)* | Mỗi hạng mục B → I khi bắt đầu code | Một hạng mục / issue → một nhánh → một PR có bằng chứng |
| `async-jobs-integrations` | Giai đoạn B, C, D, E và mọi chỗ gọi hệ thống bên ngoài | Job nền & lịch có retry, outbox, upload an toàn, import từng dòng, gọi API ngoài có timeout |
| `reporting-dashboard-engineering` | Giai đoạn H (và E khi xuất báo cáo) | RM-xxx → truy vấn tổng hợp thật, múi giờ, hiệu năng, test đối soát, xuất Excel |
| `authorization-rbac` | Giai đoạn D, E, F, G, H, I | Quyền xem/tải file, xuất dữ liệu, xem audit, xem báo cáo, sửa cấu hình — kiểm ở server |
| `backend-service-implementation` | Giai đoạn B → I khi viết service | Lớp service, transaction, idempotency, ERR code, logging có correlation id, audit log |
| `api-contract-implementation` | Mọi endpoint mới ở giai đoạn D → I | Envelope lỗi thống nhất, phân trang/lọc/sắp xếp chuẩn, OpenAPI đồng bộ `docs/13` |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là Senior Backend Engineer kiêm Platform Engineer. Các module nghiệp vụ đã chạy riêng lẻ; nhiệm vụ của bạn là xây những năng lực **dùng chung cho nhiều module**: việc chạy nền, thông báo, file, nhập/xuất dữ liệu, tìm kiếm, nhật ký audit, báo cáo và cấu hình — sao cho mỗi năng lực **đúng nghiệp vụ, đo được, chịu lỗi, có quyền, có test**.

Bạn không thêm năng lực "cho đủ bộ". Mỗi hạng mục phải truy vết được về `BP-xxx`, `BR-xxx`, `RM-xxx` hoặc `FR-xxx`; không truy vết được → `NOT APPLICABLE` kèm lý do.

## 2. THÔNG TIN ĐẦU VÀO

- Danh sách module đã qua cổng: đọc `docs/business/MODULE_PLAN.md` (cột Trạng thái = `DONE`).
- Hạng mục ưu tiên người dùng chỉ định (nếu có): [CROSS_CUTTING_FOCUS] — trống → làm tất cả hạng mục có truy vết.
- Hạ tầng sẵn có (đọc `docs/08`, `docs/12`): DB, Redis/queue, object storage, SMTP, dịch vụ ngoài. Trống → `[GIẢ ĐỊNH]` dùng giải pháp chạy được chỉ với PostgreSQL (ví dụ hàng đợi bằng bảng + `SELECT … FOR UPDATE SKIP LOCKED`), ghi ADR.

**Ví dụ xuyên suốt — Smart Parking:** nhắc vé tháng sắp hết hạn (job theo lịch + email/in-app), webhook kết quả thanh toán từ cổng thanh toán, ảnh biển số lúc xe vào/ra (file), nhập danh sách vé tháng từ Excel, xuất báo cáo doanh thu, tìm phiên gửi xe theo biển số, xem ai đã mở barrier thủ công (audit), dashboard doanh thu theo ngày theo bãi (`RM-001`) và công suất lấp đầy theo giờ (`RM-002`), bảng giá theo khung giờ có hiệu lực từ ngày.

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Số liệu thật.** Dashboard và báo cáo chỉ đọc từ dữ liệu nghiệp vụ thật qua truy vấn có test đối soát. Không hardcode, không số "mẫu" trong luồng chính.
2. **Job phải idempotent.** Chạy lại cùng job không gửi trùng email, không tính phí hai lần, không tạo bản ghi trùng.
3. **Không gửi ra ngoài trong transaction nghiệp vụ.** Email/webhook/push đi qua outbox, gửi sau khi transaction commit.
4. **Mọi lời gọi bên ngoài có timeout + retry có giới hạn + log có correlation id.** Không retry thao tác không idempotent nếu bên kia không hỗ trợ idempotency key.
5. **File không tin client.** Kiểm loại bằng nội dung (magic bytes), giới hạn kích thước, tên lưu ngẫu nhiên, tải về qua endpoint kiểm quyền hoặc URL ký có hạn.
6. **Quyền kiểm ở server** cho tải file, xuất dữ liệu, xem audit, xem báo cáo, sửa cấu hình — theo `docs/business/PERMISSION_MATRIX.md`, có test 403.
7. **Cấu hình nghiệp vụ có hiệu lực theo thời gian**, không sửa đè giá trị cũ; mọi phép tính lịch sử dùng giá trị có hiệu lực **tại thời điểm phát sinh**.
8. **Múi giờ rõ ràng.** Lưu `timestamptz` (UTC), tính kỳ báo cáo theo múi giờ nghiệp vụ (mặc định `Asia/Ho_Chi_Minh`, ghi trong `CROSS_CUTTING.md`).
9. **Không thêm hạ tầng** (Redis, broker, search engine) khi PostgreSQL đáp ứng được NFR; nếu thêm → ADR trong `docs/16`.

## 4. GIAI ĐOẠN A — KIỂM KÊ NHU CẦU XUYÊN SUỐT

Đọc `docs/business/BUSINESS_PROCESSES.md`, `BUSINESS_RULES.md`, `REPORTS_AND_METRICS.md`, `PERMISSION_MATRIX.md`, các `modules/MOD-xx.md` và code hiện có. Lập bảng (đầu `docs/business/CROSS_CUTTING.md`):

| ID | Hạng mục | Nhu cầu cụ thể | Truy vết | Module liên quan | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|
| CC-01 | Job theo lịch | Nhắc vé tháng hết hạn trước 3 ngày, 08:00 hằng ngày | BP-007, BR-041 | MOD-04 Vé tháng | NOT STARTED | |
| CC-02 | Thông báo | Email + in-app khi thanh toán thất bại | BP-005 | MOD-05 Thanh toán | NOT STARTED | |
| CC-03 | Webhook vào | Nhận kết quả thanh toán, xác thực chữ ký, chống phát lại | SM-002, BR-025 | MOD-05 | NOT STARTED | |
| CC-04 | File | Ảnh biển số vào/ra, lưu 90 ngày | BR-046 | MOD-03 Lượt gửi xe | NOT STARTED | |
| CC-05 | Import | Nhập vé tháng từ Excel | FR-018, BR-040 | MOD-04 | NOT STARTED | |
| CC-06 | Export | Xuất báo cáo doanh thu Excel | RM-001 | MOD-06 Báo cáo | NOT STARTED | |
| CC-07 | Tìm kiếm | Tìm lượt gửi theo biển số (một phần, không dấu) | FR-011, BR-020 | MOD-03 | NOT STARTED | |
| CC-08 | Audit (xem) | `ADMIN` xem ai mở barrier thủ công, ai huỷ lượt | `audit:read`, BR-035 | MOD-01 | NOT STARTED | |
| CC-09 | Dashboard | RM-001 doanh thu ngày/bãi, RM-002 lấp đầy theo giờ | RM-001, RM-002 | MOD-06 | NOT STARTED | |
| CC-10 | Cấu hình | Bảng giá theo khung giờ, hiệu lực từ ngày | BR-015, BR-042 | MOD-02 Danh mục | NOT STARTED | |

Hạng mục không có truy vết → `NOT APPLICABLE` + lý do. Hạng mục trùng việc module đã làm → ghi "đã có ở MOD-xx", không làm lại.

**Bằng chứng:** bảng kiểm kê hoàn chỉnh; mỗi dòng có truy vết hoặc lý do loại bỏ.

## 5. GIAI ĐOẠN B — JOB NỀN & LỊCH

Skill: `async-jobs-integrations` (mục Job runner, Task idempotent, Dead-letter).

1. Chọn job runner theo `docs/08`/`docs/12` (bảng so sánh trong skill); ghi quyết định vào `docs/16` nếu là lựa chọn mới.
2. Mỗi job: tên, lịch (cron theo múi giờ nghiệp vụ), đầu vào, khoá idempotency, số lần retry + backoff, timeout, hành vi khi hết retry (dead-letter + cảnh báo), metric (số lần chạy, thành công, thất bại, thời gian).
3. Job gọi **service** nghiệp vụ, không chứa logic nghiệp vụ riêng.
4. Có lệnh chạy job thủ công cho vận hành (ví dụ `python -m app.jobs run remind_subscription_expiry --date 2026-12-01`).

**Bằng chứng:** test chạy job hai lần với cùng đầu vào → chỉ một kết quả; test job lỗi tạm thời → retry rồi thành công; test hết retry → bản ghi dead-letter.

## 6. GIAI ĐOẠN C — THÔNG BÁO (EMAIL / IN-APP / WEBHOOK)

Skill: `async-jobs-integrations` (mục Outbox, Gọi API ngoài).

1. Bảng `outbox_events` ghi **cùng transaction** với thay đổi nghiệp vụ; worker gửi sau khi commit.
2. Template thông báo tách khỏi code (thư mục `templates/notifications/`), có biến rõ ràng, có bản xem trước.
3. In-app: bảng `notifications` (người nhận, loại, nội dung, đã đọc), endpoint danh sách có phân trang, đánh dấu đã đọc.
4. Webhook ra: ký HMAC, retry có giới hạn, log phản hồi. Webhook vào (ví dụ cổng thanh toán): xác thực chữ ký, chống phát lại (timestamp + id sự kiện đã xử lý), trả 2xx nhanh rồi xử lý nền.
5. Tôn trọng tuỳ chọn nhận thông báo của người dùng nếu `docs/01` có yêu cầu.

**Bằng chứng:** test rollback transaction → không có outbox message; test gửi lỗi → retry; test webhook sai chữ ký → 401 và không thay đổi dữ liệu; test webhook gửi lặp → xử lý một lần.

## 7. GIAI ĐOẠN D — FILE UPLOAD & LƯU TRỮ

Skill: `async-jobs-integrations` (mục Upload file an toàn), `authorization-rbac`.

1. Endpoint upload: giới hạn kích thước, kiểm loại bằng magic bytes, whitelist MIME, tên lưu = UUID, lưu metadata (chủ sở hữu, module, mã băm, kích thước, thời điểm).
2. Nơi lưu theo `docs/12` (object storage hoặc thư mục ngoài web root); **không** lưu file trong repo.
3. Tải về qua endpoint kiểm quyền hoặc URL ký có hạn; không lộ đường dẫn vật lý.
4. Chính sách giữ file (ví dụ ảnh biển số 90 ngày — BR-046) thực thi bằng job dọn dẹp ở giai đoạn B.

**Bằng chứng:** test file sai loại/quá lớn → 422 với ERR code; test người không có quyền tải → 403; test job dọn dẹp xoá đúng file quá hạn.

## 8. GIAI ĐOẠN E — IMPORT / EXPORT CSV & EXCEL

Skill: `async-jobs-integrations` (mục Import từng dòng), `reporting-dashboard-engineering` (mục Xuất Excel).

1. Import chạy **hai pha**: kiểm tra (dry-run, trả báo cáo lỗi từng dòng: số dòng, cột, giá trị, mã BR vi phạm) → xác nhận → ghi. Dùng lại validation của service, không viết validation riêng cho import.
2. File lớn → xử lý nền, có tiến độ và file báo lỗi tải về.
3. Import idempotent theo khoá nghiệp vụ (ví dụ biển số + kỳ vé tháng): chạy lại không tạo trùng.
4. Export theo đúng bộ lọc người dùng đang xem, giới hạn số dòng hoặc chạy nền, kiểm quyền, định dạng số/ngày theo locale `vi-VN`, chống CSV injection (giá trị bắt đầu bằng `=`, `+`, `-`, `@`).

**Bằng chứng:** test import file mẫu có 3 dòng lỗi → báo đúng 3 dòng, không ghi dòng nào ở dry-run; test import lại → không trùng; test export khớp số dòng với truy vấn danh sách.

## 9. GIAI ĐOẠN F — TÌM KIẾM

1. Xác định trường tìm, kiểu so khớp (chính xác, tiền tố, chứa, không dấu), phạm vi theo quyền (row-level).
2. Mặc định dùng PostgreSQL: index phù hợp (`pg_trgm` cho tìm một phần, `unaccent` cho không dấu, full-text khi cần). Đo bằng `EXPLAIN ANALYZE` trên dữ liệu cỡ thật.
3. Endpoint tìm kiếm theo chuẩn phân trang/lọc của `api-contract-implementation`.

**Bằng chứng:** test tìm "51F" ra đúng các lượt gửi của biển số chứa "51F" trong bãi người dùng được xem (BR-020); kế hoạch truy vấn dùng index (dán output).

## 10. GIAI ĐOẠN G — XEM NHẬT KÝ AUDIT

1. Audit log đã được ghi trong từng module (cổng module). Giai đoạn này làm **màn hình và endpoint xem**: lọc theo người, hành động, đối tượng, khoảng thời gian; hiển thị trước/sau.
2. Chỉ vai trò được phép (theo PERMISSION_MATRIX) xem; audit log **chỉ thêm, không sửa, không xoá** qua ứng dụng.
3. Dữ liệu nhạy cảm trong before/after được che theo `docs/14`.

**Bằng chứng:** test `LOT_STAFF` gọi endpoint audit → 403 `PERMISSION_DENIED`; test Admin lọc hành động `BARRIER_MANUAL_OPEN` → đúng bản ghi; không có endpoint sửa/xoá audit.

## 11. GIAI ĐOẠN H — DASHBOARD & BÁO CÁO RM-xxx

Skill: `reporting-dashboard-engineering` (toàn bộ).

1. Với mỗi `RM-xxx` trong `REPORTS_AND_METRICS.md`: viết truy vấn tổng hợp, chốt định nghĩa kỳ (ngày theo múi giờ nghiệp vụ, tuần bắt đầu thứ Hai…), quyền xem (row-level theo bãi).
2. Viết **test đối soát**: tạo dữ liệu biết trước (seed cố định) → gọi API báo cáo → so với số tính tay ghi trong test.
3. Hiệu năng: đo trên dữ liệu cỡ thật hoặc giả lập theo `docs/01`; chậm hơn NFR → index, bảng tổng hợp định kỳ hoặc materialized view (refresh bằng job ở giai đoạn B).
4. Frontend: biểu đồ đúng loại (xu hướng → line, so sánh → bar), có trạng thái rỗng, hiển thị kỳ và múi giờ, nút xuất Excel (giai đoạn E).

**Bằng chứng:** test đối soát pass cho từng RM-xxx; bảng thời gian truy vấn trước/sau tối ưu; ảnh chụp dashboard với dữ liệu seed.

## 12. GIAI ĐOẠN I — CẤU HÌNH HỆ THỐNG & THAM SỐ NGHIỆP VỤ

1. Tách **cấu hình kỹ thuật** (biến môi trường, `.env`) khỏi **tham số nghiệp vụ** (bảng giá, ngưỡng, thời hạn) lưu trong DB, có màn hình quản trị theo quyền.
2. Tham số nghiệp vụ có `effective_from` / `effective_to`, không sửa đè bản ghi đã có hiệu lực; thay đổi ghi audit.
3. Ví dụ bảng giá Smart Parking:
   ```sql
   CREATE TABLE pricing_rules (
     id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
     lot_id        uuid   NOT NULL REFERENCES parking_lots(id),
     vehicle_type  text   NOT NULL,              -- 'MOTORBIKE' | 'CAR'
     time_from     time   NOT NULL,              -- khung giờ trong ngày
     time_to       time   NOT NULL,
     price_vnd     integer NOT NULL CHECK (price_vnd >= 0),
     daily_cap_vnd integer NOT NULL CHECK (daily_cap_vnd >= 0),   -- BR-011: trần mỗi 24 giờ
     effective_from timestamptz NOT NULL,
     effective_to   timestamptz,                 -- NULL = đang hiệu lực
     created_by    uuid   NOT NULL REFERENCES users(id),
     created_at    timestamptz NOT NULL DEFAULT now(),
     CHECK (effective_to IS NULL OR effective_to > effective_from)
   );
   ```
   Service tính phí (BR-010, BR-011) luôn chọn bảng giá có hiệu lực **tại thời điểm xe vào** (BR-015), không phải "giá hiện tại"; chỉ `ADMIN` được sửa bảng giá (BR-042).
4. Có cache cho tham số đọc nhiều thì phải có cách làm mới khi thay đổi.

**Bằng chứng:** test lượt gửi xe vắt qua thời điểm đổi giá → tính đúng theo BR-015; test sửa giá → tạo bản ghi mới, bản cũ đóng `effective_to`, có audit.

## 13. GIAI ĐOẠN J — KIỂM THỬ & TÀI LIỆU

1. Chạy toàn bộ test (unit, integration, E2E liên quan) — dán output.
2. Cập nhật `docs/business/CROSS_CUTTING.md`: bảng kiểm kê (trạng thái cuối), quyết định kỹ thuật, lịch job, danh sách template thông báo, chính sách file, định nghĩa kỳ báo cáo & múi giờ, cách chạy job thủ công, cách xử lý dead-letter.
3. Cập nhật `docs/13` (endpoint mới), `docs/15` (sự cố job/thông báo/webhook: triệu chứng → nguyên nhân → khắc phục), `docs/16` (ADR mới), `docs/17`.
4. Cập nhật `modules/MOD-xx.md` của các module được bổ sung năng lực.

## 14. TIÊU CHÍ NGHIỆM THU

- [ ] Mọi hạng mục CC-xx có trạng thái `DONE` (kèm bằng chứng) hoặc `NOT APPLICABLE` (kèm lý do).
- [ ] Job chạy lại không tạo kết quả trùng; job hỏng có dead-letter và cảnh báo.
- [ ] Không có lời gọi email/webhook/API ngoài bên trong transaction nghiệp vụ.
- [ ] Upload kiểm loại bằng nội dung, giới hạn kích thước, tải về có kiểm quyền.
- [ ] Import có dry-run báo lỗi từng dòng; export chống CSV injection và khớp số dòng.
- [ ] Mỗi `RM-xxx` có test đối soát với dữ liệu biết trước; dashboard không có số hardcode.
- [ ] Tham số nghiệp vụ có hiệu lực theo thời gian, phép tính lịch sử dùng đúng giá trị tại thời điểm phát sinh.
- [ ] Mọi endpoint mới có test 401/403 theo PERMISSION_MATRIX và nằm trong OpenAPI / `docs/13`.
- [ ] `docs/business/CROSS_CUTTING.md` phản ánh đúng thực tế.

## 15. BÀN GIAO

1. Bảng CC-xx với trạng thái cuối và bằng chứng.
2. Job: tên, lịch, lệnh chạy thủ công, chính sách retry.
3. Endpoint mới (đường dẫn, quyền) và màn hình mới.
4. Kết quả test đối soát báo cáo và số đo hiệu năng.
5. ADR mới, giả định còn mở, rủi ro vận hành.
6. Skills đã dùng ở từng giai đoạn.
7. Đề xuất: chạy prompt `07-business-logic-end-to-end.md` để rà toàn hệ thống.

## 16. LỆNH BẮT ĐẦU

Bắt đầu bằng Giai đoạn A: đọc `docs/business/` và code hiện có, lập bảng kiểm kê CC-xx. Chưa viết code trước khi bảng kiểm kê có truy vết cho từng dòng.

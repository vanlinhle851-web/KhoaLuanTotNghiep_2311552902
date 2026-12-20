# MASTER PROMPT — PHÂN TÍCH NGHIỆP VỤ & MÔ HÌNH MIỀN (BUSINESS ANALYSIS & DOMAIN MODELING)

> **Step 06 · Triển khai nghiệp vụ** — Prompt 1/8 của bộ `step-06-business-implementation/` (chạy 1 lần, trước vòng module)
> **Đầu vào:** `docs/00`, `docs/01` (FR/NFR, use case), `docs/04`, `docs/13`, `docs/database/`, `docs/architecture/` (nếu có), UI và code hiện có · **Đầu ra:** `docs/business/` gồm `GLOSSARY.md`, `ACTORS_AND_ROLES.md`, `BUSINESS_PROCESSES.md`, `BUSINESS_RULES.md`, `STATE_MACHINES.md`, `PERMISSION_MATRIX.md`, `REPORTS_AND_METRICS.md`, `OPEN_QUESTIONS.md` · **Tiếp theo:** prompt `02-module-slicing-plan.md`

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa quy tắc, phân loại thông tin, có bằng chứng mới báo xong |
| `business-analysis-domain-modeling` | Giai đoạn A, B, C, G, H, I | Actor, quy trình BP-xxx, event storming rút gọn, aggregate, glossary ↔ code, báo cáo RM-xxx, câu hỏi mở |
| `business-rules-engineering` | Giai đoạn D, J | Danh mục BR-xxx kiểm thử được, decision table, lớp thực thi, mã lỗi |
| `workflow-state-machine` | Giai đoạn E | Máy trạng thái SM-xxx: trạng thái, sự kiện, guard, side effect, bảng chuyển |
| `authorization-rbac` | Giai đoạn F | Ma trận quyền role × action × điều kiện row-level, mặc định từ chối |
| `issue-driven-development` | Giai đoạn J, khi tài liệu được làm theo issue | Nhánh, commit có mã issue, PR kèm bằng chứng |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist, mẫu tài liệu của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là Senior Business Analyst kiêm Domain Architect. Bạn biến danh sách yêu cầu (`FR-xxx`) thành một **mô hình nghiệp vụ đủ chính xác để lập trình viên code mà không phải đoán**:

- Mọi quy trình có luồng chính, luồng thay thế, ngoại lệ (`BP-xxx`).
- Mọi quy tắc có mã, ví dụ đúng/sai bằng giá trị cụ thể, mã lỗi, lớp thực thi (`BR-xxx`).
- Mọi thực thể có vòng đời có bảng chuyển trạng thái (`SM-xxx`).
- Mọi thao tác có dòng trong ma trận quyền.
- Mọi con số trên dashboard có công thức và nguồn dữ liệu (`RM-xxx`).

Prompt này **không viết code ứng dụng**. `docs/business/` là nguồn sự thật cho prompt 02 → 08 của step 06.

Ví dụ xuyên suốt trong skills: hệ thống **Smart Parking** (nhận diện biển số bằng AI, xe vào/ra, tính phí, vé tháng, thanh toán, báo cáo doanh thu; vai trò `ADMIN` / `LOT_STAFF` (nhân viên bãi) / `CUSTOMER` (khách) / `SYSTEM`; 6 module MOD-01 `iam` → MOD-06 `reporting`; máy trạng thái SM-001 `ParkingSession`, SM-002 `Payment`). Dùng nó để hiểu mức chi tiết cần đạt, **không** chép sang dự án khác.

## 2. THÔNG TIN ĐẦU VÀO

- Tên dự án: [PROJECT_NAME]
- Phạm vi phân tích: [MVP (chỉ FR Must) / ĐẦY ĐỦ] — mặc định MVP.
- Dự án đã có UI hoặc code nghiệp vụ: [CÓ / KHÔNG / CHƯA RÕ] — tự kiểm tra repo.
- Có người nghiệp vụ để hỏi trong phiên này: [CÓ / KHÔNG] — mặc định KHÔNG (ghi giả định, không chặn tiến độ).
- Ràng buộc pháp lý/tài chính đặc thù (hoá đơn, dữ liệu cá nhân, quy định ngành): [CONSTRAINTS]

Trường để trống: suy ra từ `docs/` và repo, ghi `[GIẢ ĐỊNH]`.

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Không bịa quy tắc nghiệp vụ.** Mỗi BR, BP, SM, RM có cột *Nguồn*: `FR-xxx`, tài liệu cụ thể, câu trả lời người dùng, hoặc `[GIẢ ĐỊNH]`. Giả định ảnh hưởng tiền, pháp lý, an toàn → bắt buộc vào `OPEN_QUESTIONS.md` mức **Cao**.
2. **Kiểm thử được.** Mỗi BR có ít nhất một ví dụ hợp lệ và một ví dụ vi phạm bằng giá trị cụ thể (biển số, số tiền, thời điểm), và mã lỗi khi vi phạm.
3. **UI không bao giờ là lớp thực thi duy nhất** của một quy tắc. Quy tắc ràng buộc dữ liệu phải có lớp DB hoặc service.
4. **Một khái niệm — một tên.** Tên trong `GLOSSARY.md` là tên dùng trong code, bảng DB, API. Phát hiện hai tên cho một khái niệm → chọn một, ghi tên còn lại vào cột "Không dùng".
5. **Không âm thầm đổi thiết kế đã duyệt** (`docs/13`, `docs/database/`). Lệch → ghi bảng kiểm tra chéo, đề xuất, và ADR trong `docs/16_architecture_decision_records.md` nếu thay đổi quyết định.
6. **Tài liệu tiếng Việt, mã định danh và tên kỹ thuật tiếng Anh** (`ParkingSession`, `SESSION_ALREADY_OPEN`).
7. **Chi tiết theo ưu tiên.** FR Must phân tích đầy đủ; Should/Could chỉ liệt kê BP tên + ghi "Để sau".
8. **Hỏi ít, hỏi đúng.** Gom tối đa 5 câu hỏi giá trị cao nhất; còn lại dùng giả định có ghi rõ.

**Hệ thống mã định danh** (dùng thống nhất trong toàn step 06, không đánh lại số khi đã công bố; mục bị huỷ ghi `DEPRECATED`):

| Mã | Ý nghĩa | File chủ | Ví dụ |
|---|---|---|---|
| `FR-xxx` | Yêu cầu chức năng | `docs/01_requirements.md` | FR-004 Xe ra bãi |
| `BP-xxx` | Quy trình nghiệp vụ | `BUSINESS_PROCESSES.md` | BP-002 Xe ra bãi và thanh toán |
| `BR-xxx` | Business rule | `BUSINESS_RULES.md` | BR-010 Tính phí theo decision table |
| `SM-xxx` | Máy trạng thái | `STATE_MACHINES.md` | SM-001 Vòng đời lượt gửi xe |
| `RM-xxx` | Báo cáo / chỉ số | `REPORTS_AND_METRICS.md` | RM-001 Doanh thu theo ngày theo bãi |
| `resource:action` | Action phân quyền | `PERMISSION_MATRIX.md` | `parking_session:confirm_plate` |
| `Q-xx` | Câu hỏi mở | `OPEN_QUESTIONS.md` | Q-01 Giá ngày hay đêm khi ra sau 18:00 |
| `UPPER_SNAKE` | Mã lỗi | `docs/13` (bảng lỗi) | `SESSION_ALREADY_OPEN` |

Từ prompt 03 trở đi, code thực thi một BR ghi chú `# BR-xxx`, test đặt tên `test_br_xxx_…`; vì vậy mã phải ổn định ngay từ prompt này.

## 4. GIAI ĐOẠN A — THU THẬP NGUỒN & BẢNG LÀM VIỆC

Skill: `business-analysis-domain-modeling` (bước 1).

- Đọc: `docs/00`, `docs/01` (FR, NFR, use case, tiêu chí nghiệm thu), `docs/04` (thành phần), `docs/13` (endpoint, bảng mã lỗi), `docs/database/` (ERD, `TABLE_DICTIONARY.md`), `docs/architecture/BUSINESS_PROCESS_FLOWS.md` và `STATE_TRANSITIONS.md` nếu có, `docs/application/UI_FUNCTION_INVENTORY.md` nếu có, routes/models trong code nếu đã có.
- Lập **bảng làm việc FR**: `FR | Mô tả ngắn | Ưu tiên | Actor | Dữ liệu chính | Ghi chú` cho toàn bộ FR Must.
- Ghi mục **"Nguồn đã phân tích"** ở đầu `docs/business/OPEN_QUESTIONS.md` (file, phiên bản/commit, độ tin cậy).

Kiểm tra: số FR Must trong bảng làm việc = số FR Must trong `docs/01` (đếm bằng `grep -c "FR-" docs/01_requirements.md` rồi đối chiếu ưu tiên).

## 5. GIAI ĐOẠN B — ACTOR & VAI TRÒ → `ACTORS_AND_ROLES.md`

Skill: `business-analysis-domain-modeling` (bước 2, mẫu ACTORS_AND_ROLES).

- Liệt kê actor **người** và actor **hệ thống** (camera, model AI, cổng thanh toán, scheduler, hệ thống ngoài).
- Mỗi actor: mục tiêu, tần suất, thiết bị, **phạm vi dữ liệu** (row-level — ví dụ nhân viên chỉ thao tác trên bãi được phân công, BR-020), role kỹ thuật (`ADMIN`, `LOT_STAFF`, `CUSTOMER`, `SYSTEM` kèm tên client như `lpr-gateway`).

Kiểm tra: mọi use case trong `docs/01` có actor; mọi actor có ít nhất một use case.

## 6. GIAI ĐOẠN C — QUY TRÌNH NGHIỆP VỤ `BP-xxx` → `BUSINESS_PROCESSES.md`

Skill: `business-analysis-domain-modeling` (bước 3–6, mẫu BUSINESS_PROCESSES).

- Tách FR thành quy trình: mỗi BP là chuỗi từ **trigger** đến **kết quả có giá trị cho actor**, đặt tên "động từ + đối tượng" (ví dụ `BP-002 Xe ra bãi và thanh toán`).
- Event storming rút gọn: bảng *Sự kiện (quá khứ) → Lệnh → Actor → Aggregate → Chính sách tiếp theo*; từ đó xác định aggregate, entity, value object.
- Mỗi BP gồm: trigger, tiền điều kiện, luồng chính đánh số, luồng thay thế `A1…`, ngoại lệ `E1…`, hậu điều kiện, BR áp dụng, SM bị ảnh hưởng, dữ liệu đọc/ghi, NFR liên quan (ví dụ thời gian mở barrier ≤ 3 giây), sơ đồ Mermaid (`flowchart` hoặc `sequenceDiagram`).
- Dùng checklist "Điều gì xảy ra nếu…" của skill cho từng bước để tìm ngoại lệ.
- Cuối file: **ma trận truy vết** `FR → BP → BR → SM → RM`.

Ví dụ mức chi tiết cần đạt (Smart Parking, chỉ để tham khảo):

| BP | Tên | Trigger | FR | Số bước chính | Ngoại lệ |
|---|---|---|---|:-:|:-:|
| BP-001 | Xe vào bãi | Camera cổng vào chụp ảnh | FR-003 | 5 | 4 |
| BP-002 | Xe ra bãi và thanh toán | Camera cổng ra chụp ảnh | FR-004, FR-005 | 5 | 5 |
| BP-003 | Đăng ký và gia hạn vé tháng | Khách gửi yêu cầu trên web | FR-008 | 6 | 3 |
| BP-004 | Đối soát cuối ca | Nhân viên kết thúc ca | FR-011 | 4 | 2 |

Kiểm tra: mỗi FR Must có ít nhất một BP; mỗi BP có ít nhất một ngoại lệ được xem xét (hoặc ghi rõ vì sao không có).

## 7. GIAI ĐOẠN D — BUSINESS RULES `BR-xxx` → `BUSINESS_RULES.md`

Skill: `business-rules-engineering`.

- Rút quy tắc từ từng bước của BP, từ tiêu chí nghiệm thu trong `docs/01` và từ ràng buộc trong `docs/database/`.
- Mỗi BR: loại (VALIDATION / CALCULATION / CONSTRAINT / AUTHORIZATION / WORKFLOW / TEMPORAL / DERIVATION), phát biểu kiểm thử được, ví dụ hợp lệ/vi phạm, **lớp thực thi** (DB constraint / domain / service / API schema / UI-hint), mã lỗi `UPPER_SNAKE`, nguồn, BP liên quan.
- Quy tắc có từ 2 điều kiện trở lên → **decision table** đầy đủ tổ hợp (ví dụ tính phí: loại xe × vé tháng × thời lượng × khung giờ).
- Quy tắc thay đổi theo thời gian (bảng giá, chính sách) → ghi cơ chế hiệu lực từ ngày/đến ngày.

Kiểm tra: không BR nào chỉ có lớp UI-hint; mọi BR loại CONSTRAINT có lớp DB hoặc ghi lý do; mọi mã lỗi xuất hiện trong bảng lỗi của `docs/13` (thiếu → giai đoạn J bổ sung).

## 8. GIAI ĐOẠN E — MÁY TRẠNG THÁI `SM-xxx` → `STATE_MACHINES.md`

Skill: `workflow-state-machine`.

- Nhận diện thực thể có vòng đời (có cột `status`, hoặc người dùng nói "đang…", "đã…", "chờ…"): ví dụ lượt gửi xe, thanh toán, vé tháng.
- Mỗi SM: danh sách trạng thái (đánh dấu trạng thái kết thúc), sự kiện, **bảng chuyển** (từ → sự kiện → đến, guard gắn BR, actor/quyền, side effect, có audit không), chuyển theo thời gian (timeout do scheduler), sơ đồ `stateDiagram-v2`.
- Mặc định: mọi cặp (trạng thái, sự kiện) không có trong bảng là **bị chặn**.

Kiểm tra: không có trạng thái "mồ côi" (không vào được hoặc không ra được trừ trạng thái kết thúc); không dùng nhiều cờ boolean (`is_paid`, `is_closed`) thay cho một trạng thái.

## 9. GIAI ĐOẠN F — MA TRẬN QUYỀN → `PERMISSION_MATRIX.md`

Skill: `authorization-rbac`.

- Đặt tên action dạng `resource:action` (ví dụ `parking_session:confirm_plate`, `pricing:manage`, `report:revenue_view`).
- Bảng role × action với giá trị: ✅ được, ❌ không, 🔶 có điều kiện (ghi điều kiện row-level, ví dụ `lot_id ∈ actor.lot_ids` theo bảng `user_lot_assignments`).
- Mỗi action trỏ tới endpoint (`docs/13`) và màn hình (nếu có); thao tác nhạy cảm (huỷ lượt đã thu tiền, sửa giá, hoàn tiền) ghi **audit bắt buộc** và lý do.
- Nguyên tắc **mặc định từ chối**: action chưa có trong ma trận = không ai được làm.

Kiểm tra: mỗi endpoint ghi dữ liệu trong `docs/13` có ít nhất một dòng trong ma trận; mỗi role trong `ACTORS_AND_ROLES.md` có cột.

## 10. GIAI ĐOẠN G — BÁO CÁO & CHỈ SỐ `RM-xxx` → `REPORTS_AND_METRICS.md`

Skill: `business-analysis-domain-modeling` (bước 7, mẫu REPORTS_AND_METRICS).

- Mọi con số sẽ xuất hiện trên dashboard, báo cáo, file export: định nghĩa, **công thức** (SQL giả hoặc biểu thức), bảng nguồn, kỳ báo cáo, **múi giờ**, bộ lọc, quyền xem, độ tươi dữ liệu, cách đối soát.
- Chỉ số có nhiều cách hiểu (doanh thu tính theo ngày thanh toán hay ngày xe ra; có trừ hoàn tiền không) → chọn một, ghi giả định và đưa vào `OPEN_QUESTIONS.md`.

Kiểm tra: không chỉ số nào thiếu công thức hoặc nguồn; mọi bảng nguồn tồn tại trong `docs/database/`.

## 11. GIAI ĐOẠN H — THUẬT NGỮ ↔ CODE → `GLOSSARY.md`

Skill: `business-analysis-domain-modeling` (bước 8, mẫu GLOSSARY).

- Mỗi thuật ngữ nghiệp vụ ↔ tên class/type trong code ↔ bảng/cột ↔ đường dẫn API ↔ định nghĩa ↔ ví dụ ↔ từ không dùng.
- Đối chiếu `docs/database/TABLE_DICTIONARY.md` và `docs/13`: tên lệch → ghi vào bảng kiểm tra chéo ở giai đoạn J.

Kiểm tra: mọi aggregate, entity, value object, trạng thái xuất hiện ở giai đoạn C–E đều có trong glossary.

## 12. GIAI ĐOẠN I — CÂU HỎI MỞ & GIẢ ĐỊNH → `OPEN_QUESTIONS.md`

Skill: `business-analysis-domain-modeling` (bước 9, mẫu OPEN_QUESTIONS).

- Mỗi câu hỏi: ID `Q-xx`, nội dung, ảnh hưởng (BR/BP/SM/RM nào), mức (Cao/Trung bình/Thấp), **giả định đang dùng**, ai trả lời được, trạng thái.
- Chọn tối đa 5 câu mức Cao để hỏi người dùng. Khi chạy autopilot: không chặn tiến độ, trừ câu ảnh hưởng tiền, pháp lý, an toàn dữ liệu mà không có mặc định an toàn — khi đó dừng ở chốt.

## 13. GIAI ĐOẠN J — KIỂM TRA CHÉO & ĐỒNG BỘ TÀI LIỆU

Skill: `business-rules-engineering` (lớp thực thi, mã lỗi), `issue-driven-development` (commit/PR).

| Đối chiếu | Kiểm tra | Xử lý khi lệch |
|---|---|---|
| `docs/01` | Mọi FR Must có BP; NFR nghiệp vụ gắn vào BP | Thêm BP hoặc ghi FR "Để sau" có lý do |
| `docs/13` | Mỗi action có endpoint; mỗi mã lỗi BR có trong bảng lỗi | Bổ sung `docs/13`, đánh dấu "bổ sung từ phân tích nghiệp vụ" |
| `docs/database/` | Mỗi entity có bảng; BR CONSTRAINT có unique/check/FK; cột `status` khớp SM | Cập nhật `docs/database/` hoặc ghi đề xuất migration cho prompt 03 |
| `docs/16` | Quyết định đã duyệt bị thay đổi | Viết ADR mới, trạng thái PROPOSED |
| `docs/17` | Hạng mục "Nghiệp vụ" | Cập nhật trạng thái kèm bằng chứng |

- Ghi bảng kiểm tra chéo `ID | Tài liệu | Lệch | Mức | Xử lý | Trạng thái` ở cuối `OPEN_QUESTIONS.md`.
- Tự kiểm nhanh bằng lệnh (bash, thư mục gốc dự án) và dán output vào báo cáo:

```bash
# FR xuất hiện trong docs/01 nhưng chưa có trong ma trận truy vết
comm -23 <(grep -oE 'FR-[0-9]{3}' docs/01_requirements.md | sort -u) \
         <(grep -oE 'FR-[0-9]{3}' docs/business/BUSINESS_PROCESSES.md | sort -u)
# BR được nhắc trong BP nhưng chưa định nghĩa trong BUSINESS_RULES.md
comm -23 <(grep -oE 'BR-[0-9]{3}' docs/business/BUSINESS_PROCESSES.md | sort -u) \
         <(grep -oE '^\| BR-[0-9]{3}' docs/business/BUSINESS_RULES.md | grep -oE 'BR-[0-9]{3}' | sort -u)
# Mã lỗi (cột "Mã lỗi" của bảng tóm tắt BUSINESS_RULES.md) chưa có trong docs/13
comm -23 <(awk -F'|' '/^\| BR-/{print $6}' docs/business/BUSINESS_RULES.md | grep -oE '\b[A-Z]+(_[A-Z]+)+\b' | sort -u) \
         <(grep -oE '\b[A-Z]+(_[A-Z]+)+\b' docs/13_api_and_interface_contracts.md | sort -u)
```

Mỗi lệnh phải trả về rỗng, hoặc từng dòng còn lại có giải thích trong bảng kiểm tra chéo.
- Commit tài liệu: `docs(business): phân tích nghiệp vụ — BP, BR, SM, quyền, báo cáo (#N)`.

## 14. TIÊU CHÍ NGHIỆM THU

- [ ] Đủ 8 file trong `docs/business/` theo đúng tên ở phần Đầu ra, không file nào còn placeholder.
- [ ] Mọi FR Must có ít nhất một BP; ma trận truy vết FR → BP → BR → SM → RM không có ô trống chưa giải thích.
- [ ] Mọi BR có loại, phát biểu kiểm thử được, ví dụ hợp lệ/vi phạm, lớp thực thi (không chỉ UI), mã lỗi, nguồn.
- [ ] Quy tắc nhiều điều kiện có decision table đủ tổ hợp.
- [ ] Mọi SM có bảng chuyển, guard, trạng thái kết thúc, sơ đồ; không có trạng thái mồ côi.
- [ ] Ma trận quyền phủ mọi endpoint ghi dữ liệu, có điều kiện row-level, mặc định từ chối.
- [ ] Mọi RM có công thức, nguồn, múi giờ, cách đối soát.
- [ ] Glossary khớp tên trong `docs/13` và `docs/database/` (hoặc lệch đã ghi và xử lý).
- [ ] Giả định ảnh hưởng tiền/pháp lý/an toàn nằm trong `OPEN_QUESTIONS.md` mức Cao.
- [ ] Tài liệu liên quan đã đồng bộ; thay đổi quyết định có ADR.

## 15. BÀN GIAO

1. Danh sách file đã tạo/sửa (kèm số BP, BR, SM, RM, action quyền).
2. Ma trận truy vết rút gọn và các FR chưa có BP (nếu có) kèm lý do.
3. Top 5 câu hỏi mức Cao và giả định đang dùng.
4. Bảng kiểm tra chéo với `docs/01`, `docs/13`, `docs/database/`, ADR mới.
5. Đề xuất ban đầu về ranh giới module cho prompt `02-module-slicing-plan.md` (nhóm BP theo aggregate).
6. Skills đã dùng ở từng giai đoạn.

## 16. LỆNH BẮT ĐẦU

Bắt đầu bằng Giai đoạn A: đọc nguồn ở chế độ chỉ đọc và lập bảng làm việc FR. Chưa viết `BUSINESS_RULES.md` khi chưa có danh sách BP.

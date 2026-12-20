---
name: business-analysis-domain-modeling
description: Kỹ thuật phân tích nghiệp vụ và mô hình miền cho dự án phần mềm/AI — từ yêu cầu FR và ý tưởng rút ra actor, vai trò, quy trình nghiệp vụ BP-xxx (luồng chính, luồng thay thế, ngoại lệ), event storming rút gọn, aggregate, entity, value object, thuật ngữ thống nhất giữa nghiệp vụ và code, định nghĩa báo cáo RM-xxx và danh sách câu hỏi mở. Dùng khi viết docs/business/GLOSSARY.md, ACTORS_AND_ROLES.md, BUSINESS_PROCESSES.md, REPORTS_AND_METRICS.md, OPEN_QUESTIONS.md, khi chia module nghiệp vụ, hoặc khi yêu cầu còn mơ hồ cần làm rõ trước khi code. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Business Analysis & Domain Modeling

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/01-business-analysis.md` (giai đoạn A, B, C, G, H, I), `prompts/02-module-slicing-plan.md` (nhóm BP theo aggregate) · Skill liên quan: `engineering-guardrails`, `business-rules-engineering`, `workflow-state-machine`, `authorization-rbac`, `module-vertical-slicing`

Mục tiêu: lập trình viên đọc `docs/business/` là biết **ai làm gì, theo thứ tự nào, khi sai thì sao, dữ liệu nào thay đổi, con số nào tính thế nào** — không phải đoán, không phải hỏi lại.

## Khi nào dùng

- Bắt đầu step 06 (prompt 01) sau khi có `docs/01` và thiết kế dữ liệu ở step 02.
- Khi một FR chỉ có một câu mô tả ("quản lý vé tháng") và chưa rõ luồng.
- Khi chia module (prompt 02): nhóm BP theo aggregate để tìm ranh giới module.
- Khi phát hiện hai tên cho cùng một khái niệm trong code, DB, API.

## Đầu vào cần có

`docs/01` (FR, NFR, use case, tiêu chí nghiệm thu), `docs/13` (endpoint, mã lỗi), `docs/database/` (ERD, từ điển bảng), UI hoặc code hiện có nếu có. Thiếu → ghi `[GIẢ ĐỊNH]` theo `engineering-guardrails`.

## Quy trình

1. **Bảng làm việc FR.** Mỗi FR Must một dòng: mô tả, actor, dữ liệu chính, ghi chú. Đây là danh sách phải phủ hết.
2. **Actor & phạm vi dữ liệu.** Tách actor người và actor hệ thống (camera, model AI, cổng thanh toán, scheduler). Với mỗi actor ghi **phạm vi dữ liệu row-level** ngay từ đầu — đây là nguồn của điều kiện quyền ở `PERMISSION_MATRIX.md`.
3. **Use case → BP.** Một BP là chuỗi từ trigger đến kết quả có giá trị cho actor, thường 4–12 bước. Quá 15 bước → tách BP. Một bước không đem lại gì cho ai → gộp. Tên: động từ + đối tượng.
4. **Event storming rút gọn.** Liệt kê sự kiện ở thì quá khứ ("Xe đã vào bãi"), rồi hỏi: lệnh nào gây ra, ai ra lệnh, dữ liệu nào bị đổi (aggregate), sau sự kiện thì chính sách nào tự chạy ("khi… thì…"). Chính sách tự chạy thường là job nền, thông báo hoặc chuyển trạng thái theo thời gian.
5. **Aggregate, entity, value object.**
   - Aggregate root = ranh giới nhất quán trong **một transaction**; bất biến của nó phải đúng sau mỗi lệnh.
   - Entity có định danh và vòng đời; value object so sánh theo giá trị, bất biến (biển số chuẩn hoá, số tiền, khoảng thời gian).
   - Bất biến của aggregate chính là BR loại CONSTRAINT → chuyển sang `business-rules-engineering`.
6. **Luồng thay thế & ngoại lệ.** Với **từng bước** của luồng chính, chạy checklist "Điều gì xảy ra nếu…" bên dưới. Mỗi câu trả lời khác "không áp dụng" là một `A…` hoặc `E…`.
7. **Báo cáo & chỉ số.** Mỗi con số có định nghĩa, công thức, nguồn, kỳ, múi giờ, bộ lọc, quyền xem, độ tươi, cách đối soát. Chỉ số có hai cách hiểu → chọn một và ghi câu hỏi mở.
8. **Glossary ↔ code.** Chốt một tên tiếng Anh cho mỗi khái niệm và dùng nhất quán ở class, bảng, cột, endpoint, mã lỗi.
9. **Câu hỏi mở.** Gom điểm mù, xếp mức ảnh hưởng, ghi giả định đang dùng để không chặn tiến độ.

## Checklist "Điều gì xảy ra nếu…" (áp cho từng bước)

| # | Tình huống | Ví dụ Smart Parking |
|:-:|---|---|
| 1 | Dữ liệu vào sai định dạng hoặc thiếu | Camera trả biển số rỗng |
| 2 | Dữ liệu trùng / thao tác lặp lại | Callback thanh toán gửi 2 lần |
| 3 | Hai người thao tác cùng lúc | Hai nhân viên cùng xác nhận một lượt |
| 4 | Người dùng huỷ giữa chừng | Khách bỏ đi khi đang chờ thanh toán |
| 5 | Quá hạn / timeout | Không thanh toán sau 15 phút (BR-024) |
| 6 | Không đủ quyền | Nhân viên bãi A thao tác lượt của bãi B |
| 7 | Hệ thống ngoài lỗi hoặc chậm | Cổng thanh toán không phản hồi |
| 8 | AI không chắc chắn hoặc sai | Confidence 0.62 — vùng cần nhân viên duyệt (BR-031) |
| 9 | Đối tượng ở trạng thái không phù hợp | Yêu cầu ra cho lượt đã đóng |
| 10 | Dữ liệu tham chiếu thay đổi giữa chừng | Bảng giá đổi khi xe đang trong bãi |

## Mẫu — `ACTORS_AND_ROLES.md`

```markdown
# Actor & vai trò — Smart Parking

| Actor | Loại | Mục tiêu chính | Tần suất · thiết bị | Phạm vi dữ liệu | Role kỹ thuật |
|---|---|---|---|---|---|
| Nhân viên bãi | Người | Cho xe ra vào nhanh, xử lý nhận diện sai, thu tiền mặt | Liên tục trong ca · máy tính tại cổng | Chỉ bãi được phân công (`lot_id ∈ user_lot_assignments`, BR-020) | `LOT_STAFF` |
| Admin | Người | Cấu hình giá, quản lý nhân viên, xem doanh thu | Hằng ngày · web | Toàn hệ thống | `ADMIN` |
| Khách | Người | Gửi xe, mua vé tháng, xem lịch sử | Thỉnh thoảng · điện thoại | Dữ liệu của chính mình (BR-021) | `CUSTOMER` |
| Camera + model nhận diện | Hệ thống | Gửi ảnh và biển số dự đoán | Mỗi lượt xe | Không đọc dữ liệu khác | `SYSTEM` (client `lpr-gateway`) |
| Cổng thanh toán | Hệ thống ngoài | Báo kết quả giao dịch | Mỗi giao dịch | Chỉ giao dịch nó tạo | `SYSTEM` (client `payment-gateway`) |
| Scheduler | Hệ thống | Nhắc gia hạn vé, timeout thanh toán, tổng hợp báo cáo | Theo lịch | Theo job | `SYSTEM` (client `scheduler`) |
```

## Mẫu — `BUSINESS_PROCESSES.md` (một BP đầy đủ)

````markdown
## BP-002 · Xe ra bãi và thanh toán

| Thuộc tính | Giá trị |
|---|---|
| Nguồn | FR-004, FR-005, FR-009 |
| Actor | Camera + model (`SYSTEM`/`lpr-gateway`), Nhân viên bãi (`LOT_STAFF`), Khách, Cổng thanh toán (`SYSTEM`/`payment-gateway`) |
| Trigger | Xe dừng trước cổng ra, camera chụp ảnh |
| Tiền điều kiện | Có lượt gửi `ACTIVE` cùng biển số chuẩn hoá tại bãi này |
| Hậu điều kiện | Lượt gửi `CLOSED`, thanh toán `SUCCEEDED` (nếu phí > 0), sự kiện mở barrier được ghi log |
| BR áp dụng | BR-001, BR-007, BR-008, BR-010, BR-011, BR-012 (khi có MOD-04), BR-020, BR-024, BR-030, BR-031, BR-032, BR-036 |
| SM ảnh hưởng | SM-001 ParkingSession, SM-002 Payment |
| NFR | Từ lúc chụp ảnh đến mở barrier ≤ 3 giây khi phí = 0 (NFR-002) |
| Dữ liệu | Đọc `parking_sessions`, `subscriptions`, `pricing_rules` · Ghi `parking_sessions`, `payments`, `session_transitions`, `audit_logs`, `outbox_events` |

**Luồng chính**
1. Camera gửi ảnh, model trả biển số + confidence (≥ 0.90 → tự chấp nhận theo BR-030).
2. Hệ thống chuẩn hoá biển số (BR-001), tìm lượt `ACTIVE` tại bãi.
3. Tính phí theo decision table BR-010 (15 phút đầu miễn phí), trần mỗi 24 giờ BR-011, vé tháng còn hiệu lực BR-012 (khi đã có MOD-04).
4. Phí > 0 → sự kiện `REQUEST_EXIT`, lượt chuyển `AWAITING_PAYMENT`, tạo yêu cầu thanh toán, hiển thị QR.
5. Cổng thanh toán gọi callback thành công → `PAYMENT_SUCCEEDED`, lượt `CLOSED`, mở barrier.

**Luồng thay thế**
- A1 (bước 4) Phí = 0 → sự kiện `EXIT_WITHOUT_FEE`, lượt `CLOSED`, mở barrier ngay.
- A2 (bước 5) Khách trả tiền mặt → nhân viên của bãi xác nhận đã thu (BR-036), ghi audit.

**Ngoại lệ**
- E1 (bước 1) 0.60 ≤ confidence < 0.90 → chờ nhân viên xác nhận biển số trên màn hình duyệt (BR-031); < 0.60 hoặc model lỗi → nhân viên nhập tay (BR-032).
- E2 (bước 2) Không có lượt mở khớp biển số → không mở barrier, chuyển nhân viên tra cứu thủ công (BR-008).
- E3 (bước 5) Quá 15 phút chưa thanh toán → `PAYMENT_TIMEOUT`, lượt về `ACTIVE` (BR-024).
- E4 (bước 4) Cổng thanh toán lỗi/timeout → cho phép A2, ghi sự cố.
- E5 (bước 5) Callback thành công gửi lặp → bỏ qua lần sau theo idempotency key; một lượt tối đa một thanh toán `SUCCEEDED` (BR-025).

```mermaid
sequenceDiagram
    participant Cam as Camera/AI
    participant Sys as Hệ thống
    participant Op as Nhân viên
    participant Pay as Cổng thanh toán
    Cam->>Sys: Ảnh + biển số dự đoán (confidence)
    Sys->>Sys: Chuẩn hoá (BR-001) · tìm lượt ACTIVE · tính phí (BR-010)
    alt Phí = 0
        Sys-->>Op: Mở barrier (EXIT_WITHOUT_FEE)
    else Phí > 0
        Sys->>Pay: Tạo yêu cầu thanh toán (idempotency key)
        Pay-->>Sys: Callback SUCCEEDED
        Sys-->>Op: Mở barrier (PAYMENT_SUCCEEDED)
    end
```
````

Cuối file luôn có **event storming** và **ma trận truy vết**:

```markdown
## Event storming rút gọn
| Sự kiện (quá khứ) | Lệnh | Actor | Aggregate | Chính sách tiếp theo |
|---|---|---|---|---|
| Xe đã vào bãi | RecordEntry | `SYSTEM` (lpr-gateway) | ParkingSession | Confidence trong vùng BR-031 → yêu cầu nhân viên xác nhận |
| Đã yêu cầu ra bãi | RequestExit | `SYSTEM` (lpr-gateway) / `LOT_STAFF` | ParkingSession | Phí > 0 → tạo yêu cầu thanh toán |
| Thanh toán đã thành công | (callback) | `SYSTEM` (payment-gateway) | Payment | Đóng lượt gửi, mở barrier |
| Vé tháng sắp hết hạn | (lịch) | `SYSTEM` (scheduler) | Subscription | Gửi nhắc gia hạn trước 3 ngày (BR-041) |

## Aggregate · entity · value object
| Khái niệm | Loại | Bất biến phải giữ |
|---|---|---|
| ParkingSession | Aggregate root | Mỗi biển số tối đa 1 lượt mở trong toàn hệ thống (BR-003) |
| Payment | Aggregate root | Một lượt gửi không có 2 thanh toán `SUCCEEDED` (BR-025) |
| Subscription | Aggregate root | Không chồng thời gian hiệu lực cho cùng biển số (BR-040) |
| ParkingLot | Entity (danh mục) | Sức chứa > 0 |
| LicensePlate | Value object | Định dạng hợp lệ sau chuẩn hoá (BR-001) |
| Money | Value object | `Decimal`, đơn vị VND, không âm |

## Ma trận truy vết
| FR | BP | BR | SM | RM |
|---|---|---|---|---|
| FR-004 Xe ra bãi | BP-002 | BR-001, BR-007, BR-010, BR-011, BR-020 | SM-001, SM-002 | RM-001 |
```

## Mẫu — `GLOSSARY.md`

```markdown
| Thuật ngữ nghiệp vụ | Tên trong code | Bảng / cột | API | Định nghĩa | Ví dụ | Không dùng |
|---|---|---|---|---|---|---|
| Lượt gửi xe | `ParkingSession` | `parking_sessions` | `/api/v1/parking-sessions` | Một lần xe vào và ra một bãi | Lượt #A1F3 của 51F-123.45 | "vé", "phiên" |
| Biển số chuẩn hoá | `LicensePlate.normalized` | `parking_sessions.plate_normalized` | `plate` | Viết hoa, bỏ khoảng trắng, dấu chấm, gạch | `51F12345` | "biển kiểm soát" |
| Vé tháng | `Subscription` | `subscriptions` | `/api/v1/subscriptions` | Quyền gửi miễn phí trong thời hạn | 01/12 → 31/12 | "thẻ tháng", "monthly pass" |
| Bảng giá | `PricingRule` (bản ghi) · `Tariff` (value object khi tính phí) | `pricing_rules` | `/api/v1/pricing-rules` | Mức phí có hiệu lực theo khoảng thời gian (BR-015) | Từ 01/01/2027 | "biểu phí" |
```

## Mẫu — `REPORTS_AND_METRICS.md`

```markdown
### RM-001 · Doanh thu theo ngày theo bãi
| Thuộc tính | Giá trị |
|---|---|
| Định nghĩa | Tổng tiền thanh toán thành công trong ngày |
| Công thức | `SUM(p.amount) WHERE p.status = 'SUCCEEDED' AND p.paid_at` thuộc ngày theo giờ `Asia/Ho_Chi_Minh`, `GROUP BY s.lot_id, ngày` |
| Nguồn | `payments p JOIN parking_sessions s ON p.session_id = s.id` |
| Bộ lọc | Khoảng ngày, bãi |
| Quyền xem | `report:revenue_view` — `ADMIN` mọi bãi; `LOT_STAFF` chỉ bãi được phân công (BR-020) |
| Độ tươi | ≤ 1 phút `[GIẢ ĐỊNH]` |
| Đối soát | Bằng tổng cột `amount` của file export giao dịch cùng bộ lọc |
| Quy tắc liên quan | BR-027 hoàn tiền trừ vào doanh thu của ngày hoàn |
```

## Mẫu — `OPEN_QUESTIONS.md`

```markdown
## Nguồn đã phân tích
| Nguồn | Phiên bản | Độ tin cậy |
|---|---|---|
| docs/01_requirements.md | commit a1b2c3d | Cao |

## Câu hỏi mở
| ID | Câu hỏi | Ảnh hưởng | Mức | Giả định đang dùng | Người trả lời | Trạng thái |
|---|---|---|---|---|---|---|
| Q-01 | Xe vào ban ngày, ra sau 18:00 tính giá ngày hay đêm? | BR-010, RM-001 | Cao | Theo giờ vào | Chủ bãi | OPEN |

## Kiểm tra chéo
| ID | Tài liệu | Lệch | Mức | Xử lý | Trạng thái |
|---|---|---|---|---|---|
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| BP chỉ có luồng chính | Chạy checklist 10 tình huống cho từng bước |
| Mô tả BP theo màn hình ("bấm nút Lưu") | Mô tả theo hành vi nghiệp vụ; màn hình là chi tiết của prompt 05 |
| Một khái niệm ba tên (vé, phiên, lượt) | Một tên trong glossary, các tên khác vào cột "Không dùng" |
| Chỉ số "doanh thu" không có múi giờ | Ghi múi giờ, kỳ, cách đối soát |
| Giả định ẩn trong câu chữ | Mọi giả định có ID trong `OPEN_QUESTIONS.md` |
| Aggregate to bằng cả hệ thống | Ranh giới = thứ phải nhất quán trong một transaction |

## Đầu ra & tiêu chí đạt

- [ ] Mọi FR Must có ít nhất một BP, ma trận truy vết đầy đủ.
- [ ] Mỗi BP có trigger, tiền/hậu điều kiện, luồng chính, luồng thay thế, ngoại lệ, BR, SM, dữ liệu, sơ đồ.
- [ ] Bảng aggregate/entity/value object có bất biến; bất biến đã chuyển thành BR.
- [ ] Glossary phủ mọi khái niệm, khớp tên trong code/DB/API.
- [ ] Mọi RM có công thức, nguồn, múi giờ, quyền xem, cách đối soát.
- [ ] Câu hỏi mở có giả định đang dùng và mức ảnh hưởng.

---
name: module-vertical-slicing
description: Chia hệ thống thành các module nghiệp vụ (bounded context) theo lát cắt dọc — xác định ranh giới, bảng dữ liệu chủ sở hữu, đồ thị phụ thuộc không vòng, thứ tự triển khai (IAM và master data trước), spec từng module có Module DoD, map module với issue và milestone, ước lượng và kiểm tra chéo không để BP, BR, SM, RM mồ côi. Dùng khi lập MODULE_PLAN.md, viết docs/business/modules/MOD-xx, chọn module làm tiếp trong vòng module, hoặc khi cần tách, gộp, đổi thứ tự module. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Module Vertical Slicing

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/02-module-slicing-plan.md` (Giai đoạn B → G); autopilot dùng lại để chọn module tiếp theo trong vòng 03 → 04 → 05 · Skill liên quan: `engineering-guardrails`, `business-analysis-domain-modeling`, `authorization-rbac`, `github-issue-authoring` (step 04)

Một module tốt là **một lát cắt dọc nghiệp vụ**: có bảng dữ liệu riêng, luật riêng, API riêng, màn hình riêng, test riêng — làm xong là người dùng **dùng được thật một phần nghiệp vụ**. Module xấu là "một lớp kỹ thuật" (Backend, UI) hoặc "một bảng" (UsersModule chỉ có CRUD).

## Khi nào dùng

- Lập `docs/business/MODULE_PLAN.md` và các file `modules/MOD-xx-<slug>.md` (prompt 02).
- Autopilot cần chọn module kế tiếp sau một cổng module.
- Phát hiện module quá to, phụ thuộc vòng, hoặc BR rơi vào khe giữa hai module → tách/gộp lại.

## Đầu vào cần có

`docs/business/*` của prompt 01 (BP, BR, SM, PERMISSION_MATRIX, RM, glossary), `docs/database/` (bảng), `docs/13` (endpoint), `docs/09` (cấu trúc code), issue/milestone của step 04.

## Tiêu chí ranh giới

Gom vào **cùng một module** khi các thứ sau trùng nhau nhiều nhất:

| Tín hiệu | Câu hỏi kiểm tra | Ví dụ Smart Parking |
|---|---|---|
| Vòng đời chung | Cùng một máy trạng thái SM-xxx? | SM-001 `ParkingSession`: ACTIVE → AWAITING_PAYMENT → CLOSED / VOIDED |
| Luật chung | Các BR luôn được kiểm tra cùng nhau? | BR-003 "mỗi biển số tối đa một lượt mở", BR-002 "xe vào phải qua làn IN" |
| Giao dịch chung | Phải ghi trong cùng một transaction? | Tạo lượt gửi + lưu kết quả nhận diện |
| Ngôn ngữ chung | Thuật ngữ mang cùng một nghĩa? | "Lượt gửi" khác "Thanh toán" → hai module |
| Actor chính | Cùng một nhóm người dùng thao tác? | `LOT_STAFF` ở cổng vs `CUSTOMER` mua vé tháng |
| Tốc độ thay đổi | Thay đổi cùng lúc khi nghiệp vụ đổi? | Bảng giá đổi theo mùa, quy trình cổng ít đổi |

Quy tắc cứng:
- **Một bảng — một module chủ.** Module khác chỉ đọc qua service/query công khai hoặc view; không `INSERT/UPDATE` chéo.
- **Một BR — một module chủ quản**: module ra quyết định. BR liên module: BR-012 "vé tháng còn hiệu lực → phí 0" thuộc `subscription` (MOD-04); `parking-session` (MOD-03) gọi `subscription.has_valid(plate, at)` khi tính phí. BR-024 "thanh toán hết hạn sau 15 phút" thuộc `payment` (MOD-05), phát sự kiện để MOD-03 chuyển lượt về `ACTIVE`.
- **Cỡ hợp lý:** 3–12 BR, 1–3 aggregate, làm xong trong khoảng 1–2 tuần cho một người `[ƯỚC LƯỢNG]`. To hơn → tách theo quy trình con; nhỏ hơn → gộp.

## Đồ thị phụ thuộc và thứ tự

Ba loại phụ thuộc, ghi rõ trên đồ thị:
- **đọc** — cần dữ liệu của module kia (qua query service).
- **gọi** — cần quyết định đồng bộ của module kia (service call).
- **sự kiện** — phản ứng sau khi module kia làm xong (event / outbox).

```mermaid
flowchart LR
    M03[MOD-03 parking-session] -->|đọc| M02[MOD-02 master-data]
    M03 -->|đọc| M01[MOD-01 iam]
    M02 -->|đọc| M01
    M04[MOD-04 subscription] -->|mở rộng tính phí BR-012| M03
    M05[MOD-05 payment] -->|đọc lượt gửi| M03
    M05 -.->|sự kiện PAYMENT_SUCCEEDED / timeout| M03
    M06[MOD-06 reporting] -.->|đọc| M03
    M06 -.->|đọc| M04
    M06 -.->|đọc| M05
```

Thứ tự triển khai:
1. **IAM** (user, role, đăng nhập, phân công) — mọi module khác cần người dùng và quyền.
2. **Master data** — danh mục module khác đọc (bãi, cổng, bảng giá).
3. **Nghiệp vụ lõi**, ưu tiên **rủi ro cao trước** (có AI, có thanh toán, có đồng thời) để lộ vấn đề sớm.
4. **Nghiệp vụ phụ** (vé tháng, khuyến mãi…).
5. **Xuyên suốt** (`PROMPT 06`): báo cáo/dashboard, thông báo, import/export — làm khi các module nguồn đã `DONE`.

Gặp **vòng phụ thuộc** (A gọi B, B gọi A): tách phần chung thành module nền, hoặc đổi một chiều thành sự kiện. Ghi ADR.

## Mẫu `docs/business/MODULE_PLAN.md`

```markdown
# MODULE PLAN — <Tên dự án>

> Nguồn: docs/business/* (prompt 01) · Cập nhật: YYYY-MM-DD · Quy tắc chọn module tiếp theo: module NOT STARTED đầu tiên có mọi phụ thuộc DONE.

## Danh sách module (theo thứ tự thực hiện)
| # | Mã | Module | Phụ thuộc | Cách làm | AI | Epic | Milestone | Ước lượng BE/AI/FE/Test | Trạng thái |
|:-:|---|---|---|---|:-:|---|---|---|---|
| 1 | MOD-01 | iam | — | VÒNG | — | #12 | M5 | M/—/S/S | NOT STARTED |
| 2 | MOD-02 | master-data | MOD-01 | VÒNG | — | #13 | M5 | S/—/M/S | NOT STARTED |
| 3 | MOD-03 | parking-session | MOD-01, 02 | VÒNG | ✔ | #14 | M5 | L/M/M/M | NOT STARTED |
| 4 | MOD-04 | subscription | MOD-03 | VÒNG | — | #15 | M5 | M/—/M/S | NOT STARTED |
| 5 | MOD-05 | payment | MOD-03 | VÒNG | — | #16 | M6 | M/—/M/M | NOT STARTED |
| 6 | MOD-06 | reporting | MOD-03, 04, 05 | PROMPT 06 | — | #17 | M6 | M/—/M/S | NOT STARTED |

## Đồ thị phụ thuộc
(Mermaid flowchart LR)

## Lịch vòng module
| Module | Chuỗi | Ghi chú |
|---|---|---|
| MOD-01 | 03 → 05 → cổng | Không AI |
| MOD-03 | 03 → 04 → 05 → cổng | AI nhận diện biển số |

## Ước lượng & giả định
## Rủi ro kế hoạch
| Rủi ro | Module | Khả năng | Ảnh hưởng | Đối sách |

## Bảng phủ (kiểm tra chéo)
| Kiểm tra | Kết quả | Chi tiết |
```

## Mẫu `docs/business/modules/MOD-xx-<slug>.md`

```markdown
# MOD-03 · parking-session — Lượt gửi xe (xe vào/ra, tính phí, nhận diện biển số)

> Trạng thái: NOT STARTED · Epic: #14 · Milestone: M5 · Phụ thuộc: MOD-01, MOD-02

## 1. Trách nhiệm
Chịu trách nhiệm: ghi nhận xe vào/ra, nhận diện biển số (AI), tính phí theo bảng giá (BR-010, BR-011, BR-015), mở barrier, đóng lượt gửi.
Không thuộc trách nhiệm: miễn phí vé tháng BR-012 (MOD-04 bổ sung sau), thu tiền và đối soát thanh toán (MOD-05).
Actor: Nhân viên bãi (`LOT_STAFF`), cổng camera LPR (`SYSTEM`), `ADMIN` (huỷ lượt).

## 2. Nghiệp vụ chủ quản
| Loại | Mã | Tên | Nguồn |
|---|---|---|---|
| BP | BP-001 | Xe vào bãi | ../BUSINESS_PROCESSES.md#bp-001 |
| BP | BP-002 | Xe ra bãi và thanh toán (phần ra & tính phí) | ../BUSINESS_PROCESSES.md#bp-002 |
| BR | BR-001, BR-002, BR-003, BR-005, BR-007, BR-010, BR-011, BR-030, BR-031, BR-032, BR-035, BR-046 | Biển số, làn, một lượt mở, thời gian, tính phí, ngưỡng AI, huỷ lượt, lưu ảnh | ../BUSINESS_RULES.md |
| SM | SM-001 | Vòng đời lượt gửi | ../STATE_MACHINES.md |

## 3. Dữ liệu
| Bảng | Vai trò | Ghi chú |
|---|---|---|
| parking_sessions | Chủ sở hữu | `uq_open_session_per_plate`: unique (plate_normalized) where status in ('PENDING_REVIEW','ACTIVE','AWAITING_PAYMENT') — BR-003 |
| session_transitions · inference_results | Chủ sở hữu | Lịch sử SM-001; kết quả AI kèm model_version, confidence |
| pricing_rules | Chỉ đọc (MOD-02) | qua master_data.get_active_pricing_rule() — BR-015 |

## 4. API
| Method | Path | Action quyền | BR | Trạng thái docs/13 |
|---|---|---|---|---|
| POST | /api/v1/parking-sessions | parking_session:check_in | BR-001, BR-002, BR-003, BR-020 | Có |
| POST | /api/v1/parking-sessions/{id}/checkout | parking_session:check_out | BR-007, BR-010, BR-011 | Có |

## 5. Màn hình
| SCR | Tên | Action | Quyền |

## 6. Quyền (trích PERMISSION_MATRIX)
## 7. Sự kiện & job
| Sự kiện phát | Ai tiêu thụ | Payload chính |

## 8. AI (nếu có)
Bước dùng inference, ngưỡng confidence, fallback → chi tiết ở prompt 04.

## 9. Kế hoạch test
| Loại | Phạm vi | Tên test dự kiến |
|---|---|---|
| Unit | BR-010 | test_br_010_first_15_minutes_free_then_hourly |
| Integration | BR-003 | test_br_003_db_rejects_second_open_session |
| Integration | check-in API + DB | test_check_in_creates_session |
| E2E | Xe vào → xe ra | e2e_parking_happy_path |

## 10. Rủi ro & câu hỏi mở
## 11. Trạng thái từng phần
| Phần | Trạng thái | Prompt | Bằng chứng |
|---|---|---|---|
| Backend | NOT STARTED | 03 | |
| AI | NOT STARTED | 04 | |
| Frontend | NOT STARTED | 05 | |

## 12. Module DoD (cổng module)
| # | Tiêu chí | Đạt | Bằng chứng (lệnh + kết quả) |
|:-:|---|:-:|---|
| 1 | Mọi BR có code ghi mã BR + test tên chứa mã BR, pass | ☐ | |
| 2 | Migration lên/xuống trên DB sạch; ràng buộc DB cho BR CONSTRAINT | ☐ | |
| 3 | Endpoint khớp docs/13, OpenAPI cập nhật, lỗi trả mã ERR thống nhất | ☐ | |
| 4 | Quyền kiểm ở server, test 401/403 mỗi action; UI ẩn/khoá theo quyền | ☐ | |
| 5 | Chuyển trạng thái chỉ qua service theo SM; chuyển sai bị chặn + test | ☐ | |
| 6 | Audit log cho thao tác ghi quan trọng | ☐ | |
| 7 | Màn hình nối API thật, đủ 4 trạng thái, không mock luồng chính | ☐ | |
| 8 | Integration test + ≥ 1 E2E happy path + nhánh lỗi chính | ☐ | |
| 9 | File này ghi bằng chứng; issue liên quan đóng qua PR | ☐ | |
```

## Map module ↔ issue

- Mỗi module `VÒNG` có **một epic** (`type:epic`, `area:*` phù hợp) và các issue con theo độ hạt một PR: `[MOD-03] Backend check-in (BR-001, BR-003)`, `[MOD-03] Backend checkout & tính phí (BR-007, BR-010, BR-011)`, `[MOD-03] Tích hợp nhận diện biển số (BR-030 → BR-032)`, `[MOD-03] Màn hình danh sách lượt gửi SCR-031`, `[MOD-03] E2E xe vào/ra`.
- Tiền tố `[MOD-xx]` trong tiêu đề giúp lọc nhanh; nếu dự án dùng label riêng thì thêm `module:<slug>` theo quy tắc label của step 04 (chỉ tạo khi thật sự cần).
- Trước khi tạo: tìm trùng bằng `gh issue list --search "MOD-03 in:title" --state all`.

## Ước lượng

T-shirt cho từng phần, quy đổi ngày công `[ƯỚC LƯỢNG]`: S ≈ 0.5–1, M ≈ 2–3, L ≈ 4–6, XL → phải tách. Cộng thêm 20–30% cho module có AI hoặc thanh toán. Ghi giả định (ví dụ "đã có model nhận diện từ step 05").

## Kiểm tra chéo

| Kiểm tra | Đạt khi |
|---|---|
| Mỗi BP / BR / SM / RM có đúng một module chủ | 0 mồ côi, 0 trùng chủ |
| Mỗi bảng có một module chủ | 0 bảng vô chủ |
| Mỗi action trong PERMISSION_MATRIX thuộc một module | 0 mồ côi |
| Mỗi FR Must truy về ≥ 1 module | 100% |
| Đồ thị phụ thuộc | DAG, không vòng |
| Mỗi module có epic + issue/bản nháp cho từng phần | 0 khoảng trống |

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Module "Backend", "Frontend", "Database" | Lát cắt dọc theo nghiệp vụ |
| Module = một bảng (CRUD) | Module = một cụm nghiệp vụ có luật và vòng đời |
| Module "core" chứa mọi thứ | Tách theo vòng đời và ngôn ngữ |
| Hai module cùng ghi một bảng | Một chủ; module kia gọi service của chủ |
| Làm báo cáo trước khi có dữ liệu thật | Báo cáo ở cuối, sau module nguồn |
| Bỏ qua IAM vì "làm sau" | IAM là module đầu tiên — mọi API cần quyền |
| Ước lượng thành cam kết | Ghi `[ƯỚC LƯỢNG]` và giả định |

## Đầu ra & tiêu chí đạt

- [ ] `MODULE_PLAN.md` đủ: bảng thứ tự, đồ thị DAG, lịch vòng, ước lượng, rủi ro, bảng phủ.
- [ ] Mỗi module có `modules/MOD-xx-<slug>.md` đủ 12 mục, có Module DoD.
- [ ] 0 BP/BR/SM/RM mồ côi, 0 bảng vô chủ, 100% FR Must truy được.
- [ ] Mỗi module có epic và issue (hoặc bản nháp) cho từng phần.
- [ ] Quyết định tách/gộp/đổi chiều phụ thuộc có ADR.

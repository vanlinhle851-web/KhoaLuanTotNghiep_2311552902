---
name: business-flow-implementation
description: Thiết kế và hiện thực trọn vẹn một quy trình nghiệp vụ từ thao tác người dùng tới database và quay lại giao diện — đặc tả 14 trường, validation, xác thực/phân quyền, transaction, idempotency, state transition, audit log, error code theo docs/13 — trên dữ liệu thật, không mock, không số liệu cứng. Dùng khi kiểm kê chức năng UI, viết đặc tả nghiệp vụ, cài API/service/repository cho một tính năng, nối dashboard/bảng/form với dữ liệu thật, hoặc khi phát hiện nút chết, thông báo thành công giả, business rule nằm ở frontend. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Business Flow Implementation

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/03-backend-module-implementation.md` (nối chuỗi xử lý cho từng use case), `prompts/07-business-logic-end-to-end.md` (Phase 1–3, Phase 4 Backend, Phase 5–7) · Skill liên quan: `engineering-guardrails`, `issue-driven-development`, `business-rules-engineering`, `backend-service-implementation`, `api-contract-implementation`, `authorization-rbac`, `frontend-ui-engineering`, `relational-data-modeling` (step 02)

Một tính năng chỉ **xong** khi đi trọn chuỗi dưới đây, có test chứng minh, và dữ liệu nằm thật trong database.

```text
USER INTERACTION → FRONTEND EVENT → INPUT VALIDATION → API REQUEST → AUTHENTICATION / AUTHORIZATION
→ BUSINESS LOGIC → DATABASE TRANSACTION → RESPONSE MAPPING → FRONTEND STATE UPDATE → USER FEEDBACK
```

## Skill này nằm ở đâu trong step 06

Skill này là **sợi chỉ xuyên suốt** nối các skill chuyên sâu của step 06. Mỗi mắt xích trong chuỗi trên có một skill chịu trách nhiệm chi tiết:

| Mắt xích | Skill chi tiết | Tài liệu nguồn |
|---|---|---|
| Quy trình, actor, thuật ngữ | `business-analysis-domain-modeling` | `docs/business/BUSINESS_PROCESSES.md` (`BP-xxx`) |
| Business rule, decision table | `business-rules-engineering` | `docs/business/BUSINESS_RULES.md` (`BR-xxx`) |
| Trạng thái & chuyển trạng thái | `workflow-state-machine` | `docs/business/STATE_MACHINES.md` (`SM-xxx`) |
| Xác thực / phân quyền | `authorization-rbac` | `docs/business/PERMISSION_MATRIX.md` |
| Service, transaction, idempotency, audit | `backend-service-implementation` | `docs/business/modules/MOD-xx-*.md` |
| Endpoint, lỗi, phân trang, OpenAPI | `api-contract-implementation` | `docs/13_api_and_interface_contracts.md` |
| Màn hình, form, 4 trạng thái | `frontend-ui-engineering` | `docs/application/UI_SCREEN_MAP.md` |
| Dashboard, báo cáo | `reporting-dashboard-engineering` | `docs/business/REPORTS_AND_METRICS.md` (`RM-xxx`) |

**Bảng truy vết một tính năng** (ghi vào `modules/MOD-xx-*.md` hoặc UI Function Inventory):

| FR | BP | BR | SM | Endpoint | Màn hình | Test | UAT |
|---|---|---|---|---|---|---|---|
| FR-004 | BP-002 Xe ra bãi và thanh toán | BR-007, BR-010, BR-011, BR-020 | SM-001 `ACTIVE → AWAITING_PAYMENT` (phí > 0) / `ACTIVE → CLOSED` (phí = 0) | `POST /api/v1/parking-sessions/{id}/checkout` | SCR-032 | `test_br_007_*`, `test_br_010_*`, `e2e/mod-03-parking-sessions.spec.ts` | UAT-001, UAT-010 |

## Khi nào dùng

- Kiểm kê chức năng UI (UI Function Inventory) và phân tích khoảng trống.
- Viết đặc tả một quy trình nghiệp vụ trước khi code.
- Cài endpoint + service + repository cho một tính năng.
- Thay fixture dev / mock / số liệu cứng bằng dữ liệu thật.

## Đầu vào cần có

`docs/01` (`FR`, business rule), `docs/13` (endpoint, schema, error code), `docs/database/` hoặc schema hiện có, `docs/14` (quyền, dữ liệu nhạy cảm), UI Screen Map (`docs/application/UI_SCREEN_MAP.md` nếu có), bảng fixture cần thay từ prompt `05-frontend-module-implementation.md`.

## Quy trình

1. **Kiểm kê**: mỗi control trên UI → một dòng trong UI Function Inventory (Screen ID, component, hành động, endpoint, service, nguồn dữ liệu, validation, kết quả UI, trạng thái `Implemented/Partial/Missing/Blocked`). Không giả định thứ "nhìn thấy" là "đã chạy".
2. **Đặc tả** mỗi quy trình chính theo mẫu 14 trường. Business rule không có trong tài liệu → `[GIẢ ĐỊNH]`, hỏi người dùng, không coi là yêu cầu đã chốt.
3. **Thiết kế ranh giới**: route/controller (nhận request, validate schema) → service (business rule, transaction) → repository (truy vấn) → model. Controller không chứa business rule; repository không chứa quyết định nghiệp vụ.
4. **Cài theo issue** (`issue-driven-development`): test cho business rule viết trước hoặc cùng lúc với code.
5. **Nối UI**: bỏ fixture tương ứng, kiểm tra cả 4 trạng thái UI với API thật.
6. **Xác minh**: unit (rule), integration (API + DB thật hoặc DB test), E2E luồng chính; ghi kết quả.

## Mẫu đặc tả 14 trường

```markdown
### BF-<số> — <Tên quy trình> (truy vết: FR-xxx)
1. Mục tiêu nghiệp vụ:
2. Hành động kích hoạt: (Screen ID + control)
3. Actor & quyền: (vai trò; quyền trên tài nguyên nào)
4. Dữ liệu vào: (trường, kiểu, bắt buộc, ràng buộc — khớp docs/13)
5. Điều kiện tiên quyết:
6. Quy tắc validation: (server-side; client chỉ lặp lại phần hình thức)
7. Các bước xử lý:
8. Business rules: (BR-xxx, nguồn tài liệu hoặc [GIẢ ĐỊNH])
9. Thao tác database: (bảng, insert/update/delete, ranh giới transaction)
10. Dữ liệu ra: (schema response)
11. Hành vi khi thành công: (HTTP code, UI cập nhật gì, dữ liệu nào refresh)
12. Hành vi khi thất bại: (error code docs/13 → thông điệp UI; rollback gì)
13. Yêu cầu audit: (sự kiện, ai, khi nào, giá trị trước/sau)
14. Edge cases: (trùng lặp, đồng thời, rỗng, quá lớn, quyền bị thu hồi giữa chừng…)
```

## Quy tắc kỹ thuật bắt buộc

**Validation & phân quyền**
- Validate schema ở biên API (Pydantic, Zod, class-validator… theo stack); trả lỗi theo trường.
- Kiểm tra quyền ở backend cho **từng tài nguyên** (resource-level), không chỉ theo vai trò. Ẩn nút ở UI không phải bảo mật.

**Transaction & đồng thời**
- Thao tác phải cùng thành công hoặc cùng thất bại → một transaction ở tầng service.
- Chống ghi đè đồng thời bằng optimistic locking (`version` / `updated_at`) hoặc khoá hàng khi cần.
- Thao tác cần retry an toàn (tạo đơn, thanh toán, gửi job) → **idempotency key**: client gửi header `Idempotency-Key`, server lưu kết quả theo key và trả lại kết quả cũ khi trùng.

**State transition**
- Có trạng thái quy trình → định nghĩa bảng chuyển trạng thái hợp lệ; service từ chối chuyển trạng thái ngoài bảng với error code rõ ràng.

| Từ | Sang | Ai được phép | Điều kiện | Audit |
|---|---|---|---|---|
| `DRAFT` | `SUBMITTED` | Owner | Đủ trường bắt buộc | Có |
| `SUBMITTED` | `APPROVED` | Reviewer | Không phải owner | Có |

**Response & lỗi**
- Giữ đúng hợp đồng `docs/13`; nếu dự án chưa có, dùng cấu trúc thống nhất `{ success, message, data, meta }` và ghi ADR.
- HTTP status đúng ngữ nghĩa (400/401/403/404/409/422/429/500); không lộ stack trace; mỗi response lỗi có `code` máy đọc được và `request_id` để truy log.

**Dữ liệu thật**
- Dashboard, chart: tính bằng truy vấn aggregation ở backend, định nghĩa metric rõ ràng, múi giờ thống nhất, khoảng thời gian tường minh.
- Bảng: phân trang, lọc, sắp xếp phía server (xem `relational-data-modeling`).
- File: validate loại và kích thước, lưu ngoài thư mục public, metadata trong DB, kiểm tra quyền khi tải về.

**Audit & log**
- Ghi audit cho thao tác tạo/sửa/xoá/chuyển trạng thái quan trọng: actor, hành động, tài nguyên, trước/sau, thời điểm, `request_id`.
- Không log mật khẩu, token, dữ liệu cá nhân nhạy cảm.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Endpoint trả `{"success": true}` mà không ghi DB | Ghi thật, test integration xác nhận bản ghi tồn tại |
| `catch` rồi vẫn trả 200 | Trả error code đúng, UI hiển thị lỗi |
| Business rule viết trong component React | Chuyển vào service backend, có unit test |
| Select box cho phép mọi trạng thái | Service kiểm tra bảng chuyển trạng thái |
| Dashboard đếm bằng cách tải toàn bộ bản ghi về trình duyệt | `COUNT`/`GROUP BY` ở DB, trả số đã tổng hợp |
| Coi endpoint tồn tại là tính năng xong | Xong khi chuỗi 10 bước chạy và có test |

## Đầu ra & tiêu chí đạt

- [ ] UI Function Inventory phủ mọi control; không còn trạng thái `Missing` không lý do.
- [ ] Mỗi quy trình chính có đặc tả 14 trường, truy vết về `FR-xxx`.
- [ ] Không còn mock / fixture / số liệu cứng trong luồng production; bảng fixture từ prompt 01 đã được xử lý hết.
- [ ] Phân quyền kiểm tra ở backend, có test cho trường hợp bị từ chối.
- [ ] Transaction, idempotency, state transition được cài nơi cần và có test.
- [ ] Error response theo `docs/13`, không lộ thông tin nội bộ.
- [ ] Unit + integration + E2E luồng chính đã chạy thật, có output.

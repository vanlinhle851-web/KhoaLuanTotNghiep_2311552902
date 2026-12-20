# Step 06 · Triển khai nghiệp vụ (Business Implementation)

> **Khúc dài và quan trọng nhất của dự án.** Biến yêu cầu thành hệ thống chạy thật: phân tích nghiệp vụ → chia module → **làm từng module trọn vẹn** (database → business rule → API → AI → giao diện → test) → tính năng xuyên suốt → rà soát toàn hệ thống → nghiệm thu UAT.

| | |
|---|---|
| **Khi nào chạy** | Sau step 04 (đã có issue), song song hoặc sau step 05 (model AI). Dự án có sẵn giao diện nhưng nghiệp vụ còn rỗng/mock cũng vào thẳng step này |
| **Đầu vào bắt buộc** | `docs/01` (`FR`), `docs/13` (API), `docs/architecture/`, `docs/database/`, codebase chạy được (step 03), issue (step 04); inference interface (step 05) nếu có AI |
| **Đầu ra** | Hệ thống chạy end-to-end trên dữ liệu thật · `docs/business/` (quy trình, business rules, máy trạng thái, ma trận quyền, báo cáo, kế hoạch module, UAT) · `docs/application/` |
| **Step trước · sau** | ← [`step-05-ai-model-development`](../step-05-ai-model-development/) · [`step-07-testing-quality`](../step-07-testing-quality/) → |

## 🧭 Toàn cảnh step

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart TB
    P1[📋 01 · Phân tích nghiệp vụ<br/>BP · BR · SM · quyền · báo cáo] --> P2[🧩 02 · Chia module<br/>MODULE_PLAN · MOD-xx]
    P2 --> LOOP
    subgraph LOOP [🔁 VÒNG MODULE — lặp cho từng MOD theo thứ tự phụ thuộc]
        direction LR
        P3[⚙️ 03 · Backend<br/>migration · domain · service · API · test] --> P4{🤖 Module<br/>dùng AI?}
        P4 -- Có --> P4b[04 · Tích hợp AI<br/>ngưỡng · duyệt · fallback]
        P4 -- Không --> P5
        P4b --> P5[🖥️ 05 · Frontend<br/>màn hình · form · quyền · E2E]
        P5 --> G{✅ Cổng module<br/>Module DoD}
    end
    G -- Chưa đạt --> P3
    G -- Còn module --> P3
    G -- Hết module --> P6[🔔 06 · Xuyên suốt<br/>job · thông báo · file · dashboard]
    P6 --> P7[🔍 07 · Rà soát toàn hệ thống<br/>không nút chết · không mock]
    P7 --> P8{🧪 08 · UAT<br/>nghiệm thu}
    P8 -- Lỗi --> P3
    P8 -- Đạt --> N([➡️ Step 07 · Quality gate])

    classDef loop fill:#E6F6F7,stroke:#1E8FA8,color:#0E4A63
    classDef gate fill:#FFE2B3,stroke:#F28C1B,color:#0E4A63
    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    class P3,P4b,P5 loop
    class P4,G,P8 gate
    class N done
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Chạy | Skills chính |
|:-:|---|---|:-:|---|
| 1 | [`01-business-analysis.md`](prompts/01-business-analysis.md) | Actor, quy trình `BP-xxx`, business rule `BR-xxx` + decision table, máy trạng thái `SM-xxx`, ma trận quyền, báo cáo `RM-xxx`, glossary, câu hỏi mở | 1 lần | `business-analysis-domain-modeling` · `business-rules-engineering` · `workflow-state-machine` · `authorization-rbac` |
| 2 | [`02-module-slicing-plan.md`](prompts/02-module-slicing-plan.md) | Chia module (bounded context), đồ thị phụ thuộc, thứ tự làm, spec từng module, đối chiếu issue | 1 lần | `module-vertical-slicing` · `business-analysis-domain-modeling` |
| 3 | [`03-backend-module-implementation.md`](prompts/03-backend-module-implementation.md) | Một module: migration → domain/state machine → service (BR, transaction, idempotency, khoá lạc quan, audit) → API → test | 🔁 mỗi module | `backend-service-implementation` · `api-contract-implementation` · `business-rules-engineering` · `workflow-state-machine` · `authorization-rbac` |
| 4 | [`04-ai-module-integration.md`](prompts/04-ai-module-integration.md) | Module có AI: nối model vào nghiệp vụ, ngưỡng confidence → hành động, người duyệt, fallback, giám sát | 🔁 module có AI | `ai-feature-integration` · `backend-service-implementation` · `async-jobs-integrations` |
| 5 | [`05-frontend-module-implementation.md`](prompts/05-frontend-module-implementation.md) | Một module: màn hình, form, hành động theo quyền và trạng thái, 4 trạng thái UI, nối API thật, E2E | 🔁 mỗi module | `frontend-ui-engineering` · `api-contract-implementation` · `authorization-rbac` |
| 6 | [`06-cross-cutting-features.md`](prompts/06-cross-cutting-features.md) | Job nền & lịch, thông báo, file, import/export, tìm kiếm, nhật ký audit, dashboard & báo cáo từ dữ liệu thật, cấu hình | 1 lần | `reporting-dashboard-engineering` · `async-jobs-integrations` · `authorization-rbac` |
| 7 | [`07-business-logic-end-to-end.md`](prompts/07-business-logic-end-to-end.md) | Rà toàn hệ thống: mọi nút có hành động thật, không mock, dashboard số thật, lấp khoảng trống | 1 lần | `business-flow-implementation` · `business-rules-engineering` · `frontend-ui-engineering` |
| 8 | [`08-business-acceptance-uat.md`](prompts/08-business-acceptance-uat.md) | Kịch bản UAT từ quy trình và business rule, chạy thật, ma trận phủ BR, báo cáo nghiệm thu | 1 lần, lặp đến khi đạt | `uat-acceptance-testing` · `business-rules-engineering` |

> [!IMPORTANT]
> **Vòng module là phần dài nhất.** Dự án Smart Parking ví dụ có thể có 6–8 module (Định danh & phân quyền → Danh mục bãi/làn/bảng giá → Phiên gửi xe → Vé tháng → Thanh toán → Báo cáo). Mỗi module đi trọn **03 → (04) → 05 → cổng module** trước khi sang module kế tiếp, để luôn có phần hệ thống chạy được thật thay vì "làm dàn trải rồi không cái nào xong".

## 🔗 Chuỗi truy vết

```text
FR-xxx (docs/01) → BP-xxx quy trình → BR-xxx business rule → SM-xxx máy trạng thái
→ MOD-xx module → endpoint (docs/13) / màn hình SCR-xxx → test (tên chứa mã BR) → UAT-xxx
```

- Code thực thi một business rule ghi chú `# BR-012: ...`; test đặt tên `test_br_012_<mô_tả>` (Python) hoặc `it("BR-012: ...")` (TypeScript).
- Cuối step, `docs/business/BR_COVERAGE.md` cho thấy **mọi BR** đều có code → test → kịch bản UAT.

## 🅿️ Bộ ví dụ dùng xuyên suốt: Smart Parking

Mọi prompt và skill trong step này minh hoạ bằng **cùng một dự án** — bãi đỗ xe thông minh nhận diện biển số bằng AI — với **cùng một bộ mã**, để đọc từ phân tích đến UAT thấy được một tính năng đi trọn chuỗi.

| Nhóm | Ví dụ chuẩn |
|---|---|
| Vai trò | `ADMIN` · `LOT_STAFF` (chỉ bãi được giao) · `CUSTOMER` (chỉ dữ liệu của mình) · `SYSTEM` (camera, job) |
| Module | MOD-01 `iam` → MOD-02 `master-data` → MOD-03 `parking-session` (có AI) → MOD-04 `subscription` → MOD-05 `payment` → MOD-06 `reporting` (làm ở prompt 06) |
| Máy trạng thái | SM-001 lượt gửi: `PENDING_REVIEW` → `ACTIVE` → `AWAITING_PAYMENT` → `CLOSED` (+ `VOIDED`) · SM-002 thanh toán: `PENDING` → `SUCCEEDED` / `FAILED` / `EXPIRED` → `REFUNDED` |
| Business rule tiêu biểu | BR-001 chuẩn hoá biển số · **BR-003** một biển số một lượt mở (unique index) · BR-007 chỉ lượt `ACTIVE` được ra · **BR-010** tính phí theo decision table · BR-011 trần phí 24h · BR-012 vé tháng → phí 0 · BR-015 bảng giá theo hiệu lực · **BR-020** nhân viên chỉ thao tác bãi được giao · BR-030/031/032 ngưỡng confidence AI → tự động / chờ duyệt / nhập tay · BR-035 chỉ admin huỷ lượt |
| Mã lỗi | `VALIDATION_ERROR` 422 · `UNAUTHENTICATED` 401 · `PERMISSION_DENIED` / `FORBIDDEN_LOT` 403 · `*_NOT_FOUND` 404 · `SESSION_ALREADY_OPEN` · `INVALID_STATE_TRANSITION` · `CONCURRENT_MODIFICATION` 409 |
| Quyền | `parking_session:check_in` · `parking_session:check_out` · `parking_session:confirm_plate` · `parking_session:void` · `payment:confirm_cash` · `pricing:manage` · `report:revenue_view` |
| Endpoint | `POST /api/v1/parking-sessions` · `POST /api/v1/parking-sessions/{id}/checkout` · `POST /api/v1/parking-sessions/{id}/confirm-plate` · `GET /api/v1/reports/revenue` · `POST /api/v1/lanes/{lane_id}/events` (camera gửi sự kiện, vai trò `SYSTEM`) |
| Cấu trúc code | Dùng chung: `app/core/` (`errors.py`, `actor.py`, `clock.py`, `permissions.py`) · Mỗi module: `app/modules/<module>/` (`models.py`, `domain.py`, `policies.py`, `service.py`, `schemas.py`, `router.py`, `repository.py`) |
| Màn hình | `SCR-031` danh sách lượt gửi · `SCR-032` chi tiết · `SCR-033` hàng đợi duyệt biển số · `SCR-034` nhập xe vào thủ công |

> [!NOTE]
> Đây là **ví dụ minh hoạ** cách làm. Với dự án thật, AI lấy mã và nội dung từ `docs/business/` của chính dự án đó.

## 🧩 Skills của step (13)

| Skill | Vai trò | Dùng ở prompt |
|---|---|---|
| [`business-analysis-domain-modeling`](skills/business-analysis-domain-modeling/SKILL.md) | Actor, quy trình, event storming rút gọn, glossary ↔ code, entity/aggregate, báo cáo | 01, 02 |
| [`business-rules-engineering`](skills/business-rules-engineering/SKILL.md) | Phân loại BR, decision table, chọn lớp thực thi, mã lỗi, code + test theo BR | 01, 03, 07, 08 |
| [`workflow-state-machine`](skills/workflow-state-machine/SKILL.md) | Máy trạng thái: bảng chuyển, guard, side effect, một hàm `transition()` duy nhất, khoá lạc quan | 01, 03 |
| [`authorization-rbac`](skills/authorization-rbac/SKILL.md) | Ma trận quyền role × action × điều kiện, kiểm ở server, test 401/403 tự động | 01, 03, 05, 06, 07 |
| [`module-vertical-slicing`](skills/module-vertical-slicing/SKILL.md) | Chia module, thứ tự phụ thuộc, mẫu spec module, Module DoD | 02 |
| [`backend-service-implementation`](skills/backend-service-implementation/SKILL.md) | Router → schema → service → domain → repository; transaction, idempotency, đồng thời, audit | 03, 04, 06 |
| [`api-contract-implementation`](skills/api-contract-implementation/SKILL.md) | Chuẩn REST, envelope lỗi, phân trang/lọc, OpenAPI làm hợp đồng, client có kiểu | 03, 05, 06 |
| [`ai-feature-integration`](skills/ai-feature-integration/SKILL.md) | Model trong nghiệp vụ: sync/async, ngưỡng, human-in-the-loop, fallback, giám sát | 04 |
| [`frontend-ui-engineering`](skills/frontend-ui-engineering/SKILL.md) | Feature folder theo module, form + schema, server state, 4 trạng thái, quyền, E2E | 05, 07 |
| [`reporting-dashboard-engineering`](skills/reporting-dashboard-engineering/SKILL.md) | Báo cáo `RM-xxx` từ truy vấn thật, múi giờ, hiệu năng, test đối soát, xuất Excel | 06, 07 |
| [`async-jobs-integrations`](skills/async-jobs-integrations/SKILL.md) | Job nền, retry, outbox, thông báo, upload file, import/export, gọi API ngoài | 04, 06 |
| [`business-flow-implementation`](skills/business-flow-implementation/SKILL.md) | Sợi chỉ USER → … → FEEDBACK nối mọi skill trên, bảng truy vết tính năng | 03, 07 |
| [`uat-acceptance-testing`](skills/uat-acceptance-testing/SKILL.md) | Kịch bản UAT, dữ liệu test tái lập, BR_COVERAGE, UAT_REPORT | 08 |
| *Mượn:* [`relational-data-modeling`](../step-02-architecture-design/skills/relational-data-modeling/SKILL.md) (02) · [`github-issue-authoring`](../step-04-issue-planning/skills/github-issue-authoring/SKILL.md) (04) · [`model-evaluation-reporting`](../step-05-ai-model-development/skills/model-evaluation-reporting/SKILL.md) (05) · [`issue-driven-development`](../step-00-foundation/skills/issue-driven-development/SKILL.md) (00) | | 03 · 02 · 04 · mọi prompt |

## 📄 Tài liệu đầu ra trong dự án

```text
docs/business/
├── GLOSSARY.md              ← thuật ngữ nghiệp vụ ↔ tên trong code/DB           (01)
├── ACTORS_AND_ROLES.md                                                          (01)
├── BUSINESS_PROCESSES.md    ← BP-xxx: luồng chính, thay thế, ngoại lệ, sơ đồ    (01)
├── BUSINESS_RULES.md        ← BR-xxx + decision table                           (01)
├── STATE_MACHINES.md        ← SM-xxx                                            (01)
├── PERMISSION_MATRIX.md     ← role × action × điều kiện                         (01)
├── REPORTS_AND_METRICS.md   ← RM-xxx: công thức, nguồn, bộ lọc                  (01)
├── OPEN_QUESTIONS.md        ← câu hỏi mở + giả định đang dùng                   (01)
├── MODULE_PLAN.md           ← module, phụ thuộc, thứ tự, trạng thái             (02)
├── modules/MOD-xx-*.md      ← spec + tiến độ + bằng chứng từng module          (02 → 05)
├── CROSS_CUTTING.md                                                             (06)
├── UAT_SCENARIOS.md · BR_COVERAGE.md · UAT_REPORT.md                            (08)
├── uat-evidence/            ← ảnh chụp, log, video của từng kịch bản UAT                (08)
docs/api/openapi.json        ← hợp đồng API máy đọc, sinh từ code, CI kiểm lệch             (03)
docs/application/            ← UI_SCREEN_MAP.md (05) · PROJECT_AUDIT.md · UI_FUNCTION_INVENTORY.md · FUNCTIONAL_GAP_ANALYSIS.md (07)
```

## ✅ Cổng module (Module DoD) — mỗi module phải đạt trước khi sang module khác

- [ ] Mọi BR của module có code (ghi chú mã BR) và test tên chứa mã BR, pass.
- [ ] Migration chạy lên/xuống được trên DB sạch; BR loại CONSTRAINT có ràng buộc DB.
- [ ] Endpoint khớp `docs/13` (OpenAPI cập nhật), lỗi trả mã thống nhất.
- [ ] Quyền kiểm ở server (test 401/403 cho từng action trong ma trận quyền; tài nguyên ngoài phạm vi trả 404 theo quy ước của `authorization-rbac`); UI ẩn/khoá theo quyền.
- [ ] Chuyển trạng thái chỉ qua service theo `SM-xxx`; chuyển sai bị chặn và có test.
- [ ] Thao tác ghi quan trọng có audit log (ai, khi nào, trước/sau).
- [ ] Màn hình nối API thật, đủ loading/empty/error/success, không mock trong luồng chính.
- [ ] Integration test (API + DB) + ít nhất 1 E2E happy path + các nhánh lỗi chính.
- [ ] `modules/MOD-xx-*.md` ghi bằng chứng (lệnh test + kết quả); issue liên quan đóng qua PR.

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 06`** (AI tự chạy 01 → 02 → vòng module → 06 → 07 → 08), hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 02,04,05,06
   ```
2. Dán [`01-business-analysis.md`](prompts/01-business-analysis.md), rồi [`02-module-slicing-plan.md`](prompts/02-module-slicing-plan.md). Đọc `docs/business/OPEN_QUESTIONS.md` và `MODULE_PLAN.md`, sửa nếu cần.
3. Với **từng module có cột "Cách làm" = `VÒNG`** theo thứ tự trong `MODULE_PLAN.md`: dán prompt 03 (điền `[MODULE_ID]`), prompt 04 nếu module dùng AI, prompt 05. Kiểm cổng module trong `modules/MOD-xx-*.md`. Module có "Cách làm" = `PROMPT 06` (thường là báo cáo/dashboard) được làm ở bước 4.
4. Hết module: chạy prompt 06 → 07 → 08.

## ✅ Tiêu chí qua step (exit gate)

- [ ] `docs/business/` đầy đủ; không còn câu hỏi mở nào chặn nghiệp vụ lõi (hoặc đã ghi giả định được duyệt).
- [ ] Mọi module trong `MODULE_PLAN.md` đạt cổng module (hoặc `BLOCKED` có lý do và người dùng chấp nhận).
- [ ] Mọi `FR` Must chạy end-to-end trên dữ liệu thật; không còn mock/số liệu cứng trong luồng chính.
- [ ] `BR_COVERAGE.md`: 100% BR có code + test; BR quan trọng có kịch bản UAT.
- [ ] `UAT_REPORT.md` kết luận **ĐẠT** hoặc **ĐẠT CÓ ĐIỀU KIỆN** (điều kiện được liệt kê).
- [ ] `docs/13`, `docs/16`, `docs/17` khớp với code thực tế.

## ⚠️ Lưu ý

- **Không làm dàn trải.** Hoàn tất một module đến cổng rồi mới sang module khác; module nền (định danh, phân quyền, danh mục) luôn làm trước.
- **Server quyết định.** Validation ở giao diện chỉ để hỗ trợ người dùng; mọi business rule và quyền phải được kiểm ở server.
- **Dự án có sẵn giao diện** nhưng nghiệp vụ rỗng: chạy 01 → 02 để có bản đồ nghiệp vụ, rồi dùng prompt 07 để audit và lấp khoảng trống theo từng module.

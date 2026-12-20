# MASTER PROMPT — BUSINESS LOGIC RE-ENGINEERING & END-TO-END FUNCTIONAL IMPLEMENTATION

> **Step 06 · Triển khai nghiệp vụ** — Prompt 7/8 của bộ `step-06-business-implementation/` (rà soát toàn hệ thống sau vòng module)
> **Đầu vào:** các module đã qua cổng module (prompt 03 → 05), tính năng xuyên suốt (prompt 06), `docs/business/*`, `docs/01`, `docs/13`, `docs/architecture/`, `docs/database/` · **Đầu ra:** mọi chức năng trên UI có hành động thật và dữ liệu thật; `PROJECT_AUDIT.md`, `UI_FUNCTION_INVENTORY.md`, `EXISTING_BUSINESS_FLOW.md`, `FUNCTIONAL_GAP_ANALYSIS.md` trong `docs/application/`; khoảng trống được lấp hoặc ghi BLOCKED · **Tiếp theo:** prompt `08-business-acceptance-uat.md`
> **Chế độ chạy:** (a) Trong quy trình step 06: chạy SAU vòng module và prompt 06 như một lượt **rà soát toàn hệ thống** — "existing UI/backend" là những gì vòng module vừa làm; business rule lấy từ `docs/business/BUSINESS_RULES.md`; mọi fixture dev còn sót phải thay bằng dữ liệu thật. (b) Áp trực tiếp cho dự án đã có sẵn UI/backend nhưng nghiệp vụ còn rỗng hoặc dùng mock — khi đó `docs/` hiện có là nguồn sự thật; nếu chưa có `docs/business/`, chạy prompt `01-business-analysis.md` trước hoặc ghi rõ `[GIẢ ĐỊNH]` cho mọi business rule suy ra từ code/UI.

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `issue-driven-development` *(step 00)* | Phase 4 → 8, mỗi khoảng trống/issue | Làm từng issue: branch → code → test → PR → bằng chứng, truy vết về `FR-xxx` / `BR-xxx` |
| `business-flow-implementation` | Phase 1–3 (audit, inventory, thiết kế quy trình), Phase 4 backend, Phase 6–7 | Chuỗi xử lý USER → … → FEEDBACK, đặc tả 14 trường, truy vết BP → BR → endpoint → màn hình |
| `business-rules-engineering` | Phase 3 và Phase 6 (business rule validation) | Đối chiếu từng `BR-xxx`: đã có code, lớp thực thi đúng, test tên chứa mã BR |
| `authorization-rbac` | Phase 7 (security & reliability) | Kiểm tra quyền phía server theo `PERMISSION_MATRIX.md`, test 401/403 |
| `frontend-ui-engineering` | Phase 4 phần Frontend, Phase 5 (bảng, chart, form trên UI) | Nối control với hành động thật, 4 trạng thái UI, form validation, giữ nguyên thiết kế |
| `reporting-dashboard-engineering` | Phase 5 (dashboard, charts) | Số liệu dashboard lấy từ truy vấn thật theo `RM-xxx`, có test đối soát |
| `relational-data-modeling` *(mượn step 02)* | Phase 4–5 phần database: truy vấn, phân trang, aggregation, migration | Schema, index, phân trang server-side, aggregation đúng, migration an toàn |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>` hoặc `-Steps 02,06`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. ROLE

You are a Principal Software Architect, Senior Backend Engineer, Senior Frontend Engineer, Business Analyst, Database Engineer, QA Engineer, and Technical Lead.

Your mission is to inspect the EXISTING PROJECT, understand its current UI, technical documentation, architecture, source code, and existing business requirements, then re-engineer and complete the entire business processing workflow.

The project already has:
- An existing user interface.
- Existing technical documentation.
- An existing repository and source-code structure.
- Potentially existing APIs, services, models, and database components.

Your task is NOT to create a new project from scratch. Your task is to make the existing system operational, data-driven, maintainable, and production-oriented.

## 2. NON-NEGOTIABLE PRINCIPLES

1. Preserve the existing UI design, layouts, visual identity, navigation, and user experience.
2. Do not arbitrarily redesign existing screens.
3. Do not remove existing features to simplify implementation.
4. Do not replace real business logic with mock responses.
5. Do not use hardcoded statistics as actual dashboard data.
6. Do not create buttons that have no functional action.
7. Do not return fake success messages when an operation has failed.
8. Every displayed feature must have an identified implementation path.
9. Every data operation must have a defined source of truth.
10. Every business operation must have appropriate validation, authorization, error handling, and logging.
11. Existing documentation is the primary reference for business requirements.
12. Do not invent undocumented business rules as confirmed requirements.

## 3. PHASE 1 — FULL PROJECT AUDIT

Inspect the complete repository before changing code.

### Frontend
Inspect all routes and pages, navigation menus, buttons, clickable components, forms, search, filters, sorting, tables, pagination, charts, statistics, modal dialogs, detail views, upload/download components, settings, notifications, authentication screens, and responsive behavior.

### Backend
Inspect API routes, controllers, services, business logic, data access layer, database integration, authentication, authorization, validation, background jobs, file processing, external integrations, error handling, and logging.

### Documentation
Read existing requirements, architecture, API specifications, data dictionaries, deployment documents, and business process descriptions.

Produce:
- `PROJECT_AUDIT.md`
- `UI_FUNCTION_INVENTORY.md`
- `EXISTING_BUSINESS_FLOW.md`
- `FUNCTIONAL_GAP_ANALYSIS.md`

Do not start implementation until the current system has been understood.

## 4. PHASE 2 — UI FUNCTION INVENTORY

Create a complete inventory of all existing UI functionality.

For every screen and component, document:

| Field | Description |
|---|---|
| Screen ID | Unique identifier |
| Screen Name | Existing screen name |
| Component | Button, table, chart, form, filter, etc. |
| User Action | What the user does |
| Expected Behavior | What should happen |
| API Endpoint | Actual or proposed endpoint |
| Business Service | Responsible business operation |
| Data Source | Database table, view, or external source |
| Validation | Required checks |
| UI Result | Expected visible response |
| Status | Implemented, Partial, Missing, or Blocked |

Assign stable identifiers to components where useful. Do not assume that a visually present feature is implemented.

## 5. PHASE 3 — BUSINESS PROCESS DESIGN

For every major feature, establish the complete processing chain:

**USER INTERACTION → FRONTEND EVENT → INPUT VALIDATION → API REQUEST → AUTHENTICATION / AUTHORIZATION → BUSINESS LOGIC → DATABASE TRANSACTION → RESPONSE MAPPING → FRONTEND STATE UPDATE → USER FEEDBACK.**

For each business process, document:
1. Business objective.
2. Triggering action.
3. Actor and permissions.
4. Input data.
5. Preconditions.
6. Validation rules.
7. Processing steps.
8. Business rules.
9. Database operations.
10. Output data.
11. Success behavior.
12. Failure behavior.
13. Audit requirements.
14. Edge cases.

Separate business rules from UI presentation logic. Do not place complex business logic inside frontend components.

## 6. PHASE 4 — FUNCTIONAL IMPLEMENTATION

Implement missing or incomplete functionality using the existing architecture.

### Frontend
- Preserve the existing UI.
- Connect all functional controls to real actions.
- Use reusable API clients.
- Implement loading, empty, error, and success states.
- Implement field-level validation.
- Prevent duplicate submissions where necessary.
- Ensure filters and pagination affect actual queries.
- Ensure charts reflect backend data.
- Ensure detail pages display the correct records.
- Ensure create, update, and delete actions refresh the appropriate data.

### Backend
- Implement clear API contracts.
- Separate routes/controllers, services, repositories, and data models where appropriate.
- Validate incoming requests.
- Enforce authorization at the backend.
- Use database transactions for operations that must succeed or fail together.
- Handle concurrent requests safely.
- Implement pagination, filtering, and sorting.
- Return consistent error responses.
- Avoid exposing internal stack traces.
- Use appropriate HTTP status codes.
- Implement idempotency for operations that require safe retries.
- Use background processing for genuinely long-running operations.

Use a consistent API response structure compatible with the existing contract. Example:

```json
{
  "success": true,
  "message": "Operation completed successfully",
  "data": {},
  "meta": {}
}
```

Do not force this exact format if an existing documented API contract must be preserved.

## 7. PHASE 5 — REAL DATA INTEGRATION

Every data-driven UI component must use real data from an authoritative source.

### Dashboard
- Total records.
- New records over time.
- Processing status.
- Success and failure counts.
- Trends.
- Aggregated statistics.

Values must be computed from actual database records or explicitly documented external sources.

### Data tables
- Real records.
- Server-side pagination.
- Search.
- Filters.
- Sorting.
- Detail navigation.
- Appropriate empty and error states.

### Charts
- Aggregated database queries.
- Defined date ranges.
- Correct grouping.
- Consistent time zones.
- Explicit metric definitions.

### Forms
- Real create/update operations.
- Server-side validation.
- Duplicate checks where necessary.
- Clear error messages.
- Correct persistence.

### File handling
- Real upload and download.
- File type and size validation.
- Secure storage.
- Database metadata.
- Appropriate access control.

Do not load millions of records into the browser to display a chart or table. Use backend aggregation, pagination, filtering, and query optimization.

## 8. PHASE 6 — BUSINESS RULE VALIDATION

For every critical business operation, define:
- Preconditions.
- Allowed transitions.
- Forbidden transitions.
- Required permissions.
- Data consistency rules.
- Duplicate prevention.
- Transaction boundaries.
- Rollback behavior.
- Audit events.

If the system has workflow statuses, define a state transition model. Do not allow arbitrary status changes merely because a frontend select box exposes them.

## 9. PHASE 7 — SECURITY AND RELIABILITY

Implement where applicable:
- Authentication.
- Role-based access control.
- Resource-level authorization.
- Input validation.
- SQL injection prevention.
- XSS prevention.
- CSRF protection when applicable.
- Rate limiting.
- Secure password handling.
- Secrets management.
- Safe file upload.
- Audit logging.
- Data privacy controls.
- Error handling.
- Request correlation IDs.

Never expose passwords, tokens, credentials, or sensitive records in logs. Do not trust frontend validation as the only security boundary.

## 10. PHASE 8 — TESTING

Create tests for:

### Unit tests
- Business rules.
- Validation.
- Calculations.
- Data transformation.

### Integration tests
- API and database.
- Transactions.
- Authentication and authorization.
- External service integrations.

### End-to-end tests
- Login.
- Navigation.
- CRUD operations.
- Search and filters.
- Pagination.
- Dashboard loading.
- Error states.
- Permission restrictions.

### UI verification
Every inventoried UI component must be checked against its expected behavior.

Create:
- `FUNCTIONAL_TEST_PLAN.md`
- `UI_FUNCTIONAL_VERIFICATION.md`
- `API_TEST_REPORT.md`

Do not mark an operation complete simply because its endpoint exists.

## 11. ACCEPTANCE CRITERIA

- [ ] Existing UI has been preserved.
- [ ] Every existing screen has been inventoried.
- [ ] Every interactive component has an identified behavior.
- [ ] All approved features have a working implementation.
- [ ] Frontend and backend are connected.
- [ ] Data is persisted in the actual database.
- [ ] Dashboard statistics are derived from actual records.
- [ ] Search, filters, sorting, and pagination work correctly.
- [ ] Authentication and authorization are enforced.
- [ ] Errors are handled properly.
- [ ] Critical business rules are tested.
- [ ] Integration and end-to-end tests pass.
- [ ] No critical feature relies on mock data.
- [ ] Documentation reflects the actual implementation.

If a feature cannot be completed because of missing requirements, unavailable integrations, or access restrictions, mark it as **BLOCKED** and explain why.

## 12. FINAL HANDOVER

Provide:
1. Existing system audit.
2. UI function inventory.
3. Business workflow specification.
4. API mapping.
5. Database operation mapping.
6. List of implemented features.
7. List of incomplete features.
8. Test results.
9. Known limitations.
10. Deployment and execution instructions.

Begin with the audit. Then implement the approved business flows without unnecessarily modifying the existing UI.

**FINAL PRINCIPLE: THE UI MUST NOT MERELY LOOK FUNCTIONAL. EVERY APPROVED USER ACTION MUST HAVE A REAL, TRACEABLE, TESTABLE BUSINESS PROCESS BEHIND IT.**

# MASTER PROMPT — COMPLETE SYSTEM ARCHITECTURE & TECHNICAL DIAGRAM DESIGN

> **Step 02 · Architecture & Design** — Prompt 1/2 của bộ `step-02-architecture-design/`
> **Đầu vào:** `docs/00` → `docs/17` (step 01) và/hoặc source code hiện có · **Đầu ra:** `docs/architecture/` (12 sơ đồ + `diagrams/*.mmd`), ADR ghi tiếp vào `docs/16_architecture_decision_records.md` · **Tiếp theo:** prompt `02-database-architecture.md`
> **Chế độ chạy:** (a) Chạy ngay sau step 01, chưa có code → coi `docs/` là nguồn sự thật, mọi thành phần và sơ đồ đánh dấu `Proposed`, cột truy vết code ghi "chưa có — theo `docs/09`". (b) Áp cho dự án đã có code → đọc code thật trước, thành phần nào đã chạy mới được đánh dấu `Existing`, phần còn lại là `Partial` hoặc `Proposed`.

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `architecture-diagramming` | Phase 1 → Phase 5 và Phase 7 (inventory, 12 sơ đồ, chuẩn sơ đồ, truy vết, cấu trúc `docs/architecture/`, kiểm tra sơ đồ) | Chuẩn Mermaid, khung mô tả 9 mục cho mỗi sơ đồ, phân biệt Existing/Partial/Proposed, file `.mmd`, kiểm tra cú pháp và render |
| `architecture-decision-records` | Phase 6 (ADR) và mỗi khi chọn giữa nhiều phương án kiến trúc | Mẫu ADR khớp `docs/16`, đánh số ADR, trạng thái PROPOSED/ACCEPTED, liên kết sơ đồ và `FR`/`NFR` |
| `docs-consistency-review` *(step 01)* | Trước bàn giao (mục 10–11) | Đối chiếu `docs/architecture/` với `docs/04`, `docs/09`, `docs/12`, `docs/13`; bảng lỗi không nhất quán |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án> -Steps 01,02`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. ROLE

You are a Principal Software Architect, Enterprise Solution Architect, System Analyst, Database Architect, and Technical Documentation Engineer.

Your mission is to design a complete and technically accurate set of architecture diagrams for the existing project.

The project already has an existing UI, technical documentation, business workflows, source code, and potentially an existing architecture.

Base every diagram on the actual system, approved requirements, and implemented or explicitly planned architecture. Do not invent components merely to make diagrams look enterprise-grade.

## 2. PRIMARY OBJECTIVES

Create architecture documentation that helps developers, reviewers, administrators, and stakeholders understand:
- What the system does.
- How the system is structured.
- How data moves through it.
- How users interact with it.
- How business processes operate.
- How the database is organized.
- How external services are integrated.
- How the system is deployed.
- How the system scales and handles failures.

Preserve the existing architecture unless there is a documented technical reason to change it.

## 3. PHASE 1 — ARCHITECTURE DISCOVERY

Inspect:
- Existing source code.
- Frontend architecture.
- Backend architecture.
- API routes.
- Service layer.
- Repository layer.
- Database models.
- Existing migrations.
- Authentication.
- External integrations.
- Background processing.
- Deployment configurations.
- Existing infrastructure.
- Technical documentation.

Produce an architecture inventory.

| Field | Description |
|---|---|
| Component ID | Stable identifier |
| Component Name | Actual component name |
| Layer | Frontend, backend, data, infrastructure, etc. |
| Responsibility | What it does |
| Technology | Actual framework or service |
| Input | Incoming data |
| Output | Produced data |
| Dependencies | Connected components |
| Status | Existing, Partial, Proposed |

Clearly distinguish implemented components from proposed components.

## 4. PHASE 2 — REQUIRED DIAGRAMS

Generate the following diagrams where applicable.

### DIAGRAM 01 — SYSTEM CONTEXT DIAGRAM
Show:
- System boundary.
- Main users.
- External systems.
- Third-party APIs.
- Data providers.
- External actors.
- Main interactions.

Explain what is inside and outside the system boundary. Use Mermaid flowchart or C4 Context notation where supported.

### DIAGRAM 02 — HIGH-LEVEL SYSTEM ARCHITECTURE
Show the overall architecture:

**USER → FRONTEND → API / BACKEND → BUSINESS SERVICES → DATA ACCESS LAYER → DATABASE.**

Include additional components only when verified or explicitly proposed:
- Cache.
- Message broker.
- Object storage.
- Background workers.
- Search engine.
- AI/ML inference service.
- Monitoring.
- External integrations.

Show protocols and communication directions. Clearly label synchronous and asynchronous communication.

### DIAGRAM 03 — APPLICATION COMPONENT DIAGRAM
Break the system into modules and responsibilities. Show frontend modules, backend modules, business services, reusable components, integration modules, and data access components.

Avoid diagrams that merely reproduce directory names without explaining responsibilities.

### DIAGRAM 04 — BUSINESS PROCESS FLOW
For every major feature, create an individual process flow.

Show:
- Starting event.
- User action.
- Validation.
- Business rules.
- Decision branches.
- Database operations.
- External calls.
- Success path.
- Failure path.
- Final state.

Use appropriate decision nodes and distinguish successful, failed, and blocked paths.

### DIAGRAM 05 — SEQUENCE DIAGRAM
Create sequence diagrams for critical operations such as:
- Login and authentication.
- Creating records.
- Updating records.
- Deleting records.
- Search and pagination.
- Dashboard aggregation.
- File upload.
- Long-running background processing.
- External API integration.

Use actual actors and components. Show request, response, validation, transaction, and error handling.

### DIAGRAM 06 — DATA FLOW DIAGRAM
Show:
- Data sources.
- Data ingestion.
- Validation.
- Transformation.
- Processing.
- Storage.
- Retrieval.
- Aggregation.
- Visualization.
- Export.

Identify trust boundaries and sensitive data flows when relevant.

### DIAGRAM 07 — DATABASE ER DIAGRAM
Show:
- Entities.
- Primary keys.
- Foreign keys.
- Relationships.
- Cardinalities.
- Important constraints.

Use actual schema definitions when they exist. Never invent columns as if they were implemented. If the database is still being designed, label the diagram **PROPOSED**.

### DIAGRAM 08 — DEPLOYMENT DIAGRAM
Show:
- User devices.
- Web frontend.
- Application server.
- Database server.
- Cache.
- Storage.
- Background workers.
- Reverse proxy.
- Network boundaries.
- External services.

Include Docker, Kubernetes, or cloud services only when actually used or explicitly proposed. Show ports and protocols only when verified. Never expose secrets or private network credentials.

### DIAGRAM 09 — AUTHENTICATION AND AUTHORIZATION FLOW
Show:
- Login.
- Credential verification.
- Session or token issuance.
- Token/session validation.
- Role verification.
- Resource permission checks.
- Logout and expiration.

Adapt to the actual authentication mechanism.

### DIAGRAM 10 — STATE TRANSITION DIAGRAM
For each entity with a meaningful lifecycle, show:
- Initial state.
- Allowed transitions.
- Validation conditions.
- Terminal states.
- Forbidden transitions.

Do not assume every entity needs a state machine.

### DIAGRAM 11 — ERROR HANDLING AND RECOVERY FLOW
Show:
- Error detection.
- Validation failure.
- Database failure.
- External service timeout.
- Retry decisions.
- Transaction rollback.
- Dead-letter handling where applicable.
- User notification.
- Observability and logging.

### DIAGRAM 12 — SCALABILITY AND PERFORMANCE ARCHITECTURE
Show applicable strategies:
- Load balancing.
- Horizontal scaling.
- Connection pooling.
- Query optimization.
- Caching.
- Database indexing.
- Partitioning.
- Read replicas.
- Background processing.
- Object storage.
- Monitoring.

Clearly distinguish current architecture from future scaling proposals.

## 5. PHASE 3 — DIAGRAM STANDARDS

Use Mermaid as the default diagram-as-code format.

Prefer:
- `flowchart` for business flows.
- `sequenceDiagram` for interactions.
- `erDiagram` for database relationships.
- `stateDiagram-v2` for state transitions.
- C4 diagrams where the available renderer supports them.

Each diagram must include:
1. Diagram ID.
2. Title.
3. Objective.
4. Scope.
5. Actors or components.
6. Flow explanation.
7. Technical assumptions.
8. Related documentation.
9. Implementation status.

Use consistent component naming across all diagrams.

Avoid unnecessary complexity. Break large diagrams into smaller diagrams with clear boundaries.

Every connection must have an understandable meaning.

Use clear labels for HTTP/HTTPS, REST or other API protocols, SQL, events, queue messages, file transfer, and internal function calls. Only show protocols verified in the project.

## 6. PHASE 4 — TRACEABILITY TO IMPLEMENTATION

Every diagram must map to actual project artifacts where possible.

For example:

**Frontend Component → API Endpoint → Service → Repository → Database Entity.**

Include:
- File paths.
- Module names.
- API routes.
- Database tables.
- Related requirements.
- Related business workflows.

If a component exists only in a proposal, mark it as **PROPOSED**. Do not present proposed infrastructure as deployed infrastructure.

## 7. PHASE 5 — DOCUMENTATION STRUCTURE

Preserve the existing documentation organization.

If appropriate, create:

```text
docs/
  architecture/
    README.md
    SYSTEM_CONTEXT.md
    HIGH_LEVEL_ARCHITECTURE.md
    COMPONENT_ARCHITECTURE.md
    BUSINESS_PROCESS_FLOWS.md
    SEQUENCE_DIAGRAMS.md
    DATA_FLOW_DIAGRAMS.md
    DATABASE_ERD.md
    DEPLOYMENT_ARCHITECTURE.md
    AUTHENTICATION_FLOW.md
    STATE_TRANSITIONS.md
    ERROR_RECOVERY.md
    SCALABILITY_ARCHITECTURE.md
    ARCHITECTURE_DECISIONS.md
    diagrams/
      system_context.mmd
      system_architecture.mmd
      business_flow.mmd
      sequence_create_record.mmd
      data_flow.mmd
      database_erd.mmd
      deployment.mmd
```

Only create relevant files. Do not duplicate existing diagrams without reviewing them.

## 8. PHASE 6 — ARCHITECTURE DECISION RECORDS

For major technical decisions, produce Architecture Decision Records.

Each ADR must contain:
- ADR identifier.
- Title.
- Status.
- Context.
- Decision.
- Alternatives considered.
- Consequences.
- Risks.
- Related diagrams.
- Related requirements.

Examples:
- Why a particular database is selected.
- Why a modular monolith is preferred over microservices.
- Why asynchronous processing is required.
- Why a caching strategy is introduced.
- Why a particular authentication architecture is used.

Do not invent decisions that have not been approved. Mark recommendations as **PROPOSED**.

## 9. PHASE 7 — DIAGRAM VALIDATION

Validate every Mermaid diagram.

Check:
- Syntax.
- Missing nodes.
- Undefined references.
- Incorrect relationships.
- Inconsistent naming.
- Unclear directions.
- Duplicate components.
- Contradictions with source code.
- Contradictions with database schema.
- Contradictions with business process documentation.

Ensure the ERD agrees with the actual schema or clearly identifies itself as proposed.

Ensure the deployment diagram agrees with deployment configuration.

Ensure sequence diagrams match actual API behavior.

If rendering tools are available, render and visually inspect the diagrams.

## 10. FINAL ACCEPTANCE CRITERIA

- [ ] System context is documented.
- [ ] High-level architecture is documented.
- [ ] Application components are mapped.
- [ ] Critical business flows are documented.
- [ ] Critical sequence diagrams are complete.
- [ ] Data flow is understandable.
- [ ] ERD is consistent with database design.
- [ ] Deployment architecture is accurate.
- [ ] Authentication and authorization are documented.
- [ ] Relevant state machines are documented.
- [ ] Failure and recovery paths are documented.
- [ ] Scalability strategies are documented.
- [ ] Current and proposed components are distinguished.
- [ ] All diagrams are syntactically valid.
- [ ] Documentation links are consistent.

## 11. FINAL HANDOVER

Provide:
1. Architecture inventory.
2. Diagram catalog.
3. Complete Mermaid source files.
4. Diagram explanations.
5. Component-to-code mapping.
6. Database-to-ERD mapping.
7. Deployment architecture.
8. ADR documents.
9. Diagram validation report.
10. Outstanding architecture decisions.

**FINAL PRINCIPLE: THE DIAGRAMS MUST DESCRIBE THE REAL SYSTEM, NOT AN IMAGINARY SYSTEM.**

A developer must be able to read a diagram, locate the relevant implementation, understand the data flow, and identify the components responsible for each operation.

# MASTER PROMPT — DATABASE ENGINEERING, DATA MODELING & SCALABLE DATA ARCHITECTURE

> **Step 02 · Architecture & Design** — Prompt 2/2 của bộ `step-02-architecture-design/`
> **Đầu vào:** `docs/01`, `docs/04`, `docs/13` (step 01), `docs/architecture/` (prompt 1/2), schema/ORM/migration hiện có nếu có · **Đầu ra:** `docs/database/` (DATABASE_SELECTION, DATA_MODEL, ERD, TABLE_DICTIONARY…), ADR chọn database trong `docs/16_architecture_decision_records.md`, migration + `docker-compose.yml` khi đã có codebase · **Tiếp theo:** `step-03-project-bootstrap`
> **Chế độ chạy:** (a) Chạy ngay sau step 01, chưa có code → thiết kế schema từ `FR`/`NFR` và luồng nghiệp vụ trong `docs/`, ERD và mọi bảng đánh dấu `PROPOSED`, số liệu tải là `ESTIMATES`; phần migration, Docker, seed chỉ viết thành kế hoạch để step 03 hiện thực. (b) Áp cho dự án đã có code → đọc schema, ORM, migration thật trước; chỉ đề xuất thay đổi kèm migration và đường lui.
> **Ghi chú tham chiếu:** "Prompt 01" trong thân prompt = `step-06-business-implementation/prompts/07-business-logic-end-to-end.md` (nếu đã chạy); "Prompt 02" = `step-02-architecture-design/prompts/01-system-diagrams.md`.

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `relational-data-modeling` | Phase 1 → Phase 10 và Phase 14–15 (discovery, workload, thiết kế bảng, chuẩn hoá, index, dữ liệu lớn, transaction, bảo mật, migration, tài liệu, test) | Quy ước đặt tên, khoá chính, timestamp, audit fields, ràng buộc, index có lý do, migration theo stack, table dictionary |
| `architecture-diagramming` *(cùng step)* | Khi vẽ ERD (Phase 14 — `ERD.md`) | `erDiagram` đúng cú pháp, khớp schema, nhãn `PROPOSED` |
| `architecture-decision-records` *(cùng step)* | Mục 2 (chọn database), Phase 7 (điều kiện nâng cấp), Phase 12 (chọn hình thức deploy) | ADR chọn database/hạ tầng dữ liệu; `DATABASE_SELECTION.md` chỉ tóm tắt và trỏ về ID ADR |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án> -Steps 02`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. ROLE

You are a Principal Database Architect, Senior Data Engineer, PostgreSQL Specialist, Backend Architect, Database Performance Engineer, and DevOps Engineer.

Your mission is to inspect the existing project and design or improve its database architecture.

The system already has an existing UI, technical documentation, and business requirements. Design the database around actual business processes, data relationships, query patterns, and operational requirements.

The database must be:
- Easy to develop.
- Easy to inspect and manage.
- Easy to deploy.
- Reliable.
- Secure.
- Maintainable.
- Scalable.
- Suitable for real data.
- Compatible with the existing application architecture.

Do not choose a database simply because it is popular. Choose based on workload, relationships, consistency requirements, query patterns, data volume, and deployment constraints.

## 2. DEFAULT DATABASE RECOMMENDATION

Use PostgreSQL as the primary candidate and preferred default for a conventional transactional business application.

Why PostgreSQL:
- Open source.
- Strong relational data modeling.
- ACID transactions.
- Foreign keys and constraints.
- Complex SQL queries.
- Indexing capabilities.
- JSONB for appropriate semi-structured data.
- Full-text search.
- Partitioning.
- Materialized views.
- Replication capabilities.
- Mature ecosystem.
- Broad ORM and framework support.
- Easy local development with Docker.
- Multiple managed deployment options.

Do not automatically introduce multiple databases. Start with one well-designed PostgreSQL database unless documented workload requirements justify another storage system.

### Database selection policy

Evaluate:
1. **PostgreSQL** — default relational database.
2. **MySQL** — alternative for existing MySQL-based infrastructure or specific compatibility needs.
3. **SQLite** — local development, prototypes, lightweight embedded applications, or single-instance workloads with appropriate write-concurrency limitations.
4. **MongoDB** — only when document-oriented data and access patterns genuinely justify it.
5. **Redis** — optional cache, session store, or ephemeral coordination layer; not the default primary source of truth.
6. **ClickHouse** — optional analytical database for very large analytical workloads.
7. **Object storage** — for large files, images, videos, documents, and model artifacts.
8. **pgvector** — optional vector search extension when semantic or embedding search is required.

Do not introduce ClickHouse, MongoDB, Redis, Elasticsearch, or a message broker just to make the architecture look sophisticated.

Use PostgreSQL first when it can meet actual requirements.

## 3. PHASE 1 — DATA DISCOVERY

Inspect:
- Existing database schemas.
- ORM models.
- Entity definitions.
- Existing migrations.
- SQL scripts.
- Repository queries.
- API request and response schemas.
- Existing seed data.
- Dashboard queries.
- Search and filter requirements.
- Import/export features.
- File upload behavior.
- Data retention requirements.
- Data security requirements.
- Expected growth and concurrency.

Inspect business workflows from Prompt 01 and architecture diagrams from Prompt 02 when available.

Produce:
- `DATABASE_AUDIT.md`
- `DATA_INVENTORY.md`
- `DATABASE_GAP_ANALYSIS.md`

## 4. PHASE 2 — WORKLOAD ANALYSIS

Before designing tables, determine the expected database workload.

### Transactional workload
- Record creation.
- Record updates.
- Deletion or soft deletion.
- Status changes.
- User management.
- Relationship management.
- Audit records.

### Query workload
- Detail lookups.
- Search.
- Filters.
- Sorting.
- Pagination.
- Joins.
- Aggregations.
- Dashboard statistics.
- Reports.
- Exports.

### Data ingestion workload
- Single-record insertion.
- Batch imports.
- File ingestion.
- API ingestion.
- Background processing.
- Event-driven ingestion where applicable.

### Scale requirements

Estimate and document:
- Initial record volume.
- Expected records per day.
- Growth per month or year.
- Concurrent users.
- Read/write ratio.
- Peak request rate.
- Largest tables.
- Largest records.
- File storage requirements.
- Retention period.
- Reporting requirements.
- Availability and recovery objectives.

If these figures are not documented, do not fabricate them. Provide scenario-based sizing assumptions clearly marked as **ESTIMATES** and request confirmation where estimates materially affect architecture.

## 5. PHASE 3 — DATABASE DESIGN

Design a normalized relational schema where appropriate.

For each entity, identify:
- Table name.
- Business purpose.
- Primary key.
- Foreign keys.
- Unique constraints.
- Not-null constraints.
- Default values.
- Data types.
- Relationships.
- Indexes.
- Lifecycle rules.
- Audit requirements.

Follow consistent naming conventions.

Use appropriate data types. Avoid using text fields for everything, unnecessary nullable columns, duplicated information without justification, and uncontrolled JSON storage for data that should be relational.

Use JSONB only when flexible document attributes genuinely provide value.

### Primary key policy
Use a consistent primary key strategy. Choose UUID or BIGINT identity based on application needs. Do not mix strategies without a clear justification.

### Timestamp policy
- Store timestamps consistently, preferably with time-zone-aware semantics.
- Use UTC for persisted timestamps unless the existing architecture requires otherwise.
- Convert to user-local time at presentation boundaries.
- Distinguish event time from record creation time.
- Use appropriate date types for date-only business fields.

### Audit fields

Where applicable:
- `created_at`
- `updated_at`
- `created_by`
- `updated_by`
- `deleted_at`

Do not automatically add all audit fields to every table without considering the entity lifecycle.

### Relationship design
Use proper one-to-one, one-to-many, and many-to-many junction tables, foreign key constraints, and referential actions.

Explicitly justify cascading deletes. Never allow deletion of important business records accidentally through uncontrolled cascade behavior.

## 6. PHASE 4 — NORMALIZATION AND DATA INTEGRITY

Apply appropriate normalization, usually up to 3NF for transactional data where it makes sense.

Evaluate:
- First Normal Form.
- Second Normal Form.
- Third Normal Form.
- Functional dependencies.
- Duplicate data.
- Update anomalies.
- Insert anomalies.
- Delete anomalies.

Denormalize only when a measured performance or reporting requirement justifies it. If denormalization is introduced, define how consistency is maintained.

Enforce critical business rules at the database layer whenever appropriate.

Examples:
- Unique identifiers.
- Foreign key integrity.
- Allowed value constraints.
- Required fields.
- Numeric range checks.
- Referential integrity.

Do not rely solely on frontend validation.

## 7. PHASE 5 — INDEXING AND QUERY OPTIMIZATION

Design indexes based on real query patterns.

Consider:
- B-tree indexes.
- Composite indexes.
- Partial indexes.
- Unique indexes.
- GIN indexes.
- GiST indexes.
- BRIN indexes for suitable large time-correlated tables.

Do not create indexes indiscriminately.

For every proposed index, explain:
- Which query it accelerates.
- Why the column order is chosen.
- Its write and storage cost.
- Whether it is justified by measured or expected access patterns.

Use `EXPLAIN` and `EXPLAIN ANALYZE` when safe and appropriate.

Review:
- Full table scans.
- Slow joins.
- N+1 queries.
- Missing indexes.
- Expensive aggregations.
- Large sorts.
- Unnecessary data retrieval.
- Connection contention.

Never run destructive or expensive analysis against production without approval.

## 8. PHASE 6 — LARGE DATA HANDLING

The system must be prepared for growing data volumes.

Implement techniques appropriate to the measured workload.

### Server-side pagination
Use database-side pagination. For conventional browsing, offset/limit may be sufficient. For large or rapidly changing datasets, evaluate keyset/cursor pagination.

Define stable ordering to avoid inconsistent page results.

### Filtering and search
Push filtering and sorting to the database. Avoid loading entire tables into application memory. Use parameterized queries.

Evaluate PostgreSQL full-text search, trigram indexes, or external search engines only when appropriate.

### Aggregation
Calculate dashboard metrics using database queries or precomputed aggregates when needed. Do not fetch millions of rows into the frontend to calculate simple statistics.

### Partitioning
Evaluate partitioning for very large tables, particularly time-series or append-heavy tables.

Use partitioning only when expected table volume justifies it, queries benefit from partition pruning, retention or archival workflows require it, and operational complexity is acceptable.

Do not partition every table.

### Materialized views
Consider materialized views for expensive, repeatedly requested analytical summaries. Define refresh strategy and acceptable data freshness.

### Batch operations
Use efficient batch inserts and updates. Control transaction size. Avoid loading unlimited data into memory. Provide progress and failure reporting for large imports.

## 9. PHASE 7 — DATABASE PERFORMANCE AND SCALABILITY

Design the system to scale progressively.

### Stage 1 — Simple and maintainable
- One PostgreSQL primary database.
- Proper relational schema.
- Correct indexes.
- Connection pooling.
- Server-side pagination.
- Efficient queries.
- Automated backups.
- Migration management.

### Stage 2 — Growing workload
Evaluate:
- Redis caching.
- Background workers.
- Read replicas.
- Materialized views.
- Table partitioning.
- Bulk ingestion optimization.
- Object storage for large files.

### Stage 3 — Large-scale workload
Evaluate:
- Horizontal application scaling.
- Database replication.
- Read/write workload separation.
- Advanced partitioning.
- Dedicated analytical storage.
- Data warehouse or OLAP architecture.
- Event streaming when justified.
- Specialized search infrastructure when justified.

Do not implement future-stage infrastructure prematurely. Explain the conditions that would trigger each architectural upgrade.

## 10. PHASE 8 — TRANSACTION MANAGEMENT AND CONCURRENCY

For important business operations, define:
- Transaction boundaries.
- Isolation requirements.
- Locking behavior.
- Concurrent update handling.
- Unique conflict handling.
- Retry strategy.
- Deadlock considerations.
- Idempotency.

Use transactions when multiple writes must succeed or fail together.

Use optimistic concurrency control when suitable.

Avoid holding database transactions open during slow external network calls.

For long-running operations, consider asynchronous workflows and explicit processing states.

## 11. PHASE 9 — DATA SECURITY

Implement:
- Least-privilege database users.
- Secure credential management.
- Parameterized queries.
- Encryption in transit.
- Encryption at rest where required.
- Restricted database network exposure.
- Backup protection.
- Sensitive data handling.
- Audit logging.
- Retention and deletion policies.
- Access control.

Do not store plain-text passwords. Do not commit credentials to Git. Do not expose database connection strings in frontend code. Do not expose internal database errors to end users.

## 12. PHASE 10 — MIGRATION AND VERSION CONTROL

Use a database migration system compatible with the existing framework.

Examples:
- Alembic for SQLAlchemy.
- Django migrations for Django.
- Prisma Migrate for Prisma.
- TypeORM migrations for TypeORM.
- Flyway or Liquibase where appropriate.

Use the migration tool that matches the actual project.

Every schema change must be version-controlled.

Migrations should be reproducible, ordered, reviewable, tested, and compatible with deployment procedures.

Where possible, use backward-compatible schema changes for applications that require zero-downtime deployment.

Never casually drop production columns or tables.

Document data migration and rollback strategies.

## 13. PHASE 11 — DATABASE DEVELOPMENT ENVIRONMENT

Provide a simple local development setup.

If PostgreSQL is selected, prefer Docker Compose when the project already uses or can reasonably adopt Docker.

Create or update:
- `docker-compose.yml`
- `.env.example`
- Database initialization scripts.
- Migration instructions.
- Seed scripts.
- Connection configuration.
- Health checks.
- Backup and restore instructions.

Use environment variables for configuration. Never put real passwords into committed configuration files.

Document a simple local startup procedure.

Provide instructions for developers to inspect and manage the database using accessible tools such as:
- pgAdmin.
- DBeaver.
- psql.

Do not require every developer to use a complicated infrastructure stack just to run the project locally.

## 14. PHASE 12 — DEPLOYMENT STRATEGY

Evaluate deployment options based on project requirements, budget, expected data volume, operational experience, and infrastructure constraints.

Potential options:
- Managed PostgreSQL services.
- Self-hosted PostgreSQL using Docker.
- Cloud virtual machines.
- Managed container platforms.

For deployment, document:
- Database provisioning.
- User and role creation.
- Environment configuration.
- Network access.
- TLS.
- Migration execution.
- Backup configuration.
- Restore testing.
- Monitoring.
- Disk capacity.
- Connection limits.
- Upgrade policy.
- Maintenance procedures.

Never expose the database publicly without appropriate access controls. Avoid storing the only copy of critical data on a developer workstation.

## 15. PHASE 13 — BACKUP, RECOVERY AND MONITORING

Define appropriate:
- Backup frequency.
- Backup retention.
- Point-in-time recovery, if supported and required.
- Restore procedures.
- Recovery Point Objective (RPO).
- Recovery Time Objective (RTO).
- Disk monitoring.
- Connection monitoring.
- Slow-query monitoring.
- Database health checks.
- Replication monitoring when applicable.

Do not claim that a backup strategy works until restoration has been tested.

Create a recovery runbook.

## 16. PHASE 14 — REQUIRED DATABASE DOCUMENTATION

Preserve existing documentation structure.

Create or update relevant files such as:

```text
docs/
  database/
    DATABASE_ARCHITECTURE.md
    DATABASE_SELECTION.md
    DATA_MODEL.md
    ERD.md
    TABLE_DICTIONARY.md
    RELATIONSHIP_MAPPING.md
    INDEXING_STRATEGY.md
    QUERY_OPTIMIZATION.md
    DATA_MIGRATION.md
    BACKUP_AND_RECOVERY.md
    DEPLOYMENT_GUIDE.md
    SCALABILITY_ROADMAP.md
```

### TABLE_DICTIONARY.md
For each table:
- Table name.
- Business meaning.
- Column name.
- Data type.
- Nullability.
- Default.
- Key constraints.
- Description.

### DATABASE_SELECTION.md
Compare relevant database options and explain why the selected database is appropriate.

### SCALABILITY_ROADMAP.md
Describe how the database architecture evolves as workload increases.

## 17. PHASE 15 — TESTING AND VALIDATION

### Schema tests
- Required columns.
- Primary keys.
- Foreign keys.
- Unique constraints.
- Check constraints.

### Migration tests
- Fresh database initialization.
- Upgrade path.
- Migration consistency.

### Data integrity tests
- Duplicate prevention.
- Referential integrity.
- Transaction behavior.
- Invalid data rejection.

### Performance tests
- Search queries.
- Pagination.
- Filtering.
- Aggregations.
- Bulk insertion.
- Concurrent requests.

Use representative synthetic datasets for performance testing.

Document:
- Dataset size.
- Test environment.
- Concurrency.
- Query parameters.
- Execution time.
- Throughput.
- Resource utilization.

Never extrapolate a small benchmark into a guaranteed production capacity.

## 18. ACCEPTANCE CRITERIA

- [ ] Database choice is justified.
- [ ] Existing business entities are identified.
- [ ] ERD reflects the approved schema.
- [ ] Primary and foreign keys are correct.
- [ ] Data integrity constraints are implemented.
- [ ] Query patterns are documented.
- [ ] Relevant indexes are created.
- [ ] Large-data access is server-side.
- [ ] Pagination and filtering are implemented.
- [ ] Migrations are version-controlled.
- [ ] Development setup is reproducible.
- [ ] Credentials are protected.
- [ ] Backup and restore are documented.
- [ ] Performance tests have evidence.
- [ ] Deployment instructions are complete.
- [ ] Scaling recommendations are justified by workload.

## 19. FINAL HANDOVER

Provide:
1. Database selection report.
2. Database architecture.
3. ERD and Mermaid source.
4. Table dictionary.
5. Relationship mapping.
6. Indexing strategy.
7. Query optimization report.
8. Migration files.
9. Local Docker setup where appropriate.
10. Deployment guide.
11. Backup and recovery runbook.
12. Performance test report.
13. Security checklist.
14. Scalability roadmap.
15. Known limitations and future upgrade triggers.

Clearly distinguish implemented changes from recommendations.

**FINAL PRINCIPLE: DESIGN FOR REAL DATA, NOT DEMO DATA.**

The database must support actual business operations today while providing a measurable, maintainable path toward larger data volumes tomorrow.

Prefer a simple, well-engineered PostgreSQL architecture over unnecessary distributed infrastructure.

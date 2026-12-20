---
name: relational-data-modeling
description: Thiết kế và review schema quan hệ (mặc định PostgreSQL) từ nghiệp vụ thật — thực thể, quy ước đặt tên, chính sách khoá chính, timestamp UTC, audit fields, ràng buộc toàn vẹn, chuẩn hoá đến 3NF, index có lý do theo truy vấn, phân trang phía server, transaction, migration theo đúng stack (Alembic, Django, Prisma, TypeORM, Flyway), ERD và table dictionary. Dùng khi viết docs/database/, thêm hoặc sửa bảng, viết migration, tối ưu truy vấn chậm, hoặc nối tính năng với dữ liệu thật. Thuộc step 02 · Architecture & Design.
---

# Relational Data Modeling

> **Step 02 · Architecture & Design** · Dùng trong: `prompts/02-database-architecture.md` (Phase 1 → 10, Phase 14–15) · Dùng lại ở step 06 (`07-business-logic-end-to-end.md`, Phase 5 dữ liệu thật) · Skill liên quan: `engineering-guardrails`, `architecture-decision-records`, `architecture-diagramming`

Nguyên tắc cốt lõi: **thiết kế cho dữ liệu thật, không cho dữ liệu demo**. Bảng sinh ra từ nghiệp vụ và truy vấn, không từ màn hình giao diện.

## Khi nào dùng

- Thiết kế schema lần đầu từ `docs/01` + luồng nghiệp vụ (chế độ chưa có code → toàn bộ `PROPOSED`).
- Thêm/sửa bảng, cột, quan hệ, index trong dự án đã có.
- Viết migration, seed, table dictionary, ERD.
- Điều tra truy vấn chậm, N+1, phân trang sai.

## Quy trình

1. **Discovery**: liệt kê thực thể từ `FR`, API schema (`docs/13`), ORM/migration hiện có. Mỗi thực thể: ý nghĩa nghiệp vụ, vòng đời, ai tạo/sửa/xoá.
2. **Workload**: với mỗi thực thể ghi truy vấn chính (lookup, search, filter, sort, aggregate), tỉ lệ đọc/ghi, khối lượng. Thiếu số liệu → kịch bản `ESTIMATES` (nhỏ / vừa / lớn) và hỏi xác nhận khi số liệu đổi kiến trúc.
3. **Chốt quy ước một lần** (bảng bên dưới) và ghi vào `docs/database/DATA_MODEL.md`. Dự án đã có quy ước khác → giữ quy ước cũ, không trộn.
4. **Thiết kế bảng**: kiểu dữ liệu chính xác, `NOT NULL` mặc định, `DEFAULT`, `UNIQUE`, `CHECK`, FK với `ON DELETE` có lý do.
5. **Chuẩn hoá đến 3NF**; denormalize chỉ khi có truy vấn đo được cần nó, kèm cơ chế giữ nhất quán (trigger, job, materialized view).
6. **Index theo truy vấn**: mỗi index ghi truy vấn nó phục vụ, lý do thứ tự cột, chi phí ghi. Không đánh index mọi cột.
7. **Transaction & concurrency** cho thao tác nhiều bước: ranh giới transaction, xử lý xung đột unique, optimistic locking (`version`/`updated_at`), idempotency key nếu có retry.
8. **Migration** bằng công cụ khớp stack; mỗi thay đổi schema = một migration có thể review, có downgrade hoặc kế hoạch lui.
9. **Tài liệu**: ERD (`erDiagram`, dùng skill `architecture-diagramming`), table dictionary, indexing strategy.
10. **Test**: schema test, migration từ DB trống, toàn vẹn dữ liệu, truy vấn chính với dữ liệu tổng hợp có kích thước ghi rõ.

## Quy ước mặc định (đề xuất — ghi ADR nếu khác)

| Hạng mục | Quy ước |
|---|---|
| Tên bảng | `snake_case`, số nhiều: `orders`, `order_items` |
| Tên cột | `snake_case`, không viết tắt khó hiểu; boolean dạng `is_active`, `has_paid` |
| Khoá chính | **Một chiến lược cho toàn schema**: `id BIGINT GENERATED ALWAYS AS IDENTITY` (mặc định) hoặc `UUID` (khi cần sinh ID phía client, gộp dữ liệu nhiều nguồn, hoặc không muốn lộ thứ tự) |
| Khoá ngoại | `<bảng_số_ít>_id`: `customer_id`; constraint `fk_<bảng>_<cột>` |
| Index / unique / check | `ix_<bảng>_<cột>`, `uq_<bảng>_<cột>`, `ck_<bảng>_<luật>` |
| Thời điểm | `TIMESTAMPTZ`, lưu UTC; đổi sang giờ địa phương ở tầng hiển thị; tách *event time* (`occurred_at`) với *record time* (`created_at`) |
| Ngày thuần | `DATE` (ngày sinh, ngày hiệu lực) |
| Tiền | `NUMERIC(p, s)`, không dùng `FLOAT`; lưu kèm `currency` nếu đa tiền tệ |
| Trạng thái | `TEXT` + `CHECK (status IN (...))` hoặc bảng tra cứu; khớp sơ đồ state (DIAG-10) |
| Audit fields | `created_at`, `updated_at` cho bảng nghiệp vụ; `created_by`, `updated_by` khi cần biết ai sửa; `deleted_at` **chỉ** khi nghiệp vụ cần soft delete |
| JSONB | Chỉ cho thuộc tính linh hoạt thật sự; không nhét dữ liệu quan hệ vào JSON |
| File lớn | Lưu object storage; DB chỉ giữ đường dẫn, kích thước, checksum, content type |

## Mẫu

**Bảng (SQL PostgreSQL, trạng thái PROPOSED)**

```sql
CREATE TABLE orders (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id   BIGINT        NOT NULL,
    status        TEXT          NOT NULL DEFAULT 'draft',
    total_amount  NUMERIC(14,2) NOT NULL DEFAULT 0,
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT fk_orders_customer_id FOREIGN KEY (customer_id)
        REFERENCES customers (id) ON DELETE RESTRICT,           -- không cho xoá khách còn đơn
    CONSTRAINT ck_orders_status CHECK (status IN ('draft','confirmed','shipped','cancelled')),
    CONSTRAINT ck_orders_total_non_negative CHECK (total_amount >= 0)
);
-- Phục vụ: danh sách đơn của một khách, mới nhất trước (keyset pagination)
CREATE INDEX ix_orders_customer_id_created_at ON orders (customer_id, created_at DESC, id DESC);
```

**Table dictionary (`docs/database/TABLE_DICTIONARY.md`)**

| Cột | Kiểu | Null | Default | Ràng buộc | Mô tả nghiệp vụ |
|---|---|---|---|---|---|
| `id` | BIGINT identity | Không | auto | PK | Mã đơn hàng |
| `status` | TEXT | Không | `'draft'` | CHECK | Trạng thái theo DIAG-10-01 |

**Indexing strategy**

| Index | Truy vấn phục vụ | Lý do thứ tự cột | Chi phí ghi | Căn cứ |
|---|---|---|---|---|
| `ix_orders_customer_id_created_at` | Danh sách đơn theo khách | Lọc bằng `customer_id` trước, sort theo `created_at` | Thấp | Màn hình "Đơn của tôi" (FR-006) |

**Migration theo stack**

| Stack | Công cụ | Lệnh tham khảo (xác minh với tài liệu chính thức) |
|---|---|---|
| SQLAlchemy | Alembic | `alembic revision --autogenerate -m "..."` → review → `alembic upgrade head` |
| Django | Django migrations | `python manage.py makemigrations` → `migrate` |
| Prisma | Prisma Migrate | `npx prisma migrate dev --name ...` |
| TypeORM | TypeORM migrations | `migration:generate` → `migration:run` |
| Khác / SQL thuần | Flyway, Liquibase | File `V<n>__<mô_tả>.sql` có thứ tự |

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Mọi cột `TEXT`, mọi cột nullable | Kiểu chính xác, `NOT NULL` trừ khi có lý do |
| Trộn UUID và BIGINT tuỳ bảng | Một chiến lược, khác thì ghi ADR |
| `ON DELETE CASCADE` khắp nơi | Cascade chỉ cho dữ liệu con thuần tuý; còn lại `RESTRICT` + lý do |
| Phân trang/lọc trên frontend | `LIMIT` + `WHERE` phía DB, keyset cho bảng lớn |
| Thống kê dashboard bằng cách tải toàn bảng | `COUNT`/`SUM` trong SQL hoặc materialized view |
| Sửa schema bằng tay trên DB | Mọi thay đổi qua migration có version |
| Benchmark 1.000 dòng rồi kết luận "chịu được 10 triệu" | Ghi kích thước dữ liệu test; không ngoại suy thành cam kết |

## Đầu ra & tiêu chí đạt

- [ ] Quy ước đặt tên, khoá chính, timestamp, audit fields được ghi một lần và áp dụng nhất quán.
- [ ] Mỗi bảng có ý nghĩa nghiệp vụ, PK, FK, ràng buộc, `ON DELETE` có lý do.
- [ ] Mỗi index có truy vấn phục vụ và căn cứ; không có index thừa.
- [ ] ERD khớp schema/migration, hoặc gắn `PROPOSED` khi chưa có code.
- [ ] Table dictionary đầy đủ cột, kiểu, null, default, ràng buộc, mô tả.
- [ ] Migration chạy được từ DB trống (có output làm bằng chứng) — hoặc ghi là kế hoạch cho step 03 nếu chưa có codebase.
- [ ] Số liệu tải là `ESTIMATES` khi chưa đo; không có cam kết hiệu năng không có thực nghiệm.

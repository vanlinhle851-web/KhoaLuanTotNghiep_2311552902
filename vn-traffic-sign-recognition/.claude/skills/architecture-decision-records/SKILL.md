---
name: architecture-decision-records
description: Ghi lại quyết định kiến trúc và công nghệ dưới dạng ADR (Architecture Decision Record) — bối cảnh, vấn đề, các phương án, quyết định, lý do, trade-off, hệ quả, rủi ro, trạng thái, điều kiện xem xét lại — vào một log duy nhất docs/16_architecture_decision_records.md. Dùng khi chọn database, framework, kiểu kiến trúc (monolith hay microservices), cơ chế auth, caching, xử lý bất đồng bộ, hình thức deploy, hoặc bất cứ khi nào một step thay đổi một quyết định đã duyệt. Thuộc step 02 · Architecture & Design.
---

# Architecture Decision Records

> **Step 02 · Architecture & Design** · Dùng trong: `prompts/01-system-diagrams.md` (Phase 6), `prompts/02-database-architecture.md` (mục 2, Phase 7, Phase 12) · Cũng dùng ở mọi step khi thay đổi quyết định · Skill liên quan: `engineering-guardrails`, `technical-research-verification`, `architecture-diagramming`

ADR trả lời câu hỏi mà code không trả lời được: **vì sao chọn A mà không chọn B**, và **khi nào nên xem lại**.

## Luật về nơi lưu (bắt buộc)

| File | Vai trò |
|---|---|
| `docs/16_architecture_decision_records.md` | **Log ADR CHÍNH, duy nhất.** Mọi ADR đầy đủ nằm ở đây, đánh số liên tục. |
| `docs/architecture/ARCHITECTURE_DECISIONS.md` | Chỉ là **bảng tóm tắt** các ADR liên quan kiến trúc, mỗi dòng trỏ về ID trong `docs/16`. |
| `docs/database/DATABASE_SELECTION.md` | So sánh các lựa chọn database + **trỏ về ID ADR** chốt lựa chọn. Không viết lại ADR. |

Không tạo log ADR song song ở nơi khác. Nếu dự án đã có thư mục ADR riêng (ví dụ `docs/adr/0001-*.md`), giữ quy ước đó và để `docs/16` làm mục lục — báo người dùng điểm khác biệt.

## Khi nào dùng

- Có từ hai phương án khả thi trở lên và lựa chọn ảnh hưởng tới nhiều module, chi phí, hoặc khó đảo ngược.
- Thay đổi hoặc huỷ một quyết định đã `ACCEPTED`.
- Đưa vào hạ tầng mới (cache, queue, search engine, read replica, object storage…).
- **Không** cần ADR cho chi tiết nhỏ dễ đổi (tên biến, thư viện format log nội bộ).

## Quy trình

1. **Đọc `docs/16` hiện có**: lấy số ADR tiếp theo, kiểm tra quyết định đã tồn tại chưa (tránh trùng).
2. **Viết bối cảnh từ yêu cầu thật**: trích `FR`/`NFR`, ràng buộc phần cứng/ngân sách từ `docs/01`, `docs/02`.
3. **Liệt kê ≥ 2 phương án**, luôn gồm phương án đơn giản nhất làm mốc so sánh.
4. **So sánh theo tiêu chí gắn yêu cầu** (độ phức tạp vận hành, chi phí, hiệu năng, khả năng đội ngũ, license, rủi ro khoá nhà cung cấp).
5. **Ghi quyết định và trạng thái**: AI chỉ được ghi `PROPOSED`. Chỉ chuyển `ACCEPTED` khi người dùng đã duyệt (ghi ngày + người duyệt).
6. **Ghi hệ quả cả hai chiều** (được gì, mất gì) và **điều kiện xem xét lại** đo được.
7. **Liên kết**: sơ đồ (`DIAG-…`), yêu cầu (`FR`/`NFR`), tài liệu bị ảnh hưởng.
8. **Cập nhật bảng tóm tắt** trong `docs/architecture/ARCHITECTURE_DECISIONS.md` hoặc `docs/database/DATABASE_SELECTION.md` nếu liên quan.
9. **Thay quyết định cũ**: không xoá ADR cũ. ADR mới ghi `Thay thế: ADR-00X`; ADR cũ đổi trạng thái `SUPERSEDED by ADR-00Y`.

## Mẫu ADR (khớp các trường của docs/16)

```markdown
## ADR-007 — Chọn PostgreSQL làm database chính

| Trường | Nội dung |
|---|---|
| ID | ADR-007 |
| Trạng thái | PROPOSED · ACCEPTED (YYYY-MM-DD, người duyệt) · DEPRECATED · SUPERSEDED by ADR-0xx |
| Ngày | YYYY-MM-DD |
| Liên quan | FR-003, NFR-002 · DIAG-07-01 · docs/database/DATABASE_SELECTION.md |

**Bối cảnh.** <Tình huống, dữ liệu, ràng buộc — trích từ docs/01, docs/02.>

**Vấn đề cần giải quyết.** <Một câu hỏi rõ ràng.>

**Các phương án.**
| Phương án | Ưu điểm | Nhược điểm | Phù hợp yêu cầu? |
|---|---|---|---|
| A. PostgreSQL | Ràng buộc FK, ACID, JSONB | Cần vận hành backup | Có |
| B. SQLite | Không cần server | Giới hạn ghi đồng thời | Chỉ cho prototype |
| C. MongoDB | Schema linh hoạt | Dữ liệu quan hệ mạnh → khó đảm bảo toàn vẹn | Không |

**Quyết định.** <Chọn gì, phạm vi áp dụng.>

**Lý do.** <Gắn với yêu cầu cụ thể, không viết chung chung.>

**Trade-offs.** <Chấp nhận mất gì để được gì.>

**Hệ quả.** <Việc phải làm thêm: migration tool, backup, Docker Compose…>

**Rủi ro.** <Rủi ro + cách giảm thiểu.>

**Điều kiện xem xét lại.** <Ngưỡng đo được, ví dụ "bảng events > 100 triệu dòng hoặc p95 truy vấn báo cáo > 2 s".>
```

**Bảng tóm tắt (trong ARCHITECTURE_DECISIONS.md / DATABASE_SELECTION.md)**

```markdown
| ADR | Quyết định | Trạng thái | Chi tiết |
|---|---|---|---|
| ADR-007 | PostgreSQL làm database chính | PROPOSED | [docs/16](../16_architecture_decision_records.md#adr-007--chọn-postgresql-làm-database-chính) |
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| ADR chỉ có một phương án | Luôn có ≥ 2, gồm phương án đơn giản nhất |
| "Chọn X vì phổ biến/hiện đại" | Lý do gắn với `FR`/`NFR` và ràng buộc thật |
| AI tự ghi `ACCEPTED` | AI ghi `PROPOSED`; người dùng duyệt mới `ACCEPTED` |
| Sửa nội dung ADR cũ khi đổi ý | Viết ADR mới, đánh dấu ADR cũ `SUPERSEDED` |
| Viết ADR đầy đủ ở 3 nơi | Một nơi (`docs/16`), nơi khác chỉ trỏ về |
| Không có điều kiện xem xét lại | Ghi ngưỡng đo được để biết khi nào nâng cấp |

## Đầu ra & tiêu chí đạt

- [ ] Mọi quyết định lớn của step có ADR trong `docs/16`, đánh số liên tục, không trùng.
- [ ] Mỗi ADR có ≥ 2 phương án, lý do gắn yêu cầu, trade-off, rủi ro, điều kiện xem xét lại.
- [ ] Trạng thái đúng: AI chỉ `PROPOSED`; `ACCEPTED` có ngày và người duyệt.
- [ ] `ARCHITECTURE_DECISIONS.md` / `DATABASE_SELECTION.md` chỉ tóm tắt và link đúng anchor.
- [ ] Quyết định bị thay thế được đánh dấu `SUPERSEDED`, không bị xoá.

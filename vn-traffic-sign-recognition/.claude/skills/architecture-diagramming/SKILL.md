---
name: architecture-diagramming
description: Thiết kế bộ sơ đồ kiến trúc dạng diagram-as-code bằng Mermaid — system context, high-level architecture, component, business flow, sequence, data flow, ERD, deployment, auth, state, error recovery, scalability — mỗi sơ đồ có khung mô tả 9 mục, phân biệt rõ Existing / Partial / Proposed, truy vết tới file code và yêu cầu, lưu file .mmd và kiểm tra cú pháp/render. Dùng khi viết docs/architecture/, docs/04_system_architecture.md, vẽ ERD, hoặc khi cần kiểm tra một sơ đồ Mermaid có đúng với hệ thống thật không. Thuộc step 02 · Architecture & Design.
---

# Architecture Diagramming

> **Step 02 · Architecture & Design** · Dùng trong: `prompts/01-system-diagrams.md` (Phase 1 → 5 và Phase 7), `prompts/02-database-architecture.md` (ERD) · Skill liên quan: `engineering-guardrails`, `architecture-decision-records`, `relational-data-modeling`

Nguyên tắc cốt lõi: **sơ đồ mô tả hệ thống thật, không phải hệ thống tưởng tượng**. Một khối trên sơ đồ phải chỉ ra được file code, endpoint, bảng dữ liệu hoặc mục tài liệu tương ứng — nếu chưa có thì phải ghi `Proposed`.

## Khi nào dùng

- Lập architecture inventory và 12 sơ đồ của `prompts/01-system-diagrams.md`.
- Vẽ hoặc sửa sơ đồ trong `docs/04_system_architecture.md`, `docs/architecture/*`, `docs/database/ERD.md`.
- Review một sơ đồ có sẵn: đúng cú pháp chưa, có khớp code/schema/tài liệu không.

## Đầu vào cần có

`docs/01` (FR/NFR), `docs/04`, `docs/09`, `docs/12`, `docs/13` của step 01; source code, schema, file deploy (`Dockerfile`, `docker-compose.yml`, config CI) nếu đã có.

## Quy trình

1. **Lập inventory trước, vẽ sau.** Mỗi thành phần một dòng, ID ổn định dạng `CMP-<LAYER>-<NN>` (ví dụ `CMP-BE-03`). ID này dùng làm node ID trong mọi sơ đồ để tên luôn nhất quán.
2. **Gắn trạng thái** cho từng thành phần: `Existing` (thấy trong code/config và chạy được) · `Partial` (có code nhưng chưa đủ) · `Proposed` (chỉ có trong tài liệu hoặc đề xuất). Chạy sau step 01 khi chưa có code → mặc định `Proposed`.
3. **Chọn loại sơ đồ** theo bảng bên dưới; chỉ vẽ sơ đồ "where applicable" — dự án không có auth thì ghi `NOT APPLICABLE` kèm lý do, không vẽ cho đủ.
4. **Vẽ từ tổng quát đến chi tiết**: Context (01) → High-level (02) → Component (03) → các luồng (04–06, 09–11) → ERD (07) → Deployment (08) → Scalability (12).
5. **Mỗi sơ đồ một file `.mmd`** trong `docs/architecture/diagrams/`, nhúng lại vào file `.md` tương ứng kèm khung mô tả 9 mục.
6. **Gắn nhãn kết nối**: `HTTPS/REST`, `SQL`, `gRPC`, `queue message`, `event`, `file`, `function call`; nét liền `-->` = đồng bộ, nét đứt `-.->` = bất đồng bộ. Chỉ ghi giao thức/cổng đã xác minh.
7. **Truy vết**: bảng `Component → API endpoint → Service → Repository → Table → FR/NFR` cho mỗi luồng quan trọng.
8. **Kiểm tra** theo checklist ở cuối, render nếu có công cụ.

## Chọn loại sơ đồ

| Sơ đồ | Loại Mermaid | File gợi ý |
|---|---|---|
| 01 System Context | `flowchart LR` (hoặc `C4Context` nếu renderer hỗ trợ) | `system_context.mmd` |
| 02 High-level, 03 Component | `flowchart TB` + `subgraph` theo layer | `system_architecture.mmd` |
| 04 Business process | `flowchart TD` với nút quyết định `{}` | `business_flow_<feature>.mmd` |
| 05 Sequence | `sequenceDiagram` + `alt/else`, `opt`, `loop` | `sequence_<operation>.mmd` |
| 06 Data flow | `flowchart LR` + `subgraph` trust boundary | `data_flow.mmd` |
| 07 ERD | `erDiagram` | `database_erd.mmd` |
| 08 Deployment | `flowchart TB` + `subgraph` theo máy/mạng | `deployment.mmd` |
| 09 Auth | `sequenceDiagram` | `auth_flow.mmd` |
| 10 State | `stateDiagram-v2` | `state_<entity>.mmd` |
| 11 Error recovery | `flowchart TD` | `error_recovery.mmd` |
| 12 Scalability | `flowchart` tách `subgraph Current` / `subgraph Future` | `scalability.mmd` |

## Mẫu

**Khung mô tả 9 mục (đặt trên mỗi sơ đồ)**

```markdown
### DIAG-05-01 — Tạo bản ghi đơn hàng
| Mục | Nội dung |
|---|---|
| Mục tiêu | Mô tả luồng tạo đơn từ form đến DB |
| Phạm vi | Frontend → API → OrderService → orders |
| Thành phần | CMP-FE-02, CMP-BE-01, CMP-BE-03, CMP-DB-01 |
| Giải thích luồng | 1) … 2) … |
| Giả định kỹ thuật | `[GIẢ ĐỊNH]` dùng JWT trong header |
| Tài liệu liên quan | docs/01 (FR-004), docs/13 (`POST /orders`) |
| Trạng thái | Existing / Partial / Proposed |
| Nguồn sơ đồ | `diagrams/sequence_create_order.mmd` |
```

**Phân biệt trạng thái bằng classDef (dùng thống nhất mọi sơ đồ flowchart)**

```mermaid
flowchart LR
    FE["CMP-FE-01<br/>Web UI"] -->|HTTPS/REST| BE["CMP-BE-01<br/>API"]
    BE -->|SQL| DB[("CMP-DB-01<br/>PostgreSQL")]
    BE -.->|queue message| WK["CMP-BE-05<br/>Worker"]
    classDef existing fill:#E6F6F7,stroke:#1E8FA8,color:#0E4A63
    classDef proposed fill:#FFF4E5,stroke:#F28C1B,stroke-dasharray:5 3,color:#0E4A63
    class FE,BE,DB existing
    class WK proposed
```

Chú thích bắt buộc dưới sơ đồ: "Khung nét đứt cam = `Proposed`".

**Sequence có nhánh lỗi**

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant API as CMP-BE-01 API
    participant DB as CMP-DB-01 PostgreSQL
    U->>API: POST /orders (JSON)
    API->>API: Validate schema
    alt Hợp lệ
        API->>DB: BEGIN; INSERT orders; COMMIT
        API-->>U: 201 Created
    else Lỗi validate
        API-->>U: 422 + mã lỗi theo docs/13
    end
```

## Kiểm tra cú pháp và render

- Dòng đầu mỗi khối là loại sơ đồ hợp lệ (`flowchart`, `sequenceDiagram`, `erDiagram`, `stateDiagram-v2`…).
- Nhãn chứa `( ) [ ] { } : ; #` hoặc dấu tiếng Việt phức tạp → đặt trong dấu nháy kép `"..."`.
- Không dùng từ khoá `end` trần làm ID node (viết `End` hoặc `endNode`).
- Mọi node được tham chiếu phải được định nghĩa; không có node mồ côi.
- Render thử nếu có công cụ (ví dụ Mermaid CLI: `npx -p @mermaid-js/mermaid-cli mmdc -i diagrams/x.mmd -o out.svg` — chạy ở thư mục tạm, kiểm tra lệnh với tài liệu chính thức trước); nếu không render được, ghi rõ "chưa render, đã kiểm cú pháp thủ công".

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Thêm Redis, Kafka, Kubernetes "cho chuyên nghiệp" | Chỉ vẽ thứ đã có hoặc đã được đề xuất kèm ADR |
| Sơ đồ component = chép cây thư mục | Khối là trách nhiệm (OrderService), kèm đường dẫn code |
| Một sơ đồ khổng lồ 40 node | Tách theo ranh giới, mỗi sơ đồ ≤ ~15 node |
| ERD có cột "tưởng tượng" | Lấy từ schema/migration thật, hoặc gắn `PROPOSED` toàn sơ đồ |
| Tên một thành phần khác nhau ở mỗi sơ đồ | Dùng ID `CMP-…` và tên từ inventory |
| Ghi cổng/IP thật, chuỗi kết nối | Chỉ ghi giao thức; không lộ thông tin mạng nội bộ |

## Đầu ra & tiêu chí đạt

- [ ] Architecture inventory có ID, layer, công nghệ, trạng thái cho mọi thành phần.
- [ ] Đủ các sơ đồ áp dụng được trong 12 loại; loại bỏ qua có lý do `NOT APPLICABLE`.
- [ ] Mỗi sơ đồ có khung 9 mục và file `.mmd` tương ứng trong `docs/architecture/diagrams/`.
- [ ] Existing / Partial / Proposed phân biệt bằng style thống nhất và chú thích.
- [ ] Bảng truy vết Component → Endpoint → Service → Table → FR/NFR.
- [ ] Mọi sơ đồ đã kiểm cú pháp (và render nếu có công cụ); ghi rõ cách đã kiểm.
- [ ] `docs/04_system_architecture.md` trỏ tới `docs/architecture/` và không mâu thuẫn.

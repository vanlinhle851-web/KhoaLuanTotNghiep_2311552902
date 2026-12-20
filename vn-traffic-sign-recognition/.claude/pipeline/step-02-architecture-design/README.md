# Step 02 · Thiết kế kiến trúc & Database (Architecture & Design)

> Biến tài liệu đã chốt thành bộ sơ đồ kiến trúc có thể truy vết và một thiết kế database dựa trên nghiệp vụ thật, có ADR cho mọi quyết định lớn.

| | |
|---|---|
| **Khi nào chạy** | Ngay sau step 01 (chưa có code → mọi thành phần là `Proposed`), hoặc với dự án đã có code cần vẽ lại kiến trúc / chuẩn hoá database |
| **Đầu vào bắt buộc** | `docs/00` → `docs/17` từ step 01 (tối thiểu `docs/01`, `docs/04`, `docs/09`, `docs/13`); source code, schema, migration, file deploy nếu đã có |
| **Đầu ra** | `docs/architecture/` (inventory, 12 sơ đồ, `diagrams/*.mmd`), `docs/database/` (selection, data model, ERD, table dictionary, indexing…), ADR mới trong `docs/16_architecture_decision_records.md` |
| **Step trước · sau** | ← [`step-01-discovery-documentation`](../step-01-discovery-documentation/) · [`step-03-project-bootstrap`](../step-03-project-bootstrap/) → |

## 🗺️ Luồng bên trong step

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    D([📚 docs/ step 01]) --> I[🧾 Architecture inventory<br/>Existing · Partial · Proposed]
    I --> S[📐 12 sơ đồ Mermaid<br/>architecture-diagramming]
    S --> A[⚖️ ADR<br/>architecture-decision-records]
    S --> DB[🗄️ Thiết kế database<br/>relational-data-modeling]
    DB --> E[🔗 ERD + table dictionary]
    A --> R{🔁 Kiểm tra chéo<br/>docs-consistency-review}
    E --> R
    R -- Lỗi --> S
    R -- Đạt --> O([✅ Sẵn sàng bootstrap])

    classDef start fill:#3BB8C3,stroke:#0E4A63,stroke-width:2px,color:#0E4A63
    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    class D start
    class O done
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-system-diagrams.md`](prompts/01-system-diagrams.md) | Architecture inventory, 12 sơ đồ (context → scalability), truy vết tới code/yêu cầu, ADR kiến trúc, kiểm tra sơ đồ | `engineering-guardrails`, `architecture-diagramming`, `architecture-decision-records`, `docs-consistency-review` |
| 2 | [`02-database-architecture.md`](prompts/02-database-architecture.md) | Data discovery, workload, schema PostgreSQL, ràng buộc, index, migration, backup, tài liệu `docs/database/` | `engineering-guardrails`, `relational-data-modeling`, `architecture-diagramming`, `architecture-decision-records` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`architecture-diagramming`](skills/architecture-diagramming/SKILL.md) | Chuẩn Mermaid, khung 9 mục cho mỗi sơ đồ, Existing/Partial/Proposed, file `.mmd`, kiểm tra cú pháp/render | Prompt 1 (Phase 1–5, 7); Prompt 2 (ERD) |
| [`architecture-decision-records`](skills/architecture-decision-records/SKILL.md) | Mẫu ADR khớp `docs/16`; `docs/16` là log chính, các file khác chỉ trỏ về ID | Prompt 1 (Phase 6); Prompt 2 (chọn DB, nâng cấp, deploy) |
| [`relational-data-modeling`](skills/relational-data-modeling/SKILL.md) | Quy ước đặt tên, khoá chính, timestamp UTC, audit fields, ràng buộc, index có lý do, migration theo stack | Prompt 2 (Phase 1–10, 14–15); dùng lại ở step 06 |
| [`docs-consistency-review`](../step-01-discovery-documentation/skills/docs-consistency-review/SKILL.md) *(mượn từ step 01)* | Đối chiếu `docs/architecture/`, `docs/database/` với `docs/04`, `09`, `12`, `13` | Cuối Prompt 1 và Prompt 2 |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 02`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 01,02
   ```
   `step-00-foundation` luôn được cài kèm; step `01` cần cho skill `docs-consistency-review`.
2. Mở dự án đích bằng Claude Code, dán [`01-system-diagrams.md`](prompts/01-system-diagrams.md). Không cần điền placeholder — prompt tự đọc `docs/` và code.
3. Duyệt architecture inventory và các ADR `PROPOSED`, rồi dán [`02-database-architecture.md`](prompts/02-database-architecture.md).
4. Trả lời các câu hỏi về khối lượng dữ liệu (nếu AI hỏi) hoặc chấp nhận `ESTIMATES` theo kịch bản.
5. Duyệt ADR chọn database và các quyết định kiến trúc → chuyển sang `ACCEPTED`.

> [!TIP]
> Dự án không có database (ví dụ pipeline AI thuần chạy batch trên file) → chạy Prompt 1, bỏ Prompt 2 và ghi lý do `NOT APPLICABLE` vào `docs/17`.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Architecture inventory có ID ổn định và trạng thái Existing / Partial / Proposed cho mọi thành phần.
- [ ] Đủ các sơ đồ áp dụng được, mỗi sơ đồ có khung 9 mục và file `.mmd`; sơ đồ bỏ qua có lý do.
- [ ] Mọi sơ đồ đã kiểm cú pháp; ERD khớp schema hoặc gắn `PROPOSED`.
- [ ] Mọi quyết định lớn (kiến trúc, database, auth, deploy) có ADR trong `docs/16`; người dùng đã duyệt các ADR then chốt.
- [ ] `docs/database/` có selection, data model, ERD, table dictionary, indexing strategy (khi dự án có database).
- [ ] Bảng lỗi không nhất quán giữa `docs/architecture/`, `docs/database/` và `docs/04`, `09`, `12`, `13` không còn lỗi `Critical`.

## ⚠️ Lưu ý

- Hai prompt của step này được viết bằng tiếng Anh; header và skills bằng tiếng Việt. AI vẫn báo cáo bằng tiếng Việt nếu bạn yêu cầu.
- Khi chạy ngay sau step 01, phần migration, Docker Compose, seed trong Prompt 2 chỉ là **kế hoạch** — step 03 mới hiện thực trong codebase.
- Không thêm Redis, queue, search engine, Kubernetes… nếu chưa có ADR với điều kiện kích hoạt đo được.

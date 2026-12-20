---
name: work-breakdown-structure
description: Phân rã yêu cầu đã duyệt của dự án phần mềm/AI thành cấu trúc công việc có thể thực thi — từ FR/NFR trong docs/01 và milestone M0 → M8 trong docs/10 đi xuống workstream → epic → issue, với độ hạt hợp lý, dependency rõ ràng (hard/soft, critical path), ma trận truy vết requirement → issue → cách kiểm chứng, và kiểm tra trùng lặp với issue đã có. Dùng khi lập kế hoạch issue, chia milestone, viết REQUIREMENTS_TRACEABILITY.md / MILESTONE_PLAN.md, hoặc khi cần biết issue nào làm trước. Thuộc step 04 · Issue Planning.
---

# Work Breakdown Structure

> **Step 04 · Issue Planning** · Dùng trong: `prompts/01-github-issue-engineering.md` (Section 4, 5, 10, 11 — Phase 1, 2, 7, 8) · Skill liên quan: `engineering-guardrails`, `github-issue-authoring`

Mục tiêu: **tập issue nhỏ nhất nhưng đủ** để giao toàn bộ dự án — mỗi requirement có đường đi tới một issue, mỗi issue có lý do tồn tại trong tài liệu.

## Khi nào dùng

- Sau step 01–03: tài liệu đã duyệt, codebase đã có khung, cần biến tài liệu thành việc cụ thể.
- Khi requirement thay đổi và cần biết issue nào bị ảnh hưởng.
- Khi cần trả lời: "Làm issue nào trước? Cái gì chạy song song được?"

## Đầu vào cần có

| Nguồn | Lấy gì |
|---|---|
| `docs/01_requirements.md` | Danh sách `FR-xxx` / `NFR-xxx`, MoSCoW, tiêu chí nghiệm thu |
| `docs/10_implementation_roadmap.md` | Milestone M0 → M8, Definition of Done, điều kiện chuyển milestone |
| `docs/04`, `docs/09` | Thành phần kiến trúc, module → ranh giới issue |
| `docs/07`, `docs/11` | Cách kiểm chứng (thực nghiệm, loại test) |
| `docs/16`, `docs/17` | Quyết định đã chốt, hạng mục chưa xong |
| GitHub hiện tại | Issue, label, milestone đã có (để không tạo trùng) |

## Quy trình

1. **Kiểm kê requirement.** Chép mọi `FR`/`NFR` vào bảng truy vết. Tài liệu chưa có ID → gán ID tạm `P-FR-001` và đánh dấu *provisional* (Section 4.3 của prompt cấm bịa ID chính thức).
2. **Chọn workstream** từ danh sách A–S (Section 5.1) — chỉ giữ workstream có requirement thật đứng sau. Mỗi workstream ↔ một label `area:*`.
3. **Lấy milestone từ `docs/10`** làm khung (M0 → M8). Ví dụ M0–M5 trong Section 10 của prompt chỉ là mẫu; khi `docs/10` đã có milestone thì **dùng `docs/10`**, không tạo bộ thứ hai. Milestone không phù hợp → gộp hoặc bỏ, ghi lý do.
4. **Tạo epic** = một năng lực/kết quả mà người dùng hoặc stakeholder nhìn thấy được (ví dụ "Pipeline dữ liệu tái lập được", "API suy luận v1"). Mỗi epic gắn 1 milestone chính.
5. **Phân rã epic thành issue** theo luật độ hạt bên dưới. Đặt Draft ID `D-001`, `D-002`… (chỉ thay bằng `#N` sau khi tạo thật trên GitHub).
6. **Xác định dependency** cho từng issue: *hard* (không thể bắt đầu nếu chưa xong) vs *soft* (liên quan, có thể song song). Vẽ đồ thị, kiểm tra **không có vòng**, đánh dấu **critical path** và các làn song song.
7. **Gắn cách kiểm chứng** cho mỗi issue (unit/integration/e2e test, thực nghiệm, review, demo) theo `docs/11` và `docs/07`.
8. **Chống trùng**: so tiêu đề và mục tiêu với issue đã có (`gh issue list --state all --limit 500 --json number,title,state,labels`). Trùng → tái sử dụng hoặc liên kết, không tạo mới.
9. **Khép vòng truy vết**: mọi requirement Must phải → ≥ 1 issue; Won't → danh sách hoãn; chưa rõ → issue `needs-decision` (chỉ khi thực sự chặn implementation, Section 2 rule 7).
10. **Định tuyến sang step thực thi**: ghi cột "Step thực thi" cho từng issue (bảng định tuyến bên dưới).

## Luật độ hạt issue

| Dấu hiệu | Hành động |
|---|---|
| Tiêu đề có chữ "và" nối hai kết quả khác nhau | Tách |
| Chạm ≥ 3 tầng (UI + API + DB + model) cùng lúc | Tách theo tầng hoặc theo lát dọc nhỏ hơn |
| Không viết được tiêu chí nghiệm thu Given/When/Then | Chưa đủ rõ → làm rõ hoặc thành `[SPIKE]` có time-box |
| Không thể review trong một PR gọn | Tách thành chuỗi issue phụ thuộc |
| Chỉ là một thao tác nhỏ không có kết quả kiểm chứng độc lập | Gộp vào issue cha (checklist con) |
| Thực nghiệm AI | Kết quả = "thực nghiệm đã chạy đúng thiết kế và được ghi lại", **không** phải "đạt điểm X" |

Không bịa story point hay số ngày. Nếu cần ước lượng, ghi rõ *provisional* và căn cứ.

## Bảng định tuyến issue → step

| Label / loại | Step thực thi |
|---|---|
| `area:data`, `area:model`, `type:research` | `step-05-ai-model-development` |
| `area:frontend`, `area:backend`, `area:api`, DB | `step-06-business-implementation` |
| `area:testing`, `type:security` | `step-07-testing-quality` (và test đi kèm trong từng issue) |
| `area:documentation` (README, showcase) | `step-08-readme-publishing` |
| `area:deployment`, `[MLOPS]`, `[DEVOPS]` | `step-09-deployment-operations` |

## Mẫu

**Cây WBS (đặt trong `docs/project-management/IMPLEMENTATION_ROADMAP.md` hoặc plan)**

```text
OUTCOME: Hệ thống phát hiện mũ bảo hộ qua camera, cảnh báo trên dashboard
├── [EPIC] M2 · Pipeline dữ liệu tái lập được            (area:data)
│   ├── D-004 [DATA] Kiểm kê và xác thực schema dữ liệu thô       ← FR-002, NFR-006
│   └── D-005 [DATA] Chia train/val/test theo camera, chống leakage ← NFR-006  (hard: D-004)
├── [EPIC] M3 · Baseline được đánh giá                     (area:model)
│   └── D-007 [MODEL] Huấn luyện và đánh giá baseline theo docs/05  ← FR-001  (hard: D-005)
└── [EPIC] M5 · API suy luận v1                            (area:api)
    └── D-010 [API] POST /detect trả kết quả theo docs/13           ← FR-001, NFR-001 (hard: D-007 · soft: D-008)
```

**Ma trận truy vết (`docs/project-management/REQUIREMENTS_TRACEABILITY.md`)**

| Requirement | Mô tả ngắn | Nguồn | Ưu tiên | Issue | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|---|
| FR-001 | Nhận ảnh, trả bounding box | docs/01 §3 | Must | D-007, D-010 | Test API + báo cáo đánh giá | Unverified |
| NFR-001 | p95 ≤ 300 ms | docs/01 §5 | Must | D-012 | Đo latency trên phần cứng đích | Unverified |
| FR-009 | Xuất PDF | docs/01 §3 | Won't (v1) | — (hoãn) | — | Deferred |

**Đồ thị dependency (Mermaid)**

```mermaid
flowchart LR
    D004[D-004 Schema] --> D005[D-005 Split]
    D005 --> D007[D-007 Baseline]
    D007 --> D010[D-010 API /detect]
    D008[D-008 DB detections] -.soft.-> D010
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Tạo milestone M0–M5 mới trong khi `docs/10` đã có M0–M8 | Dùng milestone của `docs/10`, ghi lý do nếu gộp/bỏ |
| Một issue "Làm backend" | Mỗi endpoint/năng lực một issue có nghiệm thu riêng |
| Đánh mọi thứ `priority:critical` | Critical chỉ cho việc chặn release / rủi ro nghiêm trọng |
| Đánh `blocked` vì "có liên quan" | Chỉ hard dependency mới chặn; soft ghi ở Related |
| Bỏ qua test, docs, handover | Có issue/tiêu chí cho test, tài liệu, bàn giao trong từng milestone |
| Requirement không có issue nào và không ai biết | Mọi requirement: có issue, hoãn có lý do, hoặc `needs-decision` |

## Đầu ra & tiêu chí đạt

- [ ] Ma trận truy vết: 100% requirement Must có issue; mọi requirement còn lại có trạng thái rõ.
- [ ] Workstream và milestone bám đúng tài liệu, không có bộ milestone song song.
- [ ] Mọi issue có Draft ID, một kết quả chính, nguồn requirement, cách kiểm chứng, step thực thi.
- [ ] Đồ thị dependency không có vòng; critical path và làn song song được chỉ ra.
- [ ] Đã đối chiếu với issue hiện có; số trùng lặp phát hiện được ghi lại.
- [ ] Issue đầu tiên nên làm được chỉ ra kèm lý do.

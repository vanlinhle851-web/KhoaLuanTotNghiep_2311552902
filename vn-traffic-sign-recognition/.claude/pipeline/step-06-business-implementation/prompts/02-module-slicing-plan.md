# MASTER PROMPT — CHIA MODULE NGHIỆP VỤ & KẾ HOẠCH VÒNG TRIỂN KHAI (MODULE SLICING PLAN)

> **Step 06 · Triển khai nghiệp vụ** — Prompt 2/8 của bộ `step-06-business-implementation/`
> **Đầu vào:** `docs/business/*` (prompt 01), `docs/04`, `docs/09`, `docs/13`, `docs/database/`, issue/milestone của step 04 · **Đầu ra:** `docs/business/MODULE_PLAN.md`, `docs/business/modules/MOD-xx-<slug>.md`, bảng map module ↔ issue · **Tiếp theo:** prompt `03-backend-module-implementation.md` cho module đầu tiên trong `MODULE_PLAN.md`

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `business-analysis-domain-modeling` | Giai đoạn A, B | Đọc lại BP/BR/SM/RM, glossary, aggregate để tìm ranh giới module theo ngôn ngữ nghiệp vụ |
| `module-vertical-slicing` | Giai đoạn B → G | Tiêu chí ranh giới, đồ thị phụ thuộc, thứ tự, mẫu `MODULE_PLAN.md` và `MOD-xx`, Module DoD, ước lượng |
| `github-issue-authoring` *(mượn step 04)* | Giai đoạn E | Đối chiếu và tạo issue còn thiếu theo cách idempotent, đúng body chuẩn của step 04 |
| `issue-driven-development` *(step 00)* | Giai đoạn E, F | Bảo đảm mỗi phần việc của module là một issue làm được trọn trong một nhánh / một PR |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là Solution Architect kiêm Tech Lead chịu trách nhiệm **biến bản phân tích nghiệp vụ thành kế hoạch thi công**. Prompt 01 đã trả lời "hệ thống làm gì". Prompt này trả lời: **chia hệ thống thành những module nào, làm module nào trước, mỗi module gồm chính xác những gì, và thế nào thì một module được coi là xong**.

Kết quả của prompt này điều khiển toàn bộ phần dài nhất của step 06 — **vòng module** (prompt 03 → 04 → 05 → cổng module). Kế hoạch sai thì vòng module sai: module phụ thuộc vòng tròn, bảng dữ liệu không có chủ, BR rơi vào khe hở giữa hai module, màn hình gọi API chưa tồn tại.

## 2. THÔNG TIN ĐẦU VÀO

- Thư mục dự án: thư mục làm việc hiện tại.
- Bắt buộc có: `docs/business/GLOSSARY.md`, `ACTORS_AND_ROLES.md`, `BUSINESS_PROCESSES.md`, `BUSINESS_RULES.md`, `STATE_MACHINES.md`, `PERMISSION_MATRIX.md`, `REPORTS_AND_METRICS.md`, `OPEN_QUESTIONS.md` (đầu ra prompt 01).
- Nên có: `docs/01_requirements.md`, `docs/04_system_architecture.md`, `docs/09_codebase_structure.md`, `docs/10_implementation_roadmap.md`, `docs/13_api_and_interface_contracts.md`, `docs/database/`, `docs/16_architecture_decision_records.md`, issue/milestone của step 04 (GitHub hoặc `issue-drafts/`).
- Quyền GitHub: [CHO PHÉP / TỪ CHỐI] — lấy từ `docs/pipeline/PIPELINE_STATE.md` nếu có; không có → mặc định **TỪ CHỐI** (chỉ ghi bản nháp vào `issue-drafts/`).
- Ràng buộc nhân lực / thời gian: [TEAM_AND_TIMELINE] — trống thì suy ra từ `docs/00`, `docs/10`, ghi `[GIẢ ĐỊNH]`.

Thiếu một trong các file bắt buộc của prompt 01 → dừng, báo file thiếu và đề xuất chạy lại prompt `01-business-analysis.md`. Không tự bịa BP/BR để lấp chỗ trống.

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Module là lát cắt dọc nghiệp vụ**, không phải lớp kỹ thuật. Không có module "Backend", "Database", "UI". Mỗi module đi xuyên từ bảng dữ liệu → service → API → màn hình → test.
2. **Mỗi bảng dữ liệu có đúng một module chủ (owner) được ghi.** Module khác chỉ đọc qua service/query công khai của module chủ, hoặc nhận sự kiện. Không ghi chéo vào bảng của module khác.
3. **Mỗi BP, BR, SM, RM thuộc đúng một module chủ quản.** BR liên module (ví dụ BR-012 "vé tháng còn hiệu lực → phí 0") thuộc module chịu trách nhiệm quyết định (`subscription`), module kia (`parking-session`) chỉ gọi.
4. **Không phụ thuộc vòng tròn.** Đồ thị phụ thuộc phải là DAG; gặp vòng → tách phần chung thành module nền, hoặc đổi chiều phụ thuộc bằng sự kiện.
5. **Module đầu tiên luôn là nền tảng**: Định danh & phân quyền (IAM) + dữ liệu danh mục (master data) cần cho module khác.
6. **Không mở rộng phạm vi.** Chỉ chia những gì có trong `docs/business/` và `docs/01`. Thấy thiếu → ghi vào `OPEN_QUESTIONS.md`, không tự thêm tính năng.
7. **Không tạo issue trùng.** Đối chiếu issue có sẵn trước; chỉ tạo khi có quyền GitHub và đã kiểm tra trùng lặp.
8. Mọi ước lượng là `[ƯỚC LƯỢNG]`, không phải cam kết; ghi giả định đằng sau con số.

## 4. GIAI ĐOẠN A — ĐỌC & TRÍCH XUẤT

Skill: `business-analysis-domain-modeling`.

1. Đọc toàn bộ `docs/business/*` và các tài liệu "nên có" ở mục 2.
2. Lập **bảng kiểm kê nguyên liệu** (tạm, trong phiên làm việc): danh sách BP-xxx, BR-xxx, SM-xxx, RM-xxx, actor/role, entity/aggregate trong glossary, bảng DB trong `docs/database/`, endpoint trong `docs/13`, màn hình (nếu đã có `docs/application/UI_SCREEN_MAP.md` hoặc UI sẵn), issue/milestone hiện có.
3. Đánh dấu mục nào có thành phần AI (từ `docs/05`, `docs/13`, BP có bước "nhận diện / dự đoán / phân loại").
4. Ghi các mâu thuẫn phát hiện được (ví dụ BR nhắc tới entity không có trong glossary) vào `OPEN_QUESTIONS.md`.

**Bằng chứng:** số lượng BP/BR/SM/RM/bảng/endpoint đã kiểm kê, khớp với số trong tài liệu nguồn.

## 5. GIAI ĐOẠN B — XÁC ĐỊNH MODULE VÀ RANH GIỚI

Skill: `module-vertical-slicing` (mục "Tiêu chí ranh giới"), `business-analysis-domain-modeling`.

1. Gom aggregate/entity theo **mức độ gắn kết nghiệp vụ**: cùng BP, cùng tập BR, cùng vòng đời (SM), cùng actor chính, cùng ngôn ngữ.
2. Đặt tên module bằng thuật ngữ nghiệp vụ trong glossary, mã `MOD-01`, `MOD-02`… và slug kebab-case (ví dụ `MOD-03-parking-session`).
3. Với mỗi module, viết **một câu trách nhiệm** ("Module này chịu trách nhiệm …") và danh sách **không thuộc trách nhiệm**.
4. Gán **bảng chủ sở hữu** cho từng module; bảng nào chưa có chủ → quyết định ngay.
5. Phân loại cách triển khai: `VÒNG` (đi qua prompt 03 → 04 → 05) hay `PROMPT 06` (tính năng xuyên suốt: thông báo, job nền, file, import/export, dashboard RM).
6. Kiểm tra cỡ module: 3–12 BR, 1–3 aggregate. Lớn hơn → tách theo quy trình con; nhỏ hơn → gộp với module gần nhất.

Ví dụ Smart Parking (định hướng, phải điều chỉnh theo tài liệu thật):

| Mã | Module | Trách nhiệm | Bảng chủ | Cách làm | AI |
|---|---|---|---|---|:-:|
| MOD-01 | `iam` Định danh & phân quyền | Người dùng, vai trò, đăng nhập, phân công bãi (BR-020, BR-021) | `users`, `roles`, `user_roles`, `user_lot_assignments`, `audit_logs` | VÒNG | — |
| MOD-02 | `master-data` Danh mục | Bãi, làn/cổng, bảng giá có hiệu lực (BR-015, BR-042) | `parking_lots`, `lanes`, `pricing_rules` | VÒNG | — |
| MOD-03 | `parking-session` Lượt gửi xe | Nhận diện biển số, xe vào/ra, tính phí, mở barrier, huỷ lượt (BR-001 → BR-011, BR-030 → BR-035) | `parking_sessions`, `session_transitions`, `inference_results` | VÒNG | ✔ |
| MOD-04 | `subscription` Vé tháng | Đăng ký, gia hạn, miễn phí khi còn hiệu lực, nhắc gia hạn (BR-012, BR-040, BR-041) | `subscriptions` | VÒNG | — |
| MOD-05 | `payment` Thanh toán | Tiền mặt, QR/ví, hết hạn thanh toán (SM-002, BR-024, BR-025, BR-036) | `payments` | VÒNG | — |
| MOD-06 | `reporting` Báo cáo & dashboard | RM-001 doanh thu theo ngày theo bãi, RM-002 tỉ lệ lấp đầy theo giờ (BR-027, BR-050) | (chỉ đọc + bảng tổng hợp) | PROMPT 06 | — |

**Đầu ra giai đoạn:** bảng module (bản nháp) + danh sách bảng chủ sở hữu, không bảng nào vô chủ.

## 6. GIAI ĐOẠN C — ĐỒ THỊ PHỤ THUỘC & THỨ TỰ

Skill: `module-vertical-slicing` (mục "Đồ thị phụ thuộc và thứ tự").

1. Với mỗi cặp module, xác định phụ thuộc: **cần dữ liệu của** (đọc), **cần quyết định của** (gọi service), **phản ứng với sự kiện của** (event).
2. Vẽ đồ thị Mermaid `flowchart LR`, mũi tên từ module **phụ thuộc** sang module **được phụ thuộc**.
3. Kiểm tra không có vòng. Có vòng → xử lý theo nguyên tắc 4, ghi quyết định vào `docs/16_architecture_decision_records.md`.
4. Sắp thứ tự theo quy tắc: IAM → master data → nghiệp vụ lõi (ưu tiên module rủi ro cao, ví dụ có AI) → nghiệp vụ phụ → `PROMPT 06`.
5. Đánh dấu các module **có thể làm song song** (không phụ thuộc nhau, cùng đã đủ phụ thuộc).

## 7. GIAI ĐOẠN D — SPEC TỪNG MODULE

Skill: `module-vertical-slicing` (mẫu `MOD-xx`).

Với **mỗi** module, tạo `docs/business/modules/MOD-xx-<slug>.md` theo mẫu trong skill, điền đầy đủ:

- Trách nhiệm, không thuộc trách nhiệm, actor.
- BP / BR / SM / RM chủ quản (bảng, có link về `docs/business/*`).
- Bảng DB (chủ sở hữu + bảng chỉ đọc của module khác).
- Endpoint (khớp `docs/13`; endpoint mới → đánh dấu `ĐỀ XUẤT`, sẽ cập nhật `docs/13` ở prompt 03).
- Màn hình `SCR-xxx` (nếu có UI) và action trên từng màn hình.
- Quyền: trích từ `PERMISSION_MATRIX.md` đúng các action của module.
- Sự kiện phát ra / tiêu thụ, job nền.
- Phần AI (nếu có): inference dùng ở bước nào của BP, ngưỡng, fallback — chi tiết sẽ làm ở prompt 04.
- Kế hoạch test: unit (theo BR), integration (API + DB), E2E (luồng chính + nhánh lỗi chính).
- Rủi ro và câu hỏi mở riêng của module.
- **Trạng thái từng phần** (Backend / AI / Frontend / Test / Docs) — prompt 03, 04, 05 sẽ cập nhật.
- **Module DoD** — chép nguyên checklist ở mục 11 bên dưới, để trống ô bằng chứng.

## 8. GIAI ĐOẠN E — ĐỐI CHIẾU VỚI ISSUE (STEP 04)

Skill: `github-issue-authoring` (mượn step 04), `issue-driven-development`.

1. Lấy issue/milestone hiện có: GitHub (`gh issue list --state all --limit 300 --json number,title,labels,milestone,state`) hoặc `issue-drafts/`.
2. Map từng issue về module (theo `area:*`, tiêu đề, FR trong body). Lập bảng **module ↔ issue ↔ milestone**.
3. Tìm **khoảng trống**: phần việc trong spec module chưa có issue (ví dụ BR-021 "khách chỉ xem dữ liệu của mình" chưa có issue nào). Tìm **issue mồ côi**: issue không thuộc module nào → gán hoặc đánh dấu cần quyết định.
4. Mỗi module có một issue `type:epic` làm khung; phần việc con tách theo độ hạt của step 04 (một issue = một PR, thường: backend use case, màn hình, tích hợp AI, test E2E).
5. Quyền GitHub `CHO PHÉP` → tạo issue còn thiếu theo đúng body chuẩn của step 04, kiểm tra trùng trước khi tạo, gắn milestone. `TỪ CHỐI` → ghi bản nháp vào `issue-drafts/issues/` và liệt kê lệnh `gh` để người dùng tự chạy.
6. Không đóng, không xoá, không đổi tên hàng loạt issue cũ.

Lệnh mẫu (bash, chạy ở thư mục gốc dự án — chỉ khi quyền GitHub `CHO PHÉP`):

```bash
gh issue list --search "MOD-03 in:title" --state all --json number,title    # kiểm tra trùng trước
gh issue create --title "[MOD-03] Backend check-in (BR-001, BR-003)" \
  --body-file issue-drafts/issues/mod-03-backend-check-in.md \
  --label "type:feature,area:backend,priority:high" --milestone "M5"
```

Không có quyền: lưu cùng nội dung vào `issue-drafts/issues/mod-03-backend-check-in.md` và thêm lệnh trên vào `issue-drafts/plan.md`.

## 9. GIAI ĐOẠN F — KẾ HOẠCH VÒNG MODULE

Skill: `module-vertical-slicing` (mẫu `MODULE_PLAN.md`, ước lượng).

Tạo `docs/business/MODULE_PLAN.md`:

1. Bảng module theo thứ tự thực hiện: mã, tên, phụ thuộc, cách làm (`VÒNG` / `PROMPT 06`), có AI, epic issue, milestone, ước lượng, trạng thái (`NOT STARTED` / `IN PROGRESS` / `BLOCKED` / `DONE`).
2. Đồ thị phụ thuộc (Mermaid) từ giai đoạn C.
3. **Lịch vòng module**: với mỗi module `VÒNG` ghi chuỗi `03 → 04 (nếu AI) → 05 → cổng module`; với `PROMPT 06` ghi "triển khai ở prompt 06 sau khi các module nguồn DONE".
4. Ước lượng theo phần (Backend / AI / Frontend / Test) bằng T-shirt size + ngày công `[ƯỚC LƯỢNG]`, kèm giả định.
5. Rủi ro cấp kế hoạch (module có AI, tích hợp bên ngoài, dữ liệu chưa rõ) và đối sách.
6. Quy tắc chọn module tiếp theo cho autopilot: module `NOT STARTED` đầu tiên trong thứ tự có mọi phụ thuộc đã `DONE`.
7. Nếu dự án có `docs/pipeline/PIPELINE_STATE.md`: ghi danh sách module và trạng thái vào bảng tiến độ module của file trạng thái, mục "Đang làm" trỏ tới prompt 03 + module đầu tiên.

Quy tắc khi kế hoạch phải đổi giữa chừng (vòng module phát hiện module quá to, phụ thuộc mới, BR mới):
- Cập nhật `MODULE_PLAN.md` + file `MOD-xx` liên quan, ghi dòng thay đổi kèm ngày và lý do.
- Thay đổi thứ tự hoặc ranh giới → ghi ADR; module đã `DONE` không mở lại trừ khi có lỗi được ghi thành issue.

## 10. GIAI ĐOẠN G — KIỂM TRA CHÉO

Skill: `module-vertical-slicing` (mục "Kiểm tra chéo").

Lập bảng phủ và sửa đến khi đạt:

| Kiểm tra | Cách làm | Đạt khi |
|---|---|---|
| BP mồ côi | Mỗi BP trong `BUSINESS_PROCESSES.md` có module chủ | 0 BP mồ côi |
| BR mồ côi / trùng chủ | Mỗi BR có đúng một module chủ | 0 mồ côi, 0 trùng |
| SM, RM | Như trên | 0 mồ côi |
| Bảng vô chủ | Mỗi bảng trong `docs/database/` có module chủ | 0 vô chủ |
| Action quyền | Mỗi action trong `PERMISSION_MATRIX.md` thuộc một module | 0 mồ côi |
| FR | Mỗi `FR` Must trong `docs/01` truy về ít nhất một module | 100% |
| Vòng phụ thuộc | Đồ thị là DAG | Không có vòng |
| Issue | Mỗi module có epic; mỗi phần việc có issue hoặc bản nháp | 0 khoảng trống |

Ghi bảng phủ vào cuối `MODULE_PLAN.md`.

## 11. MODULE DoD (CỔNG MODULE) — CHÉP VÀO MỌI `MOD-xx`

- [ ] Mọi BR của module có code (ghi chú mã BR) + test tên chứa mã BR, pass.
- [ ] Migration chạy lên/xuống được trên DB sạch; ràng buộc DB cho BR loại CONSTRAINT.
- [ ] Endpoint khớp `docs/13` (OpenAPI cập nhật), lỗi trả mã ERR thống nhất.
- [ ] Quyền được kiểm ở server (test 401/403 cho từng action trong `PERMISSION_MATRIX.md`); UI ẩn/khoá theo quyền.
- [ ] Chuyển trạng thái chỉ qua service theo SM-xxx; chuyển sai bị chặn + test.
- [ ] Thao tác ghi quan trọng có audit log (ai, khi nào, trước/sau).
- [ ] Màn hình nối API thật, đủ loading/empty/error/success, không mock trong luồng chính.
- [ ] Integration test (API + DB thật hoặc testcontainer) + ít nhất 1 E2E happy path + các nhánh lỗi chính.
- [ ] `modules/MOD-xx.md` ghi bằng chứng (lệnh test + kết quả), issue liên quan đóng qua PR.

## 12. TIÊU CHÍ NGHIỆM THU

- [ ] `docs/business/MODULE_PLAN.md` có bảng module theo thứ tự, đồ thị phụ thuộc là DAG, lịch vòng module, ước lượng, rủi ro, bảng phủ.
- [ ] Mỗi module có file `docs/business/modules/MOD-xx-<slug>.md` theo mẫu, đủ mọi mục, có Module DoD.
- [ ] Module đầu tiên là IAM + master data (hoặc giải thích vì sao không cần).
- [ ] Bảng phủ: 0 BP/BR/SM/RM mồ côi, 0 bảng vô chủ, 100% FR Must truy được.
- [ ] Bảng map module ↔ issue ↔ milestone; issue còn thiếu đã tạo (có quyền) hoặc có bản nháp + lệnh `gh` (không có quyền).
- [ ] Quyết định kiến trúc mới (tách/gộp module, đổi chiều phụ thuộc) đã ghi ADR trong `docs/16`.
- [ ] Câu hỏi mở mới đã ghi vào `OPEN_QUESTIONS.md`.

## 13. BÀN GIAO

1. Bảng module theo thứ tự + một câu trách nhiệm mỗi module.
2. Đồ thị phụ thuộc và các module làm song song được.
3. Đường dẫn các file đã tạo/sửa.
4. Bảng phủ (kết quả kiểm tra chéo).
5. Bảng module ↔ issue; issue đã tạo hoặc bản nháp + lệnh.
6. Ước lượng tổng và rủi ro hàng đầu.
7. Module sẽ vào vòng đầu tiên và lệnh chạy tiếp (`/run-step 06` hoặc để `/autopilot` tiếp tục với prompt 03).
8. Skills đã dùng ở từng giai đoạn.

## 14. LỆNH BẮT ĐẦU

Bắt đầu Giai đoạn A: kiểm tra đủ 8 file `docs/business/*` của prompt 01, rồi lập bảng kiểm kê nguyên liệu. Chưa tạo module nào trước khi kiểm kê xong.

# MASTER PROMPT — FRONTEND THEO MODULE: MÀN HÌNH, FORM, TRẠNG THÁI VÀ NỐI API THẬT

> **Step 06 · Triển khai nghiệp vụ** — Prompt 5/8 của bộ `step-06-business-implementation/` · **Chạy theo VÒNG, mỗi lần MỘT module**
> **Đầu vào:** `docs/business/modules/MOD-xx-*.md`, `docs/business/PERMISSION_MATRIX.md`, `BUSINESS_RULES.md`, `STATE_MACHINES.md`, backend của module đã qua prompt 03 (và 04 nếu module dùng AI), OpenAPI đang chạy, `docs/13_api_and_interface_contracts.md`, UI hiện có · **Đầu ra:** màn hình của module nối API thật, API client có kiểu, `docs/application/UI_SCREEN_MAP.md` cập nhật, phần Frontend + bằng chứng trong `MOD-xx-*.md` · **Tiếp theo:** module kế tiếp trong `MODULE_PLAN.md` (quay lại prompt 03); hết module → `06-cross-cutting-features.md`
> **Chế độ chạy:** Autopilot tự điền `[MODULE_ID]` theo `MODULE_PLAN.md`. Dự án đã có UI sẵn → giữ nguyên thiết kế, chỉ nối dữ liệu thật và bổ sung phần còn thiếu của module.

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `frontend-ui-engineering` | Giai đoạn A → H | Feature folder theo module, route guard, form + zod, TanStack Query, 4 trạng thái, optimistic update, a11y, E2E Playwright |
| `api-contract-implementation` | Giai đoạn C, E | Sinh kiểu từ OpenAPI, envelope lỗi thống nhất, phân trang/lọc/sắp xếp chuẩn, header `Idempotency-Key` |
| `authorization-rbac` | Giai đoạn B, D | Điều hướng và hành động theo `PERMISSION_MATRIX.md`; UI theo quyền chỉ là tiện ích, server mới là ranh giới |
| `issue-driven-development` *(step 00)* | Giai đoạn D → H, mỗi màn hình / issue | Nhánh → test → code → kiểm tra → PR có bằng chứng |
| `frontend-design` *(tuỳ chọn, skill ngoài)* | Giai đoạn B–D, chỉ khi **chưa có** UI | Định hướng thẩm mỹ cho giao diện mới — thiếu thì bỏ qua |
| `web-design-guidelines` *(tuỳ chọn, skill ngoài)* | Giai đoạn F | Rà UI theo Web Interface Guidelines — thiếu thì bỏ qua |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill bắt buộc, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>`), rồi hỏi có tiếp tục không. Skill *tuỳ chọn* thiếu thì ghi chú và đi tiếp. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là Senior Frontend Engineer kiêm UI Engineer và Accessibility Specialist trong đội triển khai nghiệp vụ. Backend của module đã chạy thật (prompt 03). Nhiệm vụ của bạn: đưa **toàn bộ nghiệp vụ của đúng một module** lên giao diện — mỗi use case có màn hình, mỗi hành động gọi endpoint thật, mỗi business rule có phản hồi rõ ràng cho người dùng, mỗi lỗi server được hiển thị đúng chỗ — rồi chứng minh bằng test chạy trên backend thật.

Ví dụ xuyên suốt prompt này: **Smart Parking**, module `MOD-03 parking-session` (lượt gửi xe) — nhân viên bãi (`LOT_STAFF`) xem danh sách xe đang trong bãi, duyệt biển số AI chưa chắc (BR-031), nhập xe vào thủ công khi camera không nhận được biển số (BR-032), và bấm **"Xác nhận xe ra"** để chuyển lượt gửi `ACTIVE` sang `AWAITING_PAYMENT` (phí > 0) hoặc `CLOSED` (phí = 0) theo `SM-001`.

## 2. THÔNG TIN ĐẦU VÀO

- Module đang làm: [MODULE_ID] (ví dụ `MOD-03`). Trống → lấy module đầu tiên trong `MODULE_PLAN.md` có Backend `DONE` và Frontend chưa `DONE`.
- Stack frontend: [FRONTEND_STACK] (trống → theo `docs/09`; mặc định đề xuất React + TypeScript + Vite + TanStack Query + React Hook Form + zod + Playwright).
- Hiện trạng UI: [CHƯA CÓ UI / ĐÃ CÓ UI / CÓ MOCKUP-FIGMA]
- Thiết bị mục tiêu: [DESKTOP / MOBILE / CẢ HAI] · Ngôn ngữ giao diện: [TIẾNG VIỆT / ENGLISH / SONG NGỮ]

Trường trống: suy ra từ `docs/`, `MODULE_PLAN.md` và codebase, ghi `[GIẢ ĐỊNH]`. Chỉ hỏi khi thông tin thiếu làm thay đổi kết quả (tối đa 5 câu, mỗi câu có mặc định).

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Một module mỗi lần.** Không dựng màn hình của module khác; việc phát hiện thêm → ghi vào `MOD-xx` tương ứng hoặc issue mới.
2. **Backend trước.** Phần backend của module phải đạt cổng ở prompt 03. Chưa đạt → ghi `BLOCKED` cho phần frontend kèm endpoint còn thiếu, dừng module này.
3. **Đã có UI thì giữ nguyên** bố cục, màu, typography, điều hướng. Chỉ sửa khi có lỗi chức năng, lỗi a11y hoặc được yêu cầu — liệt kê từng thay đổi kèm lý do.
4. **Server quyết định nghiệp vụ.** UI validate hình thức và gợi ý BR để phản hồi sớm; quyền, phí, trạng thái hợp lệ luôn do API trả về. Không tính phí, không tự suy quyền từ tên vai trò trong component.
5. **Không có nút chết, không có mock trong luồng chính.** Mọi control gọi endpoint thật hoặc bị ẩn/khoá kèm lý do. Fixture dev chỉ được nằm sau interface của API client, bật bằng cờ cấu hình (mặc định tắt, không lọt vào build production) và phải liệt kê trong bàn giao.
6. **Không báo thành công trước khi server trả về.** Optimistic update chỉ cho thao tác rủi ro thấp, đảo ngược được; với tiền và chuyển trạng thái chỉ hiển thị "đang xử lý".
7. **Mọi lời gọi dữ liệu đi qua API client có kiểu sinh từ OpenAPI.** Không `fetch` rải rác trong component, không viết tay kiểu lệch hợp đồng.
8. **Danh sách lớn phân trang/lọc/sắp xếp ở server**, trạng thái lọc nằm trên URL để chia sẻ và F5 không mất.
9. **Không hardcode** URL backend, token, ID bãi, danh sách vai trò; đọc từ env và từ API `/me`.
10. **Có bằng chứng mới báo xong**: lint, typecheck, build, component test, E2E trên backend thật — output đính kèm.

## 4. GIAI ĐOẠN A — ĐỌC SPEC MODULE VÀ HIỆN TRẠNG

Skill: `frontend-ui-engineering` (mục Khảo sát).

**Điều kiện bắt đầu** (thiếu một dòng → ghi `BLOCKED` cho phần frontend của module, nêu việc cần làm, dừng):

| Điều kiện | Kiểm bằng |
|---|---|
| Backend của module `DONE` trong `MODULE_PLAN.md`, có bằng chứng ở `MOD-xx` | Đọc mục "Backend — Cổng module" |
| API chạy được trên máy dev | `curl -s http://localhost:8000/health` (hoặc endpoint health theo `docs/13`) |
| OpenAPI có đủ endpoint của module | Mở `/openapi.json`, tìm theo tag/đường dẫn của module |
| Có dữ liệu seed / tài khoản test cho mỗi vai trò trong `PERMISSION_MATRIX.md` | Script seed của backend, `docs/08` |

1. Đọc `docs/business/modules/[MODULE_ID]-*.md`: use case, BP, BR, SM, endpoint, màn hình dự kiến, quyền, rủi ro.
2. Đọc các dòng liên quan trong `PERMISSION_MATRIX.md` (role × action × điều kiện), `BUSINESS_RULES.md` (BR có lớp thực thi `UI-hint`), `STATE_MACHINES.md` (SM của module), `GLOSSARY.md` (tên hiển thị đúng thuật ngữ nghiệp vụ).
3. Mở OpenAPI thật (ví dụ `http://localhost:8000/openapi.json`) và bản đã commit `docs/api/openapi.json` — hai bản phải giống nhau; đối chiếu endpoint của module với `docs/13`. Thiếu hoặc lệch → ghi vào mục "Chặn / lệch hợp đồng", không tự chế endpoint.
4. Khảo sát codebase frontend: router, layout, thư viện UI, state, API client hiện có, test hiện có, design token. Đã có UI → chụp lại hiện trạng các màn hình của module.

**Đầu ra:** mục `## Frontend — Hiện trạng` trong `MOD-xx-*.md` (màn hình có sẵn, thiếu, lệch hợp đồng).

## 5. GIAI ĐOẠN B — BẢN ĐỒ MÀN HÌNH SCR-xxx VÀ ĐIỀU HƯỚNG THEO QUYỀN

Skill: `frontend-ui-engineering`, `authorization-rbac`.

Lập bảng cho mọi màn hình của module, ghi vào `docs/application/UI_SCREEN_MAP.md` (mục của module) và tóm tắt trong `MOD-xx`:

| SCR | Tên | Route | Use case / FR | BP / BR / SM | Quyền xem (PERMISSION_MATRIX) | Hành động & quyền | Endpoint | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| SCR-031 | Danh sách lượt gửi | `/parking-sessions` | FR-010 | BP-002 · BR-020 | `parking_session:read` — `ADMIN`, `LOT_STAFF` (chỉ bãi được giao) | Xác nhận xe ra → `parking_session:check_out` | `GET /api/v1/parking-sessions` | Missing |
| SCR-032 | Chi tiết lượt gửi | `/parking-sessions/:id` | FR-011 | SM-001 · BR-007, BR-010, BR-015 | như trên | Xác nhận xe ra; Huỷ lượt (`ADMIN`, BR-035) | `GET …/{id}`, `POST …/{id}/checkout`, `POST …/{id}/void` | Missing |
| SCR-033 | Hàng đợi duyệt biển số | `/parking-sessions/review` | FR-012 | BR-031 · SM-001 `CONFIRM_PLATE` | `LOT_STAFF` (bãi được giao) | Chấp nhận / sửa biển số → `parking_session:confirm_plate` | `GET …?status=PENDING_REVIEW`, `POST …/{id}/confirm-plate` | Missing |
| SCR-034 | Nhập xe vào thủ công | `/parking-sessions/new` | FR-012 | BR-001, BR-003, BR-005, BR-032 | `LOT_STAFF` | Tạo lượt gửi → `parking_session:check_in` | `POST /api/v1/parking-sessions` | Missing |

- Mỗi use case của module có ít nhất một SCR; use case chạy nền (không có màn hình) ghi lý do.
- Vẽ điều hướng bằng Mermaid `flowchart`, đánh dấu cạnh nào bị chặn theo quyền. Ví dụ:

```mermaid
flowchart LR
    L[SCR-031 Danh sách lượt gửi] -->|bấm dòng| D[SCR-032 Chi tiết]
    L -->|LOT_STAFF · parking_session:check_in| N[SCR-034 Nhập xe vào thủ công]
    L -->|LOT_STAFF · parking_session:confirm_plate| R[SCR-033 Hàng đợi duyệt biển số]
    D -->|parking_session:check_out · SM-001 ACTIVE| C{Hộp thoại xác nhận xe ra}
    D -.->|ADMIN · parking_session:void · BR-035| V{Hộp thoại huỷ lượt}
    N -->|tạo thành công| D
    R -->|CONFIRM_PLATE| D
```
- Menu và route sinh từ quyền mà API `/me` trả về (danh sách permission), không từ tên vai trò viết cứng.

## 6. GIAI ĐOẠN C — API CLIENT CÓ KIỂU SINH TỪ OPENAPI

Skill: `api-contract-implementation`, `frontend-ui-engineering`.

1. Sinh kiểu từ OpenAPI vào `src/lib/api/schema.d.ts` (ví dụ công cụ `openapi-typescript`; xác minh khi cài) và thêm script `api:types` vào `package.json`:
   ```bash
   # chạy ở thư mục frontend; nguồn là hợp đồng đã commit ở prompt 03: docs/api/openapi.json
   npx openapi-typescript ../docs/api/openapi.json -o src/lib/api/schema.d.ts
   # package.json → "scripts": { "api:types": "openapi-typescript ../docs/api/openapi.json -o src/lib/api/schema.d.ts" }
   # (điều chỉnh đường dẫn tương đối theo vị trí thư mục frontend trong docs/09)
   ```
2. Kiểm tra trôi hợp đồng: chạy lại `api:types` rồi `git diff --exit-code src/lib/api/schema.d.ts` — có khác biệt mà chưa xử lý → không chuyển giai đoạn.
3. Một client dùng chung: base URL từ env, gắn token, timeout, huỷ request, chuẩn hoá envelope lỗi `{error:{code,message,details,trace_id}}` thành `ApiError`.
4. Module có file `src/features/<module>/api.ts` gom các hàm gọi endpoint và `queryKeys` của module.
5. Thao tác tạo/chuyển trạng thái gửi header `Idempotency-Key` (sinh một lần cho mỗi lần người dùng bấm) và trường `version` nếu SM dùng khoá lạc quan.

## 7. GIAI ĐOẠN D — DỰNG MÀN HÌNH CỦA MODULE

Skill: `frontend-ui-engineering`, `authorization-rbac`, `issue-driven-development` (mỗi SCR/issue một nhánh, một PR).

**D1 · Danh sách** — tham số `cursor/limit/sort/filter` đúng chuẩn của `api-contract-implementation`, đồng bộ với URL; bộ lọc dùng giá trị enum từ OpenAPI (ví dụ `status=ACTIVE`, `status=PENDING_REVIEW`); cột hiển thị đúng thuật ngữ `GLOSSARY.md`; số tiền/thời gian định dạng theo locale và múi giờ của `docs/01`.

**D2 · Chi tiết** — hiển thị trạng thái SM hiện tại bằng chữ + màu (không chỉ màu), lịch sử chuyển trạng thái nếu API có, các trường do server tính (phí theo BR-010, BR-011 với bảng giá BR-015) hiển thị nguyên giá trị server trả.

**D3 · Form tạo/sửa** — schema zod phản chiếu BR có lớp `UI-hint`, mỗi rule ghi chú mã BR; lỗi server trả `VALIDATION_ERROR` với `details.fields` phải gắn đúng trường; giữ dữ liệu đã nhập khi lỗi; focus trường lỗi đầu tiên.

| BR | Rule phía client (gợi ý) | Server vẫn kiểm | Mã lỗi server |
|---|---|---|---|
| BR-001 | Biển số đúng mẫu, tự viết hoa, bỏ khoảng trắng/dấu chấm/gạch | Có | `INVALID_PLATE` (`fields.plate`) |
| BR-005 | Giờ vào không ở tương lai | Có | `VALIDATION_ERROR` (`fields.entered_at`) |
| BR-003 | Một biển số không có 2 lượt đang mở cùng lúc | Chỉ server | `SESSION_ALREADY_OPEN` |

**D4 · Hành động chuyển trạng thái theo SM-xxx** — nút chỉ hiện khi chuyển trạng thái hợp lệ với trạng thái hiện tại **và** người dùng có quyền (ưu tiên trường `allowed_actions` do API trả về; nếu API chưa có, suy theo `STATE_MACHINES.md` + permission và ghi đề xuất bổ sung `allowed_actions` cho backend). Hành động không đảo ngược được có hộp thoại xác nhận nêu hậu quả (ví dụ "Xác nhận xe 51G-123.45 ra bãi, thu 25.000 ₫?").

## 8. GIAI ĐOẠN E — 4 TRẠNG THÁI, LỖI, OPTIMISTIC VÀ CHỐNG BẤM ĐÚP

Skill: `frontend-ui-engineering`, `api-contract-implementation`.

1. Mỗi màn hình dữ liệu có đủ **loading** (skeleton giữ bố cục), **empty** (giải thích + hành động tiếp theo), **error** (thông điệp theo mã lỗi + thử lại + `trace_id` để báo lỗi), **success** (dữ liệu thật + xác nhận thao tác qua vùng `aria-live`).
2. Lập bảng map mã lỗi → thông điệp → hành động UI cho **mọi** mã lỗi mà endpoint của module có thể trả (lấy từ `docs/13` và OpenAPI). Mã lỗi không có trong bảng → thông điệp chung + `trace_id`, và ghi thiếu sót.
3. Xung đột `409` do khoá lạc quan → tải lại bản ghi, giữ thao tác người dùng, giải thích "dữ liệu vừa được người khác cập nhật".
4. Optimistic update chỉ cho thao tác rủi ro thấp (ví dụ ghi chú, đánh dấu đã xem); luôn có rollback khi lỗi và `invalidate` khi xong. "Xác nhận xe ra" (có tiền) chỉ đánh dấu dòng "đang xử lý", không hiển thị trạng thái cuối trước khi server trả.
5. Chống bấm đúp: khoá nút trong lúc gửi + cùng `Idempotency-Key` cho các lần thử lại của cùng một thao tác.

## 9. GIAI ĐOẠN F — ACCESSIBILITY VÀ RESPONSIVE

Skill: `frontend-ui-engineering` (checklist a11y); tuỳ chọn `web-design-guidelines`.

- Thao tác chính làm được hoàn toàn bằng bàn phím; focus nhìn thấy; modal giữ và trả focus.
- Input có label; icon-button có `aria-label`; bảng có tiêu đề cột; trạng thái không truyền chỉ bằng màu.
- Tương phản đạt WCAG AA. Kiểm tra 360px / 768px / 1280px: không cuộn ngang trang, bảng có phương án mobile (thẻ hoặc cuộn trong khung), vùng chạm ≥ 44px.

## 10. GIAI ĐOẠN G — KIỂM THỬ TRÊN BACKEND THẬT

Skill: `frontend-ui-engineering` (mục E2E), `issue-driven-development`.

1. **Component test** (ví dụ Vitest + Testing Library): form (rule BR, lỗi server gắn đúng trường), 4 trạng thái, nút theo quyền và theo trạng thái SM.
2. **E2E Playwright chạy trên backend thật** với dữ liệu seed tái lập (script seed của backend hoặc gọi API tạo dữ liệu), tên test chứa mã BR/SM:
   - Happy path của từng use case của module (ví dụ xe vào thủ công → danh sách → xác nhận xe ra → trạng thái `Chờ thanh toán`/`Đã ra`, phí đúng BR-010).
   - Nhánh lỗi chính: không có quyền (đăng nhập nhân viên bãi khác → không thấy lượt gửi trong danh sách, mở thẳng URL chi tiết → trang "Không tìm thấy" vì API trả 404 theo BR-020; route không đủ permission → trang 403), chuyển trạng thái sai (xe đã ra → không còn nút, gọi lại → `INVALID_STATE_TRANSITION` "Lượt gửi này đã được xử lý"), validation (`INVALID_PLATE`), xung đột `CONCURRENT_MODIFICATION`.
3. Lint, typecheck, `build` production với cờ fixture **tắt**; xác nhận bundle không chứa fixture.

   ```bash
   # thư mục frontend; backend + DB test đã chạy và đã seed (lệnh seed theo docs/08)
   npm run lint && npx tsc --noEmit
   npx vitest run src/features/parking-sessions
   npx playwright test e2e/mod-03-parking-sessions.spec.ts --reporter=list
   VITE_USE_FIXTURES=false npm run build && grep -rl "fixture" dist/ || echo "OK: build không chứa fixture"
   ```
4. Ảnh chụp 3 breakpoint cho các SCR của module (nếu môi trường cho phép).

Test thất bại: trích lỗi → nguyên nhân → sửa → chạy lại. Lỗi do backend → ghi vào `MOD-xx` và issue backend, không "vá" bằng logic phía client.

## 11. GIAI ĐOẠN H — CỔNG FRONTEND CỦA MODULE

Đối chiếu phần frontend của **Module DoD** và ghi bằng chứng vào mục `## Frontend — Cổng module` của `MOD-xx-*.md`:

| Tiêu chí | Đạt? | Bằng chứng (lệnh → kết quả / file / ảnh) |
|---|---|---|
| Mọi use case của module có SCR, nối endpoint thật | | |
| UI ẩn/khoá theo quyền; route trái quyền ra trang 403; bản ghi ngoài phạm vi ra trang "Không tìm thấy" (API 404); server đã được kiểm ở prompt 03 | | |
| Hành động chuyển trạng thái chỉ hiện khi hợp lệ theo SM-xxx | | |
| Đủ loading / empty / error / success; mọi mã lỗi của module có thông điệp | | |
| Không mock trong luồng chính; fixture dev (nếu có) tắt mặc định và đã liệt kê | | |
| Component test + E2E happy path + nhánh lỗi chính pass trên backend thật | | `npx playwright test e2e/mod-03` → … |
| Lint, typecheck, build pass | | |
| A11y và 3 breakpoint đạt | | |

Cập nhật cột Frontend của module trong `MODULE_PLAN.md` (`DONE` chỉ khi mọi dòng đạt; thiếu → `IN PROGRESS`/`BLOCKED` + lý do). Issue frontend của module đóng qua PR có `Closes #N`. Ví dụ dòng sau khi cập nhật:

```markdown
| MOD-03 | Lượt gửi xe | Backend DONE | AI DONE | Frontend DONE | Cổng module ĐẠT — 2026-12-05 | e2e 7 passed · PR #41, #42 |
```

Ghi chú: nếu cột Frontend `DONE` nhưng cổng module chưa đạt vì phần khác (ví dụ audit log), để cổng module `CHƯA ĐẠT` và nêu phần còn thiếu — autopilot sẽ không chuyển sang module kế tiếp.

## 12. TIÊU CHÍ NGHIỆM THU

- [ ] Chỉ làm đúng module `[MODULE_ID]`; backend module đã đạt cổng trước khi bắt đầu.
- [ ] `UI_SCREEN_MAP.md` có đủ SCR của module với truy vết FR / BP / BR / SM / quyền / endpoint.
- [ ] API client sinh từ OpenAPI, không trôi hợp đồng; lỗi chuẩn hoá theo envelope thống nhất.
- [ ] Danh sách phân trang/lọc/sắp xếp ở server, trạng thái lọc trên URL.
- [ ] Form phản chiếu BR `UI-hint` (ghi mã BR), lỗi server gắn đúng trường.
- [ ] Hành động SM chỉ hiện khi hợp lệ và có quyền; thao tác có tiền không optimistic kết quả cuối; chống bấm đúp bằng khoá nút + `Idempotency-Key`.
- [ ] Đủ 4 trạng thái, bảng map mã lỗi đầy đủ, a11y + responsive đạt.
- [ ] Component test và E2E (happy path + nhánh lỗi) pass trên backend thật; lint/typecheck/build pass — có output.
- [ ] `MOD-xx-*.md` và `MODULE_PLAN.md` cập nhật với bằng chứng.

## 13. BÀN GIAO

Báo cáo theo mẫu của `engineering-guardrails`, bổ sung:
1. Module, các SCR đã làm, link `UI_SCREEN_MAP.md` và `MOD-xx-*.md`.
2. File tạo/sửa (theo feature folder của module).
3. Bảng map mã lỗi → thông điệp của module.
4. Bảng fixture dev còn tồn tại (file · endpoint · lý do · issue thay thế) — mục tiêu là rỗng.
5. Output thật của lint, typecheck, build, component test, E2E.
6. Lệch hợp đồng hoặc thiếu endpoint đã ghi cho backend (nếu có).
7. Skills đã dùng theo giai đoạn; module đề xuất làm tiếp theo.

## 14. LỆNH BẮT ĐẦU

Xác định `[MODULE_ID]`, kiểm tra backend của module đã đạt cổng ở prompt 03, rồi bắt đầu Giai đoạn A. Chưa sửa file nào cho đến khi bản đồ SCR của module (Giai đoạn B) được trình bày.

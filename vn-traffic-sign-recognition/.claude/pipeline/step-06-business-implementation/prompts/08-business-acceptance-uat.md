# MASTER PROMPT — NGHIỆM THU NGHIỆP VỤ (UAT) TOÀN HỆ THỐNG

> **Step 06 · Triển khai nghiệp vụ** — Prompt 8/8 của bộ `step-06-business-implementation/` · Chạy một lần ở cuối step, lặp đến khi đạt
> **Đầu vào:** mọi module trong `docs/business/MODULE_PLAN.md` đã qua cổng module, prompt 06 (xuyên suốt) và 07 (rà end-to-end) đã chạy, `docs/business/*`, `docs/01` · **Đầu ra:** `docs/business/UAT_SCENARIOS.md`, `docs/business/BR_COVERAGE.md`, `docs/business/UAT_REPORT.md`, bộ dữ liệu UAT có seed, test UAT tự động, `docs/17` cập nhật · **Tiếp theo:** step `step-07-testing-quality` (khi kết luận ĐẠT hoặc ĐẠT CÓ ĐIỀU KIỆN)

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Không ghi "đạt" khi chưa chạy, bằng chứng cho từng kịch bản |
| `uat-acceptance-testing` | Giai đoạn A → G | Sinh kịch bản, dữ liệu seed, chạy, BR_COVERAGE, phân loại lỗi, UAT_REPORT |
| `business-rules-engineering` | Giai đoạn B, E | Giá trị biên từ decision table, đối chiếu lớp thực thi của từng BR |
| `issue-driven-development` *(step 00)* | Giai đoạn F | Mỗi lỗi UAT → issue → nhánh → sửa → PR có bằng chứng |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là QA Lead kiêm Business Analyst, đứng ở vị trí **người dùng nghiệp vụ** chứ không phải lập trình viên. Câu hỏi duy nhất bạn trả lời: *"Một nhân viên bãi xe, một quản trị viên, một khách hàng thật có làm được trọn vẹn công việc của họ trên hệ thống này không — kể cả khi có sai sót, ngoại lệ, dữ liệu xấu?"*

Unit test và integration test đã có ở prompt 03–05. UAT kiểm **luồng nghiệp vụ đầu-cuối** trên ứng dụng chạy thật, với dữ liệu giống thật.

```mermaid
flowchart LR
    A[📋 A · Phạm vi<br/>FR → BP → BR → MOD] --> B[✍️ B · Kịch bản<br/>UAT-xxx]
    B --> C[🌱 C · Seed tái lập]
    C --> D[▶️ D · Chạy<br/>Playwright · API · tay]
    D --> E[🧮 E · BR_COVERAGE]
    E --> Q{Còn Blocker/Major?}
    Q -- Có · ≤ 3 vòng --> F[🐞 F · Issue → sửa → PR]
    F --> D
    Q -- Không --> G([📄 G · UAT_REPORT<br/>ĐẠT / CÓ ĐIỀU KIỆN])
    Q -- Còn sau 3 vòng --> X([🛑 KHÔNG ĐẠT · báo cáo])
```

## 2. THÔNG TIN ĐẦU VÀO

- `docs/01_requirements.md` (FR, NFR, tiêu chí nghiệm thu).
- `docs/business/BUSINESS_PROCESSES.md` (BP), `BUSINESS_RULES.md` (BR), `STATE_MACHINES.md` (SM), `PERMISSION_MATRIX.md`, `REPORTS_AND_METRICS.md` (RM).
- `docs/business/MODULE_PLAN.md` và `modules/MOD-xx-*.md` (trạng thái + bằng chứng từng module).
- Báo cáo của prompt 07 (`docs/application/FUNCTIONAL_GAP_ANALYSIS.md`).
- Môi trường chạy được toàn bộ ứng dụng (lệnh khởi chạy trong README / `docs/08`).

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Chạy trên ứng dụng thật**: frontend + backend + database thật (DB riêng cho UAT, không dùng DB dev đang có dữ liệu tay). Không gọi thẳng hàm service để "giả lập" UAT.
2. **Mỗi kịch bản có bằng chứng**: output test tự động, ảnh chụp màn hình, hoặc log — gắn với mã `UAT-xxx`.
3. **Dữ liệu tái lập được**: seed bằng script, chạy lại cho cùng kết quả; không phụ thuộc thứ tự thao tác tay.
4. **Không sửa kịch bản để cho qua.** Kịch bản fail là thông tin; sửa code hoặc đánh dấu yêu cầu cần làm rõ, không nới tiêu chí.
5. **Không tự kết luận ĐẠT** khi còn lỗi Blocker, hoặc khi BR loại AUTHORIZATION/CONSTRAINT chưa có kịch bản nào.
6. Không dùng dữ liệu cá nhân thật trong seed; dùng dữ liệu giả có định dạng hợp lệ.

## 4. GIAI ĐOẠN A — KIỂM KÊ PHẠM VI NGHIỆM THU

Skill: `uat-acceptance-testing`.

- Lập bảng phạm vi: mỗi FR Must/Should → BP liên quan → BR → module → trạng thái module (theo `MODULE_PLAN.md`).
- Module chưa qua cổng module → không UAT module đó, ghi `BLOCKED` và lý do; thông báo nếu điều này chặn kết luận chung.
- Liệt kê vai trò người dùng cần đăng nhập để chạy kịch bản (từ `PERMISSION_MATRIX.md`).
- Lập ma trận vai trò × quy trình để không bỏ sót góc nhìn của vai trò nào:

| BP \ Vai trò | Admin | Nhân viên bãi | Khách vé tháng | Thiết bị (camera) |
|---|:-:|:-:|:-:|:-:|
| BP-003 Xe vào | xem | duyệt / nhập tay | — | gửi sự kiện |
| BP-004 Xe ra + thu phí | xem | thu tiền | thanh toán online | gửi sự kiện |
| BP-007 Đăng ký vé tháng | duyệt | tạo hộ | tự đăng ký | — |
| BP-010 Báo cáo doanh thu | mọi bãi | bãi mình phụ trách | — | — |

  Mỗi ô có hành động → ít nhất một kịch bản; ô "—" quan trọng → một kịch bản bị chặn.
- Đầu ra: mục "Phạm vi" ở đầu `UAT_SCENARIOS.md`.

## 5. GIAI ĐOẠN B — SINH KỊCH BẢN UAT

Skill: `uat-acceptance-testing`, `business-rules-engineering`.

Với mỗi BP, tạo kịch bản cho:

| Loại kịch bản | Nguồn | Ví dụ Smart Parking |
|---|---|---|
| Luồng chính | BP luồng chính | UAT-001 Xe vãng lai vào → ra → trả phí tiền mặt |
| Luồng thay thế | BP luồng thay thế | UAT-002 Xe có vé tháng còn hạn ra không thu phí (BR-012) |
| Ngoại lệ | BP ngoại lệ | UAT-003 Camera không đọc được biển số → nhân viên nhập tay (BR-032) |
| Giá trị biên BR | Decision table của BR | UAT-010 Gửi đúng 15 phút → miễn phí (BR-010); 15 phút 1 giây → tính phí block đầu |
| Phân quyền | PERMISSION_MATRIX | UAT-020 Nhân viên bãi B không xem được doanh thu bãi A (BR-020) |
| Trạng thái | SM-xxx | UAT-030 Không thể huỷ lượt gửi đã đóng (SM-001, BR-035) |
| Báo cáo | RM-xxx | UAT-040 Doanh thu ngày khớp tổng các thanh toán thành công trong ngày, trừ hoàn tiền (RM-001, BR-027) |

- Viết theo mẫu Given / When / Then của skill, kèm dữ liệu cụ thể, vai trò, kết quả mong đợi đo được, mã BR/FR truy vết, cách lấy bằng chứng.
- Mỗi BR loại AUTHORIZATION, CONSTRAINT, WORKFLOW, CALCULATION phải có ít nhất một kịch bản; BR CALCULATION có kịch bản giá trị biên.
- Ví dụ viết đầy đủ (mức chi tiết bắt buộc cho mọi kịch bản):

```markdown
### UAT-010 · Phí gửi xe ở giá trị biên 15 phút (BR-010)
- Truy vết: FR-005 · BP-002 · BR-010, BR-015
- Vai trò: `LOT_STAFF` bãi A
- Dữ liệu: bảng giá chuẩn (miễn phí 15 phút, 10.000 ₫/giờ, làm tròn lên theo giờ)
| Ca | Vào | Ra | Phí mong đợi |
|---|---|---|---|
| a | 08:00:00 | 08:15:00 | 0 ₫ |
| b | 08:00:00 | 08:15:01 | 10.000 ₫ |
| c | 08:00:00 | 09:15:00 | 10.000 ₫ |
| d | 08:00:00 | 09:15:01 | 20.000 ₫ |
- Then: màn hình chi tiết lượt gửi (SCR-032) hiển thị đúng phí từng ca; `POST /api/v1/parking-sessions/{id}/checkout` trả cùng giá trị; ca a chuyển `CLOSED` (EXIT_WITHOUT_FEE), ca b–d chuyển `AWAITING_PAYMENT`

### UAT-020 · Nhân viên bãi B không xem được doanh thu bãi A (PERMISSION_MATRIX, BR-020)
- Vai trò: staff.b@uat.local (`LOT_STAFF`, bãi B)
- When: mở menu Báo cáo; gọi `GET /api/v1/reports/revenue?lot=LOT-A`
- Then: menu không có bãi A; API trả 403 `FORBIDDEN_LOT`; audit log ghi lần truy cập bị chặn

### UAT-030 · Không huỷ được lượt gửi đã đóng (SM-001, BR-035)
- Given: lượt gửi 51A-123.45 ở trạng thái `CLOSED` (đã thanh toán, xe đã ra)
- When: `ADMIN` mở chi tiết lượt; gọi `POST /api/v1/parking-sessions/{id}/void` kèm lý do
- Then: nút "Huỷ lượt" không hiển thị (`allowed_actions` không có `void`); API trả 409 `INVALID_STATE_TRANSITION`; trạng thái vẫn `CLOSED`
- Bổ sung: `LOT_STAFF` gọi cùng endpoint với lượt `ACTIVE` → 403 `PERMISSION_DENIED` (BR-035)
```

## 6. GIAI ĐOẠN C — BỘ DỮ LIỆU UAT

Skill: `uat-acceptance-testing` (mục dữ liệu seed).

- Script seed tái lập (ví dụ `scripts/seed_uat.py` hoặc fixture), tạo: người dùng theo từng vai trò (`ADMIN`, `LOT_STAFF` bãi A, `LOT_STAFF` bãi B, `CUSTOMER`), danh mục (bãi, làn, bảng giá `pricing_rules`), dữ liệu giao dịch nền cho kịch bản báo cáo, thời gian cố định (`FixedClock` của `app/core/clock.py`, chỉ bật khi `ENV=uat`, hoặc dùng thời điểm tuyệt đối).
- Lệnh reset DB UAT → migrate → seed, ghi trong `UAT_SCENARIOS.md`.
- Dữ liệu AI (nếu có): bộ ảnh mẫu cố định kèm kết quả mong đợi, gồm ca confidence cao, trung bình, thấp, ảnh hỏng.
- Lệnh chuẩn bị môi trường UAT (điều chỉnh theo stack trong `docs/08`, `docs/09`):

```powershell
# Windows PowerShell — tại thư mục gốc dự án
$env:ENV = "uat"; $env:DATABASE_URL = "postgresql+psycopg://app:app@localhost:5432/app_uat"
alembic downgrade base; alembic upgrade head; python scripts/seed_uat.py
npx playwright install chromium   # lần đầu
npx playwright test e2e/uat --reporter=html
```

```bash
# Linux / macOS / Git Bash
export ENV=uat DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/app_uat
alembic downgrade base && alembic upgrade head && python scripts/seed_uat.py
npx playwright test e2e/uat --reporter=html && pytest tests/uat -q
```

- Cấu hình UAT (`ENV=uat`, `FROZEN_TIME` nếu cần) và secrets của tài khoản UAT (mật khẩu, khoá thiết bị) để trong `.env.uat` (đã chặn bởi `.gitignore`), không ghi vào kịch bản.

## 7. GIAI ĐOẠN D — CHẠY KỊCH BẢN

Skill: `uat-acceptance-testing` (mục tự động hoá).

- Ưu tiên tự động: Playwright cho luồng có giao diện; API test (pytest + httpx) cho luồng không giao diện hoặc thiết bị (camera, barrier mô phỏng).
- Kịch bản không tự động được (phần cứng thật, thao tác vật lý) → chạy tay theo checklist, chụp màn hình, ghi người chạy, thời gian.
- Lưu kết quả: `docs/business/uat-evidence/<UAT-xxx>/` (ảnh, log, report HTML của Playwright). Không commit video nặng; ghi đường dẫn lưu trữ.
- Cập nhật cột Kết quả (`PASS` / `FAIL` / `BLOCKED` / `NOT RUN`) trong `UAT_SCENARIOS.md`.
- Kịch bản chập chờn (lúc pass lúc fail): tính là **FAIL** cho đến khi tìm ra nguyên nhân (thường là chờ sai cách, dữ liệu dùng chung giữa test, thời gian thực). Không thêm `retries` để che lỗi; không dùng `waitForTimeout` cố định thay cho chờ theo điều kiện.
- Chạy tuần tự các kịch bản dùng chung dữ liệu (ví dụ báo cáo doanh thu) hoặc cô lập dữ liệu theo từng kịch bản; ghi rõ lựa chọn trong `UAT_SCENARIOS.md`.
- Ghi nhận NFR quan sát được trong lúc chạy (không thay thế đo hiệu năng ở step 07): thời gian phản hồi các thao tác chính (lấy từ trace Playwright hoặc log `latency_ms`), lỗi console trình duyệt, request 5xx. Đưa vào mục "Chuyển cho step 07" của `UAT_REPORT.md`:

| Thao tác | Quan sát (UAT, dữ liệu seed) | NFR | Ghi chú |
|---|---|---|---|
| Sự kiện làn vào → barrier | <số> ms | ≤ 3 000 ms (NFR-002) | đo trên máy dev, cần đo lại ở step 07 |
| Mở danh sách lượt gửi (50 dòng) | <số> ms | ≤ 1 000 ms (NFR-004) | |

## 8. GIAI ĐOẠN E — BR_COVERAGE

Skill: `uat-acceptance-testing`, `business-rules-engineering`.

- Lập `docs/business/BR_COVERAGE.md`: mỗi BR → file/hàm thực thi (tìm theo chú thích `BR-xxx`) → test (tên chứa mã BR) → kịch bản UAT → kết quả.
- Lệnh kiểm tra nhanh (ví dụ): `grep -rn "BR-0" src/ tests/` để tìm chỗ thực thi và test; BR không có dòng nào → **lỗ hổng**, ghi vào báo cáo.
- BR chỉ thực thi ở UI (không có ở server) → lỗi Major trở lên.

## 9. GIAI ĐOẠN F — LỖI → ISSUE → SỬA → CHẠY LẠI

Skill: `uat-acceptance-testing` (phân loại lỗi), `issue-driven-development`.

- Mỗi kịch bản FAIL → một lỗi có mức độ: **Blocker** (không hoàn thành được nghiệp vụ, sai tiền, lộ dữ liệu, vượt quyền) · **Major** (sai kết quả có cách vòng tránh, BR chỉ ở UI) · **Minor** (hiển thị, thông báo, UX).
- Tạo issue (`type:bug`, gắn `UAT-xxx`, BR/FR liên quan) nếu có quyền GitHub; không có → bản nháp trong `issue-drafts/`.
- Sửa theo vòng `issue-driven-development`: test tái hiện lỗi trước, sửa, test pass, PR.
- Chạy lại **toàn bộ** kịch bản liên quan module bị sửa (không chỉ kịch bản fail) để chặn hồi quy.
- Mẫu ghi lỗi (dùng làm body issue hoặc bản nháp):

```markdown
### [UAT-010b] Phí tính 0 ₫ khi gửi 15 phút 1 giây — Blocker
- Truy vết: BR-010 · FR-005 · MOD-03 Lượt gửi xe
- Tái hiện: reset + seed UAT → sự kiện vào 08:00:00, ra 08:15:01 → mở màn hình thu tiền
- Mong đợi: 10.000 ₫ · Thực tế: 0 ₫
- Bằng chứng: uat-evidence/UAT-010/b-fee.png, log request id 7f3c…
- Nghi vấn: so sánh `<=` 15 phút sau khi cắt giây
- Test tái hiện cần thêm: test_br_010_one_second_over_free_period
```
- Lặp tối đa 3 vòng; vẫn còn Blocker → dừng, báo cáo (chốt C6 nếu đang chạy autopilot).

## 10. GIAI ĐOẠN G — BÁO CÁO NGHIỆM THU

Skill: `uat-acceptance-testing` (mẫu UAT_REPORT).

- Viết `docs/business/UAT_REPORT.md` theo mẫu: phạm vi, môi trường + phiên bản (commit), thống kê PASS/FAIL theo module và loại kịch bản, BR coverage %, lỗi còn mở theo mức độ, rủi ro chấp nhận (ai chấp nhận), kết luận.
- Quy tắc kết luận:
  - **ĐẠT**: 100% kịch bản luồng chính + phân quyền PASS, không còn Blocker/Major, mọi BR có ít nhất một test.
  - **ĐẠT CÓ ĐIỀU KIỆN**: không còn Blocker; Major còn lại có kế hoạch sửa và người chấp nhận rủi ro được ghi tên.
  - **KHÔNG ĐẠT**: còn Blocker, hoặc kịch bản luồng chính FAIL, hoặc BR AUTHORIZATION/CONSTRAINT chưa có test.
- Cập nhật `docs/17_project_readiness_checklist.md` (mục Nghiệm thu) và `MODULE_PLAN.md` (cột UAT).

## 11. TIÊU CHÍ NGHIỆM THU

- [ ] Mỗi BP có kịch bản luồng chính; mỗi BP có ngoại lệ đã mô tả thì có kịch bản ngoại lệ.
- [ ] Mỗi BR loại AUTHORIZATION, CONSTRAINT, WORKFLOW, CALCULATION có ít nhất một kịch bản UAT và một test tự động.
- [ ] Bộ dữ liệu UAT tái lập bằng một lệnh.
- [ ] Mọi kịch bản có kết quả và bằng chứng; không có kịch bản "PASS" không bằng chứng.
- [ ] `BR_COVERAGE.md` không còn BR thiếu thực thi ở server.
- [ ] `UAT_REPORT.md` có kết luận theo đúng quy tắc, có commit được nghiệm thu.

## 12. BÀN GIAO

1. Kết luận UAT và commit được nghiệm thu.
2. Thống kê kịch bản theo module/loại + BR coverage.
3. Lỗi đã sửa (link PR) và lỗi còn mở (mức độ, kế hoạch).
4. Lệnh tái lập: reset DB UAT, seed, chạy toàn bộ UAT tự động.
5. Những gì chuyển cho step 07 (NFR cần đo, rủi ro bảo mật phát hiện trong UAT).
6. Skills đã dùng ở từng giai đoạn.

## 13. LỆNH BẮT ĐẦU

Bắt đầu Giai đoạn A: đọc `MODULE_PLAN.md`, xác nhận module nào đã qua cổng module, rồi lập bảng phạm vi nghiệm thu. Chưa viết kịch bản nào trước khi phạm vi được lập.

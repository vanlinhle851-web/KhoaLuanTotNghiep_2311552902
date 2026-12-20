---
name: uat-acceptance-testing
description: Nghiệm thu nghiệp vụ (UAT) trên ứng dụng chạy thật — sinh kịch bản UAT từ quy trình nghiệp vụ (luồng chính, thay thế, ngoại lệ) và business rule (giá trị biên, phân quyền, trạng thái, báo cáo), dựng bộ dữ liệu seed tái lập, chạy tự động bằng Playwright hoặc API test kèm bằng chứng, lập ma trận BR_COVERAGE, phân loại lỗi Blocker/Major/Minor, vòng lỗi → issue → sửa → chạy lại, và viết UAT_REPORT với kết luận ĐẠT / ĐẠT CÓ ĐIỀU KIỆN / KHÔNG ĐẠT. Dùng khi nghiệm thu cuối step 06, khi cần chứng minh một quy trình nghiệp vụ chạy đúng đầu-cuối, hoặc khi kiểm tra BR nào chưa có test. Thuộc step 06 · Triển khai nghiệp vụ.
---

# UAT Acceptance Testing

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/08-business-acceptance-uat.md` (Giai đoạn A → G) · Skill liên quan: `engineering-guardrails`, `business-rules-engineering`, `issue-driven-development` (step 00), `test-suite-hardening` (step 07)

Unit test chứng minh **hàm** đúng. UAT chứng minh **người dùng làm xong việc** — đăng nhập đúng vai trò, đi hết quy trình, gặp ngoại lệ vẫn xử lý được, và con số cuối cùng khớp tiền thật.

## Khi nào dùng

- Cuối step 06, sau khi mọi module qua cổng module và prompt 06, 07 đã chạy.
- Sau khi sửa lỗi nghiệp vụ lớn (chạy lại phần UAT liên quan).
- Khi cần trả lời "BR nào chưa được kiểm chứng?".

## Đầu vào cần có

`docs/business/BUSINESS_PROCESSES.md`, `BUSINESS_RULES.md`, `STATE_MACHINES.md`, `PERMISSION_MATRIX.md`, `REPORTS_AND_METRICS.md`, `MODULE_PLAN.md`; `docs/01` (FR, tiêu chí nghiệm thu); lệnh khởi chạy ứng dụng; quyền tạo DB riêng cho UAT.

## Quy trình

1. **Phạm vi**: FR Must/Should → BP → BR → module; module chưa qua cổng → `BLOCKED`.
2. **Sinh kịch bản** theo bảng "Nguồn kịch bản" — mỗi kịch bản một mã `UAT-xxx`, truy vết về BP/BR/FR.
3. **Dữ liệu seed** tái lập: reset DB UAT → migrate → seed bằng một lệnh.
4. **Tự động hoá** kịch bản có thể tự động (Playwright cho UI, pytest + httpx cho API/thiết bị). Còn lại: checklist chạy tay + ảnh chụp.
5. **Chạy và lưu bằng chứng** vào `docs/business/uat-evidence/UAT-xxx/`.
6. **BR_COVERAGE**: BR → nơi thực thi ở server → test → UAT → kết quả.
7. **Lỗi**: phân loại → issue → sửa (vòng `issue-driven-development`) → chạy lại kịch bản của cả module bị sửa.
8. **UAT_REPORT** theo quy tắc kết luận.

## Nguồn kịch bản

| Loại | Lấy từ | Tối thiểu |
|---|---|---|
| Luồng chính | BP — luồng chính | 1 / BP |
| Luồng thay thế | BP — luồng thay thế | 1 / luồng thay thế |
| Ngoại lệ | BP — ngoại lệ, mã lỗi ERR | 1 / ngoại lệ có ảnh hưởng nghiệp vụ |
| Giá trị biên | Decision table của BR CALCULATION / TEMPORAL | Biên dưới, đúng biên, biên trên |
| Phân quyền | PERMISSION_MATRIX | Mỗi action nhạy cảm: 1 vai trò được phép + 1 vai trò bị chặn + 1 ca vượt phạm vi dòng (row-level) |
| Trạng thái | SM-xxx | Mỗi chuyển trạng thái bị cấm quan trọng |
| Báo cáo | RM-xxx | Số liệu khớp tổng giao dịch seed |
| AI (nếu có) | BR ngưỡng của prompt 04 | Ca tự chấp nhận, cần duyệt, từ chối, model lỗi |

## Mẫu `docs/business/UAT_SCENARIOS.md`

```markdown
# UAT Scenarios — <dự án> — commit <sha>

## Phạm vi
| FR | BP | Module | Trạng thái module | Trong phạm vi UAT |
|---|---|---|---|---|
| FR-003, FR-004 | BP-001, BP-002 | MOD-03 Lượt gửi xe, MOD-05 Thanh toán | DONE | ✅ |

## Môi trường & dữ liệu
- Reset + seed: `alembic downgrade base && alembic upgrade head && python scripts/seed_uat.py`
- Chạy tự động: `npx playwright test e2e/uat` · `pytest tests/uat -q`

## Kịch bản
### UAT-001 · Xe vãng lai vào → ra → trả tiền mặt
- Truy vết: FR-003, FR-004 · BP-001, BP-002 · BR-010, BR-030, BR-036 · SM-001, SM-002 · RM-001
- Vai trò: `LOT_STAFF` (staff.a@uat.local, bãi A)
- Given: bảng giá seed — 15 phút đầu miễn phí, 10.000 ₫/giờ, làm tròn lên theo giờ (BR-010); không có lượt mở cho 51A-123.45 (BR-003)
- When: camera làn vào gửi ảnh lúc 08:00 (confidence ≥ 0.90 → BR-030); camera làn ra gửi ảnh lúc 09:20; nhân viên thu tiền mặt (BR-036)
- Then: lượt gửi ACTIVE → AWAITING_PAYMENT → CLOSED (SM-001); thanh toán PENDING → SUCCEEDED (SM-002); phí = 20.000 ₫; doanh thu ngày bãi A tăng đúng 20.000 ₫ (RM-001); audit log có người thu
- Tự động: `e2e/uat/uat-001-walk-in.spec.ts`
- Kết quả: PASS | FAIL | BLOCKED | NOT RUN · Bằng chứng: uat-evidence/UAT-001/
```

## Dữ liệu seed tái lập

- ID cố định (UUID viết tay hoặc `uuid5` từ tên) để kịch bản tham chiếu ổn định.
- Thời gian tuyệt đối có múi giờ (`2026-12-01T08:00:00+07:00`), không dùng `now()` trong seed.
- Logic nghiệp vụ dùng thời gian hệ thống → dùng `Clock` của `backend-service-implementation` (`app/core/clock.py`); chỉ `ENV=test`/`ENV=uat` được bật `FROZEN_TIME`, cấu hình trong `.env.uat`.
- Mỗi vai trò ít nhất một tài khoản; tài khoản thuộc **hai phạm vi khác nhau** để thử row-level (nhân viên bãi A, nhân viên bãi B).
- Dữ liệu cá nhân giả nhưng đúng định dạng; không copy dữ liệu thật.

```python
# scripts/seed_uat.py — chạy sau migrate, idempotent
from uuid import uuid5, NAMESPACE_URL
def uid(name: str): return uuid5(NAMESPACE_URL, f"uat/{name}")

LOTS = [dict(id=uid("lot-a"), code="LOT-A", name="Bãi A"), dict(id=uid("lot-b"), code="LOT-B", name="Bãi B")]
USERS = [
    dict(id=uid("admin"), email="admin@uat.local", role="ADMIN", lot_id=None),
    dict(id=uid("staff-a"), email="staff.a@uat.local", role="LOT_STAFF", lot_id=uid("lot-a")),   # BR-020
    dict(id=uid("staff-b"), email="staff.b@uat.local", role="LOT_STAFF", lot_id=uid("lot-b")),
]
PRICING_RULE = dict(id=uid("pricing-std"), lot_id=uid("lot-a"), vehicle_type="CAR", price_vnd=10_000,
                    daily_cap_vnd=100_000, effective_from="2026-01-01T00:00:00+07:00")  # BR-010, BR-011, BR-015
# upsert từng bản ghi theo id -> chạy lại không tạo trùng
```

## Mẫu Playwright — UAT-001

```ts
// e2e/uat/uat-001-walk-in.spec.ts
import { test, expect, request } from '@playwright/test';
import { readFileSync } from 'node:fs';

const API = process.env.UAT_API_URL ?? 'http://localhost:8000';
const PLATE = '51A-123.45';
const evidence = (f: string) => `docs/business/uat-evidence/UAT-001/${f}`;

async function deviceEvent(gate: string, image: string, at: string) {
  const ctx = await request.newContext({ baseURL: API, extraHTTPHeaders: { 'X-Device-Key': process.env[`UAT_KEY_${gate}`]! } });
  // Gọi đúng API mà camera thật dùng — không gọi thẳng service
  const res = await ctx.post(`/api/v1/lanes/${gate}/events`, {        // SYSTEM: IN → check-in, OUT → checkout
    multipart: { image: { name: 'frame.jpg', mimeType: 'image/jpeg', buffer: readFileSync(image) }, occurred_at: at },
  });
  expect(res.status(), await res.text()).toBe(201);
  return res.json();
}

async function dailyRevenue(page: import('@playwright/test').Page) {
  const res = await page.request.get(`${API}/api/v1/reports/revenue?lot=LOT-A&date=2026-12-01`);
  expect(res.ok()).toBeTruthy();
  return (await res.json()).total as number;                     // RM-001
}

test('UAT-001 · BP-001/BP-002 · xe vãng lai vào → ra → trả tiền mặt (BR-010, BR-030, BR-036)', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('staff.a@uat.local');
  await page.getByLabel('Mật khẩu').fill(process.env.UAT_STAFF_A_PASSWORD!);
  await page.getByRole('button', { name: 'Đăng nhập' }).click();
  const before = await dailyRevenue(page);

  const entry = await deviceEvent('LANE-A-IN', 'uat-data/plates/51A12345_day.jpg', '2026-12-01T08:00:00+07:00');
  expect(entry.decision).toBe('AUTO_ACCEPTED');                   // BR-030
  await deviceEvent('LANE-A-OUT', 'uat-data/plates/51A12345_day.jpg', '2026-12-01T09:20:00+07:00');

  await page.getByRole('link', { name: 'Lượt gửi xe' }).click();
  await page.getByPlaceholder('Tìm biển số').fill(PLATE);
  const row = page.getByRole('row', { name: new RegExp(PLATE.replace('.', '\\.')) });
  await expect(row).toContainText('Chờ thanh toán');              // SM-001: AWAITING_PAYMENT
  await row.getByRole('button', { name: 'Thu tiền' }).click();
  await expect(page.getByTestId('fee-amount')).toHaveText('20.000 ₫');   // 80 phút → 2 giờ (BR-010)
  await page.getByRole('button', { name: 'Xác nhận đã thu tiền mặt' }).click();    // BR-036 · SM-002 SUCCEEDED
  await expect(page.getByRole('status')).toContainText('Đã thanh toán');
  await page.screenshot({ path: evidence('paid.png'), fullPage: true });

  expect(await dailyRevenue(page)).toBe(before + 20_000);           // RM-001 khớp giao dịch
});
```

Kịch bản phân quyền tương ứng (UAT-020, BR-020): đăng nhập `staff.b@uat.local`, gọi `GET /api/v1/reports/revenue?lot=LOT-A` → mong đợi 403 `FORBIDDEN_LOT`; trên UI, menu doanh thu bãi A không hiển thị.

## Mẫu `docs/business/BR_COVERAGE.md`

```markdown
| BR | Loại | Thực thi ở server | Test tự động | UAT | Kết quả | Ghi chú |
|---|---|---|---|---|---|---|
| BR-010 | CALCULATION | app/modules/parking_session/domain.py:calculate_fee | test_br_010_first_15_minutes_free_then_hourly | UAT-010 | PASS | |
| BR-003 | CONSTRAINT | uq_open_session_per_plate (DB) + parking_session/service.py | test_br_003_db_rejects_second_open_session | UAT-012 | PASS | |
| BR-042 | AUTHORIZATION | — | — | — | ❌ LỖ HỔNG | Chỉ ẩn nút "Sửa bảng giá" ở UI, server chưa chặn → Major |
```

Lệnh hỗ trợ (bash, tại gốc dự án):

```bash
for br in $(grep -oE "BR-[0-9]{3}" docs/business/BUSINESS_RULES.md | sort -u); do
  impl=$(grep -rln "$br" src app backend 2>/dev/null | grep -v test | head -1)
  tst=$(grep -rlni "${br//-/_}" tests e2e 2>/dev/null | head -1)
  echo "$br | ${impl:-THIẾU} | ${tst:-THIẾU}"
done
```

## Phân loại lỗi

| Mức | Định nghĩa | Ví dụ |
|---|---|---|
| **Blocker** | Không hoàn thành được quy trình chính; sai tiền; lộ dữ liệu; vượt quyền | Tính phí sai; nhân viên bãi B xem được doanh thu bãi A |
| **Major** | Kết quả sai nhưng có cách vòng tránh; BR chỉ thực thi ở UI; ngoại lệ không xử lý | Không cho nhập tay khi camera lỗi, phải gọi admin |
| **Minor** | Hiển thị, câu chữ, UX không ảnh hưởng kết quả | Định dạng tiền thiếu dấu chấm |

Mỗi lỗi: mã `UAT-xxx`, bước tái hiện, mong đợi vs thực tế, bằng chứng, BR/FR liên quan, mức độ, issue.

## Mẫu `docs/business/UAT_REPORT.md`

```markdown
# UAT Report — <dự án>
- Commit nghiệm thu: <sha> · Môi trường: <mô tả> · Ngày: YYYY-MM-DD · Người chạy: <AI / tên>
- **Kết luận: ĐẠT | ĐẠT CÓ ĐIỀU KIỆN | KHÔNG ĐẠT**

## Thống kê
| Module | Tổng | PASS | FAIL | BLOCKED | NOT RUN |
| Loại kịch bản | ... |
- BR coverage: x/y BR có thực thi ở server + test + UAT (z%)

## Lỗi còn mở
| Mã | Mức | Mô tả | Issue | Kế hoạch | Người chấp nhận rủi ro |

## Lỗi đã sửa trong vòng UAT
| Mã | PR | Kịch bản chạy lại |

## Điều kiện (nếu ĐẠT CÓ ĐIỀU KIỆN)
## Chuyển cho step 07 (NFR cần đo, rủi ro bảo mật phát hiện)
## Lệnh tái lập toàn bộ UAT
```

Quy tắc kết luận: **ĐẠT** — luồng chính và phân quyền 100% PASS, không Blocker/Major, mọi BR có test. **ĐẠT CÓ ĐIỀU KIỆN** — không Blocker, Major còn lại có kế hoạch và người chấp nhận được ghi tên. **KHÔNG ĐẠT** — còn Blocker, luồng chính FAIL, hoặc BR AUTHORIZATION/CONSTRAINT chưa có test.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| UAT bằng cách gọi thẳng hàm service | Đi qua UI hoặc API thật mà người dùng/thiết bị dùng |
| Chỉ test happy path | Luồng thay thế, ngoại lệ, biên, phân quyền, báo cáo |
| Seed bằng thao tác tay, mỗi lần chạy một khác | Script seed idempotent, ID và thời gian cố định |
| Kiểm báo cáo bằng mắt | So số API báo cáo với tổng giao dịch đã biết |
| Sửa xong chỉ chạy lại đúng kịch bản fail | Chạy lại toàn bộ kịch bản của module bị sửa |
| Ghi PASS không bằng chứng | Mỗi kịch bản có output/ảnh/log trong uat-evidence |

## Đầu ra & tiêu chí đạt

- [ ] `UAT_SCENARIOS.md` phủ đủ loại kịch bản theo bảng "Nguồn kịch bản".
- [ ] Reset + seed + chạy UAT tự động bằng lệnh ghi sẵn.
- [ ] Mỗi kịch bản có kết quả và bằng chứng.
- [ ] `BR_COVERAGE.md` không còn BR thiếu thực thi ở server.
- [ ] `UAT_REPORT.md` có kết luận đúng quy tắc, commit nghiệm thu, lỗi còn mở có chủ.

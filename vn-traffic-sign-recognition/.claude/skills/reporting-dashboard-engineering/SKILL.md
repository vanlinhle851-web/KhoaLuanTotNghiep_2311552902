---
name: reporting-dashboard-engineering
description: Biến mỗi chỉ số và báo cáo RM-xxx trong docs/business/REPORTS_AND_METRICS.md thành truy vấn tổng hợp chạy trên dữ liệu nghiệp vụ thật — định nghĩa kỳ và múi giờ rõ ràng, quyền xem theo dòng, test đối soát với dữ liệu biết trước, tối ưu hiệu năng bằng index hoặc bảng tổng hợp, API báo cáo, biểu đồ đúng loại và xuất Excel/CSV an toàn. Dùng khi làm dashboard, thống kê, báo cáo doanh thu, chỉ số KPI, biểu đồ, xuất báo cáo, hoặc khi số liệu trên dashboard bị nghi là sai hay hardcode. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Reporting & Dashboard Engineering

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/06-cross-cutting-features.md` (giai đoạn E, H), `prompts/07-business-logic-end-to-end.md` (Phase 5 Dashboard/Charts) · Skill liên quan: `engineering-guardrails`, `business-rules-engineering`, `authorization-rbac`, `api-contract-implementation`, `async-jobs-integrations`

Một con số trên dashboard là một **khẳng định nghiệp vụ**. Nó phải có định nghĩa, có nguồn, có test chứng minh, và cho cùng kết quả mỗi lần ai đó tính lại bằng tay.

## Khi nào dùng

- Hiện thực một `RM-xxx` (chỉ số, biểu đồ, bảng báo cáo, file xuất).
- Thay số hardcode / số mẫu trên dashboard bằng số thật (Phase 5 của prompt 07).
- Báo cáo chậm, lệch số giữa hai màn hình, lệch số giữa dashboard và file Excel.

## Đầu vào cần có

- `docs/business/REPORTS_AND_METRICS.md` (định nghĩa RM-xxx), `PERMISSION_MATRIX.md` (ai xem được gì), `BUSINESS_RULES.md` (ví dụ quy tắc hoàn tiền có trừ doanh thu không).
- Schema thật (`docs/database/`, migration) và dữ liệu mẫu hoặc ước lượng khối lượng từ `docs/01` (NFR).
- Múi giờ nghiệp vụ (mặc định `Asia/Ho_Chi_Minh`) và quy ước kỳ (ngày, tuần bắt đầu thứ Hai, tháng).

## Mẫu định nghĩa RM-xxx (bắt buộc trước khi viết truy vấn)

```markdown
### RM-001 — Doanh thu theo ngày theo bãi

| Trường | Giá trị |
|---|---|
| Câu hỏi nghiệp vụ | Mỗi bãi thu được bao nhiêu tiền mỗi ngày? |
| Công thức | SUM(payments.amount_vnd) đã thu (status `SUCCEEDED` hoặc `REFUNDED`, tính theo `paid_at`) − SUM(amount_vnd) đã hoàn (status `REFUNDED`, tính theo `refunded_at`) |
| Đơn vị | VNĐ (số nguyên) |
| Thời điểm tính | `payments.paid_at` / `payments.refunded_at` (KHÔNG dùng thời điểm xe vào) — BR-027 |
| Kỳ | Ngày nghiệp vụ theo Asia/Ho_Chi_Minh, 00:00 → 24:00 giờ địa phương |
| Bộ lọc | Khoảng ngày (tối đa 366 ngày), danh sách bãi, loại xe |
| Chiều phân nhóm | Bãi × ngày |
| Quyền xem | `report:revenue_view` — `ADMIN`: mọi bãi · `LOT_STAFF`: chỉ bãi được phân công (BR-020) · `CUSTOMER`: không |
| Nguồn | Bảng `payments` (SM-002), `parking_lots` |
| Độ tươi dữ liệu | Hôm nay: thời gian thực · Ngày đã qua: bảng tổng hợp chốt lúc 01:00 |
| Truy vết | FR-021, BP-009, BR-027 (hoàn tiền trừ vào ngày hoàn) |
| Test đối soát | `test_rm_001_doanh_thu_theo_ngay_doi_soat` |
```

Không có định nghĩa → không viết truy vấn. Định nghĩa mơ hồ (ví dụ "doanh thu" gồm hoàn tiền hay không) → ghi `OPEN_QUESTIONS.md`, chọn mặc định `[GIẢ ĐỊNH]` và nêu trong báo cáo bàn giao.

## Quy trình

1. **Chốt định nghĩa** theo mẫu trên, đặc biệt: cột thời gian nào quyết định kỳ, múi giờ, trạng thái nào được tính.
2. **Tính ranh giới kỳ ở tầng ứng dụng**: đổi ngày địa phương → khoảng UTC `[start_utc, end_utc)` rồi lọc trên cột `timestamptz`. Cách này dùng được index; không bọc cột trong hàm ở mệnh đề `WHERE`.
3. **Viết truy vấn tổng hợp** (SQL thuần hoặc SQLAlchemy Core), đặt trong `app/<module>/reports.py` hoặc `repository`, không viết trong router.
4. **Viết test đối soát** trước khi làm frontend: seed dữ liệu biết trước, có bẫy biên (giao dịch 23:30 và 00:15 giờ VN, giao dịch thất bại, hoàn tiền, bãi không có quyền xem).
5. **Áp quyền theo dòng**: tập bãi được phép xem lấy từ policy của `authorization-rbac`, giao với bộ lọc người dùng gửi lên.
6. **Đo hiệu năng** bằng `EXPLAIN (ANALYZE, BUFFERS)` trên dữ liệu cỡ thật; vượt NFR → áp chiến lược hiệu năng bên dưới.
7. **API báo cáo** theo `api-contract-implementation`: tham số kỳ rõ ràng, trả kèm `timezone`, `generated_at`, `data_freshness`.
8. **Frontend**: chọn đúng loại biểu đồ, có trạng thái rỗng/lỗi, ghi rõ kỳ và múi giờ, định dạng `vi-VN`.
9. **Xuất Excel/CSV** dùng **cùng truy vấn** với màn hình (một nguồn sự thật), kiểm quyền, chống CSV injection.

## SQL mẫu — Smart Parking (PostgreSQL)

**RM-001 · Doanh thu theo ngày theo bãi**

```sql
-- :start_utc, :end_utc là timestamptz do ứng dụng tính từ ngày địa phương (xem code Python bên dưới)
WITH movements AS (
  SELECT p.lot_id, p.paid_at AS at_utc, p.amount_vnd, 1 AS is_payment
  FROM payments p
  WHERE p.status IN ('SUCCEEDED', 'REFUNDED')           -- tiền đã thu, kể cả khoản sau này bị hoàn
    AND p.paid_at >= :start_utc AND p.paid_at < :end_utc
  UNION ALL
  SELECT p.lot_id, p.refunded_at, -p.amount_vnd, 0       -- BR-027: hoàn tiền trừ vào ngày hoàn
  FROM payments p
  WHERE p.status = 'REFUNDED'
    AND p.refunded_at >= :start_utc AND p.refunded_at < :end_utc
)
SELECT
  m.lot_id,
  (m.at_utc AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS business_date,
  SUM(m.is_payment)                                 AS payment_count,
  SUM(m.amount_vnd)                                 AS revenue_vnd
FROM movements m
WHERE m.lot_id = ANY(:lot_ids)
GROUP BY m.lot_id, business_date
ORDER BY business_date, m.lot_id;
```

```python
from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo
from sqlalchemy import text

BUSINESS_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

def local_day_range_to_utc(date_from: date, date_to: date) -> tuple[datetime, datetime]:
    """[date_from 00:00, date_to + 1 ngày 00:00) theo giờ địa phương → UTC."""
    start = datetime.combine(date_from, time.min, tzinfo=BUSINESS_TZ)
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=BUSINESS_TZ)
    return start, end

def revenue_daily(session, date_from: date, date_to: date, lot_ids: list[UUID]):
    start_utc, end_utc = local_day_range_to_utc(date_from, date_to)
    return session.execute(text(RM_001_SQL), {
        "start_utc": start_utc, "end_utc": end_utc, "lot_ids": lot_ids,
    }).mappings().all()
```

> Bẫy SQLAlchemy: viết `:param::date` trong `text()` sẽ không được nhận là tham số. Dùng `CAST(:param AS date)` hoặc tính sẵn ở Python như trên.

**RM-002 · Tỉ lệ lấp đầy tại đầu mỗi giờ của một ngày** (BR-050: số lượt đang mở / sức chứa)

```sql
WITH hours AS (
  SELECT generate_series(CAST(:business_date AS date)::timestamp,
                         CAST(:business_date AS date)::timestamp + interval '23 hours',
                         interval '1 hour') AS local_hour
), points AS (
  SELECT local_hour, local_hour AT TIME ZONE 'Asia/Ho_Chi_Minh' AS at_utc FROM hours
)
SELECT
  l.id                                                     AS lot_id,
  pt.local_hour,
  COUNT(s.id)                                              AS vehicles_inside,
  l.capacity,
  ROUND(100.0 * COUNT(s.id) / NULLIF(l.capacity, 0), 1)    AS occupancy_pct
FROM points pt
CROSS JOIN parking_lots l
LEFT JOIN parking_sessions s
       ON s.lot_id = l.id
      AND s.status <> 'VOIDED'                                  -- lượt bị huỷ không tính
      AND s.entry_at <= pt.at_utc
      AND (s.exit_at IS NULL OR s.exit_at > pt.at_utc)
WHERE l.id = ANY(:lot_ids)
GROUP BY l.id, pt.local_hour, l.capacity
ORDER BY l.id, pt.local_hour;
```

Định nghĩa phải ghi rõ: "số xe trong bãi **tại thời điểm đầu giờ**" (ảnh chụp), khác với "số lượt xe vào trong giờ" (đếm sự kiện). Hai chỉ số này hay bị nhầm.

## Chiến lược hiệu năng (theo thứ tự áp dụng)

| Mức | Khi nào | Cách làm |
|---|---|---|
| 1. Index đúng | Luôn | `CREATE INDEX ON payments (lot_id, paid_at) WHERE status IN ('SUCCEEDED','REFUNDED');` · `CREATE INDEX ON payments (lot_id, refunded_at) WHERE status = 'REFUNDED';` · `CREATE INDEX ON parking_sessions (lot_id, entry_at);` |
| 2. Giới hạn kỳ | Luôn | Kỳ tối đa (ví dụ 366 ngày), trả 422 nếu vượt |
| 3. Bảng tổng hợp | Truy vấn > NFR trên dữ liệu lịch sử | `daily_revenue_summary(lot_id, business_date, payment_count, revenue_vnd, refreshed_at)`, job chốt ngày hôm trước lúc 01:00; hôm nay tính trực tiếp rồi ghép |
| 4. Materialized view | Tổng hợp phức tạp, đọc nhiều | `REFRESH MATERIALIZED VIEW CONCURRENTLY` (cần unique index), lịch refresh bằng job |
| 5. Cache ngắn hạn | Dashboard nhiều người xem cùng kỳ | Cache theo khoá (kỳ, bộ lọc, tập bãi được phép), TTL ngắn, ghi `data_freshness` |

Mỗi lần áp mức 3–5: ghi ADR, có test chứng minh bảng tổng hợp khớp truy vấn gốc.

## Test đối soát (pytest)

```python
def test_rm_001_doanh_thu_theo_ngay_doi_soat(client, db, lots, admin_headers):
    # 16:30Z ngày 01/12 = 23:30 giờ VN ngày 01/12  → thuộc ngày 01/12
    # 17:15Z ngày 01/12 = 00:15 giờ VN ngày 02/12  → thuộc ngày 02/12 (bẫy múi giờ)
    make_payment(db, lot=lots.a, amount=10_000, paid_at="2026-12-01T16:30:00Z")
    make_payment(db, lot=lots.a, amount=25_000, paid_at="2026-12-01T17:15:00Z")
    make_payment(db, lot=lots.a, amount=99_000, paid_at="2026-12-01T10:00:00Z", status="FAILED")
    make_payment(db, lot=lots.b, amount=40_000, paid_at="2026-12-01T03:00:00Z")
    make_payment(db, lot=lots.a, amount=5_000, paid_at="2026-11-30T05:00:00Z",      # BR-027: thu 30/11,
                 status="REFUNDED", refunded_at="2026-12-01T05:00:00Z")          # hoàn 01/12 → trừ vào 01/12

    r = client.get("/api/v1/reports/revenue", headers=admin_headers, params={
        "date_from": "2026-12-01", "date_to": "2026-12-02", "lot_ids": [lots.a, lots.b]})

    assert r.status_code == 200
    got = {(row["lot_id"], row["business_date"]): row["revenue_vnd"] for row in r.json()["data"]}
    assert got == {(lots.a, "2026-12-01"): 5_000, (lots.a, "2026-12-02"): 25_000,      # 10.000 − 5.000 hoàn
                   (lots.b, "2026-12-01"): 40_000}

def test_br_020_nhan_vien_khong_xem_duoc_doanh_thu_bai_khac(client, lots, staff_of_lot_b_headers):
    r = client.get("/api/v1/reports/revenue", headers=staff_of_lot_b_headers, params={
        "date_from": "2026-12-01", "date_to": "2026-12-01", "lot_ids": [lots.a]})
    assert r.status_code == 403                                   # request chỉ định rõ bãi ngoài phạm vi
    assert r.json()["error"]["code"] == "FORBIDDEN_LOT"
```

Quy tắc: số kỳ vọng trong test **tính tay và ghi thẳng**, không gọi lại hàm đang test để sinh kỳ vọng. Thêm một test so sánh bảng tổng hợp với truy vấn gốc nếu dùng mức 3–4.

## Xuất Excel / CSV

```python
from io import BytesIO
from openpyxl import Workbook

_DANGEROUS = ("=", "+", "-", "@", "\t", "\r")

def safe_text(value):
    """Chống CSV/Excel injection cho ô dạng chuỗi."""
    return "'" + value if isinstance(value, str) and value.startswith(_DANGEROUS) else value

def build_revenue_xlsx(rows, *, timezone: str, generated_at: str) -> bytes:
    wb = Workbook(write_only=True)          # tiết kiệm bộ nhớ với nhiều dòng
    ws = wb.create_sheet("Doanh thu theo ngày")
    ws.append([f"Múi giờ: {timezone}", f"Xuất lúc: {generated_at}"])
    ws.append(["Bãi", "Ngày", "Số giao dịch", "Doanh thu (VNĐ)"])
    for r in rows:
        ws.append([safe_text(r["lot_name"]), r["business_date"], r["payment_count"], r["revenue_vnd"]])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
```

- Dùng **cùng hàm truy vấn** với API màn hình; test: số dòng và tổng cột doanh thu trong file = tổng từ API.
- Số giữ kiểu số (không chuyển thành chuỗi đã định dạng) để người dùng tính tiếp trong Excel.
- Quá ngưỡng dòng (ví dụ > 50.000) → chạy nền bằng job (`async-jobs-integrations`), gửi link tải có hạn.
- Thư viện (`openpyxl` hoặc tương đương) chọn theo `docs/08`; xác minh phiên bản khi cài.

## Chọn biểu đồ

| Câu hỏi | Loại | Ví dụ Smart Parking |
|---|---|---|
| Thay đổi theo thời gian | Line | Doanh thu 30 ngày gần nhất |
| So sánh giữa nhóm | Bar | Doanh thu theo bãi trong tháng |
| Phân bố theo giờ × ngày | Heatmap | Lấp đầy theo giờ trong tuần |
| Một con số quan trọng | Thẻ KPI có so sánh kỳ trước | Doanh thu hôm nay so với cùng thứ tuần trước |

Tránh pie khi có > 5 nhóm; luôn ghi đơn vị và kỳ trên tiêu đề.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `WHERE date(paid_at) = :d` (múi giờ máy chủ, không dùng index) | Lọc theo khoảng UTC tính từ ngày địa phương |
| Lấy thời điểm xe vào làm ngày doanh thu | Dùng cột thời gian mà định nghĩa RM chỉ định |
| Dashboard và Excel mỗi bên một truy vấn | Một hàm truy vấn dùng chung |
| Số trong test lấy từ chính hàm đang test | Số kỳ vọng tính tay, ghi cứng |
| Lọc quyền ở frontend | Giao tập bãi được phép ở server, test 403 |
| Đếm `COUNT(*)` khi LEFT JOIN không có dòng → ra 1 | `COUNT(s.id)` |
| Chia cho sức chứa = 0 | `NULLIF(capacity, 0)` |

## Đầu ra & tiêu chí đạt

- [ ] Mỗi RM-xxx có định nghĩa đủ trường theo mẫu trong `REPORTS_AND_METRICS.md`.
- [ ] Truy vấn nằm ở tầng repository/report, lọc kỳ theo khoảng UTC, có index phù hợp.
- [ ] Mỗi RM-xxx có test đối soát (bao gồm bẫy múi giờ và trạng thái không được tính) và test quyền 403.
- [ ] Thời gian truy vấn trên dữ liệu cỡ thật đạt NFR, có output `EXPLAIN ANALYZE` làm bằng chứng.
- [ ] API trả kèm `timezone`, `generated_at`, `data_freshness`.
- [ ] Excel/CSV dùng chung truy vấn, chống injection, có test khớp tổng.
- [ ] Không còn số hardcode trên dashboard.

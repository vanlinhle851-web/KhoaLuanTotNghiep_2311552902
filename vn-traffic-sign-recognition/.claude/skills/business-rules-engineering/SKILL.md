---
name: business-rules-engineering
description: Thiết kế, viết và thực thi business rule BR-xxx kiểm thử được — phân loại 7 loại (validation, calculation, constraint, authorization, workflow, temporal, derivation), decision table, chọn lớp thực thi (ràng buộc DB, domain, service, schema API, gợi ý UI), mã lỗi thống nhất, code Python dạng policy và specification, test pytest parametrize theo decision table, quy tắc có hiệu lực theo thời gian. Dùng khi viết docs/business/BUSINESS_RULES.md, khi implement hoặc review code chứa logic nghiệp vụ, khi viết test cho quy tắc, khi lập BR_COVERAGE ở bước nghiệm thu UAT. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Business Rules Engineering

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/01-business-analysis.md` (giai đoạn D, J), `prompts/03-backend-module-implementation.md`, `prompts/04-ai-module-integration.md` (ngưỡng confidence thành BR), `prompts/07-business-logic-end-to-end.md` (Phase 3, 6), `prompts/08-business-acceptance-uat.md` · Skill liên quan: `engineering-guardrails`, `workflow-state-machine`, `authorization-rbac`, `backend-service-implementation`, `uat-acceptance-testing`

Một business rule chỉ có giá trị khi **viết ra được, chỉ ra được chỗ code thực thi, và có test mang đúng mã của nó**. Chuỗi bắt buộc: `BR-xxx` trong tài liệu → hàm có ghi chú `# BR-xxx` → test `test_br_xxx_…` → kịch bản UAT.

## Khi nào dùng

- Viết `docs/business/BUSINESS_RULES.md` (prompt 01).
- Implement service của một module (prompt 03): mỗi BR của module phải có code + test.
- Review code thấy `if` nghiệp vụ không có mã BR, hoặc logic nghiệp vụ nằm trong router/component.
- Lập `BR_COVERAGE.md` khi nghiệm thu (prompt 08).

## 7 loại business rule

| Loại | Ý nghĩa | Ví dụ Smart Parking | Lớp thực thi điển hình |
|---|---|---|---|
| VALIDATION | Dữ liệu vào phải hợp lệ | BR-001 Biển số sau chuẩn hoá khớp mẫu `^[0-9]{2}[A-Z]{1,2}[0-9]{4,6}$` | API schema + domain (value object) |
| CALCULATION | Công thức ra con số | BR-010 Tính phí gửi xe theo decision table | Domain (hàm thuần) |
| CONSTRAINT | Bất biến của dữ liệu | BR-003 Mỗi biển số tối đa 1 lượt gửi đang mở | DB (unique index một phần) + service |
| AUTHORIZATION | Ai được làm gì trên dữ liệu nào | BR-036 Chỉ `LOT_STAFF` của bãi được xác nhận thu tiền mặt | Service (policy) + DB filter |
| WORKFLOW | Điều kiện chuyển trạng thái | BR-035 Chỉ `ADMIN` được huỷ lượt (`VOID`), bắt buộc có lý do | Domain (state machine guard) |
| TEMPORAL | Phụ thuộc thời điểm, thời hạn | BR-015 Giá áp theo bảng giá có hiệu lực tại thời điểm xe vào; BR-024 yêu cầu thanh toán hết hạn sau 15 phút | Domain + scheduler |
| DERIVATION | Giá trị suy ra, không nhập tay | BR-012 Vé tháng còn hiệu lực lúc xe ra → phí = 0; BR-050 Tỉ lệ lấp đầy = số lượt đang mở / sức chứa | Domain / query / view |

## Quy trình

1. **Thu thập** quy tắc từ từng bước BP, tiêu chí nghiệm thu `docs/01`, ràng buộc `docs/database/`, câu trả lời người dùng.
2. **Viết phát biểu kiểm thử được** theo khuôn: *"Khi `<điều kiện>`, hệ thống phải `<hành vi>`; nếu vi phạm, từ chối với `<ERR_CODE>`."* Kèm ví dụ hợp lệ và ví dụ vi phạm bằng giá trị cụ thể.
3. **Phân loại** theo bảng trên. Một câu chứa hai loại → tách thành hai BR.
4. **Decision table** khi có từ 2 điều kiện: liệt kê đủ tổ hợp, mỗi dòng là một test case.
5. **Chọn lớp thực thi** theo bảng bên dưới. Quy tắc dữ liệu quan trọng thực thi ở **hai lớp** (service báo lỗi thân thiện + DB chặn race condition).
6. **Gán mã lỗi** `UPPER_SNAKE` theo miền và HTTP status: VALIDATION → 422, CONSTRAINT/trùng/xung đột trạng thái → 409, AUTHORIZATION → 403, không tìm thấy → 404. Thêm mã vào bảng lỗi của `docs/13`.
7. **Ghi vào `BUSINESS_RULES.md`** theo mẫu; mỗi BR trỏ về BP và nguồn.
8. **Implement** (prompt 03): hàm/policy mang ghi chú `# BR-xxx`, lỗi raise `BusinessRuleViolation` với `rule_id`.
9. **Test**: tên chứa mã BR, parametrize theo decision table, có giá trị biên.

## Chọn lớp thực thi

| Lớp | Dùng khi | Không dùng khi |
|---|---|---|
| DB constraint (unique, check, FK, exclusion) | Bất biến dữ liệu phải đúng kể cả khi có 2 request đồng thời | Quy tắc cần dữ liệu ngoài DB hoặc thông báo lỗi chi tiết cho người dùng (vẫn cần thêm lớp service) |
| Domain (value object, entity, hàm thuần) | Tính toán, kiểm tra không cần I/O | Cần đọc nhiều bảng |
| Service / use case | Cần đọc DB, kiểm tra quyền, phối hợp nhiều aggregate | Logic thuần tính toán (đưa xuống domain để test nhanh) |
| API schema (Pydantic) | Kiểu, định dạng, độ dài, bắt buộc | Quy tắc phụ thuộc dữ liệu đã lưu |
| UI hint | Báo sớm cho người dùng (định dạng, bắt buộc) | **Không bao giờ là lớp duy nhất** |

## Mẫu — `BUSINESS_RULES.md`

```markdown
# Business rules — Smart Parking

| ID | Tên | Loại | Lớp thực thi | Mã lỗi | BP | Nguồn | Test |
|---|---|---|---|---|---|---|---|
| BR-001 | Chuẩn hoá & kiểm tra biển số | VALIDATION | schema + value object | INVALID_PLATE (422) | BP-001, BP-002 | FR-003 | test_br_001_* |
| BR-003 | Một biển số tối đa 1 lượt mở | CONSTRAINT | DB partial unique + service | SESSION_ALREADY_OPEN (409) | BP-001 | FR-003 | test_br_003_* |
| BR-010 | Tính phí theo decision table | CALCULATION | domain | — | BP-002 | FR-005 | test_br_010_* |
| BR-011 | Trần phí mỗi 24 giờ | CALCULATION | domain | — | BP-002 | FR-005 | test_br_011_* |
| BR-012 | Vé tháng hiệu lực → phí 0 (MOD-04) | DERIVATION | domain + query | — | BP-002 | FR-008 | test_br_012_* |

### BR-003 · Một biển số tối đa 1 lượt gửi đang mở
- **Phát biểu:** Khi ghi nhận xe vào, nếu biển số chuẩn hoá đã có lượt ở trạng thái `PENDING_REVIEW`, `ACTIVE` hoặc `AWAITING_PAYMENT`, hệ thống từ chối với `SESSION_ALREADY_OPEN`.
- **Hợp lệ:** `51F12345` không có lượt mở → tạo lượt mới.
- **Vi phạm:** `51F12345` đang `ACTIVE` ở bãi A, camera bãi B ghi nhận vào → 409 `SESSION_ALREADY_OPEN`.
- **Lớp:** unique index một phần trên `plate_normalized` (chặn race) + kiểm tra trong service (thông báo rõ).
- **Ngoại lệ đã biết:** biển số tạm/không đọc được → không áp dụng, chuyển duyệt tay (Q-02).
```

## Decision table — BR-010 Tính phí (số tiền là ví dụ, `[GIẢ ĐỊNH]`)

| # | Loại xe | Vé tháng hiệu lực | Thời lượng | Giờ vào | Phí |
|:-:|---|---|---|---|---|
| 1 | Bất kỳ | Có | Bất kỳ | Bất kỳ | 0 (BR-012 — do MOD-04 bổ sung; trong MOD-03 luôn là "Không") |
| 2 | Xe máy | Không | ≤ 15 phút | Bất kỳ | 0 (15 phút đầu miễn phí) |
| 3 | Xe máy | Không | > 15 phút | 06:00–17:59 | 5.000 |
| 4 | Xe máy | Không | > 15 phút | 18:00–05:59 | 10.000 |
| 5 | Ô tô | Không | ≤ 15 phút | Bất kỳ | 0 (15 phút đầu miễn phí) |
| 6 | Ô tô | Không | > 15 phút | Bất kỳ | 25.000 giờ đầu + 20.000 mỗi giờ tiếp, làm tròn lên theo giờ |
| 7 | Bất kỳ | Không | Bất kỳ | Bất kỳ | Không vượt trần mỗi 24 giờ của bảng giá (BR-011) |

## Code mẫu (Python; điều chỉnh theo stack trong `docs/09`)

```python
# app/core/errors.py
class BusinessRuleViolation(Exception):
    """Lỗi vi phạm quy tắc nghiệp vụ; lớp API map `code` → HTTP status + envelope lỗi."""

    def __init__(self, rule_id: str, code: str, message: str, **details: object) -> None:
        super().__init__(f"{rule_id} {code} {message}")
        self.rule_id, self.code, self.message, self.details = rule_id, code, message, details


# app/modules/parking_session/fees.py
import math
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

FREE_MINUTES = 15  # BR-010: 15 phút đầu miễn phí


class VehicleType(StrEnum):
    MOTORBIKE = "MOTORBIKE"
    CAR = "CAR"


@dataclass(frozen=True)
class Tariff:  # một dòng bảng `pricing_rules`, chọn theo thời điểm xe vào (BR-015, TEMPORAL)
    moto_day: Decimal
    moto_night: Decimal
    car_first_hour: Decimal
    car_next_hour: Decimal
    daily_cap: Decimal          # BR-011: trần mỗi 24 giờ


def is_night(at: datetime) -> bool:
    return at.hour >= 18 or at.hour < 6


def calculate_fee(vehicle: VehicleType, entered_at: datetime, exited_at: datetime,
                  has_valid_pass: bool, tariff: Tariff) -> Decimal:
    """BR-010 Tính phí theo decision table trong docs/business/BUSINESS_RULES.md."""
    if has_valid_pass:                                   # dòng 1 · BR-012 (MOD-04)
        return Decimal("0")
    minutes = math.ceil((exited_at - entered_at).total_seconds() / 60)
    if minutes <= FREE_MINUTES:                          # dòng 2, 5 · BR-010
        return Decimal("0")
    if vehicle is VehicleType.MOTORBIKE:                 # dòng 3, 4
        fee = tariff.moto_night if is_night(entered_at) else tariff.moto_day
    else:
        hours = math.ceil(minutes / 60)                  # dòng 6
        fee = tariff.car_first_hour + tariff.car_next_hour * (hours - 1)
    days = math.ceil(minutes / (24 * 60))                # dòng 7 · BR-011
    return min(fee, tariff.daily_cap * days)


# app/modules/parking_session/policies.py
def ensure_no_open_session(repo: "SessionRepository", plate: str) -> None:
    """BR-003 Một biển số tối đa 1 lượt gửi đang mở (DB unique index là lớp thứ hai)."""
    if repo.exists_open(plate):
        raise BusinessRuleViolation("BR-003", "SESSION_ALREADY_OPEN",
                                    "Xe đang có lượt gửi chưa kết thúc", plate=plate)
```

Ràng buộc DB cho BR-003 (Alembic, PostgreSQL):

```python
op.create_index(
    "uq_open_session_per_plate", "parking_sessions", ["plate_normalized"], unique=True,
    postgresql_where=sa.text("status IN ('PENDING_REVIEW', 'ACTIVE', 'AWAITING_PAYMENT')"),
)
```

**Quy tắc theo thời gian (TEMPORAL, ví dụ BR-015 bảng giá áp dụng theo giờ xe vào):** lưu bảng giá có `effective_from`, `effective_to`; chọn theo **thời điểm của sự kiện nghiệp vụ** (giờ xe vào), không theo `now()` lúc tính. Test cả hai phía của mốc chuyển giá.

## Test mẫu (pytest)

```python
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.parking_session.fees import Tariff, VehicleType, calculate_fee

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
TARIFF = Tariff(Decimal("5000"), Decimal("10000"), Decimal("25000"), Decimal("20000"), Decimal("200000"))


@pytest.mark.parametrize(
    ("row", "vehicle", "has_pass", "minutes", "entry_hour", "expected"),
    [
        (1, VehicleType.CAR, True, 300, 9, Decimal("0")),
        (2, VehicleType.MOTORBIKE, False, 15, 9, Decimal("0")),        # biên 15 phút
        (3, VehicleType.MOTORBIKE, False, 16, 9, Decimal("5000")),
        (4, VehicleType.MOTORBIKE, False, 16, 18, Decimal("10000")),   # biên 18:00
        (5, VehicleType.CAR, False, 15, 9, Decimal("0")),
        (6, VehicleType.CAR, False, 61, 9, Decimal("45000")),          # 2 giờ
        (7, VehicleType.CAR, False, 30 * 60, 9, Decimal("400000")),    # BR-011: 2 ngày × trần 200.000
    ],
)
def test_br_010_fee_decision_table(row, vehicle, has_pass, minutes, entry_hour, expected):
    entered = datetime(2027, 1, 5, entry_hour, 0, tzinfo=TZ)
    fee = calculate_fee(vehicle, entered, entered + timedelta(minutes=minutes), has_pass, TARIFF)
    assert fee == expected, f"decision table dòng {row}"


def test_br_003_db_rejects_second_open_session(db, make_session):
    make_session(plate="51F12345", status="ACTIVE")
    with pytest.raises(IntegrityError):                 # lớp DB chặn cả khi service bị bỏ qua
        make_session(plate="51F12345", status="ACTIVE")
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Quy tắc chỉ kiểm ở form frontend | Service + DB; UI chỉ báo sớm |
| `if fee > 0` rải ở router, service, job | Một hàm domain duy nhất có `# BR-010`, nơi khác gọi lại |
| Dùng `float` cho tiền | `Decimal`, làm tròn theo quy tắc ghi trong BR |
| Tính phí theo `now()` khi bảng giá đổi giữa chừng | Theo thời điểm sự kiện nghiệp vụ, bảng giá có hiệu lực |
| Test tên `test_fee_1` | `test_br_010_…`, mỗi dòng decision table một case |
| Một BR gộp validation + quyền | Tách thành hai BR, hai mã lỗi |
| Bắt `IntegrityError` rồi bỏ qua | Map sang `SESSION_ALREADY_OPEN` (409) và log |

## Đầu ra & tiêu chí đạt

- [ ] Mỗi BR có loại, phát biểu kiểm thử được, ví dụ hợp lệ/vi phạm, lớp thực thi, mã lỗi, BP, nguồn.
- [ ] Không BR nào chỉ thực thi ở UI; BR CONSTRAINT có lớp DB hoặc lý do.
- [ ] Quy tắc nhiều điều kiện có decision table đủ tổ hợp.
- [ ] Mỗi BR của module đã implement có hàm mang `# BR-xxx` và test `test_br_xxx_…` pass.
- [ ] Mã lỗi có trong bảng lỗi `docs/13`, HTTP status đúng loại.

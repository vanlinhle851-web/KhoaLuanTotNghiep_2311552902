---
name: backend-service-implementation
description: Cách viết backend nghiệp vụ cho một module theo kiến trúc lớp router → schema → service/use case → domain → repository, với transaction đúng ranh giới, idempotency cho thao tác tạo/ghi tiền, optimistic locking và xử lý đồng thời, mã lỗi thống nhất, audit log, outbox cho sự kiện/job, kèm code mẫu FastAPI + SQLAlchemy 2 và test pytest đầy đủ cho một use case. Dùng khi cài đặt backend của một module ở step 06 (prompt 03), khi nối AI hoặc tính năng xuyên suốt vào service (prompt 04, 06), hoặc khi review code backend có logic trong router, thiếu transaction hay lỗi đồng thời. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Backend Service Implementation

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/03-backend-module-implementation.md` (Giai đoạn C, D, F), `04-ai-module-integration.md`, `06-cross-cutting-features.md` · Skill liên quan: `engineering-guardrails`, `business-rules-engineering`, `workflow-state-machine`, `authorization-rbac`, `api-contract-implementation`, `relational-data-modeling` (step 02)

Mục tiêu: mỗi use case là **một hàm service** đọc được như đặc tả — kiểm quyền, chống gửi trùng, mở transaction, kiểm BR, chuyển trạng thái, ghi + audit — và có test chứng minh từng dòng. Ví dụ dùng xuyên suốt: Smart Parking, use case **ghi nhận xe ra & tính phí**. Stack mẫu: FastAPI + SQLAlchemy 2 + Pydantic v2 + PostgreSQL (điều chỉnh theo `docs/09`).

## Khi nào dùng

- Cài backend cho một module trong vòng module của step 06.
- Thêm use case mới, nối kết quả AI hoặc job nền vào luồng nghiệp vụ.
- Review/sửa code có triệu chứng: logic trong router, `commit()` rải rác, lỗi khi hai người thao tác cùng lúc, gửi lại request bị tạo bản ghi trùng.

## Kiến trúc lớp

| Lớp | File | Được làm | Không được làm |
|---|---|---|---|
| Router | `router.py` | Nhận request, dependency quyền thô, gọi service, trả DTO | Query DB, kiểm BR, mở transaction |
| Schema | `schemas.py` | Kiểm cú pháp: kiểu, độ dài, định dạng | Kiểm BR nghiệp vụ (cần dữ liệu DB) |
| Service | `service.py` | Quyền chi tiết, idempotency, **transaction**, gọi domain, ghi, audit, outbox | Chứa SQL thô rải rác; trả ORM object ra ngoài |
| Domain | `domain.py` | Code thuần: value object, state machine, hàm tính BR | Import DB, FastAPI, gọi `datetime.now()` |
| Repository | `repository.py` | Truy vấn và lưu aggregate | `commit()`, quyết định nghiệp vụ |

Cấu trúc thư mục một module:

```text
app/
├── core/        db.py · security.py · audit.py · idempotency.py · outbox.py · clock.py · logging.py
├── domain/      errors.py · actor.py          ← dùng chung mọi module (mục "Code dùng chung")
└── modules/parking_session/
    ├── models.py · domain.py · repository.py · service.py · schemas.py · router.py · deps.py
tests/
├── unit/parking_session/test_fee_rules.py · test_state_machine.py
└── integration/parking_session/test_check_out_api.py
```

## Quy trình

1. Lập bảng use case của module: tên, actor, quyền, BR, SM-event, bảng đọc/ghi, có cần idempotency không, rủi ro đồng thời.
2. Viết domain thuần (state machine + hàm tính) và unit test trước.
3. Viết model + migration (theo `relational-data-modeling`), thêm cột `version` cho bảng bị cập nhật đồng thời.
4. Viết repository (chỉ truy vấn), rồi service theo **thứ tự cố định** ở mẫu dưới.
5. Viết router + schema, đăng ký exception handler map `DomainError` → envelope lỗi (xem `api-contract-implementation`).
6. Viết integration test trên PostgreSQL thật: thành công, từng BR vi phạm, quyền, idempotency, đồng thời.

## Code dùng chung (mọi module, mọi skill step 06 dùng lại)

**`app/core/errors.py`** — một họ lỗi duy nhất; lớp API map sang envelope lỗi (xem `api-contract-implementation`)
```python
class DomainError(Exception):
    http_status = 400

    def __init__(self, code: str, message: str, *, rule_id: str | None = None, **details: object) -> None:
        super().__init__(f"{code}: {message}")
        self.code, self.message, self.rule_id, self.details = code, message, rule_id, details


class BusinessRuleViolation(DomainError):      # vi phạm BR; HTTP lấy theo mã lỗi (bảng dưới)
    http_status = 422

    def __init__(self, rule_id: str, code: str, message: str, **details: object) -> None:
        super().__init__(code, message, rule_id=rule_id, **details)


class NotFoundError(DomainError):              # không tồn tại HOẶC truy cập theo id ngoài phạm vi (BR-020/021)
    http_status = 404


class ConflictError(DomainError):              # trùng, sai trạng thái, xung đột phiên bản
    http_status = 409


class PermissionDenied(DomainError):           # thiếu permission, chỉ định bãi ngoài phạm vi
    http_status = 403


# Nguồn sự thật mã lỗi → HTTP (khớp bảng lỗi docs/13); handler dùng: ERROR_HTTP_STATUS.get(e.code, e.http_status)
ERROR_HTTP_STATUS = {
    "VALIDATION_ERROR": 422, "INVALID_PLATE": 422, "INVALID_LANE": 422, "PLATE_NOT_RECOGNIZED": 422,
    "IDEMPOTENCY_KEY_REUSED": 422, "UNAUTHENTICATED": 401, "PERMISSION_DENIED": 403, "FORBIDDEN_LOT": 403,
    "PARKING_SESSION_NOT_FOUND": 404, "PARKING_LOT_NOT_FOUND": 404,
    "SESSION_ALREADY_OPEN": 409, "SUBSCRIPTION_OVERLAP": 409, "INVALID_STATE_TRANSITION": 409,
    "CONCURRENT_MODIFICATION": 409, "REQUEST_IN_PROGRESS": 409, "REVIEW_CONFLICT": 409,
    "INVALID_FILTER": 400, "INVALID_SORT": 400, "INTERNAL_ERROR": 500,
}
```

**`app/core/actor.py`** — ai đang thao tác (lấy từ token đã xác thực, xem `authorization-rbac`)
```python
@dataclass(frozen=True)
class Actor:
    user_id: UUID
    roles: frozenset[str]                     # ADMIN · LOT_STAFF · CUSTOMER · SYSTEM
    permissions: frozenset[str]               # "parking_session:check_out", …
    lot_ids: frozenset[UUID] = frozenset()    # BR-020: bãi được phân công (bảng user_lot_assignments)

    def has_scope_all(self) -> bool:
        return "ADMIN" in self.roles or "SYSTEM" in self.roles

    def can_access_lot(self, lot_id: UUID) -> bool:
        return self.has_scope_all() or lot_id in self.lot_ids
```

**`app/core/clock.py`** — mọi "bây giờ" đi qua `Clock`; chỉ được cố định thời gian khi `ENV=test` hoặc `ENV=uat`
```python
class Clock(Protocol):
    def now(self) -> datetime: ...

class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)

class FixedClock:                              # test & UAT: kịch bản "gửi 2 giờ 5 phút" chạy trong vài giây
    def __init__(self, at: datetime) -> None:
        self._at = at
    def now(self) -> datetime:
        return self._at
    def advance(self, **delta: float) -> None:
        self._at += timedelta(**delta)

def build_clock(settings: Settings) -> Clock:
    if settings.frozen_time is None:
        return SystemClock()
    if settings.env not in ("test", "uat"):
        raise RuntimeError("FROZEN_TIME chỉ được bật khi ENV=test hoặc ENV=uat")   # chặn lỡ tay ở production
    return FixedClock(datetime.fromisoformat(settings.frozen_time))
```

## Code mẫu — use case "ghi nhận xe ra & tính phí" (MOD-03)

**`domain.py`** — thuần, test không cần DB
```python
import math
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from app.core.errors import BusinessRuleViolation, ConflictError

class SessionStatus(StrEnum):      # SM-001 — đầy đủ ở skill workflow-state-machine
    PENDING_REVIEW = "PENDING_REVIEW"; ACTIVE = "ACTIVE"; AWAITING_PAYMENT = "AWAITING_PAYMENT"
    CLOSED = "CLOSED"; VOIDED = "VOIDED"

class SessionEvent(StrEnum):
    CONFIRM_PLATE = "CONFIRM_PLATE"; REQUEST_EXIT = "REQUEST_EXIT"; EXIT_WITHOUT_FEE = "EXIT_WITHOUT_FEE"
    PAYMENT_SUCCEEDED = "PAYMENT_SUCCEEDED"; PAYMENT_TIMEOUT = "PAYMENT_TIMEOUT"; VOID = "VOID"

S, E = SessionStatus, SessionEvent
_TRANSITIONS = {                   # SM-001 ParkingSession — bảng chuyển trạng thái DUY NHẤT
    (S.PENDING_REVIEW, E.CONFIRM_PLATE): S.ACTIVE,
    (S.PENDING_REVIEW, E.VOID): S.VOIDED,
    (S.ACTIVE, E.REQUEST_EXIT): S.AWAITING_PAYMENT,      # phí > 0
    (S.ACTIVE, E.EXIT_WITHOUT_FEE): S.CLOSED,           # phí = 0
    (S.ACTIVE, E.VOID): S.VOIDED,
    (S.AWAITING_PAYMENT, E.PAYMENT_SUCCEEDED): S.CLOSED,
    (S.AWAITING_PAYMENT, E.PAYMENT_TIMEOUT): S.ACTIVE,
}

def transition(current: SessionStatus, event: SessionEvent) -> SessionStatus:
    # BR-007: chỉ lượt ACTIVE mới được yêu cầu ra — REQUEST_EXIT / EXIT_WITHOUT_FEE chỉ đi từ ACTIVE
    try:
        return _TRANSITIONS[(current, event)]
    except KeyError:
        raise ConflictError("INVALID_STATE_TRANSITION", f"Không thể {event} khi lượt gửi đang {current}",
                            rule_id="BR-007", from_status=current, event=event) from None

FREE_MINUTES = 15

@dataclass(frozen=True)
class Tariff:          # rút gọn một mức giá/giờ; decision table đầy đủ (loại xe × khung giờ) ở business-rules-engineering
    hourly_rate: Decimal
    daily_cap: Decimal

def calculate_fee(entry_at: datetime, exit_at: datetime, tariff: Tariff) -> Decimal:
    # MOD-03 chưa có vé tháng; MOD-04 bổ sung BR-012 (vé tháng còn hiệu lực → 0) bằng một tham số mới + test riêng
    if exit_at < entry_at:
        raise BusinessRuleViolation("BR-005", "VALIDATION_ERROR", "Giờ ra sớm hơn giờ vào")
    minutes = (exit_at - entry_at).total_seconds() / 60
    if minutes <= FREE_MINUTES:                          # BR-010: 15 phút đầu miễn phí
        return Decimal("0")
    days, rest = divmod(math.ceil(minutes / 60), 24)     # BR-010: làm tròn lên theo giờ
    return days * tariff.daily_cap + min(rest * tariff.hourly_rate, tariff.daily_cap)  # BR-011: trần mỗi 24 giờ
```

**`models.py`** — ràng buộc DB cho BR loại CONSTRAINT + optimistic lock
```python
class ParkingSession(Base):
    __tablename__ = "parking_sessions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parking_lots.id"), index=True)
    plate_normalized: Mapped[str] = mapped_column(String(16))       # BR-001
    vehicle_type: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(20), default=SessionStatus.ACTIVE)
    entry_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    exit_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fee: Mapped[Decimal | None] = mapped_column(Numeric(12, 0))
    version: Mapped[int] = mapped_column(nullable=False)
    __mapper_args__ = {"version_id_col": version}        # UPDATE ... WHERE version = ? → xung đột = StaleDataError
    __table_args__ = (
        Index("uq_open_session_per_plate", "plate_normalized", unique=True,                       # BR-003
              postgresql_where=text("status IN ('PENDING_REVIEW', 'ACTIVE', 'AWAITING_PAYMENT')")),
        CheckConstraint("status IN ('PENDING_REVIEW','ACTIVE','AWAITING_PAYMENT','CLOSED','VOIDED')",
                        name="ck_parking_sessions_status"),
        CheckConstraint("fee IS NULL OR fee >= 0", name="ck_parking_sessions_fee_non_negative"),
        CheckConstraint("exit_at IS NULL OR exit_at >= entry_at", name="ck_parking_sessions_exit_after_entry"),
    )
```

**`service.py`** — thứ tự cố định: quyền → idempotency → transaction → BR → transition → ghi + audit
```python
class ParkingSessionService:
    def __init__(self, db: Session, repo: ParkingSessionRepository, audit: AuditLog,
                 idem: IdempotencyStore, clock: Clock):
        self.db, self.repo, self.audit, self.idem, self.clock = db, repo, audit, idem, clock

    def check_out(self, session_id: UUID, req: CheckOutRequest, actor: Actor, idem_key: str) -> CheckOutResponse:
        req_hash = self.idem.hash_request("check_out", session_id, req)
        with self.db.begin():                                                  # 1 use case = 1 transaction
            if (saved := self.idem.find(idem_key, actor.user_id)) is not None:
                return self.idem.replay(saved, req_hash, CheckOutResponse)    # khác hash → IDEMPOTENCY_KEY_REUSED
            s = self.repo.get(session_id)
            if s is None or not actor.can_access_lot(s.lot_id):                # BR-020: ngoài phạm vi → 404, không lộ tồn tại
                raise NotFoundError("PARKING_SESSION_NOT_FOUND", "Không tìm thấy lượt gửi xe")
            if req.expected_version != s.version:
                raise ConflictError("CONCURRENT_MODIFICATION", "Lượt gửi đã bị người khác cập nhật",
                                    current_version=s.version)
            exit_at = self.clock.now()
            tariff = self.repo.active_tariff(s.lot_id, s.vehicle_type, s.entry_at)   # BR-015: bảng giá hiệu lực lúc xe vào
            fee = calculate_fee(s.entry_at, exit_at, tariff)                         # BR-010, BR-011
            before = {"status": s.status, "exit_at": None, "fee": None}
            event = SessionEvent.REQUEST_EXIT if fee > 0 else SessionEvent.EXIT_WITHOUT_FEE
            s.status = transition(SessionStatus(s.status), event)                   # BR-007 · SM-001
            s.exit_at, s.fee = exit_at, fee
            self.db.flush()                                                    # version tăng; xung đột → StaleDataError
            self.audit.record(actor, "parking_session.check_out", "parking_session", s.id, before,
                              {"status": s.status, "exit_at": exit_at.isoformat(), "fee": str(fee)})
            if fee > 0:
                self.db.add(OutboxEvent.of("parking_session.payment_due", {"session_id": str(s.id)}))
            resp = CheckOutResponse.model_validate(s)
            self.idem.save(idem_key, actor.user_id, req_hash, 200, resp)
            return resp
```

**`router.py`** — mỏng
```python
router = APIRouter(prefix="/api/v1/parking-sessions", tags=["parking-sessions"])

@router.post("/{session_id}/checkout", response_model=CheckOutResponse,
             responses={c: {"model": ErrorEnvelope} for c in (401, 403, 404, 409, 422)})
def check_out(session_id: UUID, body: CheckOutRequest,
              idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
              actor: Annotated[Actor, Depends(require_permission(Perm.PARKING_SESSION_CHECK_OUT))],
              service: Annotated[ParkingSessionService, Depends(get_parking_session_service)]) -> CheckOutResponse:
    return service.check_out(session_id, body, actor, idempotency_key)
```

## Test mẫu

```python
# tests/unit/parking_session/test_fee_rules.py
T = Tariff(hourly_rate=Decimal("5000"), daily_cap=Decimal("50000"))
IN = datetime(2026, 1, 1, 8, 0, tzinfo=UTC)

@pytest.mark.parametrize("minutes, expected", [(0, 0), (15, 0), (16, 5000), (60, 5000), (61, 10000)])
def test_br_010_first_15_minutes_free_then_hourly(minutes, expected):
    assert calculate_fee(IN, IN + timedelta(minutes=minutes), T) == Decimal(expected)

@pytest.mark.parametrize("hours, expected", [(10, 50000), (24, 50000), (25, 55000), (48, 100000)])
def test_br_011_daily_cap(hours, expected):
    assert calculate_fee(IN, IN + timedelta(hours=hours), T) == Decimal(expected)

def test_br_005_exit_before_entry_rejected():
    with pytest.raises(BusinessRuleViolation) as e:
        calculate_fee(IN, IN - timedelta(minutes=1), T)
    assert (e.value.rule_id, e.value.code) == ("BR-005", "VALIDATION_ERROR")

def test_br_007_closed_session_cannot_request_exit():
    with pytest.raises(ConflictError) as e:
        transition(SessionStatus.CLOSED, SessionEvent.REQUEST_EXIT)
    assert e.value.code == "INVALID_STATE_TRANSITION"

# BR-012 (vé tháng → phí 0) được thêm và test khi làm MOD-04 — không test ở MOD-03
```

```python
# tests/integration/parking_session/test_check_out_api.py — PostgreSQL thật, transaction được commit thật
def test_br_007_check_out_requires_active_session(client, make_session, staff_headers):
    s = make_session(status="CLOSED")
    r = client.post(url(s), json=body(s), headers={**staff_headers(lot=s.lot_id), "Idempotency-Key": "k-br007-0001"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

def test_check_out_idempotent_same_key(client, make_session, staff_headers, count_audit):
    s = make_session(); h = {**staff_headers(lot=s.lot_id), "Idempotency-Key": "k-idem-0001"}
    r1, r2 = client.post(url(s), json=body(s), headers=h), client.post(url(s), json=body(s), headers=h)
    assert r1.status_code == r2.status_code == 200 and r1.json() == r2.json()
    assert count_audit(entity_id=s.id, action="parking_session.check_out") == 1

def test_br_020_staff_of_other_lot_gets_404(client, make_session, staff_headers, other_lot_id):
    s = make_session()   # truy cập theo id ngoài phạm vi → 404 (FORBIDDEN_LOT 403 chỉ dùng khi body chỉ định bãi, vd check-in)
    r = client.post(url(s), json=body(s), headers={**staff_headers(lot=other_lot_id), "Idempotency-Key": "k-br020-0001"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "PARKING_SESSION_NOT_FOUND"

def test_check_out_concurrent_only_one_wins(client, make_session, staff_headers):
    s = make_session(); hdr = staff_headers(lot=s.lot_id)
    send = lambda k: client.post(url(s), json=body(s), headers={**hdr, "Idempotency-Key": k}).status_code
    with ThreadPoolExecutor(max_workers=2) as ex:
        assert sorted(ex.map(send, ["k-race-a-01", "k-race-b-01"])) == [200, 409]
```

Test đồng thời chỉ có ý nghĩa khi mỗi request dùng **session DB riêng và commit thật**; fixture kiểu "bọc cả test trong một transaction rồi rollback" sẽ che mất lỗi đồng thời — tách nhóm test này ra và dọn dữ liệu bằng `TRUNCATE` sau test.

## Quy tắc kỹ thuật

| Chủ đề | Quy tắc |
|---|---|
| Transaction | Chỉ service mở `with db.begin():`; repository không `commit()`; audit + outbox + idempotency ghi **trong cùng transaction** với dữ liệu nghiệp vụ |
| Idempotency | Bảng `idempotency_keys(key, user_id, request_hash, status, response_body, created_at)` unique `(key, user_id)`; trùng key khác hash → 422 `IDEMPOTENCY_KEY_REUSED`; hai request trùng key chạy song song → unique chặn, trả 409 `REQUEST_IN_PROGRESS` |
| Đồng thời | Chọn theo use case: ràng buộc unique (trùng bản ghi), `version` (lost update), `SELECT … FOR UPDATE` (tuần tự bắt buộc, ví dụ cấp chỗ đỗ cuối cùng). Map `StaleDataError` → 409 `CONCURRENT_MODIFICATION`, `IntegrityError` của ràng buộc BR → mã ERR tương ứng |
| Lỗi | Chỉ ném lớp con của `DomainError` (`app/core/errors.py`) với mã có trong `docs/13`; không nuốt exception; lỗi không lường trước → 500 với `trace_id`, log đầy đủ ở server, không lộ stack trace ra client |
| Thời gian | Lưu UTC (`timestamptz`), inject `Clock` (`FixedClock` chỉ khi `ENV=test`/`uat`); quy đổi múi giờ ở lớp trình bày/báo cáo |
| Tiền | `Decimal`/`Numeric`, không `float`; quy định làm tròn trong BR |
| Logging | JSON log có `trace_id`, `user_id`, `use_case`, `duration_ms`; không log mật khẩu, token, dữ liệu cá nhân thô |
| Audit | Mọi thao tác ghi quan trọng: ai, khi nào, hành động, thực thể, trước/sau; không sửa/xoá được qua API |
| Sự kiện/job | Ghi `outbox_events` trong transaction; worker đọc outbox gửi thông báo/job (xem `async-jobs-integrations`) |
| Hiệu năng | Không query trong vòng lặp (N+1) — dùng `selectinload`/join; danh sách luôn phân trang |

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Router gọi `db.query(...)` và kiểm `if session.status != "ACTIVE"` | Router gọi service; BR nằm trong domain/service có mã BR |
| `db.commit()` trong repository, trong vòng lặp | Một `with db.begin()` cho cả use case |
| Kiểm "biển số đã có phiên ACTIVE chưa" bằng SELECT rồi INSERT | Partial unique index (BR-003) + bắt `IntegrityError` |
| Gán `s.status = "CLOSED"` ở bất kỳ đâu | `s.status = transition(...)` — mọi phép gán trạng thái đi qua bảng SM-001 |
| `except Exception: pass` hoặc trả 200 kèm `{"success": false}` | Ném lỗi họ `DomainError` có mã; status code đúng ngữ nghĩa |
| Integration test dùng SQLite thay PostgreSQL | PostgreSQL thật (Docker/testcontainers) vì partial index, `FOR UPDATE`, `timestamptz` |
| Tính phí bằng `float`, `datetime.now()` trong domain | `Decimal`, thời gian truyền vào từ `clock` |

## Đầu ra & tiêu chí đạt

- [ ] Mỗi use case có một hàm service theo thứ tự quyền → idempotency → transaction → BR → transition → ghi + audit.
- [ ] Domain thuần, có unit test theo mã BR, chạy không cần DB.
- [ ] Ràng buộc DB cho mọi BR loại CONSTRAINT; cột `version` cho bảng bị cập nhật đồng thời.
- [ ] Lỗi map về mã ERR thống nhất; không có `commit()` ngoài service; không có logic trong router.
- [ ] Integration test trên PostgreSQL thật gồm: thành công, từng BR vi phạm, quyền, idempotency, đồng thời.
- [ ] Audit log và outbox ghi cùng transaction với dữ liệu nghiệp vụ.

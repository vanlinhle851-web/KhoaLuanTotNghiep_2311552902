---
name: workflow-state-machine
description: Thiết kế và cài đặt máy trạng thái SM-xxx cho vòng đời thực thể nghiệp vụ — trạng thái, sự kiện, guard gắn BR, side effect, trạng thái kết thúc, chuyển theo thời gian, bảng chuyển và sơ đồ Mermaid stateDiagram, cài đặt bằng enum cộng bảng transition cộng một hàm transition duy nhất có khoá lạc quan và lịch sử chuyển trạng thái, cùng test mọi cặp trạng thái và sự kiện. Dùng khi viết docs/business/STATE_MACHINES.md, khi implement thay đổi status của đơn, lượt, thanh toán, vé, yêu cầu duyệt, hoặc khi phát hiện code gán cột status trực tiếp ở nhiều nơi. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Workflow State Machine

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/01-business-analysis.md` (giai đoạn E), `prompts/03-backend-module-implementation.md` · Skill liên quan: `engineering-guardrails`, `business-rules-engineering`, `authorization-rbac`, `backend-service-implementation`

Luật vàng: **cột `status` chỉ được đổi ở một chỗ** — hàm transition của SM — và mỗi lần đổi đều kiểm guard, tăng version, ghi lịch sử.

## Khi nào dùng

- Thực thể có cột `status`/`state`, hoặc người dùng mô tả bằng "đang…", "đã…", "chờ…", "bị huỷ".
- Có nhiều cờ boolean cùng mô tả một vòng đời (`is_paid`, `is_closed`, `is_cancelled`) → gộp thành một SM.
- Có hành động phụ thuộc trạng thái ("chỉ được huỷ khi chưa thanh toán").
- Có chuyển trạng thái theo thời gian (hết hạn, timeout).

## Đầu vào cần có

`BUSINESS_PROCESSES.md` (bước nào đổi trạng thái), `BUSINESS_RULES.md` (guard), `PERMISSION_MATRIX.md` (ai được bắn sự kiện), cột status trong `docs/database/`.

## Quy trình

1. **Liệt kê trạng thái** bằng tính từ/quá khứ phân từ (`ACTIVE`, `CLOSED`), không bằng động từ. Đánh dấu trạng thái **kết thúc** (không có đường ra). Huỷ là một trạng thái kết thúc, **không xoá bản ghi**.
2. **Liệt kê sự kiện** bằng động từ mệnh lệnh (`REQUEST_EXIT`, `PAYMENT_SUCCEEDED`). Một sự kiện có thể hợp lệ ở nhiều trạng thái nguồn.
3. **Bảng chuyển**: mỗi dòng `từ → sự kiện → đến`, guard (mã BR), actor/quyền, side effect (sự kiện phát ra, thông báo, job), có audit không. Một cặp (trạng thái, sự kiện) chỉ dẫn tới **một** trạng thái đích; cần rẽ nhánh theo điều kiện → tách thành hai sự kiện và để service chọn sự kiện.
4. **Mặc định từ chối**: mọi cặp không có trong bảng là không hợp lệ → `INVALID_STATE_TRANSITION` (409).
5. **Chuyển theo thời gian**: sự kiện do scheduler bắn (`PAYMENT_TIMEOUT`), ghi rõ chu kỳ quét và điều kiện; job phải idempotent.
6. **Trạng thái khởi tạo** do factory tạo (có thể phụ thuộc điều kiện, ví dụ confidence AI), không phải một transition.
7. **Đồng thời**: mọi transition dùng khoá lạc quan (`version`); client gửi `expected_version`, lệch → `CONCURRENT_MODIFICATION` (409).
8. **Sơ đồ** `stateDiagram-v2` trong `STATE_MACHINES.md`, khớp từng dòng bảng chuyển.
9. **Implement** theo code mẫu; **test** mọi cặp (trạng thái, sự kiện) bằng `itertools.product`.

## Mẫu — `STATE_MACHINES.md`

````markdown
## SM-001 · Vòng đời lượt gửi xe (`ParkingSession.status`)

**Trạng thái:** `PENDING_REVIEW` (chờ nhân viên xác nhận biển số) · `ACTIVE` (xe trong bãi) · `AWAITING_PAYMENT` (đã tính phí, chờ trả) · `CLOSED` *(kết thúc)* · `VOIDED` *(kết thúc)*

**Khởi tạo** (factory `record_entry`, không phải transition): BR-030 confidence ≥ 0.90 → `ACTIVE`; BR-031 0.60 ≤ confidence < 0.90 → `PENDING_REVIEW`; BR-032 confidence < 0.60 hoặc model lỗi/quá thời gian → nhân viên nhập tay biển số rồi tạo `ACTIVE`. Mọi nhánh đều kiểm BR-003 trước khi tạo.

| Từ | Sự kiện | Đến | Guard | Actor / quyền | Side effect | Audit |
|---|---|---|---|---|---|---|
| PENDING_REVIEW | CONFIRM_PLATE | ACTIVE | BR-003, BR-020 | `LOT_STAFF` của bãi · `parking_session:confirm_plate` | Lưu nhãn đã sửa cho tập dữ liệu cải thiện model | Có |
| PENDING_REVIEW | VOID | VOIDED | BR-035 (`ADMIN` + lý do) | `ADMIN` · `parking_session:void` | — | Có |
| ACTIVE | REQUEST_EXIT | AWAITING_PAYMENT | BR-007; phí > 0 (BR-010, BR-011) | `SYSTEM` (cổng LPR), `LOT_STAFF` · `parking_session:check_out` | Tạo yêu cầu thanh toán (SM-002 `PENDING`) | Không |
| ACTIVE | EXIT_WITHOUT_FEE | CLOSED | BR-007; phí = 0 (15 phút đầu theo BR-010, hoặc vé tháng BR-012 khi có MOD-04) | `SYSTEM` (cổng LPR), `LOT_STAFF` · `parking_session:check_out` | Mở barrier | Không |
| ACTIVE | VOID | VOIDED | BR-035 (`ADMIN` + lý do) | `ADMIN` · `parking_session:void` | — | Có |
| AWAITING_PAYMENT | PAYMENT_SUCCEEDED | CLOSED | Thanh toán SM-002 `SUCCEEDED`, số tiền khớp phí | `SYSTEM` (cổng thanh toán), `LOT_STAFF` thu tiền mặt (BR-036) | Mở barrier, phát `SessionClosed` | Có |
| AWAITING_PAYMENT | PAYMENT_TIMEOUT | ACTIVE | BR-024: quá 15 phút chưa thanh toán | `SYSTEM` (scheduler mỗi phút) | Yêu cầu thanh toán → SM-002 `EXPIRED` | Không |

```mermaid
stateDiagram-v2
    [*] --> ACTIVE : RECORD_ENTRY [BR-030 conf ≥ 0.90 hoặc nhập tay BR-032]
    [*] --> PENDING_REVIEW : RECORD_ENTRY [BR-031 0.60 ≤ conf < 0.90]
    PENDING_REVIEW --> ACTIVE : CONFIRM_PLATE
    PENDING_REVIEW --> VOIDED : VOID [ADMIN, BR-035]
    ACTIVE --> AWAITING_PAYMENT : REQUEST_EXIT [phí > 0]
    ACTIVE --> CLOSED : EXIT_WITHOUT_FEE [phí = 0]
    ACTIVE --> VOIDED : VOID [ADMIN, BR-035]
    AWAITING_PAYMENT --> CLOSED : PAYMENT_SUCCEEDED
    AWAITING_PAYMENT --> ACTIVE : PAYMENT_TIMEOUT [BR-024]
    CLOSED --> [*]
    VOIDED --> [*]
```
````

## Code mẫu (Python 3.11+, SQLAlchemy 2; điều chỉnh theo stack trong `docs/09`)

```python
# app/modules/parking_session/domain.py  — thuần domain, không I/O
from enum import StrEnum  # Python < 3.11: class X(str, Enum)

from app.core.errors import BusinessRuleViolation


class SessionStatus(StrEnum):
    PENDING_REVIEW = "PENDING_REVIEW"
    ACTIVE = "ACTIVE"
    AWAITING_PAYMENT = "AWAITING_PAYMENT"
    CLOSED = "CLOSED"
    VOIDED = "VOIDED"


class SessionEvent(StrEnum):
    CONFIRM_PLATE = "CONFIRM_PLATE"
    REQUEST_EXIT = "REQUEST_EXIT"
    EXIT_WITHOUT_FEE = "EXIT_WITHOUT_FEE"
    PAYMENT_SUCCEEDED = "PAYMENT_SUCCEEDED"
    PAYMENT_TIMEOUT = "PAYMENT_TIMEOUT"
    VOID = "VOID"


S, E = SessionStatus, SessionEvent
TRANSITIONS: dict[tuple[SessionStatus, SessionEvent], SessionStatus] = {   # SM-001, khớp bảng trong STATE_MACHINES.md
    (S.PENDING_REVIEW, E.CONFIRM_PLATE): S.ACTIVE,
    (S.PENDING_REVIEW, E.VOID): S.VOIDED,
    (S.ACTIVE, E.REQUEST_EXIT): S.AWAITING_PAYMENT,
    (S.ACTIVE, E.EXIT_WITHOUT_FEE): S.CLOSED,
    (S.ACTIVE, E.VOID): S.VOIDED,
    (S.AWAITING_PAYMENT, E.PAYMENT_SUCCEEDED): S.CLOSED,
    (S.AWAITING_PAYMENT, E.PAYMENT_TIMEOUT): S.ACTIVE,
}
TERMINAL = frozenset({S.CLOSED, S.VOIDED})


class InvalidTransition(BusinessRuleViolation):
    pass


def next_status(current: SessionStatus, event: SessionEvent) -> SessionStatus:
    """SM-001: trạng thái đích, hoặc InvalidTransition nếu cặp không có trong bảng."""
    try:
        return TRANSITIONS[(current, event)]
    except KeyError:
        raise InvalidTransition("SM-001", "INVALID_STATE_TRANSITION",
                                f"Không thể {event} khi lượt gửi đang {current}",
                                current=current, event=event) from None
```

```python
# app/modules/parking_session/models.py
class ParkingSession(Base):
    __tablename__ = "parking_sessions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING_REVIEW','ACTIVE','AWAITING_PAYMENT','CLOSED','VOIDED')",
            name="ck_parking_sessions_status",
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    plate_normalized: Mapped[str] = mapped_column(String(16), index=True)
    status: Mapped[str] = mapped_column(String(32))
    version: Mapped[int] = mapped_column(nullable=False)
    __mapper_args__ = {"version_id_col": version}   # UPDATE … WHERE version = :cũ, tự tăng version


class SessionTransition(Base):                      # lịch sử chuyển trạng thái, chỉ thêm
    __tablename__ = "session_transitions"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parking_sessions.id"), index=True)
    from_status: Mapped[str] = mapped_column(String(32))
    to_status: Mapped[str] = mapped_column(String(32))
    event: Mapped[str] = mapped_column(String(32))
    actor_id: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
```

```python
# app/modules/parking_session/service.py  — nơi DUY NHẤT gán ParkingSession.status
def apply_event(db: Session, session_id: uuid.UUID, event: SessionEvent, *, actor: Actor,
                expected_version: int, reason: str | None = None) -> ParkingSession:
    ps = db.get(ParkingSession, session_id)
    if ps is None:
        raise NotFoundError("PARKING_SESSION_NOT_FOUND")
    if ps.version != expected_version:              # client đang nhìn bản cũ
        raise ConflictError("CONCURRENT_MODIFICATION", current_version=ps.version)
    check_guards(ps, event, actor, reason=reason)    # quyền (authorization-rbac) + BR-003/BR-020/BR-035/…
    old = SessionStatus(ps.status)
    ps.status = next_status(old, event)
    db.add(SessionTransition(session_id=ps.id, from_status=old, to_status=ps.status,
                             event=event, actor_id=actor.id, reason=reason))
    db.flush()                                       # StaleDataError nếu có transaction khác đổi trước
    emit_side_effects(db, ps, event)                 # ghi outbox: mở barrier, thông báo… (cùng transaction)
    return ps
```

Lớp API map `StaleDataError` và `ConflictError` → 409 `CONCURRENT_MODIFICATION`; `InvalidTransition` → 409 `INVALID_STATE_TRANSITION`. `NotFoundError`, `ConflictError`, `Actor` định nghĩa trong `app/core/errors.py` / `app/core/actor.py` (xem `backend-service-implementation`); `check_guards` gọi policy quyền + BR, `emit_side_effects` ghi `outbox_events`. Commit do unit of work ở ranh giới request (xem `backend-service-implementation`).

## Test mẫu (pytest)

```python
import itertools

import pytest

from app.modules.parking_session.domain import (TERMINAL, TRANSITIONS, InvalidTransition,
                                              SessionEvent, SessionStatus, next_status)

ALL_PAIRS = list(itertools.product(SessionStatus, SessionEvent))


@pytest.mark.parametrize(("state", "event"), [p for p in ALL_PAIRS if p in TRANSITIONS])
def test_sm_001_valid_transitions(state, event):
    assert next_status(state, event) == TRANSITIONS[(state, event)]


@pytest.mark.parametrize(("state", "event"), [p for p in ALL_PAIRS if p not in TRANSITIONS])
def test_sm_001_invalid_transitions_rejected(state, event):
    with pytest.raises(InvalidTransition):
        next_status(state, event)


def test_sm_001_terminal_states_have_no_outgoing_transition():
    assert all(src not in TERMINAL for (src, _event) in TRANSITIONS)


def test_sm_001_concurrent_modification_conflict(session_factory, active_session, lot_staff, admin):
    with session_factory() as a, session_factory() as b:
        apply_event(a, active_session.id, SessionEvent.REQUEST_EXIT, actor=lot_staff, expected_version=1)
        a.commit()
        with pytest.raises(ConflictError):
            apply_event(b, active_session.id, SessionEvent.VOID, actor=admin,
                        expected_version=1, reason="ghi nhầm")
```

Thêm test integration cho guard: `test_br_035_lot_staff_cannot_void_session` (403 `PERMISSION_DENIED`), `test_br_003_confirm_plate_rejected_when_plate_has_open_session` (409 `SESSION_ALREADY_OPEN`), `test_br_020_lot_staff_cannot_confirm_plate_of_other_lot` (404/403 theo quy ước lỗi).

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `session.status = "CLOSED"` ở router, job, service khác nhau | Chỉ `apply_event` gán status; grep `\.status =` để kiểm |
| Nhiều cờ `is_paid`, `is_closed` | Một cột `status` + CHECK constraint |
| `UPDATE … SET status` trực tiếp trong SQL/migration dữ liệu | Đi qua service hoặc migration có ghi lịch sử, ghi rõ trong ADR |
| Xoá bản ghi khi huỷ | Trạng thái kết thúc `VOIDED` + lý do |
| Không có `version` → hai nhân viên ghi đè nhau | Khoá lạc quan + `expected_version` từ client |
| Frontend tự quyết nút nào bấm được rồi gửi status mới | Frontend gửi **sự kiện**; server trả trạng thái + danh sách sự kiện hợp lệ |
| Job timeout chạy hai lần tạo hai side effect | Job idempotent, chỉ bắn sự kiện khi trạng thái còn phù hợp |

## Đầu ra & tiêu chí đạt

- [ ] Mỗi SM có danh sách trạng thái (đánh dấu kết thúc), sự kiện, bảng chuyển với guard/actor/side effect/audit, sơ đồ khớp bảng.
- [ ] Không trạng thái mồ côi; không cặp (trạng thái, sự kiện) nào dẫn tới hai đích.
- [ ] Code có enum + bảng transition + một hàm áp sự kiện duy nhất; DB có CHECK constraint và cột `version`.
- [ ] Mỗi transition ghi lịch sử (từ, đến, sự kiện, ai, khi nào, lý do).
- [ ] Test phủ mọi cặp (trạng thái, sự kiện) và có test xung đột đồng thời.

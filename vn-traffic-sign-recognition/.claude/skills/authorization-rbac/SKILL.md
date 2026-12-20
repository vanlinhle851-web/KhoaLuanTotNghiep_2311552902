---
name: authorization-rbac
description: Thiết kế và cài đặt phân quyền theo vai trò (RBAC) kèm điều kiện theo dòng dữ liệu (row-level scope) cho hệ thống nghiệp vụ — ma trận quyền role × action × điều kiện, kiểm tra tập trung ở server bằng dependency và policy, lọc truy vấn theo phạm vi, seed vai trò mặc định, test tự động toàn bộ ma trận (401/403/cho phép), audit thao tác nhạy cảm; UI theo quyền chỉ là tiện ích. Dùng khi viết PERMISSION_MATRIX.md, làm module IAM, thêm endpoint hoặc màn hình mới, hoặc rà lỗ hổng truy cập dữ liệu người khác. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Authorization & RBAC

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/01-business-analysis.md` (PERMISSION_MATRIX), `03-backend-module-implementation.md` (kiểm tra ở server), `05-frontend-module-implementation.md` (UI theo quyền), `06-cross-cutting-features.md` (quản trị vai trò, nhật ký), `07-business-logic-end-to-end.md` (Phase 7 — rà quyền toàn hệ thống) · Skill liên quan: `engineering-guardrails`, `backend-service-implementation`, `api-contract-implementation`, `security-privacy-audit` (step 07)

Nguyên tắc số một: **server quyết định, client chỉ hiển thị.** Ẩn nút trên giao diện không phải là phân quyền.

## Khi nào dùng

- Viết `docs/business/PERMISSION_MATRIX.md` (prompt 01).
- Làm module IAM (thường là MOD-01) và mỗi khi thêm endpoint, màn hình, báo cáo mới.
- Rà lỗi IDOR: người dùng đổi `id` trên URL và xem được dữ liệu không thuộc phạm vi của mình.

## Khái niệm dùng thống nhất

| Khái niệm | Định nghĩa | Ví dụ Smart Parking |
|---|---|---|
| Role | Nhóm trách nhiệm nghiệp vụ | `ADMIN`, `LOT_STAFF` (nhân viên bãi), `CUSTOMER`, `SYSTEM` (cổng camera LPR, job) |
| Permission | `resource:action` — đơn vị kiểm tra trong code | `parking_session:check_in`, `pricing:manage`, `report:revenue_view` |
| Scope (row-level) | Điều kiện giới hạn dòng dữ liệu được thao tác | `LOT_STAFF` chỉ thao tác bãi được phân công (BR-020); `CUSTOMER` chỉ thấy lượt gửi, vé tháng, thanh toán của mình (BR-021) |
| Ownership | Người tạo/sở hữu bản ghi | CUSTOMER sở hữu `subscription` của mình |

Code kiểm tra **permission**, không kiểm tra tên role. Role chỉ là cách gom permission.

## Quy trình

1. **Liệt kê action** từ BP (mỗi bước có người thao tác) và từ endpoint `docs/13` — mỗi endpoint ghi được thành ít nhất một permission.
2. **Lập ma trận** role × permission × scope theo mẫu bên dưới. Mặc định **từ chối**; chỉ mở những ô có căn cứ nghiệp vụ (ghi nguồn BP/BR).
3. **Xác định scope** cho từng ô cho phép: `ALL`, `ASSIGNED_LOTS`, `OWN`, `NONE`.
4. **Mô hình dữ liệu**: `roles`, `permissions`, `role_permissions`, `user_roles`, và bảng phạm vi nghiệp vụ (ví dụ `user_lot_assignments`). Permission là danh mục cố định trong code; quan hệ role–permission seed từ code.
5. **Kiểm tra ở server** bằng một dependency duy nhất `require_permission(...)` cho mọi endpoint không công khai, và policy row-level trong service/query.
6. **Seed** vai trò mặc định bằng script idempotent (chạy lại không nhân bản).
7. **Test toàn bộ ma trận** tự động + test "không có endpoint nào thiếu kiểm quyền".
8. **UI theo quyền**: ẩn/khoá nút và route dựa trên danh sách permission server trả về.
9. **Audit** thao tác nhạy cảm (đổi bảng giá, sửa biển số thủ công, hoàn tiền, đổi vai trò).

## Mẫu `docs/business/PERMISSION_MATRIX.md`

```markdown
# PERMISSION MATRIX — Smart Parking

> Mặc định: TỪ CHỐI. Ký hiệu: ✔ ALL = mọi dữ liệu · ✔ LOTS = bãi được phân công · ✔ OWN = của chính mình · ✘ = không
> Nguồn sự thật trong code: app/core/permissions.py (phải khớp bảng này — có test kiểm tra)

| Permission | Mô tả | ADMIN | LOT_STAFF | CUSTOMER | SYSTEM | Nguồn | Module |
|---|---|:-:|:-:|:-:|:-:|---|---|
| parking_session:check_in | Ghi nhận xe vào | ✔ ALL | ✔ LOTS | ✘ | ✔ ALL | BP-001, BR-020 | MOD-03 |
| parking_session:check_out | Ghi nhận xe ra & tính phí | ✔ ALL | ✔ LOTS | ✘ | ✔ ALL | BP-002, BR-007 | MOD-03 |
| parking_session:confirm_plate | Xác nhận/sửa biển số khi AI không chắc | ✔ ALL | ✔ LOTS | ✘ | ✘ | BR-031 | MOD-03 |
| parking_session:void | Huỷ lượt gửi (bắt buộc lý do) | ✔ ALL | ✘ | ✘ | ✘ | BR-035 | MOD-03 |
| parking_session:read | Xem lượt gửi | ✔ ALL | ✔ LOTS | ✔ OWN | ✘ | BR-020, BR-021 | MOD-03 |
| pricing:manage | Tạo/sửa bảng giá | ✔ ALL | ✘ | ✘ | ✘ | BR-042 | MOD-02 |
| subscription:manage | Tạo/gia hạn vé tháng | ✔ ALL | ✔ LOTS | ✘ | ✘ | BR-040 | MOD-04 |
| payment:confirm_cash | Xác nhận đã thu tiền mặt | ✘ | ✔ LOTS | ✘ | ✘ | BR-036 | MOD-05 |
| report:revenue_view | Xem doanh thu | ✔ ALL | ✔ LOTS | ✘ | ✘ | RM-001 | MOD-06 |
| audit:read | Xem nhật ký audit | ✔ ALL | ✘ | ✘ | ✘ | — | MOD-01 |
| user:manage | Quản lý người dùng, gán vai trò, phân công bãi | ✔ ALL | ✘ | ✘ | ✘ | — | MOD-01 |

## Thao tác nhạy cảm (bắt buộc audit)
parking_session:confirm_plate, parking_session:void, pricing:manage, payment:confirm_cash, user:manage

## Quyết định — mã lỗi khi bị chặn (ADR-0xx)
- Chưa đăng nhập / token hết hạn → 401 `UNAUTHENTICATED`.
- Vai trò không có permission → 403 `PERMISSION_DENIED`.
- Thao tác **chỉ định rõ** một bãi ngoài phạm vi (ví dụ `lot_id` trong body check-in) → 403 `FORBIDDEN_LOT` (BR-020, BR-036).
- Truy cập **theo id** một bản ghi ngoài phạm vi → 404 `<RESOURCE>_NOT_FOUND` (ví dụ `PARKING_SESSION_NOT_FOUND`), không lộ sự tồn tại.
```

## Code mẫu (FastAPI — điều chỉnh theo stack trong docs/09)

```python
# app/core/permissions.py — danh mục permission + ánh xạ role (nguồn sự thật trong code)
from enum import StrEnum

class Perm(StrEnum):
    PARKING_SESSION_READ = "parking_session:read"
    PARKING_SESSION_CHECK_IN = "parking_session:check_in"
    PARKING_SESSION_CHECK_OUT = "parking_session:check_out"
    PARKING_SESSION_CONFIRM_PLATE = "parking_session:confirm_plate"
    PARKING_SESSION_VOID = "parking_session:void"
    PAYMENT_CONFIRM_CASH = "payment:confirm_cash"
    SUBSCRIPTION_MANAGE = "subscription:manage"
    PRICING_MANAGE = "pricing:manage"
    REPORT_REVENUE_VIEW = "report:revenue_view"
    AUDIT_READ = "audit:read"
    USER_MANAGE = "user:manage"

ROLE_PERMISSIONS: dict[str, set[Perm]] = {
    "ADMIN": set(Perm) - {Perm.PAYMENT_CONFIRM_CASH},          # BR-036: chỉ LOT_STAFF thu tiền mặt
    "LOT_STAFF": {Perm.PARKING_SESSION_READ, Perm.PARKING_SESSION_CHECK_IN, Perm.PARKING_SESSION_CHECK_OUT,
                  Perm.PARKING_SESSION_CONFIRM_PLATE, Perm.PAYMENT_CONFIRM_CASH, Perm.SUBSCRIPTION_MANAGE,
                  Perm.REPORT_REVENUE_VIEW},
    "CUSTOMER": {Perm.PARKING_SESSION_READ},
    "SYSTEM": {Perm.PARKING_SESSION_CHECK_IN, Perm.PARKING_SESSION_CHECK_OUT},
}
```

```python
# app/core/authz.py
from fastapi import Depends
from app.core.actor import Actor                       # định nghĩa ở backend-service-implementation
from app.core.errors import PermissionDenied
from app.core.security import get_current_actor          # ném 401 UNAUTHENTICATED nếu thiếu/sai token

def require_permission(perm: Perm):
    def dependency(actor: Actor = Depends(get_current_actor)) -> Actor:
        if perm not in actor.permissions:
            raise PermissionDenied("PERMISSION_DENIED", f"Thiếu quyền {perm}")
        return actor
    dependency.required_permission = perm          # để test quét route
    return dependency
```

```python
# app/modules/parking_session/policies.py — row-level scope
from sqlalchemy import Select
from app.modules.parking_session.models import ParkingSession

def ensure_lot_access(actor: Actor, lot_id: UUID) -> None:
    """BR-020: LOT_STAFF chỉ thao tác trên bãi được phân công — dùng khi request CHỈ ĐỊNH bãi (body check-in)."""
    if not actor.can_access_lot(lot_id):
        raise PermissionDenied("FORBIDDEN_LOT", "Bạn không phụ trách bãi này", rule_id="BR-020")

def scope_sessions(stmt: Select, actor: Actor) -> Select:
    """BR-020, BR-021: lọc theo phạm vi. Bản ghi ngoài phạm vi coi như không tồn tại → 404 khi truy cập theo id."""
    if actor.has_scope_all():
        return stmt
    if "CUSTOMER" in actor.roles:
        return stmt.where(ParkingSession.customer_id == actor.user_id)
    return stmt.where(ParkingSession.lot_id.in_(actor.lot_ids))
```

```python
# app/modules/parking_session/router.py
@router.post("", status_code=201)                    # POST /api/v1/parking-sessions = ghi nhận xe vào
def check_in(body: CheckInIn, actor: Actor = Depends(require_permission(Perm.PARKING_SESSION_CHECK_IN)),
             svc: ParkingSessionService = Depends(get_service)) -> SessionOut:
    return svc.check_in(body, actor=actor)      # service gọi ensure_lot_access(actor, body.lot_id) → 403 FORBIDDEN_LOT
```

Danh sách (`GET`) **luôn** đi qua `scope_sessions(...)` — đây là chỗ hay bị quên nhất.

## Seed vai trò (idempotent)

```python
# scripts/seed_roles.py — chạy lại bao nhiêu lần cũng ra cùng kết quả
def seed_roles(session) -> None:
    for role_name, perms in ROLE_PERMISSIONS.items():
        role = session.scalar(select(Role).where(Role.name == role_name)) or Role(name=role_name)
        session.add(role)
        role.permissions = [get_or_create_permission(session, p) for p in sorted(perms)]
    session.commit()
```

Tài khoản ADMIN đầu tiên tạo bằng lệnh CLI đọc mật khẩu từ biến môi trường, **không** hardcode trong seed.

## Test ma trận quyền

```python
# tests/integration/test_permission_matrix.py
import pytest

ALLOW, DENY = "ALLOW", "DENY"
CASES = [
    # (role, method, path, expected) — {id} được fixture thay bằng bản ghi seed thuộc bãi của role
    ("ADMIN",     "POST", "/api/v1/pricing-rules", ALLOW),
    ("LOT_STAFF", "POST", "/api/v1/pricing-rules", DENY),          # BR-042
    ("CUSTOMER",  "POST", "/api/v1/pricing-rules", DENY),
    ("LOT_STAFF", "POST", "/api/v1/parking-sessions", ALLOW),
    ("CUSTOMER",  "POST", "/api/v1/parking-sessions", DENY),
    ("LOT_STAFF", "POST", "/api/v1/parking-sessions/{id}/void", DENY),   # BR-035
    ("ADMIN",     "POST", "/api/v1/payments/{id}/confirm-cash", DENY),   # BR-036
]

@pytest.mark.parametrize("role,method,path,expected", CASES)
def test_permission_matrix(client, auth_headers, valid_payload, role, method, path, expected):
    resp = client.request(method, path, headers=auth_headers(role), json=valid_payload(method, path))
    if expected == DENY:
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "PERMISSION_DENIED"
    else:
        assert resp.status_code not in (401, 403)

@pytest.mark.parametrize("method,path", [(m, p) for _, m, p, _ in CASES])
def test_requires_authentication(client, method, path):
    assert client.request(method, path).status_code == 401

def test_br_020_lot_staff_cannot_see_other_lot(client, auth_headers, session_in_lot):
    other = session_in_lot(lot_id=99)                       # bãi không được phân công
    resp = client.get(f"/api/v1/parking-sessions/{other.id}", headers=auth_headers("LOT_STAFF", lots=[1]))
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "PARKING_SESSION_NOT_FOUND"

def test_br_020_check_in_at_unassigned_lot_forbidden(client, auth_headers, check_in_payload):
    resp = client.post("/api/v1/parking-sessions", json=check_in_payload(lot_id=99),
                       headers=auth_headers("LOT_STAFF", lots=[1]))
    assert resp.status_code == 403 and resp.json()["error"]["code"] == "FORBIDDEN_LOT"

def test_every_private_route_declares_permission(app):
    public = {"/api/v1/auth/login", "/health", "/docs", "/openapi.json"}
    missing = [r.path for r in app.routes
               if getattr(r, "path", None) not in public and not _has_permission_dependency(r)]
    assert missing == [], f"Endpoint thiếu require_permission: {missing}"

def test_matrix_doc_matches_code():
    doc_perms = parse_permission_matrix("docs/business/PERMISSION_MATRIX.md")
    assert doc_perms == {r: {p.value for p in ps} for r, ps in ROLE_PERMISSIONS.items()}
```

Sinh `CASES` từ `ROLE_PERMISSIONS` × danh sách endpoint khi dự án lớn, để ma trận và test không lệch nhau.

## UI theo quyền (tiện ích, không phải bảo mật)

- Sau đăng nhập, server trả `permissions: string[]` và `lot_ids`; frontend có helper `can("pricing:manage")`. Trang chi tiết dùng thêm `allowed_actions` do server tính theo SM + quyền.
- Route guard chuyển về trang 403 khi thiếu quyền; nút không đủ quyền thì **ẩn** (hành động phá huỷ) hoặc **khoá kèm tooltip** (để người dùng biết tính năng tồn tại).
- Dù UI đã ẩn, server vẫn phải trả 403 — test ở trên chứng minh điều đó.

## Audit thao tác nhạy cảm

Ghi `audit_logs(actor_id, action, resource_type, resource_id, before, after, ip, trace_id, created_at)` trong **cùng transaction** với thao tác. Đổi vai trò của chính mình phải bị chặn (BR riêng) để tránh tự nâng quyền.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `if user.role == "admin"` rải khắp code | Kiểm permission qua `require_permission` + policy tập trung |
| Tin role/permission gửi từ client | Lấy từ token/phiên đã xác thực và DB |
| Chỉ ẩn nút trên UI | Server trả 403; có test |
| Kiểm quyền endpoint chi tiết, quên endpoint danh sách | `GET` danh sách luôn qua hàm scope |
| Trả 403 cho bản ghi ngoài phạm vi khi truy cập theo id, lộ sự tồn tại | Trả 404 `<RESOURCE>_NOT_FOUND`; 403 `FORBIDDEN_LOT` chỉ khi request chỉ định rõ bãi |
| Ma trận chỉ nằm trong tài liệu | Code là nguồn sự thật, test đối chiếu tài liệu |
| Seed tạo admin với mật khẩu cố định | CLI tạo admin, mật khẩu từ biến môi trường |
| Không audit đổi bảng giá / hoàn tiền | Audit trong cùng transaction |

## Đầu ra & tiêu chí đạt

- [ ] `PERMISSION_MATRIX.md` đủ mọi action của mọi BP và endpoint, có scope và nguồn.
- [ ] `Perm` + `ROLE_PERMISSIONS` trong code khớp tài liệu (có test).
- [ ] Mọi endpoint không công khai có `require_permission` (có test quét route).
- [ ] Mọi truy vấn danh sách/chi tiết áp scope row-level; test IDOR pass.
- [ ] Test ma trận role × endpoint (401 / 403 / cho phép) pass.
- [ ] Seed vai trò idempotent; không có mật khẩu trong code.
- [ ] Thao tác nhạy cảm có audit log.

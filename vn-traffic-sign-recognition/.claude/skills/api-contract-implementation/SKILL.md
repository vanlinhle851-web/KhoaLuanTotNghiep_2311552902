---
name: api-contract-implementation
description: Chuẩn thiết kế và cài đặt API nghiệp vụ theo hợp đồng — quy ước endpoint và status code, envelope lỗi thống nhất kèm mã lỗi, phân trang offset/cursor, lọc/sắp xếp/tìm kiếm theo whitelist, idempotency header, kiểm soát cập nhật đồng thời, versioning, giữ OpenAPI làm hợp đồng (xuất, so khác biệt, contract test) đồng bộ với docs/13, và sinh API client TypeScript có kiểu cho frontend. Dùng khi viết router/schema cho một module ở step 06 (prompt 03), khi frontend nối API (prompt 05), khi thêm hoặc đổi endpoint, mã lỗi, hay khi OpenAPI lệch với docs/13. Thuộc step 06 · Triển khai nghiệp vụ.
---

# API Contract Implementation

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/03-backend-module-implementation.md` (Giai đoạn E, G), `05-frontend-module-implementation.md` (API client có kiểu), `06-cross-cutting-features.md` (endpoint mới: báo cáo, file, import/export) · Skill liên quan: `engineering-guardrails`, `backend-service-implementation`, `authorization-rbac`, `frontend-ui-engineering`

API là **hợp đồng** giữa backend, frontend, AI service và test. Hợp đồng có hai bản phải luôn khớp: bản cho người đọc (`docs/13_api_and_interface_contracts.md`) và bản cho máy (`docs/api/openapi.json`). Ví dụ xuyên suốt: Smart Parking, tài nguyên `parking-sessions`.

## Khi nào dùng

- Thêm/sửa endpoint, request/response, mã lỗi của một module.
- Frontend cần client có kiểu; cần kiểm tra API thật khớp tài liệu.
- Phát hiện lệch giữa code, OpenAPI và `docs/13`.

## Quy ước endpoint

| Hành động | Phương thức + đường dẫn | Thành công | Lỗi thường gặp |
|---|---|---|---|
| Danh sách | `GET /api/v1/parking-sessions?status=ACTIVE&sort=-entry_at&limit=20` | 200 | 400 tham số sai, 401, 403 |
| Chi tiết | `GET /api/v1/parking-sessions/{id}` | 200 | 404 |
| Tạo | `POST /api/v1/parking-sessions` + `Idempotency-Key` | 201 + header `Location` | 409 vi phạm BR, 422 |
| Cập nhật một phần | `PATCH /api/v1/parking-sessions/{id}` (kèm `version`) | 200 | 409 `CONCURRENT_MODIFICATION` |
| Hành động nghiệp vụ | `POST /api/v1/parking-sessions/{id}/checkout` + `Idempotency-Key` | 200 | 409 `INVALID_STATE_TRANSITION` |
| Xoá | `DELETE /api/v1/parking-lots/{id}` (thường là vô hiệu hoá mềm) | 204 | 409 còn dữ liệu phụ thuộc |

- Tài nguyên: danh từ số nhiều, kebab-case; trường JSON: `snake_case` (giữ một kiểu cho cả hệ thống).
- Hành động thay đổi trạng thái theo SM-xxx **không** dùng `PATCH status`; dùng endpoint động từ riêng để service kiểm guard và BR.
- Thời gian: ISO 8601 có múi giờ (`2026-01-01T08:00:00Z`); tiền: số nguyên đơn vị nhỏ nhất hoặc chuỗi thập phân — chọn một và ghi trong `docs/13`.
- Status code: 200/201/204 thành công · 400 tham số truy vấn sai · 401 chưa đăng nhập · 403 không đủ quyền · 404 không có (hoặc không được phép biết là có) · 409 vi phạm BR/trạng thái/đồng thời · 422 dữ liệu không hợp lệ · 429 quá tần suất · 500 lỗi hệ thống.

## Envelope lỗi thống nhất

```json
{
  "error": {
    "code": "INVALID_STATE_TRANSITION",
    "message": "Không thể REQUEST_EXIT khi lượt gửi đang CLOSED",
    "details": {"from_status": "CLOSED", "event": "REQUEST_EXIT", "rule_id": "BR-007"},
    "trace_id": "4f1c2a9e7b"
  }
}
```

Danh mục mã lỗi trong `docs/13` (mỗi mã một dòng):

| Mã | HTTP | Khi nào | BR | Gợi ý hiển thị cho người dùng |
|---|---|---|---|---|
| `VALIDATION_ERROR` | 422 | Schema không hợp lệ; giờ ra trước giờ vào | BR-005 | Hiển thị theo `details.fields` |
| `INVALID_PLATE` | 422 | Biển số sau chuẩn hoá sai mẫu | BR-001 | "Biển số không hợp lệ" |
| `INVALID_LANE` | 422 | Ghi nhận vào/ra sai hướng làn | BR-002 | "Làn này không dùng cho chiều xe này" |
| `PLATE_NOT_RECOGNIZED` | 422 | AI không đọc được biển số, cần nhập tay | BR-032 | "Không nhận diện được biển số, vui lòng nhập tay" |
| `IDEMPOTENCY_KEY_REUSED` | 422 | Cùng key, khác nội dung | — | (lỗi lập trình phía client) |
| `UNAUTHENTICATED` | 401 | Chưa đăng nhập / token hết hạn | — | Chuyển về trang đăng nhập |
| `PERMISSION_DENIED` | 403 | Vai trò không có permission | BR-035, BR-042 | "Bạn không có quyền thực hiện thao tác này" |
| `FORBIDDEN_LOT` | 403 | Request chỉ định rõ một bãi ngoài phạm vi | BR-020, BR-036 | "Bạn không phụ trách bãi này" |
| `PARKING_SESSION_NOT_FOUND` · `PARKING_LOT_NOT_FOUND` | 404 | Không tồn tại **hoặc** truy cập theo id bản ghi ngoài phạm vi | BR-020, BR-021 | "Không tìm thấy lượt gửi xe" |
| `SESSION_ALREADY_OPEN` | 409 | Biển số đã có lượt gửi đang mở | BR-003 | "Xe này đang ở trong bãi" |
| `SUBSCRIPTION_OVERLAP` | 409 | Vé tháng trùng thời gian hiệu lực | BR-040 | "Biển số đã có vé tháng trong khoảng này" |
| `INVALID_STATE_TRANSITION` | 409 | Sai trạng thái theo SM-001/SM-002 | BR-007 | "Lượt gửi này đã được xử lý" |
| `CONCURRENT_MODIFICATION` | 409 | `version` không khớp | — | "Dữ liệu vừa được cập nhật, vui lòng tải lại" |
| `REQUEST_IN_PROGRESS` | 409 | Cùng `Idempotency-Key` đang xử lý | — | "Yêu cầu đang được xử lý" |
| `REVIEW_CONFLICT` | 409 | Hai nhân viên cùng duyệt một kết quả AI | BR-031 | "Biển số này vừa được người khác xác nhận" |
| `INVALID_FILTER` · `INVALID_SORT` | 400 | Tham số danh sách ngoài whitelist | — | (lỗi lập trình phía client) |
| `INTERNAL_ERROR` | 500 | Lỗi không lường trước | — | "Hệ thống gặp sự cố, mã tra cứu: {trace_id}" |

Cài đặt trong FastAPI — một chỗ duy nhất, mọi module dùng chung:

```python
# app/core/error_handlers.py
def _envelope(status: int, code: str, message: str, details: dict, trace_id: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {
        "code": code, "message": message, "details": details, "trace_id": trace_id}})

def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)            # app/core/errors.py (backend-service-implementation)
    async def domain_error(request: Request, exc: DomainError):
        status = ERROR_HTTP_STATUS.get(exc.code, exc.http_status)
        details = {**exc.details, **({"rule_id": exc.rule_id} if exc.rule_id else {})}
        return _envelope(status, exc.code, exc.message, details, request.state.trace_id)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        fields = [{"field": ".".join(map(str, e["loc"])), "issue": e["type"]} for e in exc.errors()]
        return _envelope(422, "VALIDATION_ERROR", "Dữ liệu không hợp lệ", {"fields": fields}, request.state.trace_id)

    @app.exception_handler(StaleDataError)
    async def stale(request: Request, exc: StaleDataError):
        return _envelope(409, "CONCURRENT_MODIFICATION", "Dữ liệu vừa được cập nhật, vui lòng tải lại", {},
                         request.state.trace_id)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logger.exception("unhandled", extra={"trace_id": request.state.trace_id})   # stack trace chỉ ở log server
        return _envelope(500, "INTERNAL_ERROR", "Lỗi hệ thống", {}, request.state.trace_id)
```

`request.state.trace_id` được gán bởi middleware (lấy từ header `X-Request-ID` nếu có, không thì sinh mới) và trả lại trong header response. Mọi endpoint khai báo `responses={...: {"model": ErrorEnvelope}}` để OpenAPI mô tả đủ lỗi.

## Phân trang, lọc, sắp xếp, tìm kiếm

| Kiểu | Khi dùng | Request | Response |
|---|---|---|---|
| Offset | Bảng quản trị cần nhảy trang, dữ liệu vừa phải | `?page=2&page_size=20` | `{"items": [...], "page": 2, "page_size": 20, "total": 1284}` |
| Cursor | Dữ liệu lớn/tăng liên tục (lịch sử xe vào ra), cuộn vô hạn | `?limit=50&cursor=eyJlbnRyeV9hdCI6...` | `{"items": [...], "next_cursor": "...", "has_more": true}` |

- `page_size`/`limit` có mặc định và **giới hạn trên** (ví dụ tối đa 100).
- Cursor mã hoá khoá sắp xếp + `id` (tie-breaker), truy vấn `WHERE (entry_at, id) < (:entry_at, :id) ORDER BY entry_at DESC, id DESC`.
- Lọc: `?status=ACTIVE&lot_id=...&entry_from=...&entry_to=...` — chỉ trường trong **whitelist**; trường lạ → 400 `INVALID_FILTER`.
- Sắp xếp: `?sort=-entry_at,plate_normalized` (dấu `-` là giảm dần), whitelist trường có index.
- Tìm kiếm: `?q=51A` trên các trường đã khai báo; ghi rõ khớp tiền tố hay chứa, có phân biệt hoa thường không.
- Lọc theo quyền (row-level) áp ở server **trước** mọi bộ lọc người dùng: `LOT_STAFF` chỉ thấy lượt gửi của bãi được phân công (BR-020), `CUSTOMER` chỉ thấy của mình (BR-021).

```python
# router.py — danh sách có whitelist lọc/sắp xếp, phân trang offset (router chỉ kiểm tên trường, không đụng ORM)
SORTABLE = {"entry_at", "plate_normalized"}

@router.get("", response_model=Page[ParkingSessionOut])
def list_sessions(actor: Annotated[Actor, Depends(require_permission(Perm.PARKING_SESSION_READ))],
                  service: Annotated[ParkingSessionService, Depends(get_parking_session_service)],
                  status: SessionStatus | None = None, lot_id: UUID | None = None,
                  q: Annotated[str | None, Query(min_length=2, max_length=16)] = None,
                  sort: str = "-entry_at",
                  page: Annotated[int, Query(ge=1)] = 1,
                  page_size: Annotated[int, Query(ge=1, le=100)] = 20):
    order: list[tuple[str, bool]] = []                       # (tên trường, giảm dần?)
    for key in sort.split(","):
        if key.lstrip("-") not in SORTABLE:
            raise DomainError("INVALID_SORT", f"Không sắp xếp được theo '{key}'", allowed=sorted(SORTABLE))   # → 400
        order.append((key.lstrip("-"), key.startswith("-")))
    return service.list_sessions(actor, ListFilter(status=status, lot_id=lot_id, q=q), order, page, page_size)
```

Repository ánh xạ tên trường → cột (`{"entry_at": ParkingSession.entry_at, ...}`) và luôn thêm `id` làm tie-breaker; service áp `actor.lot_ids` (BR-020) vào câu `WHERE` trước bộ lọc người dùng; `total` đếm trên cùng điều kiện.

## Idempotency và đồng thời

- Thao tác tạo/hành động có hậu quả (ghi nhận xe vào, checkout, thanh toán) **bắt buộc** header `Idempotency-Key` (8–128 ký tự, client sinh UUID mỗi lần bấm nút). Gửi lại cùng key + cùng nội dung → trả lại đúng response cũ; cùng key + khác nội dung → 422 `IDEMPOTENCY_KEY_REUSED`.
- Cập nhật có nguy cơ ghi đè: client gửi `version` đọc được (trong body hoặc `If-Match`); lệch → 409 `CONCURRENT_MODIFICATION`. Response luôn trả `version` mới.

## Versioning

Tiền tố `/api/v1`. Thay đổi **không phá vỡ** (thêm trường tuỳ chọn, thêm endpoint, thêm mã lỗi) → giữ v1. Thay đổi **phá vỡ** (đổi/xoá trường, đổi kiểu, đổi ngữ nghĩa status) → cần ADR, giai đoạn song song v1/v2, header `Deprecation`/`Sunset` cho v1.

## OpenAPI là hợp đồng

1. **Xuất** OpenAPI từ app (không viết tay song song):
   ```python
   # app/scripts/export_openapi.py
   import json, sys
   from app.main import app
   json.dump(app.openapi(), sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
   ```
   ```bash
   python -m app.scripts.export_openapi > docs/api/openapi.json
   ```
2. **Commit** `docs/api/openapi.json` cùng PR với code và với thay đổi `docs/13`.
3. **CI kiểm lệch**: xuất lại rồi `git diff --exit-code docs/api/openapi.json` — khác → fail ("quên cập nhật hợp đồng").
4. **Kiểm thay đổi phá vỡ** giữa nhánh chính và PR bằng công cụ so sánh OpenAPI (ví dụ `oasdiff breaking base.json pr.json`; xác minh cú pháp theo phiên bản đã cài). Có thay đổi phá vỡ → phải có ADR và kế hoạch versioning.
5. **Contract test**: chạy công cụ sinh request từ OpenAPI vào server thật (ví dụ Schemathesis: `schemathesis run http://localhost:8000/openapi.json`; xác minh cú pháp theo phiên bản) để bắt response không khớp schema, 500 bất ngờ.
6. **Đồng bộ `docs/13`**: mỗi endpoint có mô tả nghiệp vụ, quyền cần có, BR liên quan, ví dụ request/response thật, danh sách mã lỗi.

## API client TypeScript có kiểu cho frontend

```bash
npx openapi-typescript docs/api/openapi.json -o src/api/schema.d.ts   # sinh kiểu từ hợp đồng
```

```ts
// src/api/client.ts — client có kiểu, một chỗ xử lý lỗi và trace_id
import createClient from "openapi-fetch";
import type { paths } from "./schema";

export const api = createClient<paths>({ baseUrl: import.meta.env.VITE_API_URL });

export async function checkOut(sessionId: string, expectedVersion: number, laneId: string) {
  const { data, error, response } = await api.POST("/api/v1/parking-sessions/{session_id}/checkout", {
    params: { path: { session_id: sessionId }, header: { "Idempotency-Key": crypto.randomUUID() } },
    body: { expected_version: expectedVersion, lane_id: laneId },
  });
  if (error) throw new ApiError(response.status, error.error.code, error.error.message, error.error.trace_id);
  return data; // kiểu CheckOutResponse sinh tự động
}
```

- Sinh lại `schema.d.ts` mỗi khi OpenAPI đổi; build frontend fail nếu gọi sai trường → lệch hợp đồng bị bắt ngay khi biên dịch.
- Không viết tay kiểu response trùng với kiểu sinh tự động. Công cụ khác (orval, openapi-generator) dùng được nếu `docs/09` đã chọn.
- Map `error.code` → thông điệp tiếng Việt ở một chỗ (theo cột "Gợi ý hiển thị" của danh mục mã lỗi).

## Quy trình cho một module

1. Viết/đối chiếu mục endpoint của module trong `docs/13` trước khi code.
2. Cài router + schema theo quy ước; khai báo `responses` lỗi.
3. Viết test API: status code, envelope, phân trang/lọc, idempotency, 401/403.
4. Xuất OpenAPI, commit, chạy contract test.
5. Sinh lại client TypeScript và báo cho prompt 05 (frontend) phần thay đổi.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Trả 200 với `{"success": false}` | Status code đúng + envelope lỗi |
| Mỗi endpoint một kiểu lỗi khác nhau | Một envelope, mã lỗi trong danh mục `docs/13` |
| `PATCH {"status": "CLOSED"}` | `POST /{id}/checkout` qua service kiểm SM và BR |
| Trả cả bảng không phân trang | Luôn phân trang, có giới hạn trên |
| Cho sort/filter theo trường bất kỳ (lộ dữ liệu, chậm) | Whitelist trường, có index |
| Viết OpenAPI tay, lệch code | Xuất từ app, CI kiểm lệch |
| Frontend tự định nghĩa interface response | Sinh kiểu từ OpenAPI |

## Đầu ra & tiêu chí đạt

- [ ] Endpoint của module theo quy ước; hành động nghiệp vụ là endpoint động từ riêng.
- [ ] Envelope lỗi thống nhất; mọi mã lỗi có trong danh mục `docs/13` kèm HTTP code và BR.
- [ ] Danh sách có phân trang, lọc/sắp xếp theo whitelist, lọc quyền áp ở server.
- [ ] Thao tác có hậu quả yêu cầu `Idempotency-Key`; cập nhật có `version`.
- [ ] `docs/api/openapi.json` xuất từ app, commit cùng PR, CI kiểm lệch, contract test pass.
- [ ] Client TypeScript sinh từ OpenAPI, build frontend pass.

---
name: async-jobs-integrations
description: Xây các năng lực chạy nền và tích hợp cho hệ thống nghiệp vụ — chọn job runner phù hợp hạ tầng, viết job theo lịch idempotent có retry và dead-letter, gửi email/in-app/webhook qua outbox sau khi transaction commit, nhận webhook có xác thực chữ ký và chống phát lại, upload file an toàn, import CSV/Excel hai pha báo lỗi từng dòng, gọi API bên ngoài có timeout, retry và idempotency key. Dùng khi làm job định kỳ, hàng đợi, thông báo, webhook, upload, import/export, tích hợp cổng thanh toán hay dịch vụ ngoài, hoặc khi gặp lỗi gửi trùng, job treo, mất thông báo. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Async Jobs & Integrations

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/06-cross-cutting-features.md` (giai đoạn B, C, D, E), `prompts/04-ai-module-integration.md` (suy luận bất đồng bộ) · Skill liên quan: `engineering-guardrails`, `backend-service-implementation`, `authorization-rbac`, `reporting-dashboard-engineering`

Ba định luật của việc chạy nền: **mọi thứ sẽ chạy lại**, **mọi lời gọi ra ngoài sẽ có lúc chậm hoặc hỏng**, **mọi thứ gửi đi trước khi commit sẽ có lúc gửi nhầm**. Thiết kế để ba điều đó không gây sai dữ liệu.

## Khi nào dùng

- Job theo lịch (nhắc vé tháng hết hạn, chốt báo cáo cuối ngày, dọn file quá hạn).
- Việc nặng không nên chặn request (suy luận AI hàng loạt, import lớn, xuất báo cáo lớn).
- Gửi thông báo, nhận/gửi webhook, gọi cổng thanh toán hoặc dịch vụ bên ngoài.
- Upload / tải file, import / export dữ liệu.

## Đầu vào cần có

- `docs/08` (môi trường, OS dev — Windows hay Linux), `docs/12` (hạ tầng triển khai: có Redis/broker/object storage không), `docs/14` (dữ liệu nhạy cảm), `docs/business/CROSS_CUTTING.md` (bảng CC-xx).
- Danh sách BP/BR sinh ra nhu cầu chạy nền, kèm SLA (ví dụ email phải đi trong 5 phút).

## Chọn job runner

Chọn theo hạ tầng **đã có** và NFR; mọi dòng dưới đây là định hướng — **phải xác minh phiên bản, hỗ trợ OS và license theo `docs/08` trước khi chốt** (skill `technical-research-verification`).

| Lựa chọn | Cần thêm hạ tầng | Hợp khi | Lưu ý cần xác minh |
|---|---|---|---|
| Hàng đợi bằng bảng PostgreSQL (`FOR UPDATE SKIP LOCKED`) | Không | Khối lượng vừa, muốn ít thành phần, cần job cùng transaction với dữ liệu | Tự viết worker hoặc dùng thư viện dựa trên PostgreSQL |
| Celery + Redis/RabbitMQ | Broker | Nhiều loại task, cần lịch (beat), hệ sinh thái lớn | Hỗ trợ worker trên Windows hạn chế; cấu hình phức tạp |
| RQ (Redis) | Redis | Task đơn giản, đồng bộ | Worker dựa vào `fork` — kiểm tra khi dev trên Windows (có thể cần WSL) |
| Arq (Redis, asyncio) | Redis | Code async (FastAPI), task I/O nhiều | Hệ sinh thái nhỏ hơn |
| APScheduler (chỉ lập lịch trong tiến trình) | Không | Lịch đơn giản, một instance | Nhiều instance → chạy trùng; dùng kèm khoá hoặc hàng đợi |

Ghi quyết định vào `docs/16` (ADR): lựa chọn, phương án B, điều kiện chuyển đổi.

## Thiết kế mỗi job (bảng trong `CROSS_CUTTING.md`)

| Trường | Ví dụ — `remind_subscription_expiry` |
|---|---|
| Truy vết | BP-007, BR-041 (nhắc gia hạn vé tháng trước 3 ngày, MOD-04) |
| Lịch | `0 8 * * *` theo `Asia/Ho_Chi_Minh` |
| Đầu vào | `run_date` (mặc định hôm nay giờ địa phương) |
| Khoá idempotency | `remind:{subscription_id}:{expires_on}` |
| Retry | 5 lần, backoff mũ 30s → 15 phút, có jitter |
| Timeout | 10 phút cho cả lô |
| Hết retry | Ghi dead-letter + cảnh báo kênh vận hành |
| Metric | số vé quét, số nhắc tạo mới, số bỏ qua do đã nhắc, thời gian chạy |
| Chạy tay | `python -m app.jobs run remind_subscription_expiry --run-date 2026-12-01` |

## Hàng đợi bằng PostgreSQL + task idempotent có retry

```python
from sqlalchemy import text

CLAIM_SQL = text("""
UPDATE jobs SET status = 'RUNNING', locked_at = now(), attempts = attempts + 1
WHERE id IN (
  SELECT id FROM jobs
  WHERE status IN ('PENDING', 'RETRY') AND run_after <= now()
  ORDER BY run_after
  FOR UPDATE SKIP LOCKED
  LIMIT :limit)
RETURNING id, kind, payload, attempts, max_attempts
""")

def work_once(session_factory, limit: int = 10) -> int:
    with session_factory.begin() as s:
        jobs = s.execute(CLAIM_SQL, {"limit": limit}).mappings().all()
    for job in jobs:
        try:
            HANDLERS[job["kind"]](**job["payload"])           # handler gọi service nghiệp vụ
            mark(session_factory, job["id"], "DONE")
        except RetryableError as exc:
            if job["attempts"] >= job["max_attempts"]:
                dead_letter(session_factory, job, exc)
            else:
                retry_later(session_factory, job["id"], delay_s=backoff(job["attempts"]), error=str(exc))
        except Exception as exc:                               # lỗi logic / dữ liệu → không retry mù
            dead_letter(session_factory, job, exc)
    return len(jobs)

def backoff(attempt: int, base: int = 30, cap: int = 900) -> int:
    return min(cap, base * 2 ** (attempt - 1)) + random.randint(0, 10)
```

Task idempotent — khoá trùng nằm ở **ràng buộc DB**, không ở bộ nhớ:

```python
def remind_subscription_expiry(run_date: str) -> None:
    day = date.fromisoformat(run_date)
    with uow() as u:
        for p in u.subscriptions.expiring_on(day + timedelta(days=3)):    # BR-041
            u.outbox.add_if_absent(                                       # INSERT ... ON CONFLICT (dedup_key) DO NOTHING
                topic="email",
                dedup_key=f"remind:{p.id}:{p.expires_on.isoformat()}",
                payload={"template": "subscription_expiring", "to": p.owner_email,
                         "vars": {"plate": p.plate, "expires_on": p.expires_on.isoformat()}})
        u.commit()
```

## Outbox — gửi ra ngoài sau khi commit

```sql
CREATE TABLE outbox_events (
  id              bigserial PRIMARY KEY,
  topic           text        NOT NULL,                 -- 'email' | 'in_app' | 'webhook'
  dedup_key       text        NOT NULL UNIQUE,
  payload         jsonb       NOT NULL,
  status          text        NOT NULL DEFAULT 'PENDING', -- PENDING | SENT | RETRY | DEAD
  attempts        int         NOT NULL DEFAULT 0,
  next_attempt_at timestamptz NOT NULL DEFAULT now(),
  last_error      text,
  created_at      timestamptz NOT NULL DEFAULT now(),
  sent_at         timestamptz
);
CREATE INDEX ON outbox_events (status, next_attempt_at);
```

```python
# Trong service nghiệp vụ — MỘT transaction
with uow() as u:
    payment = u.payments.get_for_update(payment_id)
    payment.mark_failed(reason)                                   # SM-002: PENDING → FAILED (qua hàm transition)
    u.outbox.add(topic="email", dedup_key=f"payment_failed:{payment.id}",
                 payload={"template": "payment_failed", "to": payment.customer_email,
                          "vars": {"amount_vnd": payment.amount_vnd}})
    u.commit()                                                    # rollback → không có thông báo nào
```

Dispatcher đọc `outbox_events` bằng cơ chế claim như trên, gửi, đánh `SENT`; lỗi → `RETRY` với backoff; quá số lần → `DEAD` + cảnh báo. Giao nhận là **at-least-once**: bên nhận (kể cả in-app) phải bỏ qua bản trùng theo `dedup_key`.

## Webhook vào — xác thực và chống phát lại

```python
def verify_signature(secret: bytes, body: bytes, timestamp: str, signature: str, tolerance_s: int = 300) -> bool:
    if abs(time.time() - int(timestamp)) > tolerance_s:
        return False
    expected = hmac.new(secret, timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
```

- Cách ký **theo tài liệu của nhà cung cấp** (header nào, chuỗi ký gồm gì) — mẫu trên chỉ minh hoạ, phải xác minh.
- Đọc **raw body** để kiểm chữ ký, trước khi parse JSON.
- Lưu `event_id` vào bảng `processed_webhook_events` (UNIQUE) → sự kiện gửi lặp chỉ xử lý một lần.
- Trả 2xx nhanh, đẩy xử lý vào hàng đợi; sai chữ ký → 401, không ghi gì.

## Upload file an toàn

```python
MAX_BYTES = 5 * 1024 * 1024
SIGNATURES = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG\r\n\x1a\n": "image/png"}

async def save_plate_image(file: UploadFile, *, session_id: UUID, actor_id: UUID) -> StoredFile:
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:                                     # mã mới → thêm vào ERROR_HTTP_STATUS (413) và docs/13
        raise DomainError("FILE_TOO_LARGE", "Ảnh vượt 5 MB")
    mime = next((m for sig, m in SIGNATURES.items() if data.startswith(sig)), None)
    if mime is None:                                              # không tin Content-Type và đuôi file
        raise BusinessRuleViolation("BR-046", "FILE_TYPE_NOT_ALLOWED", "Chỉ nhận ảnh JPEG/PNG")
    key = f"plates/{datetime.now(UTC):%Y/%m}/{uuid4().hex}"       # tên không đoán được
    storage.put(key, data, content_type=mime)
    return files_repo.add(StoredFile(key=key, mime=mime, size=len(data),
                                     sha256=hashlib.sha256(data).hexdigest(),
                                     owner_type="parking_session", owner_id=session_id, created_by=actor_id))
```

- Tải về: endpoint `GET /files/{id}` kiểm quyền theo đối tượng sở hữu, hoặc URL ký có hạn (vài phút).
- Không lưu file trong repo hay thư mục web công khai; không trả đường dẫn vật lý.
- Chính sách giữ file (ví dụ BR-046: ảnh biển số lưu tối đa 90 ngày) thực thi bằng job dọn dẹp, có log số file xoá.

## Import CSV/Excel — hai pha, báo lỗi từng dòng

```python
@dataclass
class RowError:
    row: int; column: str; value: str; code: str; message: str

def validate_subscription_rows(rows: list[dict]) -> tuple[list[SubscriptionCreate], list[RowError]]:
    ok, errors = [], []
    for i, raw in enumerate(rows, start=2):                       # dòng 1 là tiêu đề
        try:
            ok.append(SubscriptionCreate.model_validate(normalize(raw)))  # CÙNG schema với API
        except ValidationError as e:
            for err in e.errors():
                col = str(err["loc"][0])
                errors.append(RowError(i, col, str(raw.get(col, "")), "VALIDATION_ERROR", err["msg"]))
    errors += subscription_service.check_business_rules_bulk(ok)  # BR cần DB, kiểm theo lô (ví dụ BR-040 trùng vé → SUBSCRIPTION_OVERLAP)
    return ok, errors
```

1. **Pha kiểm tra (dry-run)**: không ghi DB, trả tổng số dòng, số dòng hợp lệ, danh sách `RowError` và file lỗi tải về.
2. **Pha ghi** (người dùng xác nhận): upsert theo **khoá nghiệp vụ** (ví dụ `plate + period_start`) → chạy lại không tạo trùng; ghi theo lô (ví dụ 500 dòng/transaction); có tiến độ.
3. File lớn → chạy bằng job, kết quả lưu để tải lại.
4. Giới hạn số dòng/kích thước file; chuẩn hoá (cắt khoảng trắng, biển số viết hoa, ngày theo định dạng đã công bố).

## Gọi API bên ngoài

```python
RETRIABLE = {429, 500, 502, 503, 504}

def call_payment_gateway(payload: dict, *, idempotency_key: str, correlation_id: str) -> dict:
    timeout = httpx.Timeout(connect=3.0, read=10.0, write=10.0, pool=3.0)
    for attempt in range(1, 4):
        try:
            r = httpx.post(settings.payment_url, json=payload, timeout=timeout, headers={
                "Authorization": f"Bearer {settings.payment_api_key}",   # lấy từ biến môi trường
                "Idempotency-Key": idempotency_key,
                "X-Correlation-Id": correlation_id})
            if r.status_code not in RETRIABLE:
                if r.is_error:
                    raise ExternalServiceError("PAYMENT_GATEWAY_REJECTED", status=r.status_code)
                return r.json()
        except (httpx.TimeoutException, httpx.TransportError):
            pass
        time.sleep(min(2 ** attempt, 10) + random.uniform(0, 0.5))
    raise ExternalServiceError("PAYMENT_GATEWAY_UNAVAILABLE")
```

- Chỉ retry khi lỗi tạm thời **và** thao tác idempotent (có `Idempotency-Key` hoặc là GET).
- Tôn trọng header `Retry-After` nếu có; giới hạn tổng thời gian chờ để không giữ request người dùng quá lâu (việc dài → đẩy vào job).
- Log có `correlation_id`, không log token, số thẻ, dữ liệu cá nhân.
- Lỗi liên tiếp nhiều lần → ngắt mạch tạm thời (circuit breaker đơn giản: đếm lỗi trong cửa sổ thời gian) và trả ERR rõ ràng cho người dùng.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Gửi email ngay trong service trước `commit()` | Ghi outbox trong transaction, gửi sau commit |
| Chống trùng bằng biến trong bộ nhớ | Ràng buộc UNIQUE trong DB (`dedup_key`, `event_id`) |
| Retry vô hạn, không backoff | Giới hạn số lần, backoff mũ + jitter, dead-letter |
| Job chứa logic nghiệp vụ riêng | Job gọi service đã có test |
| Tin `Content-Type` và đuôi file | Kiểm magic bytes + giới hạn kích thước |
| Import ghi luôn, lỗi giữa chừng để dữ liệu dở dang | Dry-run → xác nhận → ghi theo lô, upsert theo khoá nghiệp vụ |
| `httpx.post(url)` không timeout | Timeout từng pha + retry có điều kiện |
| APScheduler trên nhiều instance | Hàng đợi có khoá hoặc chỉ định một instance chạy lịch |

## Đầu ra & tiêu chí đạt

- [ ] Job runner được chọn có ADR, đã xác minh chạy được trên môi trường dev và môi trường triển khai.
- [ ] Mỗi job có bảng thiết kế đủ trường; test chạy hai lần → không trùng; test lỗi tạm → retry; test hết retry → dead-letter.
- [ ] Mọi thông báo/webhook ra đi qua outbox; test rollback → không có message.
- [ ] Webhook vào kiểm chữ ký trên raw body, chống phát lại bằng `event_id` UNIQUE, có test.
- [ ] Upload kiểm magic bytes, giới hạn kích thước, tên lưu ngẫu nhiên, tải về có kiểm quyền; có test 413/422/403.
- [ ] Import hai pha, báo lỗi từng dòng (dòng, cột, giá trị, mã), chạy lại không trùng; có test với file mẫu chứa dòng lỗi.
- [ ] Mọi lời gọi API ngoài có timeout, retry có điều kiện, idempotency key, log correlation id, không lộ secrets.

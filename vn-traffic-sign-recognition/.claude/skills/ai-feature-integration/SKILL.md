---
name: ai-feature-integration
description: Cách nối một model AI đã huấn luyện vào luồng nghiệp vụ thật — chọn gọi đồng bộ hay job nền theo ngân sách latency, lưu kết quả suy luận kèm model_version và confidence, biến ngưỡng confidence thành business rule (tự chấp nhận / cần người duyệt / từ chối), dựng hàng đợi human-in-the-loop, fallback khi model lỗi hoặc chậm, giám sát drift và tỉ lệ cần duyệt. Dùng khi một module nghiệp vụ gọi model (nhận diện, phân loại, trích xuất, LLM), khi viết endpoint duyệt kết quả AI, hoặc khi đặt ngưỡng confidence. Thuộc step 06 · Triển khai nghiệp vụ.
---

# AI Feature Integration

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/04-ai-module-integration.md` (Giai đoạn A → I) · Skill liên quan: `engineering-guardrails`, `backend-service-implementation`, `async-jobs-integrations`, `business-rules-engineering`, `model-evaluation-reporting` (step 05)

Model trả về **xác suất**, nghiệp vụ cần **quyết định**. Skill này là lớp chuyển đổi giữa hai thứ đó — sao cho hệ thống đúng khi model đúng, an toàn khi model sai, và vẫn chạy khi model chết.

## Khi nào dùng

- Module có bước gọi model: nhận diện biển số, phân loại ảnh, OCR, trích xuất thông tin, gợi ý, LLM sinh nội dung.
- Đặt hoặc chỉnh ngưỡng confidence.
- Dựng màn hình/API cho người duyệt kết quả AI.
- Model bị chậm, lỗi, drift trong vận hành.

## Đầu vào cần có

- Inference interface do step 05 bàn giao: hàm/endpoint, schema, mã lỗi, `model_version`, latency p50/p95 đo thật.
- `docs/ai/EVALUATION_REPORT.md` (precision/recall theo ngưỡng, theo nhóm dữ liệu), `docs/ai/MODEL_CARD.md` (giới hạn đã biết).
- NFR latency và tỉ lệ tự động hoá trong `docs/01`; BP/BR/SM của module.

## Quy trình

1. **Bản đồ điểm chạm**: mỗi lần nghiệp vụ gọi model — kích hoạt bởi ai/cái gì, chờ kết quả hay không, kết quả quyết định việc gì, sai thì thiệt hại gì.
2. **Ngân sách latency**: NFR tổng (ví dụ NFR-002 barrier mở ≤ 3 s khi phí = 0) trừ I/O (chụp ảnh, upload, DB, mở barrier) = thời gian còn lại cho model. p95 model phải ≤ phần còn lại; không thì chuyển async hoặc đổi model nhỏ (báo step 05).
3. **Chọn sync/async** theo bảng bên dưới; ghi ADR vào `docs/16`.
4. **Lưu kết quả** vào bảng `inference_results` (mẫu bên dưới) — mọi lời gọi, kể cả lỗi và fallback.
5. **Đặt ngưỡng từ dữ liệu thật** (mục "Chọn ngưỡng"), viết thành BR có mã, để trong cấu hình có kiểm soát.
6. **Human-in-the-loop**: hàng đợi `NEEDS_REVIEW`, API duyệt có quyền + khoá lạc quan + audit, lưu nhãn sửa.
7. **Fallback + cầu dao** cho mọi lỗi có thể đoán trước.
8. **Giám sát**: latency, phân bố quyết định, phân bố confidence, tỉ lệ người duyệt sửa.
9. **Test**: biên ngưỡng, fallback, duyệt đồng thời, quyền, golden samples với model thật, đo latency đầu-cuối.

## Sync hay async

| Câu hỏi | Nếu "có" |
|---|---|
| Người/thiết bị đang đứng chờ kết quả (cổng, quầy, form)? | Ưu tiên **sync** có timeout |
| p95 model ≤ ~30% ngân sách thời gian? | **Sync** khả thi |
| Xử lý lô, video, tài liệu dài, LLM sinh văn bản dài? | **Async** (job + trạng thái `PROCESSING`) |
| GPU dùng chung, dễ nghẽn khi cao điểm? | **Async** có hàng đợi và giới hạn song song |
| Kết quả chỉ dùng để gợi ý, không chặn nghiệp vụ? | **Async**, hiển thị khi xong |

Model CPU/GPU đồng bộ (PyTorch, ONNX) gọi trong ứng dụng async → chạy trong thread/process pool. Lưu ý: `asyncio.wait_for` hết giờ **không dừng** được thread đang suy luận — cần giới hạn số lời gọi song song (semaphore) để tránh dồn thread.

## Mẫu bảng `inference_results`

| Cột | Kiểu (PostgreSQL) | Ghi chú |
|---|---|---|
| `id` | `uuid` PK | |
| `module`, `subject_type`, `subject_id` | `text`, `text`, `uuid` | Ví dụ `parking-session` (MOD-03), `parking_session`, id lượt gửi |
| `model_name`, `model_version` | `text` | Bắt buộc — để truy vết khi đổi model |
| `input_ref` | `text` | Đường dẫn object storage hoặc hash; không lưu ảnh trong DB |
| `output` | `jsonb` | Kết quả thô của model |
| `confidence` | `numeric(5,4)` null | Null khi lỗi |
| `latency_ms` | `integer` | Đo thật |
| `decision` | `text` CHECK in (`AUTO_ACCEPTED`,`NEEDS_REVIEW`,`REJECTED`,`FALLBACK`) | |
| `error_code` | `text` null | Mã lỗi khi `FALLBACK`/`REJECTED` |
| `reviewed_output`, `reviewed_by`, `reviewed_at` | `jsonb`, `uuid`, `timestamptz` | Nhãn sửa của người duyệt |
| `version` | `integer` | Khoá lạc quan cho thao tác duyệt |
| `created_at` | `timestamptz` | |

Index: `(subject_type, subject_id)`, `(decision, created_at)` (hàng đợi duyệt), `(model_version, created_at)` (giám sát).

## Chọn ngưỡng

1. Lấy bảng precision/recall theo ngưỡng từ `EVALUATION_REPORT.md` (trên tập test giống dữ liệu thật, theo nhóm: ngày/đêm, mưa, biển 1 dòng/2 dòng…).
2. Xác định **chi phí sai** với chủ dự án: tự chấp nhận sai (mở barrier cho xe khác, tính sai tiền) nghiêm trọng hơn bắt người duyệt.
3. **Ngưỡng tự chấp nhận** = ngưỡng thấp nhất mà precision ≥ mục tiêu (ví dụ ≥ 99.5%) ở **nhóm khó nhất**, không chỉ trung bình.
4. **Ngưỡng duyệt** = dưới mức này model sai nhiều hơn đúng → từ chối, nhập tay nhanh hơn duyệt.
5. Ước lượng tỉ lệ rơi vào từng vùng → số lượt duyệt/giờ cao điểm → đủ nhân sự không? Ghi vào `MOD-xx` mục AI.
6. Chưa có số liệu → `[GIẢ ĐỊNH]` bảo thủ: mọi kết quả `NEEDS_REVIEW`, ghi `OPEN_QUESTIONS.md`.

## Code mẫu (Python, điều chỉnh theo stack trong `docs/09`)

```python
# app/modules/parking_session/plate_recognition.py
import asyncio, logging, time
from dataclasses import dataclass
from enum import StrEnum

log = logging.getLogger(__name__)

class Decision(StrEnum):
    AUTO_ACCEPTED = "AUTO_ACCEPTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    REJECTED = "REJECTED"
    FALLBACK = "FALLBACK"

@dataclass(frozen=True)
class PlateThresholds:            # đọc từ cấu hình có audit, không hardcode
    auto_accept: float            # BR-030 (ví dụ 0.90)
    review: float                 # BR-031 (ví dụ 0.60)

def decide(confidence: float | None, plate_valid: bool, th: PlateThresholds) -> Decision:
    """BR-030 / BR-031 / BR-032: confidence -> hành động nghiệp vụ."""
    if confidence is None or not plate_valid:          # biển sai mẫu BR-001
        return Decision.REJECTED                       # BR-032
    if confidence >= th.auto_accept:
        return Decision.AUTO_ACCEPTED                  # BR-030
    if confidence >= th.review:
        return Decision.NEEDS_REVIEW                   # BR-031
    return Decision.REJECTED                           # BR-032

class CircuitBreaker:
    """N lỗi liên tiếp -> bỏ qua model trong cooldown_s giây."""
    def __init__(self, max_failures: int = 5, cooldown_s: float = 60):
        self.max_failures, self.cooldown_s = max_failures, cooldown_s
        self.failures, self.opened_at = 0, None
    def is_open(self) -> bool:
        if self.opened_at and time.monotonic() - self.opened_at < self.cooldown_s:
            return True
        self.opened_at = None
        return False
    def record(self, ok: bool) -> None:
        self.failures = 0 if ok else self.failures + 1
        if self.failures >= self.max_failures:
            self.opened_at = time.monotonic()

async def recognize_plate(image_ref: str, *, model, repo, settings, breaker, limiter) -> "InferenceResult":
    started = time.perf_counter()
    base = dict(model_name="lpr", model_version=model.version, input_ref=image_ref)
    if breaker.is_open():
        return await repo.save(**base, decision=Decision.FALLBACK, error_code="MODEL_CIRCUIT_OPEN", latency_ms=0)
    try:
        async with limiter:                             # asyncio.Semaphore: giới hạn song song
            out = await asyncio.wait_for(asyncio.to_thread(model.predict, image_ref),
                                         timeout=settings.lpr_timeout_s)
        breaker.record(ok=True)
    except asyncio.TimeoutError:
        breaker.record(ok=False)
        log.warning("lpr_timeout", extra={"input_ref": image_ref})
        return await repo.save(**base, decision=Decision.FALLBACK, error_code="MODEL_TIMEOUT",
                               latency_ms=int((time.perf_counter() - started) * 1000))
    except model.InvalidInput as exc:                   # lỗi input: không phải lỗi model
        return await repo.save(**base, decision=Decision.REJECTED, error_code=exc.code, latency_ms=0)
    except Exception:
        breaker.record(ok=False)
        log.exception("lpr_failed")
        return await repo.save(**base, decision=Decision.FALLBACK, error_code="MODEL_ERROR", latency_ms=0)
    decision = decide(out.confidence, is_valid_vn_plate(out.text), settings.lpr_thresholds)
    return await repo.save(**base, output=out.as_dict(), confidence=out.confidence, decision=decision,
                           latency_ms=int((time.perf_counter() - started) * 1000))
```

Service nghiệp vụ (prompt 03) gọi `recognize_plate`, rồi rẽ nhánh theo `decision`: `AUTO_ACCEPTED` → tạo lượt `ACTIVE` + mở barrier (BR-030); `NEEDS_REVIEW` → tạo lượt `PENDING_REVIEW` + đẩy vào hàng đợi duyệt (BR-031); `REJECTED`/`FALLBACK` → trả `PLATE_NOT_RECOGNIZED`, nhân viên nhập tay biển số rồi mới tạo lượt `ACTIVE` (BR-032). Mọi nhánh tạo lượt đều qua kiểm tra BR-003. **Không nhánh nào tự chấp nhận khi `FALLBACK`.**

## Test mẫu

```python
import pytest
from app.modules.parking_session.plate_recognition import decide, Decision, PlateThresholds

TH = PlateThresholds(auto_accept=0.90, review=0.60)

@pytest.mark.parametrize("conf, valid, expected", [
    (0.90,   True,  Decision.AUTO_ACCEPTED),   # BR-030 biên
    (0.8999, True,  Decision.NEEDS_REVIEW),    # BR-031 biên trên
    (0.60,   True,  Decision.NEEDS_REVIEW),    # BR-031 biên dưới
    (0.5999, True,  Decision.REJECTED),        # BR-032
    (0.99,   False, Decision.REJECTED),        # biển sai mẫu (BR-001)
    (None,   True,  Decision.REJECTED),
])
def test_br_030_031_032_plate_decision(conf, valid, expected):
    assert decide(conf, valid, TH) is expected

async def test_br_032_timeout_falls_back_never_auto_accepts(fake_slow_model, repo, settings, breaker, limiter):
    result = await recognize_plate("s3://gate-1/x.jpg", model=fake_slow_model, repo=repo,
                                   settings=settings, breaker=breaker, limiter=limiter)
    assert result.decision is Decision.FALLBACK and result.error_code == "MODEL_TIMEOUT"
```

`fake_slow_model` chỉ tồn tại trong `tests/` (fixture), được tiêm qua dependency injection.

## Human-in-the-loop

- Hàng đợi: `GET /api/v1/parking-sessions?status=PENDING_REVIEW&lot_id=&cursor=` — phân trang server, chỉ trả lượt thuộc bãi được phân công (BR-020), kèm kết quả AI mới nhất từ `inference_results`.
- Duyệt: `POST /api/v1/parking-sessions/{id}/confirm-plate` (quyền `parking_session:confirm_plate`) body `{action: ACCEPT|CORRECT, plate, inference_result_id, version}` → chuyển SM-001 `PENDING_REVIEW → ACTIVE` qua sự kiện `CONFIRM_PLATE`, kiểm lại BR-003; 409 `REVIEW_CONFLICT` khi người khác đã duyệt (version lệch); 403 `PERMISSION_DENIED` khi thiếu quyền; ghi audit log. Ảnh không phải xe/hỏng → `ADMIN` huỷ lượt (BR-035).
- Màn hình duyệt SCR-033 (giao prompt 05): ảnh gốc phóng to được, kết quả model + confidence, ô sửa có validate định dạng, phím tắt (Enter chấp nhận, Esc từ chối), đếm hàng đợi realtime hoặc polling.
- Export nhãn sửa cho step 05: `(input_ref, output, reviewed_output, model_version)` theo kỳ, định dạng CSV/JSONL, ghi đường dẫn trong `MOD-xx`.

## Giám sát

```sql
-- Phân bố quyết định theo ngày (RM-0xx)
SELECT date_trunc('day', created_at) AS day, decision, count(*) AS n,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms
FROM inference_results
WHERE module = 'parking-session' AND created_at >= now() - interval '30 days'
GROUP BY 1, 2 ORDER BY 1, 2;
```

Cảnh báo gợi ý: tỉ lệ `NEEDS_REVIEW` hoặc `FALLBACK` > 2× trung bình 7 ngày; p95 latency vượt ngân sách; tỉ lệ người duyệt **sửa** kết quả `AUTO_ACCEPTED` (lấy mẫu) > mục tiêu → xem lại ngưỡng/model. Ghi quy trình xử lý vào `docs/15`.

## Mẫu mục "AI" trong `docs/business/modules/MOD-xx-*.md`

```markdown
## AI
- Trạng thái: DONE | NOT APPLICABLE (lý do) | BLOCKED (lý do)
- Điểm chạm: BP-001 bước 1 (cổng vào), BP-002 bước 1 (cổng ra)
- Model: lpr @ <model_version> · Kiểu gọi: sync, timeout 1.5 s (ADR-012)
- Ngân sách latency: NFR-002 3.0 s − I/O 0.8 s = 2.2 s · p95 đo thật: <số> ms (lệnh đo: ...)
- Ngưỡng: BR-030 ≥ 0.90 tự chấp nhận · BR-031 0.60–0.90 duyệt · BR-032 < 0.60 hoặc lỗi → nhập tay — nguồn: EVALUATION_REPORT §3 (nhóm ban đêm)
- Tỉ lệ dự kiến: tự động ~x% · duyệt ~y% · từ chối ~z% → ~N lượt duyệt/giờ cao điểm
- Fallback: timeout/lỗi/cầu dao → FALLBACK → nhân viên nhập tay (BR-032); không tự chấp nhận
- Giám sát: RM-0xx, cảnh báo ... (docs/15 mục ...)
- Màn hình duyệt cho prompt 05: SCR-033
- Bằng chứng test: `pytest tests/unit/parking_session -k "br_03" -q` → ...
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `if confidence > 0.5` rải trong code | Ngưỡng là BR có mã, ở cấu hình, có test biên |
| Ngưỡng chọn theo trực giác hoặc theo accuracy trung bình | Theo precision ở nhóm khó nhất và chi phí sai |
| Model lỗi → trả 500, nghiệp vụ dừng | Fallback có chủ đích, người dùng vẫn làm tiếp được |
| Không lưu `model_version` | Lưu mọi kết quả kèm version để truy vết khi đổi model |
| Mock model trong code chạy thật "cho dev nhanh" | Model nhỏ/CPU thật; mock chỉ ở `tests/` |
| Người duyệt sửa nhưng không lưu nhãn sửa | Lưu `reviewed_output` và export cho step 05 |
| Không giới hạn song song khi gọi model trong thread | Semaphore + timeout + cầu dao |

## Đầu ra & tiêu chí đạt

- [ ] Mỗi điểm chạm AI có quyết định sync/async (ADR), timeout, fallback.
- [ ] Bảng `inference_results` có migration, mọi lời gọi được ghi kể cả lỗi.
- [ ] Ngưỡng là BR có mã, nguồn số liệu rõ ràng, test biên pass.
- [ ] API duyệt có kiểm quyền, khoá lạc quan, audit log; nhãn sửa được lưu và export được.
- [ ] Latency đầu-cuối đo thật, so với NFR.
- [ ] Truy vấn/metric giám sát và cảnh báo có trong `REPORTS_AND_METRICS.md` và `docs/15`.

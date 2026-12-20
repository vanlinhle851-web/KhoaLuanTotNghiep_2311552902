# MASTER PROMPT — TÍCH HỢP AI VÀO NGHIỆP VỤ CỦA MỘT MODULE

> **Step 06 · Triển khai nghiệp vụ** — Prompt 4/8 của bộ `step-06-business-implementation/` · **Chạy theo vòng module**, chỉ cho module có dùng AI
> **Đầu vào:** module đã qua prompt 03 (backend), inference interface + `docs/ai/*` từ step 05, `docs/business/modules/MOD-xx-*.md`, NFR latency trong `docs/01` · **Đầu ra:** luồng nghiệp vụ dùng kết quả AI có ngưỡng, có người duyệt, có fallback, có giám sát; bảng lưu kết quả suy luận; test; `MOD-xx-*.md` cập nhật · **Tiếp theo:** prompt `05-frontend-module-implementation.md` cho cùng module

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa metric, có bằng chứng mới báo xong |
| `issue-driven-development` *(step 00)* | Mỗi issue của phần tích hợp AI | Nhánh → test → code → PR có bằng chứng |
| `ai-feature-integration` | Giai đoạn A → I | Sync/async, lưu kết quả, ngưỡng → hành động, human-in-the-loop, fallback, giám sát |
| `backend-service-implementation` | Giai đoạn C, D, F | Service, transaction, idempotency, ERR code, audit log |
| `async-jobs-integrations` | Giai đoạn B, F (khi chọn async) | Hàng đợi job, retry, idempotent worker, dead-letter, timeout |
| `business-rules-engineering` | Giai đoạn D | Viết ngưỡng confidence thành BR có mã, decision table, test parametrize |
| `model-evaluation-reporting` *(step 05)* | Giai đoạn A, D, G | Đọc ngưỡng, độ chính xác theo nhóm, latency đo thật để đặt ngưỡng và giám sát |
| `relational-data-modeling` *(mượn step 02)* | Giai đoạn C | Migration bảng `inference_results`, index hàng đợi duyệt |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án>`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là Senior ML Engineer kiêm Backend Engineer. Nhiệm vụ của bạn không phải huấn luyện model — việc đó đã xong ở step 05 — mà là **biến một dự đoán có xác suất sai thành một quyết định nghiệp vụ an toàn**: hệ thống biết khi nào tin model, khi nào hỏi con người, khi nào từ chối, và vẫn chạy được khi model hỏng.

## 2. THÔNG TIN ĐẦU VÀO

- Module đang làm: [MODULE_ID] — autopilot tự điền theo `docs/business/MODULE_PLAN.md`; trống → lấy module đầu tiên có cột "AI" = CÓ và backend (prompt 03) đã DONE nhưng phần AI chưa làm.
- Inference interface: đường dẫn module + hướng dẫn tích hợp do step 05 bàn giao (Giai đoạn F của `step-05-ai-model-development/prompts/01-ai-model-development.md`).
- `docs/ai/MODEL_CARD.md`, `docs/ai/EVALUATION_REPORT.md`, `docs/ai/REGRESSION_THRESHOLDS.md`.
- NFR liên quan (latency, độ chính xác, tỉ lệ tự động hoá) trong `docs/01_requirements.md`.
- BR, BP, SM của module trong `docs/business/` và `docs/business/modules/MOD-xx-*.md`.

**Module không dùng AI** → ghi `NOT APPLICABLE` vào mục "AI" của `MOD-xx-*.md` kèm lý do, rồi chuyển sang prompt 05. Không tạo code AI "cho đủ bộ".

## 3. NGUYÊN TẮC BẮT BUỘC

1. **Model là một phụ thuộc có thể sai và có thể chết.** Mọi lời gọi có timeout; mọi luồng có fallback; không có luồng nghiệp vụ nào treo vì model.
2. **Không bịa ngưỡng.** Ngưỡng confidence lấy từ số liệu thật trong `docs/ai/EVALUATION_REPORT.md` (precision/recall theo ngưỡng). Chưa có số liệu → ngưỡng `[GIẢ ĐỊNH]` bảo thủ (mọi kết quả đều cần người duyệt) và ghi vào `OPEN_QUESTIONS.md`.
3. **Mọi kết quả suy luận được lưu** kèm `model_version`, `confidence`, tham chiếu input, thời gian suy luận, và quyết định nghiệp vụ đã áp dụng. Không lưu ảnh/dữ liệu cá nhân thô vượt quá chính sách trong `docs/14`.
4. **Ngưỡng là business rule**, có mã `BR-xxx`, nằm trong cấu hình có kiểm soát (không hardcode rải rác), có test.
5. **Quyết định của con người thắng quyết định của model**, và được lưu lại làm nhãn sửa cho vòng cải thiện model.
6. **Mock model chỉ trong test.** Code chạy thật luôn gọi inference thật; môi trường dev không có GPU → dùng model nhỏ/CPU do step 05 cung cấp, không dùng hàm giả trả kết quả cố định.
7. Không tải weights lớn hoặc dùng dịch vụ suy luận trả phí khi chưa có quyền (chốt C4 của autopilot).

## 4. GIAI ĐOẠN A — HIỂU MODEL VÀ ĐIỂM CHẠM NGHIỆP VỤ

Skill: `ai-feature-integration`, `model-evaluation-reporting`.

- Đọc hướng dẫn tích hợp của step 05: hàm/endpoint gọi, schema input/output, mã lỗi, `model_version`, yêu cầu tài nguyên, latency p50/p95 đã đo.
- Liệt kê **điểm chạm**: ở BP nào, bước nào, ai/cái gì kích hoạt suy luận, kết quả dùng để quyết định gì.
- Ví dụ Smart Parking — `MOD-03 parking-session` (lượt gửi xe):

| Điểm chạm | Kích hoạt | Model | Kết quả dùng để |
|---|---|---|---|
| BP-001 bước 1 | Camera làn `IN` chụp ảnh khi cảm biến phát hiện xe | Nhận diện biển số (LPR) | Tạo lượt gửi, mở barrier |
| BP-002 bước 1 | Camera làn `OUT` | LPR | Tìm lượt gửi đang mở, tính phí |

- Đối chiếu NFR: ví dụ `NFR-002` "barrier mở ≤ 3 s sau khi xe dừng (khi phí = 0)". Latency p95 của model (step 05 đo) phải nằm trong ngân sách thời gian này, có chừa thời gian cho I/O.
- Vẽ luồng điểm chạm bằng Mermaid vào `MOD-xx-*.md`, thể hiện đủ nhánh quyết định và nhánh lỗi:

```mermaid
sequenceDiagram
    autonumber
    participant Cam as Camera cổng vào
    participant API as POST /api/v1/lanes/{lane_id}/events (SYSTEM)
    participant Svc as ParkingSessionService
    participant LPR as Inference LPR
    participant DB as PostgreSQL
    participant Staff as Màn hình nhân viên
    Cam->>API: ảnh + occurred_at (X-Device-Key)
    API->>Svc: record_entry(gate, image_ref)
    Svc->>LPR: predict(image_ref) · timeout 1.5 s
    alt confidence ≥ 0.90 (BR-030)
        LPR-->>Svc: plate, conf
        Svc->>DB: inference_results + parking_session ACTIVE (kiểm BR-003)
        Svc-->>API: 201 AUTO_ACCEPTED → mở barrier
    else 0.60 ≤ conf < 0.90 (BR-031)
        Svc->>DB: parking_session PENDING_REVIEW
        Svc-->>Staff: đẩy vào hàng đợi duyệt SCR-033
    else conf < 0.60 hoặc timeout/lỗi (BR-032, FALLBACK)
        Svc-->>Staff: PLATE_NOT_RECOGNIZED → nhập tay biển số
    end
```

**Đầu ra:** bảng điểm chạm, sơ đồ luồng, ngân sách latency trong `MOD-xx-*.md` mục "AI".

## 5. GIAI ĐOẠN B — CHỌN SYNC HAY ASYNC

Skill: `ai-feature-integration` (bảng quyết định), `async-jobs-integrations`.

| Tiêu chí | Sync (gọi trong request) | Async (job nền) |
|---|---|---|
| Người dùng/thiết bị đang chờ kết quả ngay | ✅ | |
| p95 latency model ≤ ~30% ngân sách thời gian của NFR | ✅ | |
| Xử lý theo lô, video dài, nhiều ảnh | | ✅ |
| Model chạy trên máy khác / GPU dùng chung, dễ nghẽn | | ✅ |

- Ghi quyết định thành ADR trong `docs/16_architecture_decision_records.md` (lý do, phương án B, điều kiện đổi).
- Smart Parking: cổng vào → **sync có timeout 1.5 s**; đối soát ảnh cuối ngày → **async**.
- Khi chọn **async**, phải có đủ:
  - Trạng thái chờ rõ ràng trên đối tượng nghiệp vụ (ví dụ `PROCESSING`), người dùng thấy được.
  - Job idempotent theo `(subject_id, model_version)`: chạy lại không tạo kết quả trùng.
  - Retry có giới hạn + dead-letter; job hỏng quá số lần → `FALLBACK` → nhân viên xử lý tay (BR-032).
  - Cách báo kết quả về giao diện (polling có chu kỳ hoặc WebSocket/SSE) — ghi cho prompt 05.
  - Giới hạn song song theo năng lực GPU/CPU đã đo ở step 05.

## 6. GIAI ĐOẠN C — LƯU KẾT QUẢ SUY LUẬN

Skill: `ai-feature-integration`, `backend-service-implementation`; mượn `relational-data-modeling` (step 02) cho migration.

- Tạo bảng (hoặc dùng bảng đã thiết kế ở step 02) `inference_results` với tối thiểu: `id`, `module`, `subject_type`, `subject_id`, `model_name`, `model_version`, `input_ref` (đường dẫn object storage hoặc hash), `output` (JSONB), `confidence`, `latency_ms`, `decision` (`AUTO_ACCEPTED` / `NEEDS_REVIEW` / `REJECTED` / `FALLBACK`), `decided_by`, `reviewed_output`, `reviewed_by`, `reviewed_at`, `created_at`.
- Index theo `(subject_type, subject_id)`, `(decision, created_at)` cho hàng đợi duyệt.
- Migration lên/xuống chạy được trên DB sạch. Chính sách lưu ảnh và thời hạn xoá theo `docs/14` (ví dụ BR-046: ảnh biển số lưu tối đa 90 ngày, job dọn dẹp ở prompt 06).

## 7. GIAI ĐOẠN D — NGƯỠNG CONFIDENCE → HÀNH ĐỘNG NGHIỆP VỤ

Skill: `business-rules-engineering`, `ai-feature-integration`, `model-evaluation-reporting`.

- Từ bảng precision/recall theo ngưỡng trong `EVALUATION_REPORT.md`, chọn ngưỡng theo **chi phí sai** của nghiệp vụ (mở nhầm barrier cho xe khác tốn hơn bắt nhân viên xác nhận thêm).
- Viết thành BR, ví dụ:

| BR | Loại | Quy tắc | Lớp thực thi | Mã lỗi / kết quả |
|---|---|---|---|---|
| BR-030 | DERIVATION | `confidence ≥ 0.90` và biển số khớp mẫu (BR-001) → `AUTO_ACCEPTED`, lượt `ACTIVE`, mở barrier | service | — |
| BR-031 | WORKFLOW | `0.60 ≤ confidence < 0.90` → `NEEDS_REVIEW`, lượt `PENDING_REVIEW`, đưa vào hàng đợi `LOT_STAFF` | service | — |
| BR-032 | WORKFLOW | `confidence < 0.60`, không đọc được, model lỗi hoặc quá thời gian → `REJECTED`/`FALLBACK`, nhân viên nhập tay | service | `PLATE_NOT_RECOGNIZED` |
| BR-003 *(đã có từ prompt 03)* | CONSTRAINT | Biển số đã có lượt gửi đang mở → không tạo lượt mới, kể cả khi AI tự chấp nhận | DB `uq_open_session_per_plate` + service | `SESSION_ALREADY_OPEN` |

- Ngưỡng đặt trong cấu hình có kiểm soát (bảng `settings` có audit hoặc file config có version), không rải trong code.
- Bổ sung BR vào `docs/business/BUSINESS_RULES.md`, test parametrize theo decision table.
- Ước lượng tải duyệt từ phân bố confidence trên dữ liệu đánh giá, ví dụ:

| Vùng | Tỉ lệ (từ EVALUATION_REPORT) | Lượt/giờ cao điểm (600 xe) | Hệ quả vận hành |
|---|---|---|---|
| Tự chấp nhận | 88% | 528 | Barrier tự mở |
| Cần duyệt | 9% | 54 | ~1 lượt/phút → 1 `LOT_STAFF` đủ |
| Từ chối / fallback | 3% | 18 | Nhập tay |

  Số trong bảng là ví dụ minh hoạ; phải thay bằng số thật của dự án. Tải duyệt vượt năng lực nhân sự → báo người dùng chọn: hạ ngưỡng (nhận thêm rủi ro) hoặc thêm người.
- **Nếu "model" là LLM** (trích xuất, phân loại văn bản, trả lời): ép đầu ra có cấu trúc (JSON schema) và validate trước khi dùng; coi đầu ra không hợp lệ là `REJECTED`; không đưa dữ liệu người dùng vào prompt hệ thống mà không phân tách (chống prompt injection theo `docs/14`); ghi `prompt_version` cùng `model_version`; đặt giới hạn token và chi phí mỗi lần gọi; cache kết quả cho input trùng khi nghiệp vụ cho phép. "Confidence" của LLM không tin được trực tiếp → dùng tín hiệu thay thế (validate schema, đối chiếu dữ liệu nguồn, tự kiểm tra chéo) và ghi rõ trong BR.

## 8. GIAI ĐOẠN E — HUMAN-IN-THE-LOOP

Skill: `ai-feature-integration`; phối hợp prompt 05 cho màn hình.

- Hàng đợi duyệt: `GET /api/v1/parking-sessions?status=PENDING_REVIEW` (phân trang, lọc theo bãi/làn/thời gian, chỉ bãi được phân công — BR-020); xác nhận/sửa bằng `POST /api/v1/parking-sessions/{id}/confirm-plate` (quyền `parking_session:confirm_plate`, sự kiện SM-001 `CONFIRM_PLATE`, khoá lạc quan để hai nhân viên không duyệt trùng → 409 `REVIEW_CONFLICT`).
- Khi người duyệt sửa: lưu `reviewed_output`, `reviewed_by`, `reviewed_at`; tiếp tục luồng nghiệp vụ bằng kết quả đã sửa; ghi audit log.
- Ghi yêu cầu màn hình duyệt SCR-033 vào `MOD-xx-*.md` để prompt 05 dựng: ảnh gốc, kết quả model, confidence, ô sửa, nút chấp nhận/sửa (ảnh hỏng → báo `ADMIN` huỷ lượt theo BR-035), phím tắt cho nhân viên bãi.
- Thời hạn duyệt (SLA): bản ghi chờ quá T phút (cấu hình) → nâng cảnh báo cho quản lý; xe đang chờ ở cổng thì ưu tiên lên đầu hàng đợi.
- Quyết định duyệt cũng là dữ liệu: đếm tỉ lệ người duyệt **giữ nguyên** kết quả model ở vùng `NEEDS_REVIEW`; tỉ lệ này rất cao lâu dài → bằng chứng để đề xuất hạ ngưỡng tự chấp nhận (đề xuất, không tự đổi).
- Vòng cải thiện model: export định kỳ các cặp (input, `reviewed_output`) cho step 05 — ghi đường dẫn và định dạng export, không tự huấn luyện lại ở prompt này.

## 9. GIAI ĐOẠN F — FALLBACK

Skill: `ai-feature-integration`, `backend-service-implementation`, `async-jobs-integrations`.

| Tình huống | Phát hiện | Hành vi nghiệp vụ |
|---|---|---|
| Model chưa tải được khi khởi động | Health check thất bại | Ứng dụng vẫn chạy; mọi suy luận → `FALLBACK` → nhập tay |
| Timeout | Vượt timeout cấu hình | `FALLBACK` → nhân viên nhập tay kèm ảnh (BR-032) |
| Lỗi input (ảnh hỏng, quá lớn) | Exception có mã từ inference interface | `REJECTED` + mã lỗi rõ ràng |
| Hàng đợi async nghẽn | Độ dài hàng đợi > ngưỡng | Cảnh báo; xử lý ưu tiên theo cấu hình |

- Có cầu dao đơn giản: N lỗi liên tiếp → tạm bỏ qua model trong T giây, chuyển hết sang nhập tay, ghi log cảnh báo.
- Fallback **không bao giờ** được tự động chấp nhận kết quả.

## 10. GIAI ĐOẠN G — GIÁM SÁT

Skill: `ai-feature-integration`, `model-evaluation-reporting`.

- Ghi metric: latency suy luận (p50/p95), tỉ lệ `AUTO_ACCEPTED` / `NEEDS_REVIEW` / `REJECTED` / `FALLBACK`, phân bố confidence theo ngày, tỉ lệ người duyệt sửa kết quả `AUTO_ACCEPTED` (lấy mẫu kiểm tra).
- Endpoint hoặc truy vấn báo cáo để dashboard (prompt 06) dùng; ghi chỉ số vào `REPORTS_AND_METRICS.md` dạng RM-xxx.
- Ngưỡng cảnh báo: ví dụ tỉ lệ `NEEDS_REVIEW` tăng gấp đôi so với trung bình 7 ngày → dấu hiệu drift, ghi vào runbook (`docs/15`).

## 11. GIAI ĐOẠN H — KIỂM THỬ

Skill: `ai-feature-integration` (mục test), `issue-driven-development`.

- Unit test quyết định ngưỡng: parametrize theo decision table BR-030 → BR-032, gồm giá trị biên (0.90, 0.8999, 0.60, 0.5999).
- Test fallback: inference ném timeout / lỗi / chưa tải → luồng vẫn hoàn tất với `FALLBACK`, không tự chấp nhận.
- Test human-in-the-loop: duyệt đồng thời hai người → một người nhận 409 `REVIEW_CONFLICT`; người không có quyền → 403 `PERMISSION_DENIED`; nhân viên bãi khác → 404 (BR-020).
- Integration test với model thật (model nhỏ/CPU) trên vài mẫu cố định (golden samples từ step 05).
- Đo latency đầu-cuối của điểm chạm sync (≥ 50 lần gọi), so với ngân sách NFR, ghi số thật.
- Mock/stub model **chỉ** trong thư mục test, qua dependency injection.

## 12. GIAI ĐOẠN I — CẬP NHẬT MODULE

- Mục "AI" trong `docs/business/modules/MOD-xx-*.md`: điểm chạm, sync/async, ngưỡng (mã BR), fallback, metric, kết quả test + latency đo thật, yêu cầu màn hình duyệt cho prompt 05.
- Cập nhật `MODULE_PLAN.md` (cột AI: DONE), `docs/16` (ADR sync/async), `docs/13` (endpoint duyệt), `docs/15` (runbook khi model lỗi/drift).

## 13. TIÊU CHÍ NGHIỆM THU

- [ ] Mọi điểm chạm AI của module có timeout, fallback và test fallback pass.
- [ ] Ngưỡng là BR có mã, nằm trong cấu hình, có test biên pass; nguồn ngưỡng là số liệu thật hoặc được đánh `[GIẢ ĐỊNH]` bảo thủ.
- [ ] Mọi kết quả suy luận được lưu với `model_version`, `confidence`, `latency_ms`, `decision`.
- [ ] Hàng đợi duyệt và API duyệt có kiểm quyền + khoá lạc quan + audit log.
- [ ] Latency đầu-cuối đo thật nằm trong ngân sách NFR (hoặc ghi rõ chênh lệch và đề xuất).
- [ ] Không có mock model trong code chạy thật.
- [ ] `MOD-xx-*.md`, `MODULE_PLAN.md`, `docs/13`, `docs/15`, `docs/16` đã cập nhật.

## 14. BÀN GIAO

1. Module đã làm, trạng thái phần AI (DONE / NOT APPLICABLE / BLOCKED kèm lý do).
2. Quyết định sync/async (link ADR).
3. Bảng BR ngưỡng và nguồn số liệu.
4. Bằng chứng test: lệnh + kết quả; số đo latency.
5. Yêu cầu màn hình duyệt chuyển cho prompt 05.
6. Rủi ro còn lại (drift, thiếu dữ liệu duyệt, chi phí GPU).
7. Skills đã dùng ở từng giai đoạn.

Mẫu bảng tóm tắt đưa vào báo cáo:

| Hạng mục | Giá trị | Bằng chứng |
|---|---|---|
| Kiểu gọi | sync, timeout 1.5 s | ADR-012 |
| p95 latency đầu-cuối | <số đo> ms / ngân sách 2 200 ms | `pytest tests/perf/test_gate_latency.py -q` |
| Ngưỡng | BR-030 0.90 · BR-031 0.60 | EVALUATION_REPORT §3 |
| Test ngưỡng + fallback | <n> passed | `pytest tests/unit/parking_session -k "br_03 or fallback" -q` |
| Hàng đợi duyệt | API + quyền + khoá lạc quan | `tests/integration/parking_session/test_confirm_plate_api.py` |

## 15. LỆNH BẮT ĐẦU

Xác định `[MODULE_ID]`. Đọc mục "AI" của `MOD-xx-*.md`: module không dùng AI → ghi `NOT APPLICABLE` và dừng prompt này. Có dùng AI → bắt đầu Giai đoạn A bằng việc đọc hướng dẫn tích hợp của step 05 và số đo latency thật.

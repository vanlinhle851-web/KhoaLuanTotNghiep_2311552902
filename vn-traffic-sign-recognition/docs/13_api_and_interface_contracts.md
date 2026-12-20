# 13 · Hợp đồng API và giao diện

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/01](01_requirements.md), [docs/04](04_system_architecture.md), [docs/14](14_security_privacy_and_responsible_ai.md)
>
> **Nguồn của tài liệu này** `[ĐÃ XÁC MINH]` bằng cách đọc mã: `backend/app/` (router, schema, service) và `docs/api/openapi.json`, đọc lúc 2026-12-06 00:12 và không đổi tới ảnh chụp 01:01 (xem [docs/09](09_codebase_structure.md#1-hiện-trạng-mã-nguồn)). Mã backend được viết song song với bộ tài liệu, nên hợp đồng dưới đây mô tả **đúng mã đang có**; các điểm mã còn lệch so với yêu cầu ở docs/01 được gom ở mục 9. OpenAPI do FastAPI sinh là hợp đồng chính thức; khi mã đổi, tài liệu này phải được cập nhật theo. Mọi giá trị trong ví dụ là **minh hoạ định dạng**, không phải kết quả đo.

## 1. Quy ước chung

| Hạng mục | Quy ước (theo mã) |
| --- | --- |
| Tiền tố | `/api/v1` |
| Định dạng | JSON UTF-8; upload dùng `multipart/form-data` |
| Xác thực | `Authorization: Bearer <JWT>` (HS256); công khai: `auth/register`, `auth/login`, `signs`, `signs/{class_id}`, `health` |
| Thời gian | ISO 8601 theo UTC **có** múi giờ, ví dụ `2026-12-20T02:15:30.123456+00:00` (CSDL lưu UTC không múi giờ, API gắn lại khi trả ra — FE-02, 2026-12-06; trước đó chuỗi không có múi giờ) |
| Phân trang | `page` (từ 1), `page_size` (tối đa 100; mặc định 12 ở `history`, 20 ở `admin/users`); phản hồi `{items, total, page, page_size}` |
| Toạ độ hộp | Pixel trên ảnh gốc, mảng `[x1, y1, x2, y2]`, gốc toạ độ ở góc trên trái |
| Định danh model | `model_id` dạng chuỗi lấy từ `artifacts/models/registry.json` (ví dụ `E05_yolo11s`, `X01_ref_yolo11m_kaggle`, bản export `E05_yolo11s@onnx`); **không** nhận đường dẫn file từ client; trường `path` bị loại khỏi phản hồi |
| File tĩnh | `/reports/...` phục vụ thư mục `artifacts/reports/` (hình, `summary.json`); `/assets/...` và mọi đường dẫn khác phục vụ `frontend/dist` khi đã build |

## 2. Danh sách endpoint

Khớp 21 cặp phương thức–đường dẫn trong `docs/api/openapi.json`, cộng một kênh WebSocket (không nằm trong OpenAPI).

| Phương thức và đường dẫn | Mô tả | Quyền | FR |
| --- | --- | --- | --- |
| `POST /auth/register` | Đăng ký, trả luôn token | Công khai | FR-010 |
| `POST /auth/login` | Đăng nhập, nhận token | Công khai | FR-011 |
| `GET /auth/me` | Hồ sơ người gọi | user, admin | FR-011 |
| `GET /admin/users` | Danh sách người dùng (`q`, phân trang) | admin | FR-013 |
| `PATCH /admin/users/{user_id}` | Đổi `role`, `is_active` | admin | FR-013 |
| `GET /signs` | Danh mục biển (`q`, `group`); trả cả danh sách nhóm kèm màu | Công khai | FR-020 |
| `GET /signs/{class_id}` | Chi tiết một biển | Công khai | FR-021 |
| `GET /models` | Danh sách model (user: chỉ model đang bật; admin: tất cả) | user, admin | FR-080 |
| `PATCH /admin/models/{model_id}` | Đổi `enabled`, `is_default` | admin | FR-081, FR-082 |
| `POST /detect` | Nhận diện một ảnh, lưu lịch sử (`kind` = `image` hoặc `snapshot`) | user, admin | FR-030 – FR-033, FR-060 |
| `POST /compare` | So sánh 2–4 model trên một ảnh, lưu mỗi model một lượt cùng `compare_group` | user, admin | FR-040 |
| `WS /realtime` | Nhận diện thời gian thực theo khung hình, không lưu | user, admin (token ở query) | FR-050 |
| `GET /history` | Lịch sử (lọc `model_id`, `kind`, `review_status`, `class_id`, `date_from`, `date_to`, `mine`) | user (của mình), admin (tất cả) | FR-061 |
| `GET /history/export.csv` | Xuất từng biển đã nhận diện theo bộ lọc ra CSV UTF-8 có BOM | user (của mình), admin | FR-063 |
| `GET /history/{run_id}` | Chi tiết một lượt | chủ sở hữu, admin | FR-061 |
| `GET /history/{run_id}/image` | Ảnh đã lưu của một lượt | chủ sở hữu, admin | FR-061 |
| `DELETE /history/{run_id}` | Xoá một lượt; xoá file ảnh khi không còn lượt nào dùng | chủ sở hữu, admin | FR-061 |
| `PATCH /history/{run_id}/items/{item_id}` | Phản hồi đúng / sai cho một biển | chủ sở hữu, admin | FR-034 |
| `GET /stats/overview` | Thống kê (`days` 1–90, `mine`) theo ngày, model, lớp, nhóm, trạng thái duyệt | user (của mình), admin (tất cả) | FR-062 |
| `GET /experiments/summary` | Toàn bộ `artifacts/reports/summary.json` | user, admin | FR-070, FR-071 |
| `GET /experiments/dataset` | Toàn bộ `artifacts/reports/data/dataset_stats.json` | user, admin | FR-021, FR-071 |
| `GET /health` | Tình trạng hệ thống | Công khai | FR-090 |

## 3. Schema chính

### 3.1 Nhận diện ảnh

**Yêu cầu** `POST /api/v1/detect` (multipart):

| Trường | Kiểu | Bắt buộc | Ràng buộc (theo `detection_service.py`) |
| --- | --- | :---: | --- |
| `image` | file | Có | `Content-Type` thuộc JPEG, PNG, WebP, BMP; không rỗng; ≤ `VNTSR_MAX_UPLOAD_MB` (10 MB); giải mã được bằng OpenCV; cạnh ngắn ≥ 32 px, cạnh dài ≤ 4096 px |
| `model_id` | chuỗi | Không | Mặc định: model mặc định đang bật |
| `conf` | số thực | Không | 0,05 – 0,95; bỏ trống thì dùng `operating_conf` của model trong registry (hoặc 0,25) |
| `iou` | số thực | Không | 0,1 – 0,9; mặc định 0,7 |
| `kind` | chuỗi | Không | `image` (mặc định) hoặc `snapshot` (khung hình người dùng chủ động lưu từ MOD-05) |

**Phản hồi 200** (một lượt nhận diện, cùng cấu trúc với phần tử của `GET /history`):

```json
{
  "id": 128,
  "user_id": 2,
  "username": "demo",
  "kind": "image",
  "compare_group": null,
  "model_id": "E05_yolo11s",
  "model_version": "E05_yolo11s-83fba409",
  "image_name": "anh_duong_pho.jpg",
  "image_w": 960,
  "image_h": 540,
  "conf": 0.25,
  "iou": 0.7,
  "n_detections": 1,
  "latency_ms": 22.7,
  "review_status": "auto",
  "created_at": "2026-12-20T02:15:30.123456+00:00",
  "image_url": "/api/v1/history/128/image",
  "items": [
    {
      "id": 301,
      "class_id": 10,
      "class_code": "P.130",
      "name_vi": "Cấm dừng và đỗ xe",
      "name_en": "No Stopping and No Parking",
      "group": "cam",
      "group_name": "Biển báo cấm",
      "description": "Cấm các loại xe cơ giới dừng và đỗ ở phía đường có đặt biển.",
      "score": 0.87,
      "box": [512.0, 140.5, 548.2, 176.0],
      "trusted": true,
      "feedback": null
    }
  ]
}
```

- `latency_ms` là thời gian gọi `engine.predict` (gồm tiền xử lý, suy luận, hậu xử lý của engine), không tách theo giai đoạn.
- `trusted` = `score` ≥ `VNTSR_AUTO_ACCEPT_SCORE` (mặc định 0,60). `review_status` = `needs_review` khi có ít nhất một biển chưa tin cậy, ngược lại `auto`; chuyển sang `reviewed` khi mọi biển chưa tin cậy đã có phản hồi.
- Ảnh không có biển: `items` rỗng, `n_detections` = 0, mã 200.
- Ảnh được lưu lại dưới dạng JPEG chất lượng 90 với tên do server sinh: `backend/storage/uploads/<YYYYMM>/<uuid>.jpg`.

### 3.2 So sánh

`POST /api/v1/compare`: như 3.1 nhưng thay `model_id` bằng `model_ids` (chuỗi các mã cách nhau bằng dấu phẩy, 2–4 mã khác nhau), không có `kind`. Phản hồi:

```json
{"compare_group": "5f0c...", "runs": [{"id": 129, "kind": "compare", "model_id": "E02_yolov8n_noflip", "items": []}, {"id": 130, "kind": "compare", "model_id": "E07_rtdetr_l", "items": []}]}
```

Mỗi phần tử `runs` có cấu trúc như 3.1; các lượt dùng chung một file ảnh. Các model chạy **lần lượt**. Model lỗi không làm mất kết quả model khác: phản hồi có thêm `errors: [{"model_id", "code", "message"}]`; các model thành công được lưu cùng một ảnh, cùng `compare_group`, trong một transaction. Chỉ khi **mọi** model đều lỗi mới trả envelope lỗi (5xx) và không ghi gì (GAP-01 đã đóng).

### 3.3 Thời gian thực (WebSocket)

Địa chỉ: `ws://<host>/api/v1/realtime?token=<JWT>&model_id=<mã>&conf=<số>` (`model_id`, `conf` tuỳ chọn).

| Chiều | Thông điệp | Ý nghĩa |
| --- | --- | --- |
| server → client | `{"type": "ready", "model_id": "...", "conf": 0.25, "user": "..."}` | Kết nối hoặc cấu hình mới đã được chấp nhận |
| client → server | Khung hình JPEG dạng **binary** | Yêu cầu nhận diện một khung |
| client → server | Văn bản JSON `{"model_id": "...", "conf": 0.3}` | Đổi model hoặc ngưỡng giữa phiên |
| server → client | `{"type": "result", "model_id": "...", "latency_ms": 18.4, "image_w": 960, "image_h": 540, "detections": [{"class_id": 10, "class_code": "P.130", "name_vi": "...", "name_en": "...", "group": "cam", "group_name": "...", "score": 0.87, "box": [512.0, 140.5, 548.2, 176.0], "trusted": true}]}` | Kết quả một khung |
| server → client | `{"type": "error", "code": "...", "message": "..."}` | Lỗi; khi lỗi ở bước bắt tay, server đóng kết nối với mã 4401 (token) hoặc 4400 (tham số). Văn bản không phải đối tượng JSON → `VALIDATION_ERROR`, phiên vẫn giữ (F-07) |

Trong phiên, server kiểm lại token, trạng thái tài khoản và model mỗi `REALTIME_RECHECK_S` = 2 giây (ở khung kế tiếp): tài khoản bị khoá / token hết hạn → `error` rồi đóng 4401; model bị tắt hoặc rời registry → `error` rồi đóng 4400 (F-02, ADR-025).

Khung hình không được lưu vào lịch sử; muốn giữ một khung thì client gọi `POST /detect` với `kind=snapshot`. Chưa có endpoint xử lý tệp video (mục 9, GAP-02).

### 3.4 Model

`GET /api/v1/models` trả mảng; mỗi phần tử là một mục của `registry.json` (bỏ `path`) cộng trạng thái vận hành:

```json
{
  "id": "X01_ref_yolo11m_kaggle",
  "name": "YOLO11m · 640px · tham chiếu",
  "arch": "YOLO11m",
  "family": "ultralytics",
  "family_label": "CNN một giai đoạn (anchor-free)",
  "format": "pytorch",
  "imgsz": 640,
  "source": "external",
  "version": "X01_ref_yolo11m_kaggle-83fba409",
  "operating_conf": 0.2,
  "comparable": false,
  "size_mb": 38.72,
  "params_m": null,
  "metrics": {"split": "val", "map50": 0.0, "map50_95": 0.0},
  "latency": {},
  "provenance": {"author": "...", "url": "...", "license": "..."},
  "note": "...",
  "recommended": false,
  "enabled": true,
  "is_default": true,
  "loaded": false
}
```

- `source`: `fine-tuned` (model huấn luyện trong dự án, E..) hoặc `external` (mô hình tham chiếu, X..). `comparable` = `true` chỉ với `fine-tuned`. Với `external`, `provenance` chứa tác giả, đường dẫn nguồn, ghi chú license; giao diện phải hiển thị cảnh báo "không dùng để so sánh công bằng" ([docs/07](07_experiment_and_evaluation.md#14-mô-hình-tham-chiếu-công-khai)).
- `format`: `pytorch`, `onnx` hoặc `openvino` (bản export được thêm vào registry khi đã có benchmark).
- `metrics`: số đo thống nhất trên test nếu có, không thì trên val; `null` khi chưa đánh giá. Giá trị `0.0` trong ví dụ trên chỉ minh hoạ định dạng.
- `PATCH /admin/models/{model_id}`: thân `{"enabled": bool, "is_default": bool}` (mỗi trường tuỳ chọn). Hệ thống luôn giữ đúng một model mặc định đang bật.

### 3.5 Biển báo

- `GET /signs`: `{"items": [...], "total": n, "groups": [{"group": "cam", "group_name": "...", "color": "#...", "count": n}]}`; không phân trang (52 mục).
- `GET /signs/{class_id}`: các trường của `signs.json` (`id`, `code`, `raw`, `name_vi`, `name_en`, `group`, `group_name`, `description`). Số mẫu theo lớp **không** nằm trong phản hồi này; giao diện lấy từ `GET /experiments/dataset` (`splits.<tập>.class_boxes[class_id]`), xem GAP-03.

### 3.6 Thực nghiệm

- `GET /experiments/summary` trả nguyên văn `summary.json` do `python -m ml.make_report` sinh: `generated_at`, `project`, `dataset`, `environment`, `selection_rule`, `recommended`, `experiments[]` (mỗi model: `id`, `arch`, `family`, `imgsz`, `source`, `comparable`, `size_mb`, `params_m`, `gflops`, `val`, `test`, `latency`, `curves`, `figures`, `role`, `parent`, `hypothesis`, `train`, `provenance`), `per_class`, `deployment[]`, `findings[]`, `notes[]`.
- Khi file chưa tồn tại: **404** `REPORT_NOT_READY`; giao diện hiển thị "chờ kết quả thực nghiệm" (FR-070). Backend **không** tự tính hay nội suy số liệu.

### 3.7 Xác thực

- `POST /auth/register`: `{"username": "...", "password": "...", "full_name": "..."}`; `username` 3–50 ký tự thuộc `A-Z a-z 0-9 _ . -`, duy nhất không phân biệt hoa thường; `password` 8–72 ký tự, có cả chữ và số; `full_name` ≤ 100 ký tự. Phản hồi **201**: `{"access_token": "...", "token_type": "bearer", "user": {"id": ..., "username": ..., "full_name": ..., "role": "user", "is_active": true, "created_at": "..."}}`.
- `POST /auth/login`: `{"username": "...", "password": "..."}`. Phản hồi 200 cùng cấu trúc trên. Thời hạn token: `VNTSR_TOKEN_MINUTES`, mặc định trong mã là 720 phút (GAP-05).
- `PATCH /admin/users/{user_id}`: `{"role": "admin" | "user", "is_active": bool}`; admin không tự khoá hay tự hạ quyền chính mình.

### 3.8 Thống kê và sức khoẻ

- `GET /stats/overview`: `scope` (`all` hoặc `mine`), `total_runs`, `total_detections`, `avg_latency_ms`, `low_confidence_items`, `review` (`auto`, `needs_review`, `reviewed`), `feedback` (`correct`, `wrong`, `confirmed_precision`), `users` (chỉ admin) và các phân rã theo lớp, nhóm, model, ngày (kỳ tính theo giờ UTC).
- `GET /health` (công khai): `{"status": "ok" | "degraded", "version": "0.1.0", "db": "ok" | "error", "device": "cpu" | "cuda:0", "cuda_available": true, "models": <số model trong registry có file>, "models_loaded": [<mã model đang nạp>]}`; CSDL lỗi → **503** cùng thân. Không trả đường dẫn hay cấu hình (BE-04).
- Mọi phản hồi có header `X-Request-ID` (lấy từ yêu cầu nếu client gửi, tối đa 64 ký tự; không thì server sinh). Mỗi yêu cầu `/api/*` ghi một dòng JSON vào logger `vntsr.access`: `request_id`, `method`, `path` (không kèm query), `status`, `ms`, `user_id`, `model_id` (BE-02).

## 4. Giới hạn và timeout

| Hạng mục | Giá trị theo mã | Cấu hình |
| --- | --- | --- |
| Ảnh tải lên | ≤ 10 MB; cạnh ngắn ≥ 32 px; cạnh dài ≤ 4096 px | `VNTSR_MAX_UPLOAD_MB`, `VNTSR_MAX_IMAGE_SIDE` |
| Khung hình thời gian thực | Cùng giới hạn với ảnh; việc thu nhỏ trước khi gửi do frontend đảm nhiệm `[ĐỀ XUẤT]` (cạnh dài tối đa 960 px) | |
| Số model nạp đồng thời | 3 (loại model ít dùng nhất khi vượt) | `VNTSR_MAX_LOADED_MODELS` |
| Suy luận đồng thời | Một suy luận tại một thời điểm (khoá trong `model_service`); các yêu cầu khác chờ | |
| Timeout suy luận, giới hạn hàng chờ, giới hạn tần suất | **Chưa có** trong mã (GAP-09) | |
| Phân trang | `page_size` ≤ 100 | |

## 5. Mã lỗi

Phong bì lỗi thống nhất (`backend/app/errors.py`):

```json
{"error": {"code": "FILE_TOO_LARGE", "message": "Ảnh vượt quá 10 MB", "details": null}}
```

| HTTP | `code` | Khi nào |
| :---: | --- | --- |
| 400 | `UNSUPPORTED_MEDIA` | `Content-Type` không phải JPEG, PNG, WebP, BMP |
| 400 | `EMPTY_FILE` | File rỗng |
| 400 | `FILE_TOO_LARGE` | Vượt `VNTSR_MAX_UPLOAD_MB` |
| 400 | `INVALID_IMAGE` | Nội dung không mang chữ ký JPEG / PNG / WebP / BMP (kể cả khi `Content-Type` khai đúng), header hỏng, hoặc không giải mã được |
| 400 | `INVALID_IMAGE_SIZE` | Cạnh ngắn dưới 32 px hoặc cạnh dài vượt giới hạn — kiểm từ header **trước** khi giải mã (chặn bom giải nén) |
| 400 | `INVALID_THRESHOLD` | `conf` hoặc `iou` ngoài khoảng |
| 413 | `PAYLOAD_TOO_LARGE` | Thân request vượt `VNTSR_MAX_UPLOAD_MB` + 1 MB (11 MB mặc định) — chặn ở middleware **trước** khi phân tích multipart và trước kiểm tra đăng nhập, kể cả khi gửi chunked (QA-01) |
| 400 | `INVALID_MODEL_COUNT` | So sánh không đủ 2–4 model khác nhau |
| 400 | `MODEL_DISABLED` | Model đang tắt (khi suy luận hoặc khi đặt làm mặc định) |
| 400 | `CANNOT_DISABLE_DEFAULT` | Tắt model đang là mặc định |
| 400 | `DEFAULT_REQUIRED` | Bỏ mặc định mà không chọn model thay thế |
| 400 | `CANNOT_MODIFY_SELF` | Admin tự khoá hoặc tự hạ quyền |
| 401 | `INVALID_CREDENTIALS` | Sai tên đăng nhập hoặc mật khẩu |
| 401 | `UNAUTHENTICATED` | Thiếu token, token sai hoặc hết hạn, tài khoản đã bị khoá |
| 403 | `ACCOUNT_LOCKED` | Đăng nhập bằng tài khoản bị khoá |
| 403 | `FORBIDDEN` | Không đủ quyền; truy cập lượt nhận diện của người khác |
| 404 | `NOT_FOUND` | Không có bản ghi, biển, model hoặc file ảnh |
| 404 | `REPORT_NOT_READY` | Chưa có `summary.json` hoặc `dataset_stats.json` |
| 404 | `NOT_FOUND` | Đường dẫn `/api/...` không tồn tại — kể cả khi đang phục vụ bản build SPA (F-05) |
| 405 | `METHOD_NOT_ALLOWED` | Sai phương thức |
| 409 | `USERNAME_TAKEN` | Tên đăng nhập đã dùng (kể cả hai yêu cầu đăng ký đồng thời — F-10) |
| 422 | `VALIDATION_ERROR` | Thân yêu cầu sai kiểu hoặc sai ràng buộc; `details` là danh sách `{field, message}`. Gồm cả: `kind` ngoài `image`/`snapshot` (F-09); phản hồi thiếu trường `feedback` — muốn bỏ phản hồi phải gửi `{"feedback": null}` (F-13); `PATCH /admin/users/{id}` không có `role` lẫn `is_active` |
| 500 | `INFERENCE_FAILED` | Lỗi khi suy luận |
| 500 | `INTERNAL_ERROR` | Lỗi ngoài dự kiến; `details.request_id` để tra log, không lộ chi tiết nội bộ (F-14) |
| 503 | `MODEL_UNAVAILABLE` | Registry không có model mặc định sẵn sàng |
| 503 | `MODEL_LOAD_FAILED` | Không nạp được model (thiếu file, hết bộ nhớ) |
| 503 | `REPORT_NOT_READY` | `summary.json` / `dataset_stats.json` hỏng hoặc đang được ghi (pipeline ghi nguyên tử nên chỉ gặp khi file hỏng) |

Nhận xét `[ĐỀ XUẤT]` cho step 02: lỗi kích thước và loại file hiện dùng mã HTTP 400 kèm `code` riêng; chuẩn HTTP có 413 và 415 cho hai trường hợp này. Giữ nguyên hay đổi là quyết định thiết kế, nhưng `code` là thứ frontend và test phải dựa vào.

## 6. Trạng thái giao diện

Mỗi màn hình phải có đủ bốn trạng thái (NFR-012):

| Trạng thái | Quy tắc |
| --- | --- |
| Loading | Hiển thị trong lúc chờ; nút gửi bị vô hiệu để tránh gửi lặp |
| Empty | Có thông điệp cụ thể: "Không phát hiện biển báo nào", "Chưa có lịch sử", "Chờ kết quả thực nghiệm" |
| Success | Hiển thị dữ liệu thật từ API |
| Error | Thông báo tiếng Việt theo `code`; lỗi 401 chuyển về trang đăng nhập; lỗi 5xx có nút thử lại |

Giao diện ẩn chức năng theo vai trò chỉ để tiện dùng; **server** mới là nơi quyết định quyền.

## 7. Hợp đồng giữa frontend và backend

- Frontend chỉ dùng các endpoint ở mục 2; kiểu dữ liệu TypeScript nên được sinh từ `docs/api/openapi.json` `[ĐỀ XUẤT]`.
- Ảnh kết quả: frontend vẽ hộp từ `items[].box` lên ảnh gốc; backend không trả ảnh đã vẽ (giảm tải và cho phép bật tắt lớp hiển thị).
- Màu theo nhóm biển lấy từ `GROUP_COLORS` của `vntsr/catalog.py` thông qua `GET /signs` (`groups[].color`) để hai phía thống nhất.
- Hình của từng run trong `summary.json` là đường dẫn tĩnh dạng `/reports/figures/runs/<model_id>/<tên file>`.
- Thay đổi phá vỡ hợp đồng phải tăng phiên bản tiền tố và ghi ADR.

## 8. Giao diện dòng lệnh của pipeline nghiên cứu

Tham số đã cài đặt `[ĐÃ XÁC MINH]` (đọc `argparse` của từng file):

| Lệnh | Tham số |
| --- | --- |
| `python -m ml.prepare_data` | `--config` (mặc định `ml/configs/dataset.yaml`) |
| `python -m ml.train` | `--exp <ID>` (bắt buộc), `--smoke` |
| `python -m ml.run_queue` | Đọc danh sách từ `artifacts/experiments/_queue/queue.txt`; `--wait-pid <PID>` |
| `python -m ml.evaluate` | `--models <model_id> ...`, `--split val` hoặc `test`, `--force` |
| `python -m ml.export` | `--models <model_id> ...`, `--formats onnx openvino engine` (mặc định `onnx openvino`) |
| `python -m ml.benchmark` | `--models <model_id> ...`, `--devices gpu cpu` (mặc định `gpu`), `--n-images` (200), `--warmup` (10), `--half`, `--force` |
| `python -m ml.make_report` | `--figures` (gọi `ml.figures`) |
| `python -m ml.figures` | Không tham số; sinh hình và `figures_index.json` |
| `python -m ml.finalize` | `--skip-test`, `--skip-bench`, `--skip-export` |
| `python -m ml.ensemble` | `--name <ID>`, `--members <model_id> ...`, `--split val` hoặc `test`, `--iou-thr` (0,55) |

Schema `run_meta.json`: `exp`, `smoke`, `status` (`running` / `done` / `failed`), `config`, `data` (`dataset`, `version`, `data_hash`, `n_images`, `seed`), `git_commit`, `env`, `started`, `finished`, `duration_min`, `run_dir`, `model_path`, `val` (`epochs_ran`, `best_epoch`, `val_precision`, `val_recall`, `val_map50`, `val_map50_95`), `error` (khi thất bại).

Schema các file số liệu: xem [docs/07](07_experiment_and_evaluation.md#16-định-dạng-lưu-kết-quả).

## 9. Chênh lệch giữa mã hiện có và yêu cầu

Ghi nhận khi đối chiếu mã với [docs/01](01_requirements.md); chưa mục nào được sửa trong step 01 (step này không sửa mã). Mỗi mục cần một quyết định: sửa mã hoặc điều chỉnh yêu cầu.

| Mã | Yêu cầu | Hiện trạng mã | Mức độ |
| --- | --- | --- | --- |
| GAP-01 | FR-040: một model lỗi không làm hỏng kết quả model khác | **Đã đóng (step 02):** `run_compare` cô lập lỗi từng model, trả `errors[]`; test `test_compare_isolates_failing_model_FR_040` | Đã xử lý |
| GAP-02 | FR-051: nhận diện tệp video ngắn | Chưa có endpoint; có thể hiện thực phía trình duyệt bằng cách tách khung và gửi qua `WS /realtime` `[ĐỀ XUẤT]` | Trung bình (yêu cầu mức Should) |
| GAP-03 | FR-021: trang chi tiết biển có số mẫu trong dữ liệu | `GET /signs/{class_id}` không trả số mẫu; phải ghép từ `GET /experiments/dataset` (cần đăng nhập) | Thấp |
| GAP-04 | FR-090: health trả trạng thái DB và thiết bị suy luận | **Đã đóng (BE-04, 2026-12-06):** `GET /health` trả `db`, `device`, `cuda_available`; CSDL lỗi → 503 `degraded`. Test `tests/api/test_ops.py::test_health_reports_db_and_device`; kiểm bằng uvicorn thật | Đã đóng |
| GAP-05 | NFR-007: thời hạn token ngắn; không có secrets mặc định | **Đóng phần secrets (BE-01, 2026-12-06):** `VNTSR_ENV=production` còn `secret_key`/mật khẩu seed mặc định hoặc khoá < 32 ký tự → từ chối khởi động (uvicorn thoát mã 3, thông báo chỉ nêu tên biến); `dev` (mặc định) vẫn chạy và cảnh báo. **Còn mở:** token 720 phút, chưa giới hạn số lần đăng nhập sai (đăng nhập sai đã được ghi audit) | Thấp |
| GAP-06 | NFR-014: log có mã yêu cầu, thời gian xử lý, model | **Đã đóng (BE-02, 2026-12-06):** middleware ghi JSON `vntsr.access` cho mọi `/api/*`, trả `X-Request-ID`; logger `vntsr` có handler riêng (`VNTSR_LOG_LEVEL`) nên log xuất hiện khi chạy uvicorn; token trong query string được che `token=***` trong log của uvicorn. Test `tests/api/test_ops.py` (4 test) | Đã đóng |
| GAP-07 | NFR-004: giới hạn VRAM khi phục vụ | Mặc định nạp tối đa 4 model = số model tối đa của một lần so sánh (F-17), nên so sánh 4 model không còn tự gỡ/nạp lại; VRAM chưa đo — đo ở step 07 | Trung bình |
| GAP-08 | Mã HTTP theo ngữ nghĩa (413, 415, 409) | Dùng 400 kèm `code` riêng (docs/01 đã được chỉnh theo `code`) | Thấp |
| GAP-09 | Giới hạn hàng chờ và timeout suy luận | Chưa có; chấp nhận được cho demo một người dùng | Thấp |
| GAP-10 | Dữ liệu thực nghiệm chỉ cho người đã đăng nhập | Thư mục `/reports` được phục vụ tĩnh không cần đăng nhập (gồm `summary.json`; chờ Q-07). Token còn đi qua query string ở WebSocket và `GET /history/{id}/image`: **đã kiểm bằng uvicorn thật** — log của uvicorn có ghi query string, nay được che `token=***`; ảnh lịch sử nhận thêm header `Authorization` (F-08). Sửa tận gốc: BE-03 | Thấp – Trung bình |
| GAP-11 | FR-007: một lệnh sinh cả bảng và hình | Đã có `ml/figures.py` và 8 hình tại ảnh chụp 01:01 (lúc 00:12 chưa có); mã sinh hình chưa được rà trong step 01 | Đã đóng, chờ rà |
| GAP-12 | Truy vết quy tắc nghiệp vụ | `docs/business/modules/` đã có thư mục nhưng còn trống. Mã và test tham chiếu các mã `BR-IAM-01…04`, `BR-DET-01…03`, `BR-DET-05`, `BR-DET-06`, `BR-MDL-01…03`, `BR-CMP-01`, `BR-RT-01`, `BR-HIS-01` nhưng chưa có tài liệu định nghĩa | Trung bình (việc của step 06) |

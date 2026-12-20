# Quy trình nghiệp vụ (BP) — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 · Mô tả **đúng hiện trạng mã** `[ĐÃ XÁC MINH]` (đọc `backend/app/routers/*.py`, `backend/app/services/*.py`, `ml/*.py`; các nhánh lỗi quan trọng đã chạy thử trên CSDL tạm của bộ test).
> Mã lỗi trong tài liệu là giá trị `error.code` thật trong code. Mã `BR-…` có dấu ⊕ là **mã đề xuất**, chưa có trong comment code (xem BUSINESS_RULES.md).

## Danh sách

| BP | Tên | Trigger | FR (docs/01) | Module | Bước chính | Ngoại lệ |
| --- | --- | --- | --- | --- | :-: | :-: |
| BP-001 | Đăng ký và đăng nhập | Khách gửi form | FR-010, FR-011, FR-012 | MOD-01 | 6 | 6 |
| BP-002 | Nhận diện biển báo trên ảnh | Người dùng tải ảnh | FR-030, FR-031, FR-032, FR-033, FR-060 | MOD-03 | 8 | 9 |
| BP-003 | Phản hồi đúng / sai kết quả nhận diện | Người dùng bấm đúng / sai trên một biển | FR-034 | MOD-03 | 5 | 4 |
| BP-004 | So sánh đa kiến trúc trên cùng ảnh | Người dùng chọn 2–4 model + ảnh | FR-040 | MOD-04 | 8 | 5 |
| BP-005 | Nhận diện thời gian thực và lưu khung hình | Người dùng bật webcam | FR-050 (FR-051 chưa cài) | MOD-05 | 6 | 5 |
| BP-006 | Tra cứu danh mục biển báo | Mở trang danh mục | FR-020, FR-021 | MOD-02 | 3 | 1 |
| BP-007 | Xem lịch sử, xoá và xuất CSV | Mở trang lịch sử | FR-061, FR-063 | MOD-06 | 5 | 4 |
| BP-008 | Xem thống kê sử dụng | Mở trang thống kê | FR-062 | MOD-06 | 3 | 1 |
| BP-009 | Xem kết quả nghiên cứu | Mở trang kết quả nghiên cứu | FR-070, FR-071 | MOD-07 | 3 | 1 |
| BP-010 | Quản trị model | Admin đổi bật/tắt hoặc mặc định | FR-080, FR-081, FR-082 | MOD-08 | 5 | 5 |
| BP-011 | Quản trị người dùng | Admin khoá/mở hoặc đổi vai trò | FR-013, FR-014 | MOD-01 | 4 | 3 |
| BP-012 | Nghiên cứu ngoại tuyến: dữ liệu → huấn luyện → đánh giá → benchmark → báo cáo + registry | Nhà nghiên cứu chạy lệnh | FR-001 … FR-008 | Pipeline `ml/` (step 05) | 6 | 8 |

---

## BP-001 · Đăng ký và đăng nhập

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Khách → trở thành Người dùng |
| Tiền điều kiện | Ứng dụng đã khởi động (`init_db` đã seed `admin`, `demo`) |
| Hậu điều kiện | Có JWT hợp lệ; `audit_logs` có dòng `auth.register` hoặc `auth.login` |
| BR | BR-IAM-01, BR-IAM-02, BR-IAM-03, BR-IAM-05⊕, BR-IAM-06⊕, BR-IAM-07⊕ |
| SM | SM-003 (khởi tạo `active`) |
| Dữ liệu | Đọc/ghi `users`; ghi `audit_logs` |
| Endpoint | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |

**Luồng chính**

1. Khách gửi `POST /auth/register` với `username`, `password`, `full_name`.
2. Schema `RegisterIn` kiểm định dạng (BR-IAM-02): tên 3–50 ký tự `A-Za-z0-9_.-`; mật khẩu 8–72 ký tự có cả chữ và số.
3. Hệ thống kiểm tên chưa tồn tại, **không phân biệt hoa thường** (BR-IAM-01).
4. Tạo tài khoản `role = user` (BR-IAM-06⊕), băm mật khẩu bằng bcrypt, ghi audit `auth.register`, trả **201** kèm `access_token` (không cần đăng nhập lại).
5. Lần sau: `POST /auth/login` — so tên (không phân biệt hoa thường) và mật khẩu, kiểm tài khoản chưa bị khoá (BR-IAM-03), ghi audit `auth.login`, trả token.
6. Client gọi `GET /auth/me` để lấy hồ sơ và vai trò.

**Luồng thay thế**

- A1 (bước 5) Tài khoản seed `admin` / `demo` đăng nhập trực tiếp, không qua đăng ký.

**Ngoại lệ**

- E1 (bước 2) Sai định dạng → 422 `VALIDATION_ERROR`, `details[]` nêu từng trường.
- E2 (bước 3) Tên đã có (`OTHER_USER` khi đã có `other_user`) → 409 `USERNAME_TAKEN`.
- E3 (bước 5) Sai tên hoặc sai mật khẩu → 401 `INVALID_CREDENTIALS` (cùng một thông báo cho cả hai trường hợp, BR-IAM-07⊕).
- E4 (bước 5) Đúng mật khẩu nhưng tài khoản bị khoá → 403 `ACCOUNT_LOCKED`.
- E5 (bước 6 và mọi request sau) Thiếu token, token sai hoặc hết hạn → 401 `UNAUTHENTICATED`.
- E6 Tài khoản bị khoá **sau khi** đã có token → request kế tiếp trả 401 `UNAUTHENTICATED` (token cũ mất hiệu lực, BR-IAM-03).

---

## BP-002 · Nhận diện biển báo trên ảnh

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Người dùng, Quản trị viên; Engine suy luận |
| Tiền điều kiện | Đã đăng nhập; registry có ít nhất một model đang bật |
| Hậu điều kiện | Đúng **một** `detection_runs` thuộc người gọi + N `detection_items`; một file ảnh trong `backend/storage/uploads/<YYYYMM>/` |
| BR | BR-DET-01, BR-DET-02, BR-DET-03, BR-DET-04⊕, BR-DET-05, BR-DET-07⊕ |
| SM | SM-001 (khởi tạo `auto` hoặc `needs_review`) |
| Dữ liệu | Đọc `model_settings`, `registry.json`, `signs.json` · Ghi `detection_runs`, `detection_items`, file ảnh |
| NFR | NFR-002 (p95 ≤ 150 ms — mục tiêu), NFR-008 (kiểm tra upload ở server) |
| Endpoint | `POST /detect` (multipart: `image`, `model_id?`, `conf?`, `iou?`, `kind`) |

**Luồng chính** (thứ tự kiểm tra đúng như code)

1. Người dùng gửi ảnh, tuỳ chọn model và ngưỡng.
2. Kiểm `kind` ∈ {`image`, `snapshot`} (BR-DET-07⊕).
3. Chọn model: có `model_id` thì dùng, bỏ trống thì lấy model mặc định; model phải có trong registry và đang bật (BR-DET-03).
4. Kiểm ngưỡng: `conf` ∈ [0,05; 0,95], `iou` ∈ [0,1; 0,9]; bỏ trống `conf` → ngưỡng vận hành của model (hoặc 0,25), bỏ trống `iou` → 0,7 (BR-DET-02).
5. Kiểm và giải mã ảnh: JPEG / PNG / WebP / BMP, không rỗng, ≤ 10 MB, giải mã được, cạnh ngắn ≥ 32 px và cạnh dài ≤ 4096 px (BR-DET-01).
6. Engine suy luận (một lượt tại một thời điểm; model được nạp và giữ theo LRU).
7. Lưu ảnh (JPEG chất lượng 90, tên do server sinh), ghi lượt nhận diện kèm `model_id`, `model_version`, `conf`, `iou`, `latency_ms` (BR-DET-04⊕); gắn `trusted` cho từng biển và `review_status` cho lượt (BR-DET-05).
8. Trả lượt nhận diện kèm tên, nhóm, mô tả của từng biển lấy từ danh mục.

**Luồng thay thế**

- A1 (bước 6) Ảnh không có biển → 200, `items = []`, `n_detections = 0`, `review_status = auto`.
- A2 (bước 7) Mọi biển có `score ≥ 0,60` → `auto`; quy trình kết thúc.
- A3 (bước 7) Có ít nhất một biển `score < 0,60` → `needs_review` → tiếp BP-003.

**Ngoại lệ**

- E1 (bước 2) `kind` khác `image` / `snapshot` → 422 `VALIDATION_ERROR`, `details.field = kind` (trước 2026-12-06 là 400 — F-09).
- E2 (bước 3) `model_id` không có trong registry → 404 `NOT_FOUND`.
- E3 (bước 3) Model đang tắt → 400 `MODEL_DISABLED`.
- E4 (bước 3) Bỏ trống `model_id` nhưng chưa có model mặc định sẵn sàng → 503 `MODEL_UNAVAILABLE`.
- E5 (bước 4) Ngưỡng ngoài khoảng → 400 `INVALID_THRESHOLD`; giá trị không phải số → 422 `VALIDATION_ERROR`.
- E6 (bước 5) → 400 `UNSUPPORTED_MEDIA` · `EMPTY_FILE` · `FILE_TOO_LARGE` · `INVALID_IMAGE` · `INVALID_IMAGE_SIZE`.
- E7 (bước 6) Không nạp được model → 503 `MODEL_LOAD_FAILED`; không lưu gì.
- E8 (bước 6) Suy luận lỗi → 500 `INFERENCE_FAILED`; không lưu gì (ảnh chỉ được lưu sau khi suy luận xong).
- E9 Chưa đăng nhập → 401 `UNAUTHENTICATED`.

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant API as Backend
    participant MS as model_service
    participant DB as CSDL
    U->>API: POST /detect (ảnh, model_id, conf, iou)
    API->>MS: resolve model (BR-DET-03)
    API->>API: kiểm ngưỡng (BR-DET-02), kiểm ảnh (BR-DET-01)
    API->>MS: predict (khoá tuần tự)
    MS-->>API: danh sách phát hiện + latency
    API->>DB: lưu ảnh, lượt, từng biển, trusted, review_status (BR-DET-05)
    API-->>U: 200 lượt nhận diện
```

---

## BP-003 · Phản hồi đúng / sai kết quả nhận diện (human-in-the-loop)

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Chủ sở hữu lượt; Quản trị viên (được phản hồi cả lượt của người khác) |
| Tiền điều kiện | Lượt nhận diện tồn tại và thuộc phạm vi quyền của người gọi |
| Hậu điều kiện | `detection_items.feedback` cập nhật; `review_status` tính lại; audit `detection.feedback` |
| BR | BR-DET-06, BR-HIS-01 |
| SM | SM-001 |
| Dữ liệu | Ghi `detection_items.feedback`, `detection_runs.review_status`, `audit_logs` |
| Endpoint | `PATCH /history/{run_id}/items/{item_id}` thân `{"feedback": "correct" | "wrong" | null}` |

**Luồng chính**

1. Người dùng mở một lượt, thấy biển có nhãn "cần kiểm tra" (`trusted = false`).
2. Người dùng chọn đúng hoặc sai cho một biển.
3. Hệ thống kiểm quyền trên lượt (BR-HIS-01) và kiểm biển thuộc lượt đó.
4. Lưu phản hồi. Nếu lượt không ở `auto`: còn biển chưa tin cậy nào thiếu phản hồi → `needs_review`, ngược lại → `reviewed` (BR-DET-06).
5. Ghi audit (`item:<id>`, giá trị phản hồi hoặc `cleared`), trả lại toàn bộ lượt.

**Luồng thay thế**

- A1 (bước 2) Gửi `null` (hoặc thân rỗng `{}`) để xoá phản hồi → lượt `reviewed` quay về `needs_review` nếu biển đó chưa tin cậy.
- A2 (bước 2) Phản hồi cho biển **đã tin cậy** hoặc cho lượt `auto`: phản hồi vẫn được lưu và tính vào RM-006, trạng thái lượt không đổi.
- A3 Đổi `correct` ↔ `wrong` bất kỳ lúc nào; không giới hạn số lần.

**Ngoại lệ**

- E1 (bước 3) Lượt không tồn tại → 404 `NOT_FOUND`.
- E2 (bước 3) Lượt của người khác (người gọi không phải admin) → 403 `FORBIDDEN`.
- E3 (bước 3) `item_id` không thuộc lượt → 404 `NOT_FOUND`.
- E4 (bước 2) Giá trị khác `correct` / `wrong` / null → 422 `VALIDATION_ERROR`.

---

## BP-004 · So sánh đa kiến trúc trên cùng ảnh

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Người dùng, Quản trị viên |
| Hậu điều kiện | Mỗi model **thành công** có một lượt `kind = compare` cùng `compare_group`, dùng chung **một** file ảnh; model lỗi được báo trong `errors[]` |
| BR | BR-CMP-01, BR-CMP-02⊕, BR-CMP-03⊕, BR-DET-01, BR-DET-02, BR-DET-03, BR-DET-05 |
| SM | SM-001 (mỗi lượt khởi tạo độc lập) |
| Dữ liệu | Ghi `detection_runs`, `detection_items`, một file ảnh |
| Endpoint | `POST /compare` (multipart: `image`, `model_ids` cách nhau bằng dấu phẩy, `conf?`, `iou?`) |

**Luồng chính**

1. Người dùng chọn 2–4 model và một ảnh.
2. Kiểm số lượng: 2 ≤ số model ≤ 4, không trùng (BR-CMP-01).
3. Kiểm từng model có trong registry và đang bật (BR-DET-03) — **trước** khi suy luận.
4. Kiểm ngưỡng cho **mọi** model (bỏ trống `conf` → ngưỡng vận hành **riêng của model đó**) — trước khi suy luận (BR-DET-02).
5. Kiểm và giải mã ảnh (BR-DET-01).
6. Suy luận lần lượt từng model theo thứ tự gửi lên; **chưa ghi gì**. Model lỗi khi nạp hoặc suy luận được ghi vào `errors[]` (`model_id`, `code`, `message`), các model khác vẫn chạy (BR-CMP-03⊕).
7. Sinh `compare_group`, lưu ảnh **một lần**, ghi lượt của mọi model thành công trong **một** transaction (BR-CMP-02⊕); COMMIT lỗi → xoá ảnh vừa lưu.
8. Trả `{compare_group, runs[], errors[]}`; `runs` theo thứ tự model đã gửi, không gồm model lỗi.

**Ngoại lệ**

- E1 (bước 2) → 400 `INVALID_MODEL_COUNT`; thiếu hẳn trường `model_ids` hoặc chuỗi rỗng → 422 `VALIDATION_ERROR`.
- E2 (bước 3) Một model không tồn tại → 404 `NOT_FOUND`; một model đang tắt → 400 `MODEL_DISABLED`. Cả yêu cầu bị từ chối, chưa ghi gì.
- E3 (bước 5) Lỗi ảnh như BP-002 E6.
- E4 (bước 4) Ngưỡng ngoài khoảng → 400 `INVALID_THRESHOLD`; chưa suy luận, chưa ghi gì.
- E5 (bước 6) **Mọi** model đều lỗi → trả lỗi của model đầu tiên (503 `MODEL_LOAD_FAILED` / 500 `INFERENCE_FAILED`); không ghi lượt nào, không lưu ảnh. Chỉ một phần model lỗi → 200 kèm `errors[]` (luồng chính bước 6). Test: `test_compare_isolates_failing_model_FR_040`.

---

## BP-005 · Nhận diện thời gian thực và lưu khung hình

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Người dùng, Quản trị viên |
| Hậu điều kiện | Không có bản ghi nào cho các khung hình; chỉ khung người dùng chủ động lưu mới thành lượt `kind = snapshot` |
| BR | BR-RT-01, BR-DET-01 (không kiểm MIME), BR-DET-02, BR-DET-03, BR-DET-07⊕ |
| SM | SM-001 chỉ áp cho khung đã lưu |
| NFR | NFR-003 (≥ 10 FPS với model nano — mục tiêu) |
| Endpoint | `WS /api/v1/realtime?token=&model_id=&conf=` · `POST /detect` với `kind=snapshot` |

**Luồng chính**

1. Client mở WebSocket kèm token ở query, tuỳ chọn `model_id`, `conf`.
2. Server xác thực token, chọn model (BR-DET-03), kiểm `conf` (BR-DET-02), gửi `{"type": "ready", model_id, conf, user}`.
3. Client gửi từng khung JPEG dạng binary. Server giải mã (BR-DET-01), suy luận, trả `{"type": "result", latency_ms, image_w, image_h, detections[]}`; mỗi phát hiện có cờ `trusted`. **Không ghi CSDL, không lưu ảnh** (BR-RT-01).
4. Client có thể gửi văn bản JSON `{"model_id": …, "conf": …}` để đổi cấu hình giữa phiên; server trả `ready` mới.
5. Muốn giữ một khung: client gọi `POST /detect` với `kind=snapshot` → đi theo BP-002, tạo lượt `snapshot`.
6. Client đóng kết nối.

**Luồng thay thế**

- A1 (bước 4) Đổi model nhưng không gửi `conf` → giữ `conf` đang dùng (không tự chuyển sang ngưỡng vận hành của model mới).

**Ngoại lệ**

- E1 (bước 2) Token thiếu / sai / hết hạn / tài khoản bị khoá → gửi `{"type": "error", "code": "UNAUTHENTICATED"}` rồi đóng với mã **4401**.
- E2 (bước 2) Model không tồn tại (`NOT_FOUND`), đang tắt (`MODEL_DISABLED`), chưa có mặc định (`MODEL_UNAVAILABLE`), `conf` ngoài khoảng (`INVALID_THRESHOLD`) hoặc không phải số (`VALIDATION_ERROR`) → gửi `error` rồi đóng với mã **4400**.
- E3 (bước 3) Khung không giải mã được hoặc sai kích thước → `error` với `INVALID_IMAGE` / `FILE_TOO_LARGE` / `INVALID_IMAGE_SIZE`; kết nối **giữ nguyên**. Khung rỗng bị bỏ qua, không trả gì.
- E4 (bước 3) Lỗi model → `error` với `MODEL_LOAD_FAILED` / `INFERENCE_FAILED`; kết nối giữ nguyên.
- E5 (bước 4) Cấu hình sai → `error` với `INVALID_THRESHOLD` / `NOT_FOUND` / `MODEL_DISABLED` / `VALIDATION_ERROR` (JSON hỏng); cấu hình cũ vẫn dùng.

**Giới hạn đã biết** (đã chạy thử): quyền chỉ kiểm lúc bắt tay — khoá tài khoản hoặc tắt model giữa phiên **không** ngắt phiên đang mở; văn bản JSON không phải object (ví dụ `[1]`) làm rớt kết nối. Nhận diện tệp video (FR-051) chưa cài.

```mermaid
sequenceDiagram
    participant C as Trình duyệt
    participant S as Backend WS
    C->>S: mở /realtime kèm token, model_id, conf
    S-->>C: ready
    loop mỗi khung hình
        C->>S: JPEG binary
        S-->>C: result (không lưu, BR-RT-01)
    end
    C->>S: POST /detect kind=snapshot (tuỳ chọn)
    S-->>C: lượt snapshot đã lưu
```

---

## BP-006 · Tra cứu danh mục biển báo

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Khách, Người dùng, Quản trị viên (endpoint công khai) |
| BR | BR-CAT-01⊕ |
| Dữ liệu | Đọc `vntsr/data/signs.json` (nạp một lần, giữ trong bộ nhớ) |
| Endpoint | `GET /signs?q=&group=`, `GET /signs/{class_id}` |

**Luồng chính**

1. Mở danh mục: `GET /signs` trả 52 lớp và danh sách nhóm kèm màu, số lớp mỗi nhóm.
2. Lọc theo `group` và / hoặc từ khoá `q` (so khớp chuỗi con, không phân biệt hoa thường, trên mã, tên Việt, tên Anh). `groups[]` luôn tính trên toàn bộ danh mục.
3. Xem chi tiết: `GET /signs/{class_id}` trả mã, tên Việt / Anh, nhóm, mô tả.

**Luồng thay thế**

- A1 Số mẫu của lớp trong dữ liệu không nằm trong API danh mục; giao diện ghép từ `GET /experiments/dataset` (cần đăng nhập) — GAP-03.
- A2 `group` không tồn tại hoặc `q` không khớp → 200 với `items = []`.

**Ngoại lệ**

- E1 (bước 3) `class_id` ngoài 0–51 → 404 `NOT_FOUND`; không phải số nguyên → 422 `VALIDATION_ERROR`.

---

## BP-007 · Xem lịch sử, xoá và xuất CSV

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Người dùng (của mình), Quản trị viên (tất cả, hoặc `mine=true`) |
| BR | BR-HIS-01, BR-HIS-02⊕, BR-HIS-03⊕ |
| Dữ liệu | Đọc `detection_runs`, `detection_items`, `users` · Xoá `detection_runs` (+ `detection_items`, file ảnh) · Ghi `audit_logs` |
| Endpoint | `GET /history`, `GET /history/{run_id}`, `GET /history/{run_id}/image?token=`, `DELETE /history/{run_id}`, `GET /history/export.csv` |

**Luồng chính**

1. Danh sách: `GET /history` phân trang ở server (`page`, `page_size` ≤ 100, mặc định 12), mới nhất trước; lọc theo `model_id`, `kind`, `review_status`, `class_id`, `date_from`, `date_to` (UTC, `date_to` tính hết ngày); phạm vi theo quyền (BR-HIS-01).
2. Chi tiết: `GET /history/{run_id}`; ảnh gốc: `GET /history/{run_id}/image?token=<JWT>` (token ở query để dùng trong thẻ `<img>`).
3. Xoá: `DELETE /history/{run_id}` → xoá cứng lượt và các biển, ghi audit `history.delete`; file ảnh chỉ bị xoá khi không còn lượt nào tham chiếu (BR-HIS-02⊕) → 204.
4. Xuất: `GET /history/export.csv` với cùng bộ lọc → CSV UTF-8 có BOM, mỗi dòng một biển; lượt không có biển vẫn có một dòng "(không phát hiện biển)" (BR-HIS-03⊕).
5. Ghi audit `history.export` kèm số lượt đã xuất.

**Luồng thay thế**

- A1 (bước 1) Admin gửi `mine=true` → chỉ lượt của chính admin.
- A2 (bước 4) `export.csv` **không** có tham số `mine`: admin luôn xuất toàn hệ thống.

**Ngoại lệ**

- E1 Lượt không tồn tại → 404 `NOT_FOUND`.
- E2 Lượt của người khác → 403 `FORBIDDEN` (xem, ảnh, xoá, phản hồi đều vậy).
- E3 (bước 2) File ảnh đã mất trên đĩa → 404 `NOT_FOUND`; ảnh gọi không kèm `token` ở query → 401 `UNAUTHENTICATED` (endpoint này **không** đọc header `Authorization`).
- E4 (bước 1) `page_size` > 100 hoặc ngày sai định dạng → 422 `VALIDATION_ERROR`.

---

## BP-008 · Xem thống kê sử dụng

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Người dùng (của mình), Quản trị viên (toàn hệ thống hoặc `mine=true`) |
| BR | BR-HIS-01 |
| RM | RM-001 … RM-011 |
| Endpoint | `GET /stats/overview?days=14&mine=false` |

**Luồng chính**

1. Mở trang thống kê; client gọi `GET /stats/overview` (`days` 1–90, mặc định 14).
2. Server tính trực tiếp từ `detection_runs`, `detection_items` trong phạm vi quyền; trường `scope` cho biết `mine` hay `all`.
3. Hiển thị tổng, phân rã theo lớp, nhóm, model, ngày, trạng thái duyệt, phản hồi.

**Luồng thay thế**

- A1 Chưa có lượt nào → mọi tổng bằng 0, `by_day` vẫn đủ `days` phần tử bằng 0, `confirmed_precision = null`.
- A2 Tham số `days` **chỉ** ảnh hưởng `by_day`; mọi chỉ số khác tính trên toàn thời gian (xem RM và Q-06).

**Ngoại lệ**

- E1 `days` ngoài 1–90 → 422 `VALIDATION_ERROR`.

---

## BP-009 · Xem kết quả nghiên cứu

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Người dùng, Quản trị viên |
| BR | BR-EXP-01⊕ |
| RM | RM-020 … RM-031 |
| Dữ liệu | Đọc `artifacts/reports/summary.json`, `artifacts/reports/data/dataset_stats.json`, hình trong `artifacts/reports/figures/` |
| Endpoint | `GET /experiments/summary`, `GET /experiments/dataset`, file tĩnh `/reports/...` |

**Luồng chính**

1. Client gọi `GET /experiments/summary` → server trả **nguyên văn** file do `ml.make_report` sinh (đọc lại ở mỗi request, không tính toán, không nội suy).
2. Client gọi `GET /experiments/dataset` cho thống kê dữ liệu.
3. Hình của từng run được tải qua đường dẫn tĩnh `/reports/figures/runs/<model_id>/<tên file>` ghi sẵn trong `summary.json`.

**Ngoại lệ**

- E1 File chưa tồn tại → 404 `REPORT_NOT_READY` (thông báo kèm lệnh `python -m ml.make_report`); giao diện hiển thị trạng thái chờ, không hiển thị số giả.

---

## BP-010 · Quản trị model

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Quản trị viên |
| Hậu điều kiện | `model_settings` cập nhật; luôn đúng một model mặc định đang bật; audit `admin.model.update` |
| BR | BR-MDL-01, BR-MDL-02, BR-MDL-03, BR-MDL-04⊕, BR-MDL-05⊕ |
| SM | SM-002 |
| Endpoint | `GET /models`, `PATCH /admin/models/{model_id}` thân `{"enabled"?: bool, "is_default"?: bool}` |

**Luồng chính**

1. Admin mở danh sách: `GET /models` trả mọi model trong registry (kể cả đã tắt) kèm `enabled`, `is_default`, `loaded`, metric, độ trễ; không có trường `path`.
2. Admin tắt hoặc bật một model → `PATCH` với `enabled`.
3. Admin đặt mặc định → `PATCH` với `is_default = true`; model mặc định cũ tự bỏ cờ trong cùng transaction.
4. Ghi `updated_by`, audit `admin.model.update` kèm thân yêu cầu.
5. Thay đổi có hiệu lực ngay ở request kế tiếp (BP-002 bước 3).

**Luồng thay thế**

- A1 Bật và đặt mặc định một model đang tắt trong **một** yêu cầu (`enabled = true, is_default = true`) → hợp lệ.
- A2 Khi khởi động, `sync_settings` tạo dòng cho model mới trong registry và sửa lại nếu số model mặc định đang bật khác 1: ưu tiên model `recommended`, không có thì model đầu tiên (BR-MDL-01).

**Ngoại lệ** (bảng đầy đủ 27 tổ hợp ở BUSINESS_RULES.md)

- E1 Tắt model đang mặc định → 400 `CANNOT_DISABLE_DEFAULT`.
- E2 Bỏ cờ mặc định của model đang mặc định → 400 `DEFAULT_REQUIRED`.
- E3 Đặt model đang tắt làm mặc định → 400 `MODEL_DISABLED`.
- E4 `model_id` không có trong registry → 404 `NOT_FOUND`.
- E5 Người gọi không phải admin → 403 `FORBIDDEN`; chưa đăng nhập → 401 `UNAUTHENTICATED`.

**Giới hạn đã khắc phục (F-01, ADR-024):** model xuất hiện trong registry sau khi server khởi động trước đây chưa có dòng `model_settings` và không đặt mặc định được; nay `model_settings` tự đồng bộ ở request kế tiếp khi registry đổi, dòng mới có `enabled = true` tường minh. Test `tests/api/test_step06_fixes.py::test_F01_*`.

---

## BP-011 · Quản trị người dùng

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Quản trị viên |
| Hậu điều kiện | `users.role` / `users.is_active` cập nhật; audit `admin.user.update` |
| BR | BR-IAM-03, BR-IAM-04, BR-IAM-05⊕ |
| SM | SM-003 |
| Endpoint | `GET /admin/users?q=&page=&page_size=`, `PATCH /admin/users/{user_id}` thân `{"role"?: "admin" | "user", "is_active"?: bool}` |

**Luồng chính**

1. Admin mở danh sách người dùng (tìm theo tên đăng nhập hoặc họ tên, phân trang, mặc định 20, tối đa 100).
2. Admin khoá / mở (`is_active`) hoặc đổi vai trò (`role`).
3. Hệ thống chặn thao tác tự khoá / tự hạ quyền (BR-IAM-04), cập nhật, ghi audit kèm thân yêu cầu.
4. Hiệu lực ngay: tài khoản bị khoá không đăng nhập được và token cũ bị từ chối (BR-IAM-03); vai trò mới áp dụng ở request kế tiếp.

**Ngoại lệ**

- E1 Admin sửa chính mình với `is_active = false` hoặc `role = user` → 400 `CANNOT_MODIFY_SELF`.
- E2 `user_id` không tồn tại → 404 `NOT_FOUND`; `role` ngoài `admin` / `user` → 422 `VALIDATION_ERROR`.
- E3 Người gọi không phải admin → 403 `FORBIDDEN`.

---

## BP-012 · Nghiên cứu ngoại tuyến: dữ liệu → huấn luyện → đánh giá → benchmark → báo cáo + registry

| Thuộc tính | Giá trị |
| --- | --- |
| Actor | Nhà nghiên cứu (chạy lệnh), Pipeline nghiên cứu (tác nhân hệ thống) |
| Tiền điều kiện | Dữ liệu gốc ở `data/raw/vnts/archive`; GPU rảnh khi huấn luyện và benchmark |
| Hậu điều kiện | `artifacts/reports/summary.json`, `tables/model_comparison.csv`, hình, và `artifacts/models/registry.json` — nguồn số liệu duy nhất cho MOD-07, MOD-08 và khóa luận |
| BR | BR-ML-01⊕ … BR-ML-07⊕ |
| RM | RM-020 … RM-031 |
| NFR | NFR-005 (tái lập), NFR-006 (trung thực số liệu), NFR-015 (ngân sách huấn luyện) |
| Giao tiếp với web app | **Chỉ qua file** trong `artifacts/`; không gọi API, không ghi CSDL |

**Luồng chính**

1. **Chuẩn bị dữ liệu** — `python -m ml.prepare_data`: đối chiếu danh mục với `classes.txt`, xác thực ảnh và nhãn (BR-ML-02⊕), gom cảnh, chia train / val / test theo cảnh có phân tầng lớp với seed 42 (BR-ML-01⊕); ghi bố cục YOLO, annotation COCO, `manifest.json` kèm `data_hash` (BR-ML-07⊕) và `dataset_stats.json`.
2. **Huấn luyện** — `python -m ml.train --exp <ID>` (hoặc `python -m ml.run_queue` đọc `queue.txt`, mỗi run một tiến trình): fine-tune từ trọng số pretrained, chọn checkpoint theo validation, ghi `run_meta.json`, chép trọng số tốt nhất sang `artifacts/models/<ID>/`. Tập test không được dùng (BR-ML-03⊕).
3. **Đánh giá thống nhất** — `python -m ml.evaluate --models … --split val`: mọi họ kiến trúc suy luận qua `vntsr.engines` với `conf = 0,001` và chấm bằng pycocotools (BR-ML-04⊕); ngưỡng vận hành = ngưỡng F1 tốt nhất trên validation. Chỉ model đã chốt mới chạy `--split test`, dùng lại ngưỡng của validation (BR-ML-03⊕).
4. **Export và benchmark** — `python -m ml.export` (ONNX, OpenVINO, TensorRT FP16) và `python -m ml.benchmark` (p50, p95, FPS, kích thước, tham số, GFLOPs trên GPU / CPU).
5. **Sinh báo cáo và registry** — `python -m ml.make_report [--figures]`: chỉ gom run `done` có trọng số (BR-ML-05⊕), chọn model khuyến nghị (BR-ML-06⊕), ghi `summary.json`, bảng CSV, `registry.json`, hình.
6. **Web app nhận kết quả** — `model_service.registry()` đọc lại `registry.json` khi file đổi; `model_settings` được đồng bộ ở lần khởi động kế tiếp (BP-010 A2); MOD-07 đọc `summary.json` ở mỗi request.

**Luồng thay thế**

- A1 (bước 2) `--smoke`: 1 epoch trên 10% dữ liệu, không chép trọng số sang `artifacts/models/`.
- A2 (bước 2) Hàng đợi bỏ qua run đã `done`; `queue.txt` được đọc lại trước mỗi run nên có thể thêm / đổi thứ tự khi đang chạy.
- A3 (bước 3, 4) File kết quả đã có thì bỏ qua, trừ khi dùng `--force`.
- A4 (bước 5) Model tham chiếu trong `external_models.yaml` được đưa vào với `source = external`, `comparable = false`, không tham gia chọn khuyến nghị.

**Ngoại lệ**

- E1 (bước 1) Danh mục không khớp `classes.txt` → dừng (`AssertionError`).
- E2 (bước 1) Ảnh hỏng, thiếu file nhãn → bỏ qua ảnh đó, ghi vào `validation.corrupt_images` / `missing_label_files`; dòng nhãn sai → bỏ dòng, đếm vào `n_label_errors`.
- E3 (bước 2) Run lỗi → `run_meta.json` có `status = failed` kèm `error`; hàng đợi ghi `failed (rc=…)`, **không chạy lại trong cùng phiên**, chuyển sang run kế tiếp.
- E4 (bước 2) Mã thực nghiệm sai trong `queue.txt` → hàng đợi dừng với "QUEUE config error".
- E5 (bước 3, 4) Chưa có trọng số → `FileNotFoundError` "Chưa có trọng số cho …".
- E6 (bước 4) Export lỗi → ghi `status = failed` vào `benchmark/_export_log.json`, tiếp tục định dạng khác; benchmark lỗi → in "THẤT BẠI" kèm lý do, không ghi file.
- E7 (bước 5) Run chưa `done` hoặc thiếu trọng số → không vào `summary.json` / `registry.json`.
- E8 (bước 5) Thiếu dữ liệu cho một hình → bỏ qua hình đó và in lý do.

```mermaid
flowchart LR
    A["1. prepare_data"] --> B["2. train / run_queue"]
    B --> C["3. evaluate val"]
    C --> D["3b. evaluate test cho model đã chốt"]
    C --> E["4. export + benchmark"]
    D --> F["5. make_report"]
    E --> F
    F --> G["summary.json + hình"]
    F --> H["registry.json"]
    G --> I["MOD-07 Kết quả nghiên cứu"]
    H --> J["MOD-08 Quản trị model"]
```

---

## Event storming rút gọn

| Sự kiện (quá khứ) | Lệnh | Actor | Aggregate | Chính sách tiếp theo |
| --- | --- | --- | --- | --- |
| Tài khoản đã được tạo | `register` | Khách | User | Cấp token ngay; ghi audit |
| Tài khoản đã bị khoá | `patch_user` | Quản trị viên | User | Token cũ bị từ chối ở request kế tiếp |
| Lượt nhận diện đã được ghi | `run_detection` | Người dùng | DetectionRun | Có biển dưới ngưỡng tự chấp nhận → `needs_review` |
| Lần so sánh đã hoàn tất | `compare` | Người dùng | DetectionRun × N (chung `compare_group`) | — |
| Phản hồi đã được ghi | `feedback` | Chủ sở hữu / admin | DetectionRun (gồm DetectionItem) | Hết biển chờ phản hồi → `reviewed` |
| Lượt nhận diện đã bị xoá | `delete_run` | Chủ sở hữu / admin | DetectionRun | Không còn lượt nào dùng ảnh → xoá file |
| Lịch sử đã được xuất | `export_csv` | Người dùng / admin | (chỉ đọc) | Ghi audit |
| Model đã được tắt / bật / đặt mặc định | `patch_model` | Quản trị viên | ModelSetting | Model mặc định cũ bỏ cờ; có hiệu lực ngay cho BP-002 |
| Registry đã được sinh lại | `make_report` | Pipeline nghiên cứu | (file) registry | Lần khởi động kế tiếp đồng bộ `model_settings` |
| Run huấn luyện đã xong / đã lỗi | `ml.train` | Pipeline nghiên cứu | (file) run_meta | Hàng đợi chọn run kế tiếp |

Không có chính sách chạy theo thời gian (không scheduler, không job nền, không thông báo).

## Aggregate · entity · value object

| Khái niệm | Loại | Bất biến phải giữ | BR |
| --- | --- | --- | --- |
| User | Aggregate root | `username` duy nhất không phân biệt hoa thường; `role` ∈ {admin, user} | BR-IAM-01, CHECK `ck_users_role` |
| DetectionRun (gồm DetectionItem) | Aggregate root | `kind` và `review_status` trong tập cho phép; `review_status` nhất quán với `trusted` + `feedback` của các biển; thuộc đúng một người dùng | BR-DET-05, BR-DET-06, CHECK `ck_runs_kind`, `ck_runs_review` |
| DetectionItem | Entity thuộc DetectionRun | `feedback` ∈ {null, correct, wrong}; `trusted` chốt lúc tạo | CHECK `ck_items_feedback` |
| ModelSetting | Aggregate root (tập hợp mọi dòng) | Đúng một dòng `is_default` trong các model đang bật; model mặc định không bị tắt | BR-MDL-01, 02, 03 |
| Model (mục registry) | Entity chỉ đọc (file) | File trọng số tồn tại | BR-MDL-05⊕ |
| Sign | Entity danh mục chỉ đọc | 52 mục, `id` liên tục 0–51 | BR-CAT-01⊕ |
| Detection | Value object | `class_id` 0–51, `score`, `box` | — |
| Ngưỡng (`conf`, `iou`) | Value object | Trong khoảng cho phép | BR-DET-02 |
| AuditLog | Entity chỉ thêm | — | FR-014 |

## Ma trận truy vết FR → BP → BR → SM → RM

| FR | Ưu tiên | BP | BR | SM | RM |
| --- | :-: | --- | --- | --- | --- |
| FR-001 | Must | BP-012 (bước 1) | BR-ML-01⊕, BR-ML-02⊕, BR-ML-07⊕ | — | RM-020 |
| FR-002, FR-004 | Must | BP-012 (bước 2) | BR-ML-03⊕ | — | RM-027 |
| FR-003 | Must | BP-012 (bước 2, A2, E3) | — | — | — |
| FR-005 | Must | BP-012 (bước 3) | BR-ML-03⊕, BR-ML-04⊕ | — | RM-021 … RM-025 |
| FR-006 | Must | BP-012 (bước 4) | — | — | RM-026, RM-029 |
| FR-007 | Must | BP-012 (bước 5) | BR-ML-05⊕, BR-ML-06⊕ | — | RM-020 … RM-031 |
| FR-008 | Could | BP-012 (A4) | BR-ML-06⊕ | — | RM-028 |
| FR-010 | Must | BP-001 | BR-IAM-01, BR-IAM-02, BR-IAM-06⊕ | SM-003 | — |
| FR-011 | Must | BP-001 | BR-IAM-03, BR-IAM-07⊕ | SM-003 | — |
| FR-012 | Must | BP-001, BP-011 | BR-IAM-05⊕ | — | — |
| FR-013 | Should | BP-011 | BR-IAM-03, BR-IAM-04 | SM-003 | RM-007 |
| FR-014 | Should | BP-001, 003, 007, 010, 011 | (ghi audit — chưa có mã BR, chưa có test) | — | — |
| FR-020, FR-021 | Must | BP-006 | BR-CAT-01⊕ | — | RM-020 (số mẫu theo lớp) |
| FR-030, FR-031 | Must | BP-002 | BR-DET-02, BR-DET-03, BR-DET-04⊕ | SM-001 | RM-001 … RM-003 |
| FR-032 | Must | BP-002 | BR-DET-01, BR-DET-02, BR-DET-03, BR-DET-07⊕ | — | — |
| FR-033 | Should | BP-002 | BR-DET-05 | SM-001 | RM-004, RM-005 |
| FR-034 | Should | BP-003 | BR-DET-06, BR-HIS-01 | SM-001 | RM-005, RM-006 |
| FR-040 | Must | BP-004 | BR-CMP-01, BR-CMP-02⊕, BR-CMP-03⊕ | SM-001 | RM-010 |
| FR-050 | Should | BP-005 | BR-RT-01 | — | — |
| FR-051 | Should | (chưa cài — GAP-02) | — | — | — |
| FR-060 | Must | BP-002, BP-004 | BR-DET-04⊕ | SM-001 | RM-001 |
| FR-061 | Must | BP-007 | BR-HIS-01, BR-HIS-02⊕ | — | — |
| FR-062 | Should | BP-008 | BR-HIS-01 | — | RM-001 … RM-011 |
| FR-063 | Could | BP-007 | BR-HIS-01, BR-HIS-03⊕ | — | RM-012 |
| FR-070, FR-071 | Must / Should | BP-009 | BR-EXP-01⊕ | — | RM-020 … RM-031 |
| FR-080 | Must | BP-010 | BR-MDL-04⊕, BR-MDL-05⊕ | SM-002 | — |
| FR-081 | Must | BP-010 | BR-MDL-02, BR-DET-03 | SM-002 | — |
| FR-082 | Must | BP-010 | BR-MDL-01, BR-MDL-02, BR-MDL-03 | SM-002 | — |
| FR-090 | Must | (không có BP — endpoint kỹ thuật `GET /health`) | — | — | — |

Ô trống đã giải thích: FR-003, FR-006 là yêu cầu vận hành pipeline, không có quy tắc nghiệp vụ riêng; FR-051 chưa cài đặt; FR-090 là kiểm tra kỹ thuật.

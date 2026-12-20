# D05 — Sơ đồ tuần tự (Sequence Diagrams)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D05a Đăng nhập · D05b Nhận diện ảnh · D05c So sánh đa kiến trúc · D05d Thời gian thực qua WebSocket · D05e Phản hồi đúng/sai · D05f Lịch sử có phân trang và xuất CSV · D05g Bảng kết quả thực nghiệm |
| Mục tiêu | Cho thấy thứ tự lời gọi thật giữa trình duyệt, router, service, engine, CSDL và file; vị trí kiểm tra, transaction và xử lý lỗi. |
| Phạm vi | Các thao tác quan trọng của MOD-01, 03, 04, 05, 06, 07. |
| Tác nhân / thành phần | `SPA` (frontend), `API` (router FastAPI + dependency `deps`), `DS` (`detection_service`), `MS` (`model_service`), `ENG` (`vntsr.engines`), `DB` (SQLite qua SQLAlchemy), `FS` (kho ảnh / `artifacts`). |
| Giải thích luồng | Xem từng sơ đồ; tên hàm và mã lỗi lấy từ code. |
| Giả định kỹ thuật | Token JWT HS256 sống `VNTSR_TOKEN_MINUTES` = 720 phút, gửi qua header `Authorization: Bearer`; riêng WebSocket và ảnh lịch sử (`<img src>`) gửi token qua query `?token=` vì trình duyệt không gắn header được cho hai trường hợp này. |
| Tài liệu liên quan | `docs/13_api_and_interface_contracts.md`, `docs/api/openapi.json`, `docs/architecture/AUTHENTICATION_FLOW.md` |
| Trạng thái | **Existing** — các luồng đều có test API trong `tests/api/`. |

## D05a — Đăng nhập

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant SPA
    participant API as API /auth/login
    participant DB
    U->>SPA: Nhập tên đăng nhập, mật khẩu
    SPA->>API: POST /api/v1/auth/login {username, password}
    API->>DB: SELECT users WHERE lower(username) = lower(:u)
    alt Không có user hoặc bcrypt.checkpw sai
        API-->>SPA: 401 INVALID_CREDENTIALS
    else Tài khoản bị khoá (is_active = false, BR-IAM-03)
        API-->>SPA: 403 ACCOUNT_LOCKED
    else Hợp lệ
        API->>DB: INSERT audit_logs (auth.login), COMMIT
        API->>API: create_token(sub = user.id, role, exp = now + 720 phút)
        API-->>SPA: 200 {access_token, user}
        SPA->>SPA: Lưu token (localStorage), AuthContext cập nhật
        SPA-->>U: Chuyển tới trang Nhận diện
    end
```

## D05b — Nhận diện ảnh

```mermaid
sequenceDiagram
    autonumber
    participant SPA
    participant API as API /detect
    participant MS as model_service
    participant DS as detection_service
    participant ENG as Engine
    participant FS as Kho ảnh
    participant DB
    SPA->>API: POST /api/v1/detect (multipart: image, model_id?, conf?, iou?, kind)
    API->>API: current_user (giải mã JWT, kiểm user còn hoạt động)
    API->>MS: resolve(model_id) — BR-DET-03
    MS->>DB: SELECT model_settings
    MS-->>API: spec (đường dẫn trọng số, imgsz, operating_conf, version)
    API->>DS: validate_thresholds — BR-DET-02
    API->>DS: decode_image — BR-DET-01
    API->>DS: run_detection (trong thread pool)
    DS->>MS: predict(spec, ảnh, conf, iou)
    MS->>MS: engine(spec): LRU, nạp nếu chưa có, đẩy model cũ nhất khi vượt 3
    MS->>ENG: predict (giữ khoá suy luận)
    ENG-->>MS: danh sách Detection(class_id, score, box)
    MS-->>DS: detections, latency_ms
    DS->>FS: Ghi uploads/YYYYMM/uuid.jpg
    DS->>DS: review_status = needs_review nếu có điểm < 0.60 (BR-DET-05)
    DS->>DB: INSERT detection_runs + detection_items, COMMIT
    DS-->>API: run
    API-->>SPA: 200 run (items kèm mã biển, tên tiếng Việt, trusted)
    Note over API,ENG: Lỗi nạp model → 503 MODEL_LOAD_FAILED, lỗi suy luận → 500 INFERENCE_FAILED. Cả hai xảy ra trước khi ghi file và CSDL.
```

## D05c — So sánh đa kiến trúc

```mermaid
sequenceDiagram
    autonumber
    participant SPA
    participant API as API /compare
    participant MS as model_service
    participant DS as detection_service
    participant FS as Kho ảnh
    participant DB
    SPA->>API: POST /api/v1/compare (image, model_ids = "A,B,C", conf?, iou?)
    API->>API: BR-CMP-01: 2 đến 4 model, không trùng
    loop Mỗi model_id
        API->>MS: resolve(model_id)
        API->>DS: validate_thresholds(conf, iou, spec)
    end
    API->>DS: decode_image
    API->>DS: run_compare (thread pool)
    loop Mỗi model (tuần tự)
        DS->>MS: predict
        opt Model lỗi (AppError)
            DS->>DS: errors.append({model_id, code, message})
        end
    end
    alt Tất cả model đều lỗi
        DS-->>API: ném lỗi đầu tiên (503 hoặc 500)
        API-->>SPA: envelope lỗi, không có gì được ghi
    else Ít nhất một model thành công
        DS->>FS: save_image (một lần cho cả nhóm)
        DS->>DB: INSERT run + items cho các model thành công (compare_group = uuid4), một COMMIT
        Note over DS,FS: COMMIT lỗi → ROLLBACK và xoá ảnh vừa ghi
        API-->>SPA: 200 {compare_group, runs[], errors[]}
    end
```

## D05d — Nhận diện thời gian thực qua WebSocket

```mermaid
sequenceDiagram
    autonumber
    participant CAM as Camera (trình duyệt)
    participant SPA
    participant WS as API /realtime (WebSocket)
    participant MS as model_service
    SPA->>WS: Kết nối ws://…/api/v1/realtime?token=…&model_id=…&conf=…
    WS->>WS: user_from_token, resolve(model_id), validate_thresholds
    alt Token sai hoặc tham số sai
        WS-->>SPA: {"type": "error", code} rồi đóng (4401 hoặc 4400)
    else Hợp lệ
        WS-->>SPA: {"type": "ready", model_id, conf}
        loop Mỗi khung (SPA chỉ gửi khung mới khi đã nhận kết quả khung trước)
            CAM->>SPA: Khung video
            SPA->>WS: Nhị phân JPEG
            WS->>MS: predict (thread pool)
            MS-->>WS: detections, latency_ms
            WS-->>SPA: {"type": "result", detections, latency_ms}
        end
        opt Đổi model hoặc ngưỡng giữa chừng
            SPA->>WS: Văn bản JSON {model_id?, conf?}
            WS-->>SPA: {"type": "ready"} hoặc {"type": "error"}
        end
    end
    Note over WS: BR-RT-01: không lưu từng khung. Muốn giữ khung nào thì SPA gọi POST /detect với kind = snapshot.
```

## D05e — Phản hồi đúng/sai cho một biển (human-in-the-loop)

```mermaid
sequenceDiagram
    autonumber
    participant SPA
    participant API as API /history/{run}/items/{item}
    participant DB
    SPA->>API: PATCH {feedback: correct | wrong | null}
    API->>DB: SELECT detection_runs (get_run)
    alt Không tồn tại
        API-->>SPA: 404 NOT_FOUND
    else Không phải chủ sở hữu và không phải admin (BR-HIS-01)
        API-->>SPA: 403 FORBIDDEN
    else Hợp lệ
        API->>DB: UPDATE detection_items.feedback
        API->>API: BR-DET-06: tính lại review_status (trừ lượt auto)
        API->>DB: INSERT audit_logs (detection.feedback), COMMIT
        API-->>SPA: 200 run đã cập nhật
        SPA->>SPA: Ghi kết quả mới vào cache TanStack Query (lỗi → toast, giữ trạng thái cũ)
    end
```

## D05f — Lịch sử có phân trang, lọc và xuất CSV

```mermaid
sequenceDiagram
    autonumber
    participant SPA
    participant API as API /history
    participant DB
    SPA->>API: GET /history?page&page_size&model_id&kind&review_status&class_id&date_from&date_to
    API->>API: scoped(): user thường chỉ thấy lượt của mình (BR-HIS-01)
    API->>DB: SELECT COUNT(*) + SELECT … ORDER BY created_at DESC LIMIT/OFFSET
    API-->>SPA: 200 {items, total, page, page_size}
    SPA->>API: GET /history/export.csv (cùng bộ lọc)
    API->>DB: SELECT lượt + biển theo phạm vi
    API-->>SPA: 200 text/csv (UTF-8 BOM, mở được bằng Excel)
```

## D05g — Bảng kết quả thực nghiệm

```mermaid
sequenceDiagram
    autonumber
    participant SPA
    participant API as API /experiments
    participant FS as artifacts/reports
    SPA->>API: GET /api/v1/experiments/summary
    API->>FS: Đọc summary.json (sinh bởi ml.make_report)
    alt Chưa có file
        API-->>SPA: 404 REPORT_NOT_READY (kèm lệnh cần chạy)
    else Có file
        API-->>SPA: 200 summary (mAP, độ trễ, đường cong huấn luyện, phát hiện)
        SPA->>FS: GET /reports/figures/*.png (tĩnh)
    end
```

**Truy vết:** D05a → `backend/app/routers/auth.py::login`, `backend/app/security.py`; D05b/c/d → `backend/app/routers/detect.py`; D05e/f → `backend/app/routers/history.py`; D05g → `backend/app/routers/experiments.py`.

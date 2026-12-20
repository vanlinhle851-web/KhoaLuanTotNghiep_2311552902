# 04 · Kiến trúc hệ thống

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/09](09_codebase_structure.md), [docs/12](12_deployment_and_mlops.md), [docs/13](13_api_and_interface_contracts.md), [docs/16](16_architecture_decision_records.md)
>
> Đây là kiến trúc mức tổng thể. Thiết kế chi tiết (ERD đầy đủ, sơ đồ tuần tự từng luồng) thuộc step 02. Trạng thái thành phần: **Có** = đã có mã tại ảnh chụp mã nguồn 2026-12-06 ([docs/09](09_codebase_structure.md#1-hiện-trạng-mã-nguồn)) · **Kế hoạch** = chưa có mã. Các mục mô tả backend dưới đây đã được đối chiếu với mã `backend/app/`.

## 1. Kiến trúc tổng thể

Hệ thống là một **monolith một máy** gồm hai mặt phẳng dùng chung gói lõi `vntsr/`:

- **Mặt phẳng nghiên cứu (offline)**: các lệnh trong `ml/` biến dữ liệu thô thành dữ liệu đã chia, mô hình đã huấn luyện, số liệu và hình.
- **Mặt phẳng ứng dụng (online)**: FastAPI phục vụ API và bản build tĩnh của frontend React; suy luận chạy trong cùng tiến trình.

Hai mặt phẳng chỉ giao tiếp qua **file artifact** (`artifacts/models/`, `artifacts/reports/`), không gọi lẫn nhau lúc chạy. Lý do chọn và phương án đã loại: ADR-008, ADR-009, ADR-010.

```mermaid
flowchart LR
    subgraph OFF["Mặt phẳng nghiên cứu - ml/"]
        PREP["prepare_data"]
        TRAIN["train + run_queue"]
        EVAL["evaluate"]
        BENCH["export + benchmark"]
        REP["make_report"]
    end
    subgraph ART["Kho artifact trên đĩa"]
        RAW[("data/raw/vnts")]
        PROC[("data/processed/vnts")]
        EXP[("artifacts/experiments")]
        MODELS[("artifacts/models")]
        REPORTS[("artifacts/reports")]
    end
    subgraph CORE["Lõi dùng chung - vntsr/"]
        CAT["catalog: 52 lớp"]
        ENG["engines: giao diện suy luận"]
    end
    subgraph ON["Mặt phẳng ứng dụng"]
        API["FastAPI - backend/app"]
        DB[("SQLite")]
        STORE[("backend/storage")]
        FE["React SPA - frontend"]
    end
    USER(["Người dùng - trình duyệt"])

    RAW --> PREP --> PROC
    PROC --> TRAIN --> EXP
    TRAIN --> MODELS
    MODELS --> EVAL --> REPORTS
    MODELS --> BENCH --> REPORTS
    REPORTS --> REP --> REPORTS
    REP --> MODELS
    CAT --> PREP
    ENG --> EVAL
    ENG --> BENCH
    MODELS --> ENG
    ENG --> API
    CAT --> API
    REPORTS --> API
    API --> DB
    API --> STORE
    USER --> FE --> API
```

## 2. Thành phần và trách nhiệm

| Thành phần | Trách nhiệm | Không làm | Trạng thái |
| --- | --- | --- | --- |
| `vntsr/catalog.py` | Nạp `vntsr/data/signs.json`; tra cứu lớp theo `class_id`; màu theo nhóm | Không truy cập DB | Có |
| `vntsr/engines/` | Giao diện suy luận thống nhất `predict(ảnh BGR, conf, iou, max_det)` trả danh sách `Detection(class_id, score, box)` theo pixel ảnh gốc. `UltralyticsEngine` (`ultra.py`) nạp `.pt`, `.onnx`, OpenVINO, TensorRT và ánh xạ tên lớp của model về `class_id` của catalog; `FasterRCNNEngine` (`frcnn.py`) nạp checkpoint torchvision | Không biết về HTTP, người dùng, DB | Có |
| `ml/prepare_data.py` | Xác thực, gom cảnh, chia tập, sinh COCO, manifest, thống kê | Không sửa dữ liệu thô | Có |
| `ml/train.py`, `ml/run_queue.py`, `ml/common.py` | Huấn luyện theo config, hàng đợi, metadata | Không đụng tập test | Có |
| `ml/train_frcnn.py` | Vòng huấn luyện Faster R-CNN (đa tỉ lệ, SGD, warmup + cosine, chọn checkpoint theo mAP@0.5:0.95 trên val) | | Có |
| `ml/registry.py`, `ml/configs/external_models.yaml` | Phân giải `model_id` (E.., X.., `<id>@<định dạng>`) thành file trọng số và metadata | | Có |
| `ml/evaluate.py` | Đánh giá thống nhất pycocotools; chọn ngưỡng vận hành trên val | Không chọn model theo test | Có |
| `ml/export.py`, `ml/benchmark.py` | Export ONNX / OpenVINO / TensorRT; đo độ trễ, FPS, kích thước | | Có mã, chưa có kết quả |
| `ml/make_report.py` | Tổng hợp `summary.json`, bảng CSV, và sinh `artifacts/models/registry.json` cho web app | Không tự tính lại metric, không có số gõ tay | Có |
| `backend/app/` | API, xác thực, phân quyền, nghiệp vụ 8 module, lưu lịch sử, phản hồi đúng / sai, audit | Không chứa logic huấn luyện; không import `ml` | Có |
| `frontend/` | Giao diện 8 module, vẽ hộp, biểu đồ | Không chứa quy tắc nghiệp vụ quyết định; server quyết định quyền | Có một phần (đang viết, chưa build; xem [docs/09](09_codebase_structure.md#1-hiện-trạng-mã-nguồn)) |

Ánh xạ module nghiệp vụ → thành phần:

| Module | Backend (file router) | Dùng lõi / artifact | Bảng dữ liệu chính |
| --- | --- | --- | --- |
| MOD-01 Tài khoản và phân quyền | `auth.py` (`/auth/*`, `/admin/users`) | | `users`, `audit_logs` |
| MOD-02 Danh mục biển báo | `catalog.py` (`/signs`) | `vntsr.catalog`, `dataset_stats.json` | (không, đọc file) |
| MOD-03 Nhận diện ảnh | `detect.py` (`POST /detect`) | `vntsr.engines` | `detection_runs`, `detection_items` |
| MOD-04 So sánh đa kiến trúc | `detect.py` (`POST /compare`) | `vntsr.engines` | `detection_runs` (`kind = compare`, chung `compare_group`) |
| MOD-05 Nhận diện thời gian thực | `detect.py` (`WS /realtime`) | `vntsr.engines` | (không lưu khung hình; khung chủ động lưu đi qua `POST /detect`, `kind = snapshot`) |
| MOD-06 Lịch sử và thống kê | `history.py` (`/history`, `/stats/overview`) | | `detection_runs`, `detection_items` |
| MOD-07 Bảng kết quả thực nghiệm | `experiments.py` (`/experiments/*`), file tĩnh `/reports` | `artifacts/reports/` | (không, đọc file) |
| MOD-08 Quản trị model | `catalog.py` (`/models`, `/admin/models`) | `artifacts/models/registry.json` | `model_settings` |

## 3. Luồng dữ liệu nghiên cứu

```mermaid
flowchart TD
    A["Dữ liệu thô VNTS: ảnh + nhãn YOLO"] --> B["Xác thực ảnh và nhãn"]
    B --> C["Gom cảnh theo chênh lệch thumbnail"]
    C --> D["Chia theo cảnh có phân tầng lớp, seed 42"]
    D --> E["Dữ liệu đã chia + COCO json + manifest + data_hash"]
    E --> F["Huấn luyện theo experiments.yaml"]
    F --> G["Chọn checkpoint tốt nhất trên validation"]
    G --> H["Đánh giá thống nhất trên val"]
    H --> I{"Đã chốt danh sách model?"}
    I -- "Chưa" --> F
    I -- "Rồi" --> J["Đánh giá một lần trên test"]
    G --> K["Export ONNX, OpenVINO, TensorRT"]
    K --> L["Benchmark độ trễ và mức giữ mAP"]
    J --> M["Bảng và hình trong artifacts/reports"]
    L --> M
    M --> N["MOD-07 và báo cáo khóa luận"]
```

## 4. Luồng xử lý suy luận (MOD-03)

```mermaid
sequenceDiagram
    participant U as Trình duyệt
    participant A as FastAPI
    participant S as Dịch vụ nhận diện
    participant E as Engine
    participant D as SQLite

    U->>A: POST /api/v1/detect (ảnh, model_id, conf, iou)
    A->>A: Kiểm tra JWT và quyền
    A->>S: Kiểm tra kích thước, loại file, giải mã ảnh
    S->>D: Đọc trạng thái model (bật, mặc định) và đối chiếu registry.json
    S->>E: Lấy engine từ bộ đệm hoặc nạp mới
    E->>E: Tiền xử lý, suy luận, hậu xử lý
    E-->>S: Danh sách phát hiện
    S->>S: Gắn thông tin biển từ catalog, gắn cờ tin cậy theo ngưỡng
    S->>D: Ghi detection_runs và detection_items
    S-->>A: Kết quả
    A-->>U: 200 JSON
```

Điểm thiết kế (đã có trong `backend/app/services/`):

- **Bộ đệm engine** giữ tối đa `VNTSR_MAX_LOADED_MODELS` model trong bộ nhớ (mặc định 4 = số model tối đa khi so sánh, xem NFR-004), loại bỏ model ít dùng nhất và gọi giải phóng bộ nhớ GPU; có khoá để chỉ một suy luận chạy tại một thời điểm.
- Suy luận là thao tác chặn nên chạy trong thread pool, không chặn vòng lặp sự kiện.
- **MOD-04** gọi lần lượt từng model trên cùng ảnh đã giải mã và lưu mỗi model một lượt. Model lỗi được báo riêng trong `errors[]`, các model thành công vẫn được lưu trong một transaction (FR-040, GAP-01 đã đóng).
- **Ngưỡng tin cậy nghiệp vụ**: biển có điểm dưới `VNTSR_AUTO_ACCEPT_SCORE` (0,60) được gắn `trusted = false`, lượt nhận diện chuyển `needs_review` và chờ người dùng phản hồi đúng / sai (FR-033, FR-034).
- **MOD-05 webcam**: trình duyệt gửi khung hình JPEG qua WebSocket `/api/v1/realtime` và nhận JSON kết quả từng khung (ADR-013). Phía trình duyệt nên chỉ gửi khung kế tiếp khi khung trước đã trả về để tự điều tiết `[ĐỀ XUẤT]`.

## 5. Ranh giới huấn luyện và suy luận

| Khía cạnh | Huấn luyện (`ml/`) | Suy luận (`vntsr/engines`, `backend/`) |
| --- | --- | --- |
| Phụ thuộc | Ultralytics, torchvision, pycocotools | Ultralytics (kể cả khi chạy bản ONNX / OpenVINO, vì bản export được nạp qua `UltralyticsEngine`) hoặc torchvision |
| Dữ liệu | `data/processed/vnts` | Ảnh người dùng |
| Đầu ra | `artifacts/experiments`, `artifacts/models`, `artifacts/reports` | Kết quả JSON, bản ghi lịch sử |
| Quy tắc import | `ml` được import `vntsr`; **không** import `backend` | `backend` được import `vntsr`; **không** import `ml` |

Cùng một lớp engine được dùng cho đánh giá, benchmark và web app để số liệu trong báo cáo phản ánh đúng đường suy luận của sản phẩm.

## 6. Quản lý model artifact

- Mỗi thực nghiệm có thư mục `artifacts/experiments/<ID>/` (log, `args.yaml`, `results.csv`, `run_meta.json`) và checkpoint tốt nhất tại `artifacts/models/<ID>/best.pt` (đã cài trong `ml/train.py`).
- Checkpoint của họ torchvision: `best.pth` (gồm `arch`, `num_classes`, `min_size`, `max_size`, `state_dict`).
- Bản export đặt cạnh checkpoint: `best.onnx`, `best_openvino_model/`, `best.engine` (theo `ml/registry.py`).
- Mô hình tham chiếu: khai báo trong `ml/configs/external_models.yaml`, trọng số ở `artifacts/models/X.._ref_.../best.pt`.
- **Registry**: file `artifacts/models/registry.json` do `python -m ml.make_report` sinh (chỉ gồm model đã có file trọng số; kèm metric, ngưỡng vận hành, `source` = `fine-tuned` hoặc `external`, cờ `comparable`, `recommended`). Backend đọc file này (tự nạp lại khi file đổi) và chỉ giữ **trạng thái vận hành** trong bảng `model_settings` (bật / tắt, mặc định). Khi khởi động, nếu chưa có model mặc định hợp lệ thì chọn model `recommended`, không có thì chọn model đầu tiên đang bật.
- Chi tiết versioning: [docs/12](12_deployment_and_mlops.md).

## 7. Lưu trữ dữ liệu và metadata

| Loại | Nơi lưu | Commit git |
| --- | --- | :---: |
| Dữ liệu thô, dữ liệu đã chia | `data/` | Không |
| Log và checkpoint huấn luyện | `artifacts/experiments/`, `artifacts/models/` | Không (trọng số bị `.gitignore` chặn) |
| Số liệu và hình báo cáo, `registry.json` | `artifacts/reports/`, `artifacts/models/registry.json` | Có |
| Dữ liệu nghiệp vụ | SQLite (đường dẫn qua biến môi trường) | Không |
| Ảnh người dùng tải lên | `backend/storage/` | Không |

Mô hình dữ liệu theo `backend/app/models.py` `[ĐÃ XÁC MINH]` (đọc mã). Model **không** là bảng: `model_id` trong `detection_runs` và `model_settings` là chuỗi tham chiếu sang `registry.json`, không có khoá ngoại.

```mermaid
erDiagram
    USERS ||--o{ DETECTION_RUNS : "thực hiện"
    DETECTION_RUNS ||--o{ DETECTION_ITEMS : "gồm"
    USERS ||--o{ AUDIT_LOGS : "ghi nhận"
    USERS ||--o{ MODEL_SETTINGS : "cập nhật"
    USERS {
        int id PK
        string username "duy nhất"
        string full_name
        string password_hash
        string role "admin hoặc user"
        bool is_active
        datetime created_at
    }
    DETECTION_RUNS {
        int id PK
        int user_id FK
        string kind "image, compare, snapshot"
        string compare_group
        string model_id
        string model_version
        string image_path
        string image_name
        int image_w
        int image_h
        float conf
        float iou
        int n_detections
        float latency_ms
        string review_status "auto, needs_review, reviewed"
        datetime created_at
    }
    DETECTION_ITEMS {
        int id PK
        int run_id FK
        int class_id
        string class_code
        float score
        float x1
        float y1
        float x2
        float y2
        bool trusted
        string feedback "correct, wrong hoặc rỗng"
    }
    MODEL_SETTINGS {
        string model_id PK
        bool enabled
        bool is_default
        datetime updated_at
        int updated_by FK
    }
    AUDIT_LOGS {
        int id PK
        int user_id FK
        string action
        string target
        string detail
        datetime created_at
    }
```

Bảng được tạo bằng `Base.metadata.create_all` khi khởi động; chưa dùng migration (Alembic) `[CHƯA GIẢI QUYẾT]` cho step 02. Thời gian lưu UTC. Xoá người dùng kéo theo xoá lượt nhận diện (`ON DELETE CASCADE`); SQLite được bật kiểm tra khoá ngoại.

## 8. Giao diện

- **API REST** tiền tố `/api/v1` và một kênh **WebSocket** `/api/v1/realtime`, hợp đồng ở [docs/13](13_api_and_interface_contracts.md); OpenAPI đã xuất tại `docs/api/openapi.json`.
- **File tĩnh** `/reports` trỏ tới `artifacts/reports/` (hình, ảnh mẫu từng lớp).
- **Giao diện web**: SPA React; bản build (`frontend/dist`) được FastAPI phục vụ như file tĩnh [R-20](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo), mọi đường dẫn không bắt đầu bằng `/api` trả về `index.html`.

## 9. Logging, xử lý lỗi, giám sát

- Mục tiêu (NFR-014): log có `request_id`, model, thời gian xử lý, số phát hiện. **Hiện trạng**: chỉ có log truy cập mặc định của uvicorn và bảng `audit_logs` (đăng ký, đăng nhập, đổi quyền, đổi trạng thái model, xoá lịch sử, phản hồi); chưa có `request_id` (GAP-06).
- Lỗi trả theo một phong bì thống nhất kèm mã lỗi ([docs/13](13_api_and_interface_contracts.md#5-mã-lỗi)).
- Giám sát ở mức demo: `GET /api/v1/health`; thống kê độ trễ lấy từ bảng `detection_runs` (`GET /stats/overview`). Không dùng hệ thống giám sát ngoài (xem [docs/12](12_deployment_and_mlops.md)).

## 10. Xác thực, phân quyền, ranh giới bảo mật

- JWT Bearer (HS256, PyJWT); mật khẩu băm bằng bcrypt; hai vai trò `admin`, `user`; kiểm tra quyền bằng dependency `current_user` / `require_admin` ở server (ADR-011). Lọc dữ liệu theo chủ sở hữu thực hiện trong truy vấn (`history.scoped`).
- Ranh giới tin cậy: mọi thứ từ trình duyệt (file, tham số) là không tin cậy. Đường dẫn file model **không** nhận từ client; client chỉ gửi `model_id`.
- Ma trận quyền: [docs/14](14_security_privacy_and_responsible_ai.md#3-quyền-truy-cập).

## 11. Chiến lược mở rộng

Thiết kế cho một người dùng tại một thời điểm. Nếu sau này cần mở rộng: đổi SQLite sang PostgreSQL qua SQLAlchemy; tách suy luận thành tiến trình riêng có hàng đợi; đặt reverse proxy. Các bước này **không** thuộc phạm vi hiện tại (tránh over-engineering).

## 12. Phương án khi một thành phần lỗi

| Thành phần lỗi | Hành vi |
| --- | --- |
| Không có GPU hoặc CUDA lỗi | `VNTSR_DEVICE=auto` tự chuyển sang CPU; engine chạy bản PyTorch trên CPU hoặc bản ONNX / OpenVINO nếu đã export (NFR-010). Health hiện chưa báo thiết bị (GAP-04) |
| Một file model hỏng hoặc thiếu | Model thiếu file bị loại khỏi danh sách khi đọc registry; file hỏng thì gọi tới trả 503 `MODEL_LOAD_FAILED`; các model khác vẫn phục vụ |
| Hết bộ nhớ GPU khi nạp model | Trả 503 `MODEL_LOAD_FAILED`; cơ chế tự giải phóng rồi thử lại **chưa có** `[ĐỀ XUẤT]`; giảm `VNTSR_MAX_LOADED_MODELS` |
| Chưa có `summary.json` | API trả 404 `REPORT_NOT_READY`; MOD-07 hiển thị trạng thái "chờ kết quả thực nghiệm" (FR-070), không hiển thị số giả |
| Registry rỗng hoặc không có model mặc định | 503 `MODEL_UNAVAILABLE` kèm hướng dẫn chạy pipeline |
| SQLite bị khoá | Thử lại ngắn; bật chế độ WAL `[ĐỀ XUẤT]` |
| Frontend chưa build | API vẫn hoạt động; đường dẫn gốc trả 404 (đã quan sát trong `backend/storage/server.log`) |

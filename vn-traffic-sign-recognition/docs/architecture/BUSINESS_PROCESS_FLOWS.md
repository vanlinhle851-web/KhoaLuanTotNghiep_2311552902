# D04 — Luồng quy trình nghiệp vụ (Business Process Flows)

> Mã quy tắc `BR-*` khớp với chú thích trong code và `docs/business/BUSINESS_RULES.md`. Đường **thành công** kết thúc ở nút “OK”, đường **thất bại** ở nút mã lỗi (HTTP + `error.code` trong envelope `{"error": {code, message, details}}`).

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D04a Nhận diện ảnh · D04b So sánh đa kiến trúc · D04c Duyệt kết quả AI (human-in-the-loop) · D04d Quản trị model · D04e Quy trình thực nghiệm ML |
| Mục tiêu | Mô tả điểm bắt đầu, kiểm tra, quy tắc, rẽ nhánh, thao tác dữ liệu, kết quả thành công/thất bại của từng nghiệp vụ chính. |
| Phạm vi | MOD-03, MOD-04, MOD-06, MOD-08 và pipeline ML (nguồn số liệu cho MOD-07). |
| Tác nhân / thành phần | Người dùng, quản trị viên, nhà nghiên cứu; routers, services, SQLite, kho ảnh. |
| Giải thích luồng | Xem từng sơ đồ. |
| Giả định kỹ thuật | Ngưỡng tự chấp nhận `VNTSR_AUTO_ACCEPT_SCORE` = 0.60 (mặc định). Ngưỡng `conf` bỏ trống → dùng ngưỡng vận hành của model (`operating_conf` = ngưỡng F1 tốt nhất trên validation, lấy từ `registry.json`). |
| Tài liệu liên quan | `docs/business/BUSINESS_PROCESSES.md`, `docs/business/BUSINESS_RULES.md`, `docs/13_api_and_interface_contracts.md` |
| Trạng thái | **Existing** (đã có code + test trong `tests/api/`). |

## D04a — Nhận diện biển báo trên một ảnh (`POST /api/v1/detect`)

```mermaid
flowchart TD
    S(["Người dùng chọn ảnh, model, ngưỡng"]) --> AU{"JWT hợp lệ và<br/>tài khoản đang hoạt động?"}
    AU -- không --> E401["401 UNAUTHENTICATED"]
    AU -- có --> K{"kind là image<br/>hoặc snapshot?"}
    K -- không --> E400a["400 VALIDATION_ERROR"]
    K -- có --> M{"BR-DET-03: model có trong registry<br/>và đang bật? (trống → mặc định)"}
    M -- không --> E404["404 NOT_FOUND (model)<br/>hoặc 400 MODEL_DISABLED"]
    M -- có --> T{"BR-DET-02: conf ∈ [0.05, 0.95],<br/>iou ∈ [0.1, 0.9]?"}
    T -- không --> E400b["400 INVALID_THRESHOLD"]
    T -- có --> I{"BR-DET-01: JPEG/PNG/WebP/BMP,<br/>≤ 10 MB, cạnh ∈ [32, 4096]?"}
    I -- không --> E400c["400 UNSUPPORTED_MEDIA, EMPTY_FILE,<br/>FILE_TOO_LARGE, INVALID_IMAGE,<br/>INVALID_IMAGE_SIZE"]
    I -- có --> L["Nạp engine (LRU, tối đa 3 model)"]
    L -- lỗi nạp --> E503["503 MODEL_LOAD_FAILED"]
    L --> P["Suy luận (khoá tuần tự)"]
    P -- lỗi --> E500["500 INFERENCE_FAILED"]
    P --> SV["Lưu ảnh vào storage/uploads/YYYYMM/"]
    SV --> R{"BR-DET-05: có biển nào<br/>điểm < 0.60?"}
    R -- có --> NR["review_status = needs_review<br/>item.trusted = false cho biển điểm thấp"]
    R -- không --> AT["review_status = auto"]
    NR & AT --> DB["INSERT detection_runs + detection_items<br/>(một transaction, COMMIT)"]
    DB --> OK(["200 OK: hộp, mã biển, tên tiếng Việt,<br/>điểm, cờ tin cậy, độ trễ"])
```

## D04b — So sánh đa kiến trúc (`POST /api/v1/compare`)

```mermaid
flowchart TD
    S(["Người dùng chọn ảnh + 2–4 model"]) --> C{"BR-CMP-01: 2 ≤ số model ≤ 4<br/>và không trùng?"}
    C -- không --> E1["400 INVALID_MODEL_COUNT"]
    C -- có --> M{"Mọi model có trong registry, đang bật<br/>và ngưỡng hợp lệ cho từng model?"}
    M -- không --> E2["404 NOT_FOUND / 400 MODEL_DISABLED<br/>/ 400 INVALID_THRESHOLD"]
    M -- có --> I{"Ảnh hợp lệ (BR-DET-01)?"}
    I -- không --> E3["400 lỗi ảnh (như D04a)"]
    I -- có --> LOOP["Suy luận lần lượt từng model (chưa ghi gì)<br/>model lỗi → ghi vào errors[], tiếp tục model kế"]
    LOOP --> ANY{"Có ít nhất một model<br/>thành công?"}
    ANY -- không --> E4["503 MODEL_LOAD_FAILED / 500 INFERENCE_FAILED<br/>không lưu ảnh, không ghi lượt nào"]
    ANY -- có --> G["Sinh compare_group (UUID), lưu ảnh MỘT lần"]
    G --> TX["INSERT run kind=compare cho các model thành công<br/>trong MỘT transaction"]
    TX -- COMMIT lỗi --> RB["ROLLBACK + xoá ảnh vừa ghi"]
    TX -- COMMIT ok --> OK(["200 OK: compare_group, runs[] (số hộp, độ trễ)<br/>+ errors[] của model lỗi (FR-040)"])
```

## D04c — Duyệt kết quả AI (human-in-the-loop) (`PATCH /history/{run}/items/{item}`)

```mermaid
flowchart TD
    S(["Người dùng bấm Đúng / Sai trên một biển"]) --> F{"feedback là correct, wrong<br/>hoặc null (xoá phản hồi)?"}
    F -- không --> E422["422 VALIDATION_ERROR"]
    F -- có --> X{"Lượt tồn tại?"}
    X -- không --> E404["404 NOT_FOUND"]
    X -- có --> O{"BR-HIS-01: lượt thuộc về người dùng<br/>hoặc người dùng là admin?"}
    O -- không --> E403["403 FORBIDDEN"]
    O -- có --> IT{"Biển thuộc lượt này?"}
    IT -- không --> E404b["404 NOT_FOUND"]
    IT -- có --> U
    U["UPDATE detection_items.feedback"] --> A{"review_status của lượt<br/>đang là auto?"}
    A -- có --> KEEP["Giữ auto"]
    A -- không --> P{"BR-DET-06: còn biển chưa tin cậy<br/>chưa có phản hồi?"}
    P -- còn --> NR["review_status = needs_review"]
    P -- hết --> RV["review_status = reviewed"]
    KEEP & NR & RV --> AL["INSERT audit_logs, COMMIT"] --> OK(["200 OK: lượt đã cập nhật"])
```

## D04d — Quản trị model (`PATCH /admin/models/{id}`)

```mermaid
flowchart TD
    S(["Admin bật/tắt model hoặc đặt mặc định"]) --> AD{"role = admin?"}
    AD -- không --> E403["403 FORBIDDEN"]
    AD -- có --> EX{"Model có trong registry?"}
    EX -- không --> E404["404 NOT_FOUND"]
    EX -- có --> D1{"Tắt model đang là mặc định?"}
    D1 -- có --> E1["400 CANNOT_DISABLE_DEFAULT (BR-MDL-02)"]
    D1 -- không --> D2{"Bỏ cờ mặc định của model mặc định?"}
    D2 -- có --> E2["400 DEFAULT_REQUIRED (BR-MDL-01)"]
    D2 -- không --> D3{"Đặt mặc định cho model đang tắt?"}
    D3 -- có --> E3["400 MODEL_DISABLED (BR-MDL-03)"]
    D3 -- không --> W["UPDATE model_settings<br/>(đặt mặc định → bỏ cờ ở model khác)<br/>+ INSERT audit_logs"]
    W --> OK(["200 OK"])
```

## D04e — Quy trình thực nghiệm học máy (nguồn số liệu cho MOD-07)

```mermaid
flowchart TD
    S(["Dữ liệu thô VNTS (Kaggle)"]) --> V{"prepare_data: ảnh đọc được,<br/>nhãn đúng định dạng YOLO, lớp hợp lệ?"}
    V -- lỗi --> X["Dừng, báo file lỗi"]
    V -- ok --> SC["Gom khung hình liên tiếp thành cảnh<br/>(237 cảnh)"]
    SC --> SP["Chia nhóm theo cảnh, phân tầng theo lớp<br/>train 2016 / val 578 / test 622 (seed 42)"]
    SP --> MF["Ghi manifest + data_hash,<br/>kiểm tra ảnh gần trùng giữa các tập"]
    MF --> TR["Fine-tune từng kiến trúc từ trọng số pretrained<br/>(E01…E10, hàng đợi run_queue)"]
    TR --> EV["Đánh giá thống nhất trên VALIDATION<br/>(pycocotools, cùng engine với web)"]
    EV --> SEL{"Chọn model: mAP@0.5:0.95 val cao nhất,<br/>ưu tiên ≥ 30 FPS GPU"}
    SEL --> TE["Chấm TEST một lần cho mỗi model"]
    TE --> BM["Đo độ trễ GPU/CPU, export ONNX/OpenVINO/TensorRT"]
    BM --> RP["make_report: summary.json, registry.json,<br/>bảng CSV, hình cho khóa luận"]
    RP --> OK(["Ứng dụng web đọc registry + báo cáo"])
```

**Truy vết:** D04a/b → `backend/app/routers/detect.py`, `backend/app/services/detection_service.py`; D04c → `backend/app/routers/history.py::feedback`; D04d → `backend/app/routers/catalog.py`; D04e → `ml/prepare_data.py`, `ml/run_queue.py`, `ml/evaluate.py`, `ml/finalize.py`, `ml/make_report.py`. Test: `tests/api/test_detection.py`, `tests/api/test_history_stats_models.py`, `tests/data/test_dataset.py`.

# D12 — Hiệu năng và khả năng mở rộng (Scalability & Performance)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D12a Hiện tại · D12b Hướng mở rộng (PROPOSED) |
| Mục tiêu | Tách rõ các biện pháp hiệu năng **đang có** và các hướng mở rộng **đề xuất** khi tải tăng. |
| Phạm vi | Suy luận, CSDL, kho ảnh, phục vụ tĩnh. |
| Tác nhân / thành phần | `model_service` (LRU + khoá), chỉ mục CSDL, bản export ONNX/OpenVINO/TensorRT của pipeline ML. |
| Giải thích luồng | Nút cổ chai là suy luận trên một GPU 4 GB. Hiện tại: giữ tối đa 3 engine trong bộ nhớ (LRU), khởi động nóng (`warmup`) khi nạp, tuần tự hoá suy luận bằng khoá để tránh tranh chấp VRAM, chạy suy luận trong thread pool để vòng lặp sự kiện vẫn phục vụ yêu cầu khác. Truy vấn lịch sử có chỉ mục `(user_id, created_at)`, `model_id`, `class_id`, `compare_group`. Phân trang ở server (tối đa 100 dòng/trang). |
| Giả định kỹ thuật | Quy mô mục tiêu: demo khóa luận, vài người dùng đồng thời. Số đo độ trễ chính thức nằm trong `artifacts/reports/benchmark/` và `docs/ai/EVALUATION_REPORT.md` (sinh bởi `ml.benchmark`). |
| Tài liệu liên quan | `docs/01_requirements.md` (NFR hiệu năng), `docs/ai/EVALUATION_REPORT.md`, `docs/12_deployment_and_mlops.md` |
| Trạng thái | D12a **Existing**; D12b **Proposed**. |

## D12a — Hiện tại

```mermaid
flowchart LR
    REQ["Yêu cầu suy luận"] --> TP["Thread pool của Starlette"]
    TP --> LRU{"Engine đã nạp?<br/>(OrderedDict, tối đa 3)"}
    LRU -- có --> LOCK["Khoá suy luận<br/>(một ảnh một lúc trên GPU)"]
    LRU -- chưa --> LD["Nạp + warmup,<br/>đẩy engine ít dùng nhất,<br/>empty_cache"] --> LOCK
    LOCK --> GPU["GPU (FP32 PyTorch)<br/>hoặc bản export ONNX/OpenVINO<br/>nếu admin bật trong registry"]
    REQ2["Truy vấn lịch sử/thống kê"] --> IDX["SQLite + chỉ mục<br/>(user_id, created_at), model_id,<br/>class_id, compare_group"]
    REQ3["Tài nguyên tĩnh"] --> ST["StaticFiles: SPA đã build<br/>(tách chunk react/charts), hình báo cáo"]
```

## D12b — Hướng mở rộng (PROPOSED)

```mermaid
flowchart LR
    LB["Nginx<br/>(cân bằng tải, cache tĩnh)"] --> W1["uvicorn worker 1<br/>(API, không giữ model)"]
    LB --> W2["uvicorn worker 2"]
    W1 & W2 -->|"HTTP/gRPC nội bộ"| INF["Dịch vụ suy luận riêng<br/>(Triton/ONNX Runtime,<br/>gộp batch động, TensorRT FP16)"]
    W1 & W2 --> PG[("PostgreSQL<br/>connection pool")]
    W1 & W2 --> OBJ[("Object storage<br/>cho ảnh tải lên")]
    INF --> GPU["1..n GPU"]
    MON["Giám sát: Prometheus + Grafana<br/>độ trễ p95, tỉ lệ needs_review"] -.-> W1 & W2 & INF
```

| Biện pháp | Hiện tại | Khi nào cần (đề xuất) |
|---|---|---|
| Nhiều worker uvicorn | Không (một tiến trình giữ model trong RAM/VRAM) | Khi CPU-bound ở phần API; phải tách suy luận ra dịch vụ riêng trước, nếu không mỗi worker nạp model riêng |
| Dịch vụ suy luận riêng + batch động | Không | Khi nhiều luồng camera đồng thời |
| TensorRT FP16 / ONNX / OpenVINO | Pipeline ML đã export và đo (xem `deploy_formats` trong báo cáo) | Bật bản export trong registry khi số đo cho thấy nhanh hơn mà mAP không giảm đáng kể |
| PostgreSQL thay SQLite | Không | Khi có ghi đồng thời nhiều (SQLite khoá cả file khi ghi) |
| Object storage cho ảnh | Không (đĩa cục bộ) | Khi chạy nhiều máy |
| Bộ nhớ đệm kết quả | Không | Ít giá trị: mỗi ảnh tải lên thường khác nhau |

**Truy vết:** `backend/app/services/model_service.py`, `backend/app/models.py` (chỉ mục), `backend/app/routers/history.py` (phân trang `page_size ≤ 100`), `frontend/vite.config.ts` (`manualChunks`), `ml/export.py`, `ml/benchmark.py`.

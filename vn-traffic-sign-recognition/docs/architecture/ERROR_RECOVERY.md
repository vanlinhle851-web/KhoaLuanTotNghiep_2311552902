# D11 — Xử lý lỗi và phục hồi (Error Handling & Recovery)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D11a Ứng dụng web · D11b Pipeline học máy |
| Mục tiêu | Chỉ ra lỗi được phát hiện ở đâu, có rollback không, có thử lại không, người dùng được báo gì và lỗi được ghi lại ở đâu. |
| Phạm vi | Lỗi kiểm tra đầu vào, lỗi quyền, lỗi nạp model/suy luận, lỗi CSDL, mất kết nối WebSocket, lỗi huấn luyện. |
| Tác nhân / thành phần | `backend/app/errors.py` (envelope lỗi), service, SQLAlchemy Session, SPA (`lib/api/client.ts`, toast), `ml/run_queue.py`. |
| Giải thích luồng | Mọi lỗi nghiệp vụ là `AppError(status, code, message)` và được trả về dạng `{"error": {"code", "message", "details"}}`; lỗi kiểm tra Pydantic trả 422 `VALIDATION_ERROR` với `details` theo trường. Một yêu cầu = một Session; ngoại lệ trước `commit()` khiến Session bị đóng mà không ghi gì (rollback ngầm). Hệ thống **không tự thử lại** suy luận (lỗi suy luận thường là lỗi xác định — thử lại không giúp); người dùng thử lại bằng thao tác. |
| Giả định kỹ thuật | Không có hàng đợi/dead-letter vì không có tác vụ nền trong ứng dụng web. Log ứng dụng là log của uvicorn (stdout). |
| Tài liệu liên quan | `docs/13_api_and_interface_contracts.md` (bảng mã lỗi), `docs/15_troubleshooting_and_operations.md` |
| Trạng thái | **Existing** (kể cả cô lập lỗi từng model trong `/compare`, test `test_compare_isolates_failing_model_FR_040`). |

## D11a — Ứng dụng web

```mermaid
flowchart TD
    REQ["Yêu cầu tới /api/v1"] --> V{"Pydantic hợp lệ?"}
    V -- không --> E422["422 VALIDATION_ERROR + details theo trường"]
    V -- có --> AUTH{"Xác thực / phân quyền"}
    AUTH -- lỗi --> E4xx["401 UNAUTHENTICATED / 403 FORBIDDEN"]
    AUTH -- ok --> BIZ{"Quy tắc nghiệp vụ (BR-*)"}
    BIZ -- vi phạm --> E400["400/404/409 + mã lỗi cụ thể"]
    BIZ -- ok --> LOAD{"Nạp model"}
    LOAD -- lỗi file/định dạng --> E503["503 MODEL_LOAD_FAILED<br/>engine không được đưa vào cache"]
    LOAD -- ok --> INF{"Suy luận"}
    INF -- lỗi --> E500["500 INFERENCE_FAILED"]
    INF -- ok --> TX["Ghi ảnh + INSERT trong Session"]
    TX --> CM{"COMMIT thành công?"}
    CM -- không --> RB["Session đóng, không có bản ghi<br/>500 (lỗi chưa xử lý được log stack trace)"]
    CM -- có --> OK["200 / 201 / 204"]

    E422 & E4xx & E400 & E503 & E500 & RB --> ENV["Envelope {error: {code, message, details}}"]
    ENV --> SPA{"SPA xử lý"}
    SPA -- "401 với token đang dùng" --> LOGOUT["Xoá phiên, về /login"]
    SPA -- khác --> TOAST["Hiện thông báo tiếng Việt theo mã lỗi,<br/>giữ nguyên dữ liệu đã nhập"]
```

### Các tình huống cụ thể

| Tình huống | Phát hiện | Phục hồi | Người dùng thấy |
|---|---|---|---|
| Ảnh sai định dạng/quá lớn | `decode_image` trước khi suy luận | Không ghi gì | Thông báo lỗi ảnh, chọn ảnh khác |
| File trọng số thiếu/hỏng | `model_service.engine` khi nạp | Không cache engine lỗi; lần sau thử nạp lại | 503, chọn model khác |
| Hết VRAM khi nhiều model | Giới hạn LRU `VNTSR_MAX_LOADED_MODELS`, `torch.cuda.empty_cache()` khi đẩy model | Có thể đặt `VNTSR_DEVICE=cpu` | Độ trễ tăng, không lỗi |
| Một model lỗi trong `/compare` | `AppError` khi suy luận model đó (trước mọi thao tác ghi) | Bỏ qua model lỗi, lưu các model thành công trong một transaction; tất cả lỗi → không ghi gì | 200 với `errors[]` cho model lỗi (thẻ báo lỗi riêng ở cột model đó); tất cả lỗi → 5xx |
| COMMIT lỗi khi tạo lượt | `persist_runs` | ROLLBACK + xoá file ảnh vừa ghi | Lỗi 500, không có gì thay đổi |
| COMMIT lỗi khi xoá lượt | `db.commit()` | File ảnh chỉ bị xoá **sau** khi COMMIT thành công | Lỗi 500, lượt vẫn còn |
| Mất kết nối WebSocket | `WebSocketDisconnect` | Server đóng Session; SPA dừng vòng gửi khung | Trạng thái “mất kết nối”, bấm để kết nối lại |
| Khung hỏng trong WebSocket | `decode_image` | Gửi `{"type": "error"}`, giữ kết nối | Bỏ qua khung đó |
| Thiếu báo cáo thực nghiệm | `routers/experiments.py::_load` | — | 404 `REPORT_NOT_READY` kèm lệnh cần chạy |

## D11b — Pipeline học máy

```mermaid
flowchart TD
    Q["run_queue đọc lại queue.txt"] --> N{"Còn thực nghiệm chưa done<br/>và chưa lỗi trong phiên?"}
    N -- không --> FIN["QUEUE FINISHED, ghi status.json"]
    N -- có --> T["Tiến trình con: python -m ml.train --exp X<br/>(VRAM được giải phóng khi tiến trình kết thúc)"]
    T --> R{"Mã thoát = 0?"}
    R -- có --> D["run_meta.status = done,<br/>chép best.* sang artifacts/models"]
    R -- không --> F["run_meta.status = failed + error,<br/>đánh dấu lỗi, chuyển thực nghiệm kế tiếp"]
    D & F --> Q
    T -.-> L["Log đầy đủ: artifacts/experiments/_queue/<id>.log"]
```

Loss không hữu hạn trong Faster R-CNN (`train_frcnn.py`) dừng ngay bằng ngoại lệ thay vì âm thầm huấn luyện tiếp. Đánh giá (`ml.evaluate`) không chạy lại nếu đã có kết quả (cần `--force`) để tránh vô tình chấm lại test nhiều lần.

**Truy vết:** `backend/app/errors.py`, `backend/app/services/model_service.py`, `backend/app/routers/detect.py`, `backend/app/routers/history.py::delete_run`, `frontend/src/lib/api/client.ts`, `ml/run_queue.py`, `ml/train.py`, `ml/train_frcnn.py`.

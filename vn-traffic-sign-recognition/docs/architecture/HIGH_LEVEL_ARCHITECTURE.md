# D02 — Kiến trúc tổng thể (High-level Architecture)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D02 |
| Mục tiêu | Cho thấy các lớp của hệ thống và cách chúng giao tiếp: đồng bộ (REST, WebSocket, gọi hàm) và ngoại tuyến (ghi/đọc file). |
| Phạm vi | Ứng dụng web khi chạy + ranh giới với pipeline ML. |
| Tác nhân / thành phần | Trình duyệt (SPA), FastAPI (routers → services), lõi suy luận dùng chung `vntsr.engines`, SQLite qua SQLAlchemy 2, kho ảnh trên đĩa, `artifacts/`. |
| Giải thích luồng | Mọi yêu cầu từ SPA đi qua `/api/v1/*` (REST JSON, multipart cho ảnh) hoặc `/api/v1/realtime` (WebSocket). Router xác thực JWT (`deps.current_user`), gọi service. `model_service` giữ tối đa `VNTSR_MAX_LOADED_MODELS` engine trong bộ nhớ (LRU) và tuần tự hoá suy luận bằng khoá. Kết quả được lưu vào SQLite (`detection_runs`, `detection_items`) và ảnh lưu vào `backend/storage/uploads/`. Báo cáo thực nghiệm và hình được phục vụ tĩnh ở `/reports`. Cùng một `vntsr.engines` được pipeline ML dùng khi đánh giá → số đo trong báo cáo và kết quả trên web đi qua **cùng một đường code**. |
| Giả định kỹ thuật | Monolith một tiến trình (uvicorn). Không có cache phân tán, message broker hay worker nền: suy luận ảnh đủ nhanh để chạy đồng bộ (đo được: YOLOv8n ~24 ms/ảnh trên GPU khi đánh giá). |
| Tài liệu liên quan | `docs/04_system_architecture.md`, `docs/13_api_and_interface_contracts.md`, `docs/api/openapi.json`, ADR trong `docs/16_architecture_decision_records.md` |
| Trạng thái | **Existing** (backend, lõi suy luận, CSDL, phục vụ tĩnh); SPA **Partial** (đang hoàn thiện các trang). |

```mermaid
flowchart TB
    subgraph CLIENT["Thiết bị người dùng"]
        BR["Trình duyệt<br/>React 18 + Vite + TS + Tailwind<br/>TanStack Query, Recharts"]
        CAM["Camera / tệp ảnh"]
    end

    subgraph SERVER["Tiến trình uvicorn (một máy)"]
        direction TB
        MW["FastAPI app<br/>CORS, envelope lỗi, /api/v1"]
        subgraph ROUTERS["Routers (backend/app/routers)"]
            RA["auth"]
            RC["catalog"]
            RD["detect (+WebSocket)"]
            RH["history + stats"]
            RE["experiments"]
        end
        subgraph SERVICES["Services (backend/app/services)"]
            SM["model_service<br/>registry, LRU engine, khoá suy luận"]
            SD["detection_service<br/>kiểm tra ảnh/ngưỡng, lưu kết quả"]
        end
        ENG["vntsr.engines<br/>UltralyticsEngine / FasterRCNNEngine"]
        ORM["SQLAlchemy 2 Session"]
        STATIC["StaticFiles<br/>/reports, SPA (frontend/dist)"]
    end

    DB[("SQLite<br/>backend/storage/vntsr.db")]
    FS[("Kho ảnh<br/>backend/storage/uploads/")]
    ART[("artifacts/<br/>models/registry.json, *.pt, *.pth<br/>reports/summary.json, figures")]
    GPU["GPU CUDA / CPU"]

    CAM --> BR
    BR -->|"REST JSON + multipart (đồng bộ)"| MW
    BR <-->|"WebSocket: khung JPEG ↔ kết quả JSON"| MW
    BR -->|"GET tĩnh"| STATIC
    MW --> ROUTERS
    RD --> SD
    RD --> SM
    RC --> SM
    RH --> ORM
    RA --> ORM
    RE -->|"đọc JSON"| ART
    SD --> ORM
    SD -->|"ghi ảnh"| FS
    SM -->|"đọc registry + trọng số"| ART
    SM --> ENG
    ENG --> GPU
    ORM -->|"SQL"| DB
    STATIC -->|"đọc file"| ART
```

**Đồng bộ / bất đồng bộ:** mọi lời gọi đều đồng bộ theo yêu cầu. Suy luận trong WebSocket chạy trong thread pool (`run_in_threadpool`) để không chặn vòng lặp sự kiện. Không có hàng đợi tin nhắn — huấn luyện là việc ngoại tuyến của pipeline ML, không do web kích hoạt.

**Truy vết:** `backend/app/main.py` (khởi tạo, CORS, mount `/reports` và SPA), `backend/app/routers/*.py`, `backend/app/services/model_service.py`, `backend/app/services/detection_service.py`, `vntsr/engines/__init__.py::create_engine`.

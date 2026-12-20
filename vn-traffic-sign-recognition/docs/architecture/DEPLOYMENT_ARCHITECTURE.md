# D08 — Kiến trúc triển khai (Deployment)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D08a Hiện tại: một máy cục bộ · D08b Đề xuất: máy chủ Ubuntu sau reverse proxy |
| Mục tiêu | Mô tả nơi từng thành phần chạy, cổng, giao thức và ranh giới mạng — tách rõ cái **đang chạy** và cái **đề xuất**. |
| Phạm vi | Ứng dụng web và máy huấn luyện. |
| Tác nhân / thành phần | Máy Windows 11 có GPU NVIDIA 4 GB (dùng cho phát triển, huấn luyện và chạy demo), trình duyệt, uvicorn, Vite dev server (chỉ khi phát triển). |
| Giải thích luồng | **Hiện tại:** một tiến trình uvicorn phục vụ cả API (`/api/v1`), báo cáo tĩnh (`/reports`) và SPA đã build (`frontend/dist`) trên cổng 8000. Khi phát triển giao diện, Vite chạy ở 5173 và proxy `/api`, `/reports` sang 8000. **Đề xuất:** Nginx kết thúc TLS và chuyển tiếp HTTP/WebSocket tới uvicorn chạy dưới systemd; không mở cổng 8000 ra ngoài. |
| Giả định kỹ thuật | Chưa dùng Docker/Kubernetes. Không triển khai lên Internet khi chưa được người dùng cho phép (chốt C5 của pipeline). Chi tiết cài đặt ở `docs/deployment/`. |
| Tài liệu liên quan | `docs/12_deployment_and_mlops.md`, `docs/08_environment_and_setup.md`, `docs/deployment/` |
| Trạng thái | D08a **Existing** (đã chạy và kiểm thử). D08b **Proposed**. |

## D08a — Hiện tại (một máy)

```mermaid
flowchart LR
    subgraph PC["Máy Windows 11 · GPU NVIDIA 4 GB · Python 3.11 · Node"]
        subgraph PROC["uvicorn backend.app.main:app — cổng 8000"]
            API["/api/v1 (REST + WebSocket)"]
            REP["/reports (tĩnh)"]
            SPA["/ → frontend/dist (SPA)"]
        end
        VITE["Vite dev server :5173<br/>(chỉ khi phát triển giao diện)"]
        DB[("backend/storage/vntsr.db")]
        UP[("backend/storage/uploads/")]
        ART[("artifacts/")]
        ML["Pipeline ML (CLI)<br/>python -m ml.*"]
        GPU["CUDA GPU"]
    end
    BRW["Trình duyệt"]

    BRW -->|"HTTP :8000"| PROC
    BRW -.->|"HTTP :5173 (dev)"| VITE
    VITE -.->|"proxy /api, /reports"| PROC
    API --> DB
    API --> UP
    API --> ART
    API --> GPU
    ML --> ART
    ML --> GPU
```

## D08b — Đề xuất khi đưa lên máy chủ (PROPOSED)

```mermaid
flowchart LR
    USR["Người dùng (Internet)"]
    subgraph VPS["Máy chủ Ubuntu 22.04/24.04 — PROPOSED"]
        NGX["Nginx :443<br/>TLS, gzip, giới hạn body 10 MB,<br/>Upgrade cho WebSocket"]
        SVC["systemd: vntsr.service<br/>uvicorn 127.0.0.1:8000"]
        DATA[("/srv/vntsr/backend/storage<br/>SQLite + uploads")]
        MOD[("/srv/vntsr/artifacts<br/>chỉ đọc: model, báo cáo")]
        BK["cron: sao lưu SQLite + uploads"]
    end
    TRAIN["Máy huấn luyện có GPU<br/>(máy hiện tại)"]

    USR -->|"HTTPS / WSS"| NGX
    NGX -->|"HTTP nội bộ"| SVC
    SVC --> DATA
    SVC --> MOD
    BK --> DATA
    TRAIN -.->|"rsync/scp artifacts sau khi chốt model"| MOD
```

**Truy vết:** `backend/app/main.py` (mount `/reports` và SPA), `frontend/vite.config.ts` (proxy dev), `.env.example` (cấu hình `VNTSR_*`). Cổng 8000 và 5173 là giá trị đang dùng trong dự án; cổng 443 và đường dẫn `/srv/vntsr` ở D08b là đề xuất.

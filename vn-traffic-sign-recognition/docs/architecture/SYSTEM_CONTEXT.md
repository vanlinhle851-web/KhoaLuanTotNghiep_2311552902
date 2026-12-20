# D01 — Sơ đồ ngữ cảnh hệ thống (System Context)

> Nguồn sự thật: mã nguồn `backend/app/`, `ml/`, `vntsr/`, `frontend/src/`; quyết định kỹ thuật trong `docs/pipeline/PIPELINE_STATE.md`.
> Quy ước trạng thái: **Existing** = đã có code chạy được và đã kiểm chứng · **Partial** = có code nhưng chưa đủ · **Proposed** = mới là đề xuất.

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D01 |
| Mục tiêu | Xác định ranh giới hệ thống VN-TSR (Vietnamese Traffic Sign Recognition), ai dùng hệ thống, hệ thống phụ thuộc nguồn bên ngoài nào. |
| Phạm vi | Toàn hệ thống: ứng dụng web (frontend + backend + CSDL + kho ảnh) và pipeline học máy chạy ngoại tuyến. |
| Tác nhân / thành phần | Người dùng (role `user`), Quản trị viên (role `admin`), Nhà nghiên cứu/Sinh viên (chạy pipeline ML qua dòng lệnh), Kaggle (nguồn dữ liệu VNTS và model tham chiếu), kho trọng số pretrained của Ultralytics và torchvision. |
| Giải thích luồng | Người dùng và quản trị viên dùng trình duyệt gọi REST/WebSocket tới backend. Nhà nghiên cứu chạy `ml.prepare_data`, `ml.train`, `ml.evaluate`, `ml.make_report` trên máy có GPU; kết quả (trọng số, `registry.json`, `summary.json`, hình) được ghi vào `artifacts/` và backend **đọc** từ đó. Các nguồn bên ngoài chỉ được tải **một lần** khi chuẩn bị (dữ liệu, trọng số pretrained), không gọi trong lúc ứng dụng phục vụ người dùng. |
| Giả định kỹ thuật | Ứng dụng chạy cục bộ (một máy, GPU 4 GB hoặc CPU). Không có dịch vụ bên thứ ba nào được gọi khi chạy ứng dụng (không có email, thanh toán, bản đồ…). |
| Tài liệu liên quan | `docs/00_project_overview.md`, `docs/01_requirements.md`, `docs/06_dataset_and_data_pipeline.md`, `ml/configs/external_models.yaml` |
| Trạng thái | **Existing** (mọi tương tác trong sơ đồ đã có code); triển khai lên Internet là **Proposed** (xem D08). |

```mermaid
flowchart LR
    U["Người dùng<br/>(role user)"]
    A["Quản trị viên<br/>(role admin)"]
    R["Nhà nghiên cứu / Sinh viên<br/>(dòng lệnh, máy GPU)"]

    subgraph SYS["Ranh giới hệ thống VN-TSR"]
        WEB["Ứng dụng web VN-TSR<br/>React SPA + FastAPI + SQLite"]
        ML["Pipeline học máy ngoại tuyến<br/>ml/* (Ultralytics, torchvision)"]
        ART[("artifacts/<br/>trọng số, registry.json,<br/>summary.json, hình")]
    end

    KG["Kaggle<br/>bộ dữ liệu VNTS (CC BY-SA 4.0)<br/>+ model tham chiếu bên thứ ba"]
    PW["Kho trọng số pretrained<br/>Ultralytics (GitHub releases)<br/>torchvision (download.pytorch.org)"]

    U -->|"HTTPS/HTTP: tải ảnh, so sánh,<br/>WebSocket camera, xem lịch sử"| WEB
    A -->|"HTTP: quản lý người dùng, bật/tắt model,<br/>xem thống kê toàn hệ thống"| WEB
    R -->|"CLI: chuẩn bị dữ liệu, huấn luyện,<br/>đánh giá, xuất báo cáo"| ML
    ML -->|"ghi file"| ART
    WEB -->|"đọc file (registry, báo cáo, trọng số)"| ART
    KG -.->|"tải một lần (Kaggle API)"| ML
    PW -.->|"tải một lần khi huấn luyện"| ML
```

**Bên trong ranh giới:** giao diện web, API, CSDL ứng dụng, kho ảnh đã tải lên (`backend/storage/`), mã pipeline ML, thư mục `artifacts/`.
**Bên ngoài ranh giới:** Kaggle và kho trọng số pretrained (chỉ dùng lúc chuẩn bị), trình duyệt của người dùng, camera của thiết bị người dùng (luồng khung hình đi qua WebSocket).

**Truy vết:** `ml/prepare_data.py` (đọc `data/raw/vnts/`), `ml/train.py::fetch_pretrained`, `ml/configs/external_models.yaml` (X01), `backend/app/services/model_service.py` (đọc `artifacts/models/registry.json`), `backend/app/routers/experiments.py` (đọc `artifacts/reports/summary.json`).

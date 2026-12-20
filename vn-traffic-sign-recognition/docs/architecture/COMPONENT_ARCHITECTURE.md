# D03 — Sơ đồ thành phần ứng dụng (Application Components)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D03a (ứng dụng web), D03b (pipeline học máy) |
| Mục tiêu | Chia hệ thống thành module có trách nhiệm rõ ràng và chỉ ra phụ thuộc giữa chúng; ánh xạ module nghiệp vụ MOD-01…MOD-08 về file code. |
| Phạm vi | Frontend (feature folders), backend (routers, services, hạ tầng), lõi dùng chung `vntsr`, pipeline `ml`. |
| Tác nhân / thành phần | Xem bảng ánh xạ bên dưới. |
| Giải thích luồng | Frontend gọi API qua một client có kiểu (`lib/api`). Mỗi router chỉ làm việc HTTP (đọc tham số, phân quyền qua `deps`) và giao logic cho service. `vntsr` là lõi **dùng chung** giữa backend và pipeline ML (danh mục 52 lớp biển báo, engine suy luận) để hai bên không lệch nhau. Pipeline ML chỉ giao tiếp với web qua file trong `artifacts/`. |
| Giả định kỹ thuật | Monolith theo module (modular monolith); không có lớp repository riêng — truy vấn SQLAlchemy nằm trong service/router vì quy mô nhỏ (ghi nhận ở ADR). |
| Tài liệu liên quan | `docs/09_codebase_structure.md`, `docs/business/MODULE_PLAN.md`, `docs/business/modules/MOD-*.md` |
| Trạng thái | Backend, `vntsr`, `ml`: **Existing**. Frontend: **Partial** (một số trang đang dựng — xem `docs/application/SCREEN_MAP.md`). |

## D03a — Ứng dụng web

```mermaid
flowchart LR
    subgraph FE["frontend/src"]
        FA["features/auth<br/>Đăng nhập, đăng ký"]
        FD["features/detect<br/>Nhận diện ảnh"]
        FC["features/compare<br/>So sánh đa kiến trúc"]
        FR["features/realtime<br/>Camera thời gian thực"]
        FX["features/experiments<br/>Bảng kết quả thực nghiệm"]
        FO["Lịch sử, thống kê, danh mục,<br/>quản trị (các feature còn lại)"]
        LA["lib/api<br/>client có kiểu, xử lý lỗi"]
        LU["lib/auth<br/>AuthContext, token"]
        CMP["components<br/>RunViewer, BoxLayer, charts"]
    end

    subgraph BE["backend/app"]
        DEP["deps.py<br/>current_user, require_admin, audit"]
        R1["routers/auth.py"]
        R2["routers/catalog.py"]
        R3["routers/detect.py"]
        R4["routers/history.py"]
        R5["routers/experiments.py"]
        S1["services/model_service.py"]
        S2["services/detection_service.py"]
        INF["db.py, models.py, security.py,<br/>errors.py, config.py, schemas.py"]
    end

    subgraph CORE["vntsr (lõi dùng chung)"]
        CAT["catalog.py + data/signs.json<br/>52 lớp biển báo"]
        ENG["engines/<br/>base, ultra, frcnn"]
    end

    FA & FD & FC & FR & FX & FO --> LA
    FA --> LU
    FD & FC --> CMP
    LA -->|"REST /api/v1"| R1 & R2 & R3 & R4 & R5
    FR -->|"WebSocket /api/v1/realtime"| R3
    R1 & R2 & R3 & R4 --> DEP
    R2 --> S1
    R3 --> S1 & S2
    R2 --> CAT
    S2 --> CAT
    S1 --> ENG
    R1 & R4 & S2 & DEP --> INF
```

### Ánh xạ module nghiệp vụ → code

| Module | Trách nhiệm | Frontend | API | Service / lõi | Bảng dữ liệu |
|---|---|---|---|---|---|
| MOD-01 Tài khoản & phân quyền | Đăng ký, đăng nhập JWT, khoá/mở, đổi vai trò | `features/auth`, `lib/auth`, `app/guards.tsx` | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `GET/PATCH /admin/users` | `security.py`, `deps.py` | `users`, `audit_logs` |
| MOD-02 Danh mục biển báo | Tra cứu 52 lớp, nhóm, mô tả, ảnh mẫu | (trang danh mục) | `GET /signs`, `GET /signs/{id}` | `vntsr/catalog.py` | — (file `signs.json`) |
| MOD-03 Nhận diện ảnh | Tải ảnh, chọn model/ngưỡng, lưu kết quả | `features/detect`, `components/detection` | `POST /detect` | `detection_service`, `model_service` | `detection_runs`, `detection_items` |
| MOD-04 So sánh đa kiến trúc | Chạy 2–4 model trên cùng ảnh | `features/compare` | `POST /compare` | như MOD-03 | như MOD-03 (`compare_group`) |
| MOD-05 Thời gian thực | Khung hình camera qua WebSocket | `features/realtime` | `WS /realtime` | `model_service` | — (không lưu từng khung, BR-RT-01) |
| MOD-06 Lịch sử & thống kê | Lọc, xem lại, phản hồi đúng/sai, xuất CSV, thống kê | (trang lịch sử, tổng quan) | `GET/DELETE /history…`, `PATCH /history/{id}/items/{item}`, `GET /history/export.csv`, `GET /stats/overview` | `routers/history.py` | `detection_runs`, `detection_items` |
| MOD-07 Bảng kết quả thực nghiệm | Hiển thị số đo thật từ pipeline ML | `features/experiments` | `GET /experiments/summary`, `GET /experiments/dataset`, tĩnh `/reports/*` | `routers/experiments.py` | — (file `summary.json`) |
| MOD-08 Quản trị model | Bật/tắt, chọn model mặc định | (trang quản trị) | `GET /models`, `PATCH /admin/models/{id}` | `model_service.sync_settings` | `model_settings`, `audit_logs` |

## D03b — Pipeline học máy

```mermaid
flowchart LR
    CFG["ml/configs<br/>dataset.yaml, experiments.yaml,<br/>external_models.yaml"]
    PD["prepare_data.py<br/>kiểm tra, chia theo cảnh, manifest"]
    TR["train.py / train_frcnn.py<br/>fine-tune từ pretrained COCO"]
    Q["run_queue.py<br/>hàng đợi sửa được"]
    EV["evaluate.py<br/>pycocotools, cùng engine với web"]
    ENS["ensemble.py<br/>WBF đa kiến trúc"]
    BM["benchmark.py + export.py<br/>ONNX, OpenVINO, TensorRT"]
    MR["make_report.py + figures.py"]
    FN["finalize.py<br/>điều phối sau huấn luyện"]
    REG["registry.py<br/>resolve_model"]
    ENG["vntsr.engines"]

    CFG --> PD & TR & REG
    Q -->|"subprocess"| TR
    FN --> EV & BM & MR
    EV & BM --> REG
    EV & BM --> ENG
    ENS -->|"đọc predictions_*.json"| EV
    MR -->|"summary.json, registry.json,<br/>bảng CSV, hình PNG"| OUT[("artifacts/")]
    TR -->|"best.pt / best.pth,<br/>run_meta.json"| OUT
```

**Truy vết:** mỗi khối trên tương ứng đúng một file trong `ml/`. Lệnh chạy và đầu ra của từng khối có trong `docs/07_experiment_and_evaluation.md` và `docs/ai/EXPERIMENT_LOG.md`.

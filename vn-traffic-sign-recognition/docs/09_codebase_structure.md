# 09 · Cấu trúc codebase

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/04](04_system_architecture.md), [docs/10](10_implementation_roadmap.md)
>
> Ký hiệu: **(có)** đã tồn tại trên đĩa · **(kế hoạch)** chưa tồn tại · `[ĐỀ XUẤT]` tên do tài liệu này đề xuất. Không tạo module rỗng trước khi cần.

## 1. Hiện trạng mã nguồn

**Ảnh chụp mã nguồn: 2026-12-06 01:01** `[ĐÃ XÁC MINH]` (liệt kê thư mục, đọc mã, `git log`). Trong lúc bộ tài liệu step 01 được soạn, mã của các step sau (bộ đánh giá, engine, backend, test, khung frontend) được viết song song và thay đổi liên tục. Mọi nhận định "có / kế hoạch" trong bộ docs/00–17 lấy theo ảnh chụp này; phần backend (`backend/app/`, `docs/api/openapi.json`) được đọc kỹ lúc 00:12 và không đổi từ đó tới 01:01. Mã thay đổi sau ảnh chụp chưa được phản ánh và phải được cập nhật ở step tương ứng.

| Nhóm | Có tại ảnh chụp | Chưa có / chưa rà |
| --- | --- | --- |
| Lõi `vntsr/` | `catalog.py`, `data/signs.json`, `engines/` (`base.py`, `ultra.py`, `frcnn.py`) | Engine ONNX Runtime riêng (bản export chạy qua `ultra.py`) |
| Pipeline `ml/` | `prepare_data`, `train`, `train_frcnn`, `run_queue`, `registry`, `evaluate`, `export`, `benchmark`, `make_report`, `figures`, `finalize`, `ensemble`, `common` | `figures`, `finalize`, `ensemble` xuất hiện sau 00:20, mới đọc phần mô tả đầu file, **chưa rà chi tiết** |
| Backend | `backend/app/` đủ router cho 8 module, 2 service, `docs/api/openapi.json` (21 thao tác) | Middleware `request_id`, cấu hình log, xử lý tệp video |
| Frontend | `frontend/` có `package.json`, cấu hình Vite / Tailwind / TypeScript, `src/app`, `src/lib`, `src/features/` (`auth`, `compare`, `detect`, `realtime`), `node_modules` | Màn hình cho MOD-02, 06, 07, 08; bản build `frontend/dist`; **chưa rà mã frontend** |
| Test | 78 test thu thập được: `tests/api/` (64), `tests/data/` (5), `tests/unit/` (9) | Test giao diện; step 01 không tự chạy bộ test |
| Cấu hình | `pyproject.toml` (pytest, ruff), `requirements.txt`, `.env.example`, `.gitignore`, `ml/configs/` (4 file) | |
| Thực nghiệm | E01, E02 đã `done`; E04 đang chạy; hàng đợi còn E11, E03, E05, E09, E08, E06, E10, E07 (theo `queue.txt`) | Đánh giá thống nhất có cho E01, E02 và X01 (tập val; `summary.json` sinh lúc 01:03); chưa có benchmark, chưa có kết quả test |
| Git | Hai commit cục bộ: `ce5a7bc` (00:20) và `35bd340` (01:04, xuất hiện sau ảnh chụp); bộ docs/00–17 chưa được commit | `run_meta.json` của E01, E02 ghi `git_commit: null` (chạy trước commit); E04 ghi `ce5a7bc` |

## 2. Cây thư mục

```text
vn-traffic-sign-recognition/
├── CLAUDE.md                      (có)  hướng dẫn cho quy trình pipeline
├── .gitignore                     (có)
├── .env.example                   (có)  biến VNTSR_* mẫu
├── pyproject.toml                 (có)  cấu hình pytest, ruff
├── requirements.txt               (có)  phiên bản ghim
├── README.md                      (kế hoạch, step 08)
│
├── vntsr/                         (có)  LÕI DÙNG CHUNG
│   ├── __init__.py                (có)  __version__ = "0.1.0"
│   ├── catalog.py                 (có)  danh mục 52 lớp, GROUP_COLORS
│   ├── data/signs.json            (có)  mã, tên Việt/Anh, nhóm, mô tả
│   └── engines/                   (có)
│       ├── __init__.py            (có)  create_engine(family, weights, imgsz, device)
│       ├── base.py                (có)  Engine, Detection, EngineError
│       ├── ultra.py               (có)  UltralyticsEngine: .pt, .onnx, OpenVINO, TensorRT
│       └── frcnn.py               (có)  FasterRCNNEngine, build_frcnn
│
├── ml/                            (có)  PIPELINE NGHIÊN CỨU (chạy bằng python -m)
│   ├── configs/dataset.yaml       (có)
│   ├── configs/experiments.yaml   (có)  ma trận E01–E10 và E11 (nghiên cứu rò rỉ)
│   ├── configs/external_models.yaml (có)  mô hình tham chiếu X..
│   ├── configs/dataset_random.yaml  (có)  biến thể chia ngẫu nhiên theo ảnh, chỉ cho thực nghiệm rò rỉ E11
│   ├── common.py                  (có)  đọc config, môi trường, ghi metadata
│   ├── prepare_data.py            (có)  ĐIỂM KHỞI CHẠY: dữ liệu
│   ├── train.py                   (có)  ĐIỂM KHỞI CHẠY: một thực nghiệm
│   ├── train_frcnn.py             (có)  vòng huấn luyện Faster R-CNN, được train.py gọi
│   ├── run_queue.py               (có)  ĐIỂM KHỞI CHẠY: hàng đợi (đọc _queue/queue.txt)
│   ├── registry.py                (có)  phân giải model_id thành file trọng số
│   ├── evaluate.py                (có)  ĐIỂM KHỞI CHẠY: đánh giá thống nhất pycocotools
│   ├── export.py                  (có)  ĐIỂM KHỞI CHẠY: export ONNX, OpenVINO, TensorRT
│   ├── benchmark.py               (có)  ĐIỂM KHỞI CHẠY: đo độ trễ
│   ├── make_report.py             (có)  ĐIỂM KHỞI CHẠY: summary.json, registry.json, bảng CSV
│   ├── figures.py                 (có)  sinh hình PNG + figures_index.json
│   ├── finalize.py                (có)  ĐIỂM KHỞI CHẠY: chuỗi sau huấn luyện (val, test, benchmark, export, báo cáo)
│   └── ensemble.py                (có)  kết hợp dự đoán nhiều model bằng Weighted Boxes Fusion
│
├── backend/                       (có)
│   ├── app/
│   │   ├── main.py                (có)  ĐIỂM KHỞI CHẠY: tạo ứng dụng FastAPI, seed tài khoản
│   │   ├── config.py              (có)  Settings đọc biến VNTSR_*
│   │   ├── db.py, models.py       (có)  phiên làm việc, 5 bảng ORM
│   │   ├── schemas.py             (có)  schema Pydantic
│   │   ├── security.py, deps.py   (có)  bcrypt, JWT, kiểm tra quyền, audit
│   │   ├── errors.py              (có)  phong bì lỗi thống nhất
│   │   ├── routers/               (có)  auth, catalog, detect, history, experiments
│   │   └── services/              (có)  model_service, detection_service
│   └── storage/                   (có, không commit)  vntsr.db, uploads/, server.log
│
├── frontend/                      (có, đang viết)
│   ├── package.json, vite.config.ts, tailwind.config.js, tsconfig.json   (có)
│   ├── src/app, src/lib, src/components   (có)
│   ├── src/features/              (có một phần)  auth, compare, detect, realtime
│   └── dist/                      (chưa build)
│
├── tests/                         (có)
│   ├── conftest.py                (có)  CSDL tạm, registry giả, engine giả (không cần GPU)
│   ├── api/                       (có)  test xác thực, phân quyền, nhận diện, lịch sử, thống kê, model
│   ├── data/test_dataset.py       (có)
│   ├── unit/test_ml_core.py       (có)
│   └── fixtures/                  (kế hoạch)  vài ảnh mẫu nhỏ có nhãn
│
├── data/                          (có, KHÔNG commit)
│   ├── raw/vnts/archive/          bản gốc VNTS, chỉ đọc, nộp kèm khóa luận
│   ├── processed/vnts/            sinh bởi ml.prepare_data (chia theo cảnh, dùng cho mọi kết luận)
│   └── processed/vnts_random/     chia ngẫu nhiên theo ảnh, chỉ cho E11
│
├── artifacts/
│   ├── pretrained/                (có)  trọng số COCO tải về (không commit)
│   ├── experiments/               (có, KHÔNG commit)  log, args, run_meta của từng run
│   ├── models/                    (có; trọng số KHÔNG commit)  <model_id>/best.pt, bản export, registry.json
│   ├── external/                  (có)  file gốc của notebook tham chiếu tải từ Kaggle
│   └── reports/                   (có, CÓ commit)  data/, data_random/, eval/, tables/, figures/, signs/, summary.json; benchmark/ chưa có
│
├── docs/                          (có)
│   ├── 00 … 17_*.md               bộ tài liệu này
│   ├── api/openapi.json           (có)  OpenAPI xuất từ backend
│   ├── ai/                        (thư mục có, trống)  tài liệu step 05
│   ├── business/modules/          (thư mục có, trống)  tài liệu step 06
│   ├── pipeline/                  PIPELINE_STATE.md, reports/
│   └── BM Khóa luận tốt nghiệp/   biểu mẫu của Khoa, không sửa
│
├── .claude/                       (có)  prompt và skill của quy trình
└── ai-engineering-prompts/        (có, bị .gitignore)  repo prompt riêng
```

## 3. Trách nhiệm và phụ thuộc

| Gói | Vai trò | Được import | Không được import |
| --- | --- | --- | --- |
| `vntsr` | Lõi không phụ thuộc web hay pipeline: danh mục lớp, engine suy luận | Thư viện ngoài (numpy, torch, ultralytics ...) | `ml`, `backend` |
| `ml` | Chuẩn bị dữ liệu, huấn luyện, đánh giá, export, benchmark, báo cáo | `vntsr`, thư viện ngoài | `backend` |
| `backend.app` | API, nghiệp vụ, lưu trữ | `vntsr`, thư viện ngoài | `ml` |
| `frontend` | Giao diện | Chỉ gọi API qua HTTP / WebSocket | Không đọc trực tiếp file trong `artifacts/` |
| `tests` | Kiểm thử | Mọi gói | |

Đối chiếu với mã `[ĐÃ XÁC MINH]`: `backend/app` chỉ import `vntsr` (không import `ml`); `ml` import `vntsr.engines` và `vntsr.catalog`; `vntsr` không import hai gói kia. Backend đọc kết quả của `ml` qua file (`artifacts/models/registry.json`, `artifacts/reports/`).

Quy tắc bổ sung:

- Trong `backend/app`, phụ thuộc đi một chiều: `routers` → `services` → `models` / `vntsr`; router chỉ điều phối, quy tắc nghiệp vụ nằm ở service (hiện một số quy tắc về model mặc định còn nằm trong `routers/catalog.py`).
- `vntsr.engines` import framework nặng (torch, ultralytics, torchvision) **bên trong** hàm tạo engine (đã áp dụng trong `create_engine`).
- Mọi tham số thực nghiệm nằm trong `ml/configs/`, không hardcode trong mã (đã áp dụng).

## 4. Điểm khởi chạy

| Lệnh (thư mục gốc dự án) | Việc làm | Trạng thái |
| --- | --- | --- |
| `python -m ml.prepare_data --config ml/configs/dataset.yaml` | Xác thực, chia tập, sinh manifest và thống kê | Có, đã chạy |
| `python -m ml.train --exp <ID> [--smoke]` | Huấn luyện một thực nghiệm | Có; họ Ultralytics đã chạy; họ torchvision có mã, chưa thấy bằng chứng đã chạy |
| `python -m ml.run_queue [--wait-pid <PID>]` | Chạy tuần tự các thực nghiệm liệt kê trong `artifacts/experiments/_queue/queue.txt` (file được đọc lại trước mỗi run) | Có, đang chạy |
| `python -m ml.evaluate --models <ID> ... --split val` | Đánh giá thống nhất | Có; đã chạy cho `X01_ref_yolo11m_kaggle` và `E01_yolov8n_base` trên val |
| `python -m ml.export --models <ID> ... --formats onnx openvino` | Export | Có mã; chưa có bằng chứng đã chạy |
| `python -m ml.benchmark --models <ID> ... --devices gpu cpu` | Đo độ trễ | Có mã; chưa có bằng chứng đã chạy (`artifacts/reports/benchmark/` chưa tồn tại) |
| `python -m ml.make_report [--figures]` / `python -m ml.figures` | Sinh `summary.json`, `registry.json`, bảng CSV, hình | Có, đã chạy (8 hình trong `artifacts/reports/figures/`) |
| `python -m ml.finalize [--skip-test] [--skip-bench] [--skip-export]` | Chuỗi sau huấn luyện: chấm val, chọn model, chấm test, benchmark, export, tổng hợp | Có mã; chưa có bằng chứng đã chạy trọn |
| `python -m ml.ensemble --name <ID> --members <ID> ... --split val` | Kết hợp dự đoán đã lưu của nhiều model (WBF), chấm bằng cùng bộ đánh giá | Có mã; chưa có kết quả |
| `uvicorn backend.app.main:app --port 8000` | Chạy web app (phục vụ cả frontend khi đã build) | Có; `backend/storage/server.log` ghi nhận đã khởi động và trả 200 cho các yêu cầu thử |
| `npm run dev` / `npm run build` trong `frontend/` | Phát triển / build giao diện | Có `package.json`; chưa có bằng chứng build thành công (`frontend/dist` chưa tồn tại) |
| `pytest` | Chạy test (mặc định bỏ qua nhãn `e2e`, `slow`) | Có 78 test; người điều phối báo đều qua, step 01 không tự chạy |

Tham số đầy đủ của từng lệnh: [docs/13](13_api_and_interface_contracts.md#8-giao-diện-dòng-lệnh-của-pipeline-nghiên-cứu).

## 5. Mã nguồn, dữ liệu, artifact

| Loại | Vị trí | Do ai sinh | Commit |
| --- | --- | --- | :---: |
| Mã nguồn | `vntsr/`, `ml/`, `backend/app/`, `frontend/src/`, `tests/` | Người viết | Có |
| Cấu hình | `ml/configs/`, `.env.example`, `pyproject.toml`, `requirements.txt` | Người viết | Có |
| Dữ liệu tĩnh nhỏ | `vntsr/data/signs.json`, `tests/fixtures/` | Người viết | Có |
| Dữ liệu thô và đã xử lý | `data/` | Tải về / `prepare_data` | Không |
| Trọng số pretrained, checkpoint, bản export | `artifacts/pretrained/`, `artifacts/models/` | Tải về / huấn luyện | Không (`*.pt`, `*.pth`, `*.onnx`, `*.engine` bị chặn) |
| Registry model | `artifacts/models/registry.json` | `make_report` | Có |
| Log thực nghiệm | `artifacts/experiments/` | Huấn luyện | Không |
| Số liệu và hình báo cáo | `artifacts/reports/` | `prepare_data`, `evaluate`, `benchmark`, `make_report` | Có |
| Dữ liệu chạy ứng dụng | `backend/storage/`, `*.db`, `*.log` | Ứng dụng | Không |
| Bản build frontend | `frontend/dist/` | `npm run build` | Không |

Lưu ý về `.gitignore` hiện tại `[ĐÃ XÁC MINH]`:

- Thư mục `artifacts/external/` và `artifacts/pretrained/` đã bị chặn ở mức thư mục (kiểm tra lại lúc 01:07; ở ảnh chụp trước đó chưa có hai dòng này).
- `artifacts/reports/eval/**/predictions_*.json` đã bị chặn; `confusion_<split>.npy` và `metrics_<split>.json` vẫn được commit theo quy tắc hiện tại.

## 6. Quy ước đặt tên

- Thực nghiệm: `E<hai chữ số>_<kiến trúc>[_<biến thể>]`, ví dụ `E09_yolo11n_960`; thư mục run và thư mục model trùng mã này. Kết quả kết hợp nhiều model: tiền tố `ENS` (theo ví dụ trong `ml/ensemble.py`).
- Mô hình tham chiếu: tiền tố `X<hai chữ số>_ref_` (theo `ml/configs/external_models.yaml`), hiện có `X01_ref_yolo11m_kaggle`. File gốc tải về nằm ở `artifacts/external/kaggle_duchung03_yolo11n` và `artifacts/external/kaggle_epochandchill_yolo11s`.
- Bản export: `<model_id>@<định dạng>` với định dạng `onnx`, `openvino`, `engine` (theo `ml/registry.py`).
- Module nghiệp vụ: `MOD-01` … `MOD-08`; router backend đặt theo chức năng (`auth`, `catalog`, `detect`, `history`, `experiments`).
- Python: `snake_case`; TypeScript: component `PascalCase`; mã lỗi API: `CHU_HOA_GACH_DUOI`.

## 7. Đối chiếu với kiến trúc và lộ trình

| Thành phần kiến trúc ([docs/04](04_system_architecture.md)) | Thư mục | Milestone ([docs/10](10_implementation_roadmap.md)) | Trạng thái mã |
| --- | --- | :---: | --- |
| Catalog | `vntsr/catalog.py` | Có sẵn | Có |
| Pipeline dữ liệu | `ml/prepare_data.py` | M2 | Có, đã chạy |
| Huấn luyện | `ml/train.py`, `ml/run_queue.py`, `ml/train_frcnn.py` | M3, M4 | Có; hàng đợi đang chạy |
| Đánh giá | `ml/evaluate.py`, `ml/registry.py` | M4 | Có |
| Engine | `vntsr/engines/` | M5 | Có |
| Export, benchmark, báo cáo | `ml/export.py`, `ml/benchmark.py`, `ml/make_report.py`, `ml/figures.py`, `ml/finalize.py` | M5 | Có mã; đã có `summary.json` và hình; chưa có export, benchmark |
| Backend | `backend/app/` | M1, M6 | Có |
| Frontend | `frontend/` | M1, M6 | Có một phần, chưa build |
| Test | `tests/` | M1 trở đi | Có một phần |

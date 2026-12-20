# 08 · Môi trường phát triển và cài đặt

> Step 01 · Cập nhật: 2026-12-06 · Skill: `technical-research-verification` · Liên quan: [docs/09](09_codebase_structure.md), [docs/15](15_troubleshooting_and_operations.md)
>
> Chỉ các phiên bản có nhãn `[ĐÃ XÁC MINH]` là đã kiểm tra trên máy phát triển. Tại ảnh chụp 2026-12-06 đã có `requirements.txt`, `pyproject.toml` (cấu hình pytest, ruff) và `.env.example`; `frontend/package.json` **chưa tồn tại**. Các lệnh cài đặt ở mục 4, 5 **chưa được chạy thử trên một môi trường sạch** (máy phát triển dùng Python toàn cục đã cài sẵn các gói), nên vẫn là kế hoạch cần kiểm chứng.

## 1. Hệ điều hành và phần cứng

| Thành phần | Giá trị | Nhãn |
| --- | --- | --- |
| Hệ điều hành | Windows 11 (bản dựng 10.0.26300; `platform.platform()` của Python báo "Windows-10-10.0.26300") | `[ĐÃ XÁC MINH]` |
| GPU | NVIDIA GeForce RTX 3050 Laptop, 4 GB VRAM (4096 MiB), driver 610.62 | `[ĐÃ XÁC MINH]` `nvidia-smi` |
| CPU | AMD64 Family 23 Model 96 | `[ĐÃ XÁC MINH]` `run_meta.json` |
| RAM, đĩa trống | Chưa ghi nhận | cần xác minh |
| Hệ điều hành khác | Linux, macOS: **chưa kiểm tra**; lệnh bash ở mục 5 là `[GIẢ ĐỊNH]` | |

## 2. Ma trận phiên bản

| Thành phần | Phiên bản | Nguồn xác minh | Ghi chú tương thích |
| --- | --- | --- | --- |
| Python | 3.11.9 | `python --version` `[ĐÃ XÁC MINH]` | Cài toàn cục, hiện **không dùng** môi trường ảo |
| torch | 2.6.0+cu124 | `pip list`, `run_meta.json` `[ĐÃ XÁC MINH]` | CUDA runtime 12.4 đi kèm wheel; `cuda_available = true` |
| torchvision | 0.21.0+cu124 | `pip list` `[ĐÃ XÁC MINH]` | Cặp với torch 2.6.0 theo [R-15](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo) |
| ultralytics | 8.4.115 | `pip list` `[ĐÃ XÁC MINH]` | Có cấu hình YOLOv8, YOLO11, YOLO26, RT-DETR |
| pycocotools | 2.0.11 | `pip list` `[ĐÃ XÁC MINH]` | Bộ đánh giá thống nhất |
| onnxruntime-gpu | 1.27.0 | `pip list` `[ĐÃ XÁC MINH]` | Chưa chạy thử với CUDA 12.4; xem mục 7 |
| onnx / onnxslim | 1.21.0 / 0.1.91 | `pip list` `[ĐÃ XÁC MINH]` | Dùng khi export |
| openvino | 2026.1.0 | `pip list` `[ĐÃ XÁC MINH]` | Chưa chạy thử |
| tensorrt (gói Python) | 10.16.1.11 | `pip list` `[ĐÃ XÁC MINH]` có cài; **chưa** kiểm tra build engine | Rủi ro RK-06 |
| fastapi / uvicorn | 0.115.6 / 0.34.0 | `pip list` `[ĐÃ XÁC MINH]` | |
| SQLAlchemy / alembic | 2.0.36 / 1.14.0 | `pip list` `[ĐÃ XÁC MINH]` | |
| pydantic / pydantic-settings | 2.10.4 / 2.15.0 | `pip list` `[ĐÃ XÁC MINH]` | |
| python-multipart / websockets | 0.0.20 / 14.1 | `pip list` `[ĐÃ XÁC MINH]` | Upload; kênh WebSocket của MOD-05 |
| pytest / httpx / ruff / playwright | 9.0.3 / 0.26.0 / 0.16.4 / 1.62.0 | `pip list` `[ĐÃ XÁC MINH]` | Playwright cho test giao diện (nhãn `e2e`); trình duyệt của Playwright đã cài hay chưa: cần xác minh |
| numpy / Pillow / PyYAML | 2.2.6 / 12.3.0 / 6.0.2 | `pip list` `[ĐÃ XÁC MINH]` | `prepare_data` dùng `np.bitwise_count` (cần NumPy 2) |
| opencv-python | 4.10.0.84 | `pip list` `[ĐÃ XÁC MINH]` | Xem mục 7 |
| matplotlib / pandas / seaborn | 3.10.8 / 2.2.2 / 0.13.2 | `pip list` `[ĐÃ XÁC MINH]` | Vẽ hình báo cáo |
| Node.js / npm | v22.20.0 / 10.9.3 | `node --version`, `npm --version` `[ĐÃ XÁC MINH]` | Thoả yêu cầu của Vite (20.19+ hoặc 22.12+) theo [R-22](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo) |
| React, Vite, TypeScript, Tailwind CSS, Recharts | React 18 theo quyết định ở PIPELINE_STATE; phiên bản cụ thể **chưa chốt** | cần xác minh khi tạo `frontend/` ở step 03 | Trang Vite hiện mô tả bản 8; tương thích với React 18 cần kiểm tra |
| Thư viện băm mật khẩu và JWT | `bcrypt 5.0.0` (gọi trực tiếp) và `PyJWT 2.9.0` theo `backend/app/security.py` và `requirements.txt` | `pip list` `[ĐÃ XÁC MINH]` | ADR-011. Máy còn có `argon2-cffi`, `passlib`, `python-jose` nhưng mã không dùng |

Quan hệ tương thích cần nhớ: wheel `torch 2.6.0+cu124` mang theo thư viện CUDA 12.4, chỉ cần driver NVIDIA đủ mới (driver hiện tại chạy được `[ĐÃ XÁC MINH]` qua run huấn luyện). ONNX Runtime GPU và TensorRT có yêu cầu CUDA / cuDNN riêng: **cần xác minh** bằng lệnh ở mục 6 trước khi dựa vào.

## 3. Cấu trúc môi trường ảo `[ĐỀ XUẤT]`

Hiện tại các gói nằm trong Python toàn cục. Để tái lập trên máy khác, dùng môi trường ảo tại `.venv/` (đã có trong `.gitignore`) và file dependency ghim phiên bản theo bảng trên. Không bắt buộc chuyển máy hiện tại sang môi trường ảo khi đang huấn luyện.

## 4. Cài đặt trên Windows (PowerShell)

Thư mục thực thi: thư mục gốc dự án. Điều kiện: Python 3.11, Node.js 22, driver NVIDIA đã cài.

```powershell
# 1) Môi trường ảo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip

# 2) PyTorch khớp CUDA 12.4 (lệnh theo trang "Previous PyTorch Versions")
pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124

# 3) Các gói còn lại (requirements.txt đã ghim phần lớn phiên bản theo mục 2)
pip install -r requirements.txt

# 4) Frontend (sau khi có mã trong frontend/)
cd frontend
npm install
npm run build
cd ..
```

Máy không có GPU NVIDIA: thay bước 2 bằng `--index-url https://download.pytorch.org/whl/cpu` (chỉ đủ cho suy luận và test, không dùng để huấn luyện).

## 5. Cài đặt trên Linux (bash) `[GIẢ ĐỊNH]` chưa kiểm tra

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

## 6. Kiểm tra môi trường và smoke test

Chạy ở thư mục gốc dự án (PowerShell). Các lệnh dùng GPU **không chạy khi hàng đợi huấn luyện đang hoạt động**.

```powershell
# Phiên bản
python --version
python -m pip list | Select-String "torch|ultralytics|onnxruntime|openvino|fastapi|SQLAlchemy|pytest|pycocotools"
node --version

# PyTorch thấy GPU (dùng GPU rất ngắn)
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"

# ONNX Runtime có provider CUDA không
python -c "import onnxruntime as ort; print(ort.__version__, ort.get_available_providers())"

# Xung đột dependency
python -m pip check

# Pipeline dữ liệu (không dùng GPU; cần dữ liệu gốc tại data/raw/vnts/archive)
python -m ml.prepare_data --config ml/configs/dataset.yaml

# Smoke test huấn luyện: 1 epoch trên 10% dữ liệu (dùng GPU)
python -m ml.train --exp E01_yolov8n_base --smoke
```

Kết quả mong đợi: `prepare_data` in `images=3216 boxes=8334 scenes=237 data_hash=83fba4093c34`; smoke run kết thúc bằng dòng `[E01_yolov8n_base] done in ... min` và tạo `artifacts/experiments/_smoke_E01_yolov8n_base/run_meta.json` với `status: done`. Hai lệnh này đã được chạy thành công theo nhật ký PIPELINE_STATE `[ĐÃ XÁC MINH]`; các lệnh còn lại của mục này (trừ kiểm tra phiên bản) chưa được chạy trong phiên soạn tài liệu.

Lưu ý: `python -m ml.run_queue` gọi tiến trình con với `-X utf8` để log tiếng Việt không lỗi mã hoá trên Windows; khi chạy tay các lệnh in tiếng Việt nên đặt `$env:PYTHONUTF8 = "1"`.

## 7. Quan sát về môi trường hiện tại

Các điểm sau là **quan sát** từ `pip list`, chưa phải lỗi đã gặp; cần xử lý khi chốt file dependency ở step 03:

| Quan sát | Rủi ro | Đề xuất |
| --- | --- | --- |
| Cài đồng thời `onnxruntime 1.27.0` và `onnxruntime-gpu 1.27.0` | Hai gói dùng chung tên module; provider CUDA có thể không xuất hiện | Chỉ giữ `onnxruntime-gpu`; kiểm tra bằng `get_available_providers()` |
| Cài đồng thời `opencv-python 4.10.0.84` và `opencv-python-headless 5.0.0.93` | Hai gói ghi đè cùng module `cv2` | Giữ một bản |
| `passlib 1.7.4` cùng `bcrypt 5.0.0` | Tổ hợp có thể không tương thích (cần xác minh) | Đã tránh: mã gọi `bcrypt` trực tiếp, không qua `passlib` |
| Có cả `PyJWT` và `python-jose` | Hai thư viện cùng chức năng | Đã chọn `PyJWT` (theo mã và `requirements.txt`) |
| `requirements.txt` không ghim `pyyaml`, `pycocotools`; không có `tensorrt`, `onnxslim` | Môi trường dựng lại có thể khác phiên bản đã kiểm chứng (PyYAML 6.0.2, pycocotools 2.0.11) | Ghim hai gói đó; ghi rõ TensorRT là tuỳ chọn |
| `requirements.txt` liệt kê `torch`, `torchvision` không kèm chỉ mục CUDA | Chạy `pip install -r` trước bước 2 có thể cài bản CPU | Giữ đúng thứ tự ở mục 4: cài torch từ chỉ mục cu124 trước |
| Không dùng môi trường ảo | Khó tái lập trên máy khác | Mục 3 |
| File `yolo26n.pt` ở thư mục gốc dự án | Do thư viện tự tải khi kiểm tra AMP `[GIẢ ĐỊNH]`; đã bị `.gitignore` chặn | Có thể xoá sau khi hàng đợi kết thúc; không ảnh hưởng kết quả |

## 8. File cấu hình môi trường

`.env.example` **đã có** ở thư mục gốc `[ĐÃ XÁC MINH]`; sao chép thành `.env` và đổi giá trị (file `.env` bị `.gitignore` chặn). Nội dung hiện tại:

```text
VNTSR_SECRET_KEY=change-me-to-a-long-random-string
VNTSR_ADMIN_USERNAME=admin
VNTSR_ADMIN_PASSWORD=Admin@12345
VNTSR_DEMO_USERNAME=demo
VNTSR_DEMO_PASSWORD=Demo@12345
VNTSR_DEVICE=auto
VNTSR_MAX_LOADED_MODELS=4
VNTSR_MAX_UPLOAD_MB=10
VNTSR_AUTO_ACCEPT_SCORE=0.60
VNTSR_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

`VNTSR_ENV` (`dev` mặc định; `production` từ chối khởi động nếu còn secret/mật khẩu mẫu — BE-01) và `VNTSR_LOG_LEVEL` đã có trong `.env.example`. Các biến khác mà `backend/app/config.py` nhận (tiền tố `VNTSR_`, có giá trị mặc định, không nằm trong `.env.example`): `TOKEN_MINUTES` (720), `DATABASE_URL` (SQLite tại `backend/storage/vntsr.db`), `STORAGE_DIR`, `REGISTRY_FILE` (`artifacts/models/registry.json`), `REPORTS_DIR`, `FRONTEND_DIST`, `MAX_IMAGE_SIDE` (4096), `APP_NAME`.

- Mật khẩu trong `.env.example` là **giá trị mẫu công khai**, trùng với giá trị mặc định trong mã; phải đổi trước khi demo trên mạng dùng chung ([docs/14](14_security_privacy_and_responsible_ai.md#4-quản-lý-secrets)).
- Đường dẫn dữ liệu và model của pipeline nghiên cứu nằm trong `ml/configs/dataset.yaml`, `ml/configs/experiments.yaml`, `ml/configs/external_models.yaml` (đường dẫn tương đối so với thư mục gốc) `[ĐÃ XÁC MINH]`.
- Logging: logger `vntsr` in ra stderr ở mức `VNTSR_LOG_LEVEL` (mặc định `INFO`); mỗi yêu cầu `/api/*` có một dòng JSON `vntsr.access` kèm `request_id` (BE-02). Log pipeline nghiên cứu nằm ở `artifacts/experiments/_queue/<ID>.log`.

## 9. Lỗi cài đặt thường gặp

Xem bảng đầy đủ ở [docs/15](15_troubleshooting_and_operations.md). Ba lỗi cần chú ý nhất khi cài: wheel torch bản CPU bị cài nhầm (`cuda_available = False`); `Activate.ps1` bị chặn bởi chính sách thực thi của PowerShell; lỗi mã hoá khi in tiếng Việt ra console.

## 10. Tái tạo môi trường trên máy khác

1. Sao chép repo (không gồm `data/`, trọng số).
2. Tải VNTS từ Kaggle vào `data/raw/vnts/archive/` (giữ nguyên cấu trúc `images/`, `labels/`, `classes.txt`).
3. Cài đặt theo mục 4 hoặc 5.
4. Chạy `python -m ml.prepare_data` và đối chiếu `data_hash` với giá trị ở [docs/06](06_dataset_and_data_pipeline.md); khác hash nghĩa là dữ liệu hoặc cấu hình khác.
5. Chạy smoke test ở mục 6.
6. Số đo độ trễ **không** tái lập được trên phần cứng khác; chỉ số đo chất lượng (mAP) được kỳ vọng xấp xỉ.

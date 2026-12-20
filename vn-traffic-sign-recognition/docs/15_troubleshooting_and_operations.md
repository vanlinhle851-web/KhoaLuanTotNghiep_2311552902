# 15 · Xử lý sự cố và vận hành

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/08](08_environment_and_setup.md), [docs/12](12_deployment_and_mlops.md)
>
> **Phân biệt:** mục 1 là điều **đã quan sát thực tế**; các mục còn lại là lỗi **dự kiến** theo công nghệ đang dùng, chưa xảy ra trong dự án. Khi một lỗi dự kiến xảy ra thật, chuyển nó lên mục 1 kèm ngày và bằng chứng.

## 1. Đã quan sát thực tế (tính đến 2026-12-06)

Nhật ký PIPELINE_STATE **không ghi nhận lỗi nào** trong các lần chạy `prepare_data`, smoke run E01 và khi khởi động hàng đợi; hàng đợi được khởi động lại lúc 00:58 ngày 2026-12-06 để đọc `queue.txt`; cả `queue.err` và `queue2.err` trong `artifacts/experiments/_queue/` đều rỗng lúc 01:01 `[ĐÃ XÁC MINH]`. Các quan sát sau không phải lỗi chạy nhưng cần xử lý:

| Quan sát | Nguyên nhân | Cách kiểm tra | Cách xử lý | Xác minh đã xử lý |
| --- | --- | --- | --- | --- |
| `run_meta.json` của E01, E02 có `git_commit: null` | Hai run này bắt đầu trước commit đầu tiên (`ce5a7bc`, 00:20) | `git log`; đọc `run_meta.json` | Đã có commit; ghi chú trong báo cáo rằng E01, E02 chạy trên mã chưa commit | E04 ghi `git_commit: ce5a7bc` `[ĐÃ XÁC MINH]` |
| Cài đồng thời `onnxruntime` và `onnxruntime-gpu`; hai bản OpenCV | Cài nhiều gói kéo phụ thuộc khác nhau | `python -m pip list` | Giữ một bản mỗi cặp khi chốt dependency | `python -m pip check` sạch; `ort.get_available_providers()` có `CUDAExecutionProvider` |
| File `yolo26n.pt` xuất hiện ở thư mục gốc | Thư viện tự tải khi kiểm tra AMP `[GIẢ ĐỊNH]` | Liệt kê thư mục gốc | Xoá sau khi hàng đợi kết thúc; đã bị `.gitignore` chặn | `git status` không liệt kê file |
| `ml/train_frcnn.py` được viết sau khi hàng đợi đã khởi động; chưa có smoke run cho E08 | Mã các step chạy song song | Tìm `artifacts/experiments/_smoke_E08_frcnn_mnv3/run_meta.json` | Chạy `python -m ml.train --exp E08_frcnn_mnv3 --smoke` khi GPU rảnh, trước khi hàng đợi tới E08; nếu E08 lỗi, hàng đợi ghi `failed` và chạy tiếp | Smoke run E08 đạt `status: done` |
| Cấu hình `ml/configs/experiments.yaml` được chỉnh (E07, E08, E10) khi hàng đợi đang chạy | Điều chỉnh ngân sách thời gian | So `config` trong `run_meta.json` của từng run với file config hiện tại | Mỗi run đọc config lúc nó bắt đầu; báo cáo phải lấy tham số từ `run_meta.json`, không lấy từ file config | `run_meta.json` của E07, E08, E10 ghi đúng epoch và `min_size` đã dùng |
| Truy cập `/` trả 404 khi chạy backend | Frontend chưa build (`frontend/dist` chưa có) | `backend/storage/server.log` | Build frontend; API vẫn dùng được | `GET /` trả trang giao diện |
| Backend cảnh báo "Đang dùng giá trị mặc định cho VNTSR_…" | Chưa tạo file `.env` | stderr / `backend/storage/server.log` | Sao chép `.env.example` thành `.env`, đặt khoá ngẫu nhiên ≥ 32 ký tự và mật khẩu riêng | Không còn cảnh báo khi khởi động |
| Khởi động dừng ngay với `InsecureConfigError` | `VNTSR_ENV=production` nhưng còn secret/mật khẩu mẫu (BE-01) | Dòng lỗi nêu tên biến | Đặt các biến được nêu trong `.env` | `GET /api/v1/health` trả 200 |
| Cần tra một lỗi người dùng báo | — | Header `X-Request-ID` trên phản hồi, hoặc `details.request_id` của lỗi 500 `INTERNAL_ERROR` | Tìm `request_id` đó trong log `vntsr.access` / traceback `vntsr` | Thấy đúng yêu cầu, mã trạng thái, thời gian, người dùng, model |
| `scripts\start.cmd` báo "Cổng 8000 đang bị tiến trình PID … chiếm" (OPS-01) | Một chương trình khác (không phải VN-TSR) đang lắng nghe cổng | `Get-NetTCPConnection -LocalPort 8000 -State Listen` | Dừng tiến trình đó hoặc chạy `scripts\start.cmd -Port 8080` | Script in "VN-TSR sẵn sàng sau … s" |
| Chạy `scripts\start.cmd` lần hai khi đã có bản chạy | Bấm nhầm hai lần trước buổi demo | Script gọi `/api/v1/health` ở cổng đó | Script tự nhận ra, chỉ mở trình duyệt, không chạy bản thứ hai | Đã thử 2026-12-06: thoát mã 0, vẫn chỉ 1 tiến trình lắng nghe `[ĐÃ XÁC MINH]` |
| Production nhận `.env` có `VNTSR_ADMIN_PASSWORD=` để trống (S-15, phát hiện khi viết `deploy/`) | Giá trị rỗng không trùng mật khẩu mặc định nên trước đây qua được kiểm tra BE-01, rồi tạo admin mật khẩu rỗng | Đọc `insecure_defaults` trong `backend/app/config.py` | Mật khẩu seed dưới 8 ký tự bị coi là không an toàn (commit 747cc0d) | `tests/api/test_ops.py::test_production_refuses_empty_or_short_seed_password_OPS_01`: đỏ 4/4 trước khi sửa, xanh sau `[ĐÃ XÁC MINH]` |
| `python -m pytest -q` không in dòng tổng kết "N passed" | `pyproject.toml` đã có `-q` trong `addopts`, thêm `-q` thành `-qq` | Đọc `[tool.pytest.ini_options]` | Chạy `python -m pytest` (không thêm `-q`) hoặc `python -m pytest -o addopts="" -m "not e2e and not slow" -q` | Dòng tổng kết hiện: `186 passed, 14 deselected` (2026-12-06) `[ĐÃ XÁC MINH]` |

## 2. Dependency và môi trường (dự kiến)

| Triệu chứng | Nguyên nhân có khả năng | Cách kiểm tra | Cách khắc phục | Xác minh |
| --- | --- | --- | --- | --- |
| `torch.cuda.is_available()` trả `False` | Cài nhầm wheel CPU; driver cũ | In `torch.__version__` (phải có `+cu124`), `nvidia-smi` | Gỡ torch, cài lại với `--index-url` cu124; cập nhật driver | Lệnh trả `True` và đúng tên GPU |
| `Activate.ps1 cannot be loaded` | Chính sách thực thi PowerShell | `Get-ExecutionPolicy` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` | Kích hoạt được môi trường ảo |
| `UnicodeEncodeError` khi in tiếng Việt | Console không dùng UTF-8 | Chạy lệnh in chuỗi có dấu | Đặt `$env:PYTHONUTF8 = "1"` hoặc chạy `python -X utf8` | In đúng dấu |
| `ModuleNotFoundError: ml` hoặc `vntsr` | Chạy lệnh ngoài thư mục gốc | `Get-Location` | Chuyển về thư mục gốc; dùng `python -m ...` | Lệnh chạy |
| Lỗi nhập `cv2` hoặc thiếu hàm | Hai gói OpenCV ghi đè nhau | `pip list` có cả hai | Gỡ cả hai, cài lại một bản | `import cv2` và in phiên bản |
| `npm install` hoặc `npm run build` lỗi phiên bản Node | Node không thoả yêu cầu của công cụ build | `node --version` | Dùng Node 22 | Build thành công |

## 3. Dữ liệu (dự kiến)

| Triệu chứng | Nguyên nhân có khả năng | Cách kiểm tra | Cách khắc phục | Xác minh |
| --- | --- | --- | --- | --- |
| `AssertionError: Catalog không khớp classes.txt` | Dữ liệu gốc khác phiên bản hoặc `signs.json` bị sửa | So `raw` trong `signs.json` với `classes.txt` | Khôi phục file đúng; không sửa tay thứ tự lớp | `prepare_data` chạy hết |
| `data_hash` khác giá trị đã ghi | Dữ liệu gốc, config hoặc seed thay đổi | So `manifest.json` cũ và mới | Xác định thay đổi; nếu chủ ý thì tăng `version` và chạy lại mọi run | Hash khớp hoặc phiên bản mới được ghi nhận |
| Ultralytics báo không tìm thấy ảnh | `data.yaml` chứa đường dẫn tuyệt đối của máy khác | Mở `data/processed/vnts/data.yaml` | Chạy lại `prepare_data` trên máy hiện tại | Huấn luyện đọc được dữ liệu |
| Hardlink thất bại | Dữ liệu gốc và thư mục xử lý khác ổ đĩa | Xem dung lượng thư mục `processed` | Mã tự chuyển sang copy; hoặc đặt `link_mode: copy` | Đủ 3.216 ảnh trong `processed` |
| Số ảnh sau xử lý ít hơn 3.216 | Ảnh hỏng hoặc thiếu nhãn bị bỏ | Xem `validation` trong `dataset_stats.json` | Tải lại dữ liệu gốc | `n_images = 3216` |

## 4. GPU và huấn luyện (dự kiến)

| Triệu chứng | Nguyên nhân có khả năng | Cách kiểm tra | Cách khắc phục | Xác minh |
| --- | --- | --- | --- | --- |
| `CUDA out of memory` | Batch hoặc imgsz quá lớn cho 4 GB; tiến trình khác chiếm GPU | `nvidia-smi`; log run | Giảm `batch` trong `experiments.yaml`; đóng ứng dụng dùng GPU; giữ AMP | Run qua epoch đầu |
| Huấn luyện rất chậm, GPU dùng ít | Nghẽn nạp dữ liệu | Mức dùng CPU, tham số `workers` | Chỉnh `workers`; cắm sạc, chế độ hiệu năng cao | Tốc độ vòng lặp tăng |
| Loss thành `nan` | AMP không ổn định với kiến trúc đó; learning rate | Log epoch đầu | Tắt `amp` cho thực nghiệm đó và ghi vào config | Loss hữu hạn |
| mAP validation gần 0 | Sai ánh xạ lớp; nhãn sai định dạng | Xem `train_batch*.jpg`, `labels.jpg` | Kiểm tra `data.yaml`, chạy lại data test | Hộp hiển thị đúng; mAP tăng |
| Hàng đợi dừng giữa chừng | Máy ngủ, mất điện, đóng cửa sổ | `status.json`, log của run cuối | Tắt chế độ ngủ; chạy lại `python -m ml.run_queue` (bỏ qua run đã `done`) | `status.json` có `finished` |
| Một run ghi `failed` | Lỗi trong run đó | Trường `error` trong `run_meta.json` và file log | Sửa nguyên nhân, chạy lại riêng run đó | `status: done` |
| Run dừng sớm trước số epoch tối đa | Early stopping theo `patience` | `epochs_ran`, `best_epoch` trong `run_meta.json` | Không phải lỗi; ghi nhận trong báo cáo | |
| Laptop quá nhiệt, giảm xung | Tải GPU kéo dài | Nhiệt độ trong `nvidia-smi` | Kê cao máy, làm mát; chia hàng đợi thành nhiều đợt | Tốc độ ổn định |

## 5. Đánh giá, export, suy luận (dự kiến)

| Triệu chứng | Nguyên nhân có khả năng | Cách kiểm tra | Cách khắc phục | Xác minh |
| --- | --- | --- | --- | --- |
| mAP của pycocotools lệch nhiều so với Ultralytics | Sai quy đổi toạ độ, sai `category_id`, khác ngưỡng `conf` | Test TC-005; vẽ dự đoán lên ảnh | Sửa quy đổi; thống nhất tham số | Chênh lệch nhỏ và giải thích được |
| Faster R-CNN cho AP gần 0 khi đánh giá | Lệch chỉ số lớp (nền = 0) | So nhãn dự đoán với `category_id` | Trừ 1 khi xuất dự đoán | AP hợp lý |
| ONNX Runtime chạy bằng CPU dù có GPU | Thiếu provider CUDA; xung đột hai gói | `ort.get_available_providers()` | Chỉ giữ `onnxruntime-gpu`; kiểm tra yêu cầu CUDA / cuDNN của bản đang cài | Phiên chạy báo `CUDAExecutionProvider` |
| Kết quả ONNX khác PyTorch | Khác tiền xử lý hoặc hậu xử lý; export có NMS khác | Test TC-006 | Dùng chung mã tiền / hậu xử lý trong engine | Lệch trong sai số cho phép |
| Không build được TensorRT engine | Phiên bản TensorRT không khớp CUDA; thiếu thư viện | Thông báo lỗi khi export | Ghi `BLOCKED` kèm lỗi; bỏ qua (mức Could) | Bảng benchmark ghi rõ trạng thái |
| Export RT-DETR hoặc Faster R-CNN lỗi toán tử | Opset không hỗ trợ | Thông báo lỗi export | Thử opset khác; nếu không được thì dùng engine PyTorch cho model đó | Model có ít nhất một định dạng chạy được |
| Hộp vẽ lệch trên giao diện | Quy đổi letterbox sai; ảnh có hướng EXIF | So toạ độ với ảnh gốc | Áp dụng hướng EXIF khi giải mã; test engine | Hộp khớp trên ảnh mẫu |

## 6. API, ứng dụng, bộ nhớ (dự kiến)

| Triệu chứng | Nguyên nhân có khả năng | Cách kiểm tra | Cách khắc phục | Xác minh |
| --- | --- | --- | --- | --- |
| Lần nhận diện đầu rất chậm | Nạp model lần đầu | `timing_ms`, log | Nạp trước model mặc định khi khởi động | Lần đầu nhanh tương đương các lần sau |
| `MODEL_LOAD_FAILED` | Thiếu file model; hết VRAM | Health check; `nvidia-smi` | Chép lại file; giảm số model nạp đồng thời; dừng huấn luyện | Model báo `available: true` |
| `database is locked` | Ghi đồng thời vào SQLite | Log lỗi | Bật WAL; giữ giao dịch ngắn; một worker | Không còn lỗi khi thao tác liên tiếp |
| 401 liên tục sau một thời gian | Token hết hạn | Thời điểm đăng nhập | Đăng nhập lại | Gọi API thành công |
| Trang trắng khi mở ứng dụng | Chưa build frontend hoặc sai đường dẫn tĩnh | Có `frontend/dist/index.html` không | `npm run build`; kiểm tra cấu hình phục vụ file tĩnh | Trang đăng nhập hiển thị |
| Webcam không bật | Trình duyệt chặn quyền; không phải ngữ cảnh an toàn | Quyền camera của trang | Cho phép camera; dùng `localhost` | Luồng video hiển thị |
| FPS webcam thấp | Model nặng; khung gửi quá lớn | FPS hiển thị; `timing_ms` | Chọn model cỡ n; giảm kích thước khung | Đạt mục tiêu NFR-003 hoặc ghi nhận số đo |
| MOD-07 trống | Chưa có `artifacts/reports/experiments/` | Liệt kê thư mục | Chạy đánh giá và sinh báo cáo | Bảng hiển thị số liệu |
| Bộ nhớ tăng dần khi dùng lâu | Giữ ảnh hoặc model trong bộ nhớ | Theo dõi RAM tiến trình | Giới hạn bộ đệm; giải phóng ảnh sau xử lý | RAM ổn định sau 100 lượt |

## 7. Vận hành thường ngày

| Việc | Lệnh hoặc thao tác |
| --- | --- |
| Xem tiến độ hàng đợi | Mở `artifacts/experiments/_queue/status.json`; xem cuối file `<ID>.log` |
| Xem GPU | `nvidia-smi` |
| Chạy tiếp hàng đợi sau khi bị ngắt | `python -m ml.run_queue --all` |
| Chạy lại một thực nghiệm | `python -m ml.train --exp <ID>` (ghi đè thư mục run cùng tên) |
| Sao lưu kết quả | Chép `artifacts/models/`, `artifacts/experiments/` sang nơi lưu trữ khác |
| Trước buổi demo | Dừng huấn luyện; chạy `scripts\start.cmd` (in thời gian sẵn sàng và mở trình duyệt); thử một ảnh mẫu với model mặc định; sao lưu `python scripts/backup_db.py backup` |
| Vận hành chi tiết (demo + VPS đề xuất) | [docs/deployment/VPS_OPERATIONS.md](deployment/VPS_OPERATIONS.md) |

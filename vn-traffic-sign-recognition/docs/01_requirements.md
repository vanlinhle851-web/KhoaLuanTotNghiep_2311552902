# 01 · Định nghĩa bài toán và yêu cầu

> Step 01 · Cập nhật: 2026-12-06 · Skill: `requirements-engineering` · Liên quan: [docs/00](00_project_overview.md), [docs/07](07_experiment_and_evaluation.md), [docs/11](11_testing_strategy.md), [docs/13](13_api_and_interface_contracts.md)
>
> Mã `FR-xxx` / `NFR-xxx` là xương sống truy vết cho các step sau. **Không đổi số** khi đã công bố; yêu cầu bị huỷ thì đánh dấu `DEPRECATED`.
>
> Ngày 2026-12-06 tiêu chí nghiệm thu của các yêu cầu web được **đối chiếu với mã backend đã có** ([docs/13](13_api_and_interface_contracts.md)): mã lỗi và đường dẫn được chỉnh theo mã; bốn yêu cầu đã có trong mã nhưng chưa có trong danh sách được bổ sung (FR-014, FR-033, FR-034, FR-063). Chỗ mã chưa đạt yêu cầu được đánh dấu GAP-xx, chi tiết ở [docs/13](13_api_and_interface_contracts.md#9-chênh-lệch-giữa-mã-hiện-có-và-yêu-cầu).

## 1. Problem statement

Cần một hệ thống (a) so sánh có kiểm soát nhiều kiến trúc Deep Learning cho bài toán nhận diện biển báo giao thông Việt Nam trên phần cứng phổ thông và (b) đưa các mô hình đó vào một ứng dụng web minh hoạ, trong đó mọi số liệu đều là kết quả chạy thật, tái lập được.

## 2. Bài toán AI

- **Loại bài toán:** object detection một bước, đa lớp. Với mỗi ảnh, mô hình trả về tập hộp bao kèm lớp và độ tin cậy.
- **Đơn vị dự đoán:** một hộp bao (bounding box) của một biển báo trong một ảnh hoặc một khung hình.
- **Không gian nhãn:** 52 lớp cố định theo `vntsr/data/signs.json`; `class_id` trùng chỉ số lớp trong nhãn YOLO của bộ dữ liệu.
- **Bài toán con:** (1) huấn luyện và so sánh kiến trúc; (2) tối ưu triển khai; (3) phục vụ suy luận trong web app.

### Bảng Input / Output

| Hạng mục | Input | Output |
| --- | --- | --- |
| Kiểu dữ liệu | Ảnh màu; khung hình webcam (tệp video: xem FR-051) | Danh sách phát hiện: hộp, `class_id`, mã biển, tên, nhóm, điểm tin cậy, cờ tin cậy |
| Định dạng | JPEG, PNG, WebP, BMP ≤ 10 MB; video MP4 ≤ 50 MB `[ĐỀ XUẤT]` (chưa cài đặt) | JSON theo [docs/13](13_api_and_interface_contracts.md) |
| Kích thước | Cạnh ngắn ≥ 32 px, cạnh dài ≤ 4096 px; dữ liệu huấn luyện đa số 960×540 | Toạ độ pixel `[x1, y1, x2, y2]` trên ảnh gốc |
| Nguồn / đích | Người dùng tải lên hoặc webcam trình duyệt | Giao diện web; bảng lịch sử trong SQLite |
| Tham số | `model_id`, ngưỡng `conf` (0,05–0,95), `iou` (0,1–0,9) | Thời gian suy luận `latency_ms`; trạng thái duyệt của lượt |
| Ví dụ (minh hoạ định dạng) | `anh_duong_pho.jpg` | `{"class_id": 10, "class_code": "P.130", "name_vi": "Cấm dừng và đỗ xe", "score": 0.87, "box": [512.0, 140.5, 548.2, 176.0], "trusted": true}` |

## 3. Actor và use case

| UC | Actor | Hành động | Kết quả mong đợi | Module |
| --- | --- | --- | --- | --- |
| UC-01 | Khách | Đăng ký, đăng nhập | Nhận phiên làm việc theo vai trò | MOD-01 |
| UC-02 | User | Tra cứu biển báo theo mã, tên, nhóm | Danh sách và trang chi tiết biển | MOD-02 |
| UC-03 | User | Tải ảnh, chọn model và ngưỡng, nhận diện | Ảnh có hộp + bảng phát hiện + thời gian | MOD-03 |
| UC-04 | User | So sánh nhiều model trên cùng một ảnh | Kết quả song song từng model | MOD-04 |
| UC-05 | User | Bật webcam (hoặc tải video, khi có) để nhận diện | Hộp vẽ đè theo thời gian thực | MOD-05 |
| UC-06 | User / Admin | Xem lại lịch sử và thống kê | Danh sách lượt nhận diện, biểu đồ | MOD-06 |
| UC-07 | Mọi vai trò đã đăng nhập | Xem bảng kết quả thực nghiệm | Bảng, biểu đồ từ số liệu thật | MOD-07 |
| UC-08 | Admin | Bật/tắt model, đặt mặc định, quản lý người dùng | Thay đổi có hiệu lực ngay | MOD-08, MOD-01 |
| UC-09 | Nhà nghiên cứu (sinh viên) | Chạy pipeline dữ liệu → huấn luyện → đánh giá → benchmark → báo cáo | Số liệu, hình trong `artifacts/reports/` | Pipeline `ml/` |

## 4. User stories (rút gọn)

- Là **sinh viên làm khóa luận**, tôi muốn chạy lại toàn bộ thực nghiệm bằng lệnh và cấu hình cố định để hội đồng có thể kiểm tra số liệu.
- Là **người dùng**, tôi muốn tải một ảnh đường phố và thấy từng biển báo được khoanh kèm tên tiếng Việt và ý nghĩa.
- Là **người dùng**, tôi muốn thấy cùng một ảnh được nhiều kiến trúc xử lý khác nhau thế nào để hiểu đánh đổi tốc độ và độ chính xác.
- Là **giảng viên**, tôi muốn xem bảng kết quả kèm nguồn gốc (cấu hình, phiên bản dữ liệu) để tin số liệu là thật.
- Là **admin**, tôi muốn tắt một model lỗi mà không phải sửa code.

## 5. Yêu cầu chức năng

Phân loại: **NC** = yêu cầu nghiên cứu / mô hình AI · **PM** = yêu cầu phần mềm · **NV** = yêu cầu nghiệp vụ. Ưu tiên theo MoSCoW; MVP = toàn bộ Must.

### 5.1 Pipeline nghiên cứu (NC)

| ID | Mô tả | Ưu tiên | Tiêu chí nghiệm thu |
| --- | --- | :---: | --- |
| FR-001 | Chuẩn bị và xác thực dữ liệu bằng một lệnh `python -m ml.prepare_data` | Must | Given dữ liệu gốc ở `data/raw/vnts/archive`, When chạy lệnh, Then sinh `data/processed/vnts/` (ảnh, nhãn, `data.yaml`, `annotations_{train,val,test}.json`, `manifest.json`) và `artifacts/reports/data/dataset_stats.json`; chạy lại cho cùng `data_hash` |
| FR-002 | Huấn luyện một thực nghiệm theo config `python -m ml.train --exp <ID>`, có chế độ `--smoke` | Must | Sau run có `run_meta.json` gồm config, seed, `data_hash`, phiên bản thư viện, phần cứng, thời lượng, metric validation tốt nhất; checkpoint tốt nhất được chép sang `artifacts/models/<ID>/` |
| FR-003 | Hàng đợi chạy tuần tự nhiều thực nghiệm, mỗi run một tiến trình, bỏ qua run đã `done` | Must | Chạy lại hàng đợi không huấn luyện lại run đã xong; `status.json` phản ánh đúng trạng thái từng run; một run lỗi không chặn run sau |
| FR-004 | Huấn luyện Faster R-CNN (torchvision) qua cùng giao diện `ml.train` | Must | `python -m ml.train --exp E08_frcnn_mnv3 --smoke` chạy thông và ghi `run_meta.json` cùng schema với họ Ultralytics (mã đã có, chưa có bằng chứng chạy) |
| FR-005 | Đánh giá thống nhất bằng pycocotools cho mọi họ kiến trúc trên `val` hoặc `test` (`python -m ml.evaluate`) | Must | Với mỗi model sinh `artifacts/reports/eval/<model_id>/metrics_<split>.json` gồm mAP@0.5, mAP@0.5:0.95, AP theo lớp, AP small/medium/large, ngưỡng vận hành; cùng một script, cùng annotation COCO cho mọi model; tập test chỉ được chạy ở bước đánh giá cuối, file ghi thời điểm chạy và không bị ghi đè nếu không có `--force` |
| FR-006 | Export và benchmark triển khai: PyTorch, ONNX (Must), OpenVINO (Should), TensorRT FP16 (Could) | Must | Bảng benchmark có p50, p95 độ trễ, FPS, kích thước file, mức giữ mAP so với bản PyTorch, kèm mô tả phần cứng và số lần lặp; định dạng không chạy được trên máy phải ghi rõ lý do |
| FR-007 | Sinh số liệu và hình cho dashboard và khóa luận vào `artifacts/reports/` | Must | `python -m ml.make_report --figures` sinh lại `summary.json`, bảng CSV, `registry.json` và hình PNG; mỗi file ghi nguồn và `data_hash`; không có con số gõ tay trong mã |
| FR-008 | Đăng ký và đánh giá **mô hình tham chiếu** công khai (Kaggle) | Could | Model xuất hiện với `source = external`, `comparable = false`, nhãn "tham chiếu", ghi nguồn + tác giả; số đo trên dữ liệu của dự án hiển thị kèm cảnh báo "không so sánh công bằng"; không tham gia chọn model khuyến nghị và không nằm trong bảng xếp hạng chính. Trạng thái: đã tích hợp `X01_ref_yolo11m_kaggle` `[ĐÃ XÁC MINH]`; license notebook `[CHƯA GIẢI QUYẾT]` |

### 5.2 Ứng dụng web (PM / NV)

| ID | Module | Mô tả | Ưu tiên | Tiêu chí nghiệm thu |
| --- | --- | --- | :---: | --- |
| FR-010 | MOD-01 | Đăng ký tài khoản bằng tên đăng nhập và mật khẩu | Must | Tên trùng (không phân biệt hoa thường) → 409 `USERNAME_TAKEN`; mật khẩu < 8 ký tự hoặc thiếu chữ / số → 422; thành công → 201 kèm token, vai trò mặc định `user` |
| FR-011 | MOD-01 | Đăng nhập, nhận JWT; xem hồ sơ của mình | Must | Sai thông tin → 401; đúng → token có hạn; `GET /auth/me` trả đúng người dùng |
| FR-012 | MOD-01 | Phân quyền 2 vai trò `admin`, `user` kiểm tra ở server | Must | Mọi endpoint quản trị trả 403 với `user`, 401 khi không có token (test theo ma trận ở [docs/14](14_security_privacy_and_responsible_ai.md)) |
| FR-013 | MOD-01 | Admin liệt kê người dùng, khoá/mở, đổi vai trò | Should | Người dùng bị khoá không đăng nhập được (403 `ACCOUNT_LOCKED`) và token cũ hết hiệu lực; admin không tự khoá hay tự hạ quyền (400 `CANNOT_MODIFY_SELF`) |
| FR-014 | MOD-01 | Ghi nhật ký thao tác nhạy cảm (đăng ký, đăng nhập, đổi quyền, đổi trạng thái model, xuất và xoá lịch sử, phản hồi) | Should | Mỗi thao tác tạo một dòng `audit_logs` có người thực hiện, hành động, đối tượng, thời điểm; không chứa mật khẩu hay token |
| FR-020 | MOD-02 | Liệt kê, tìm kiếm, lọc theo nhóm 52 lớp biển báo | Must | Trả đủ 52 mục; lọc `group=cam` trả 23 mục; tìm "P.130" trả đúng biển |
| FR-021 | MOD-02 | Trang chi tiết biển: mã, tên Việt/Anh, nhóm, mô tả, số mẫu trong dữ liệu | Must | Số mẫu khớp `dataset_stats.json` (giao diện ghép từ `GET /experiments/dataset`, GAP-03); `class_id` không tồn tại → 404 |
| FR-030 | MOD-03 | Tải ảnh, chọn model và ngưỡng, nhận kết quả phát hiện | Must | Given ảnh hợp lệ, When gửi `POST /detect`, Then trả JSON đúng schema, toạ độ nằm trong kích thước ảnh, mọi `score` ≥ ngưỡng đã chọn; bỏ trống ngưỡng thì dùng ngưỡng vận hành của model |
| FR-031 | MOD-03 | Hiển thị hộp, nhãn, độ tin cậy và liên kết sang chi tiết biển | Must | Hộp vẽ khớp toạ độ trả về (kiểm tra thủ công + E2E); bấm một phát hiện mở đúng trang MOD-02 |
| FR-032 | MOD-03 | Từ chối input không hợp lệ | Must | File > 10 MB → `FILE_TOO_LARGE`; sai loại → `UNSUPPORTED_MEDIA`; ảnh hỏng → `INVALID_IMAGE`; kích thước ngoài khoảng → `INVALID_IMAGE_SIZE`; ngưỡng ngoài khoảng → `INVALID_THRESHOLD`; `model_id` bị tắt → `MODEL_DISABLED` (mã hiện trả HTTP 400 cho các lỗi này, GAP-08); `model_id` lạ → 404; ảnh không có biển → 200 với danh sách rỗng và giao diện trạng thái "không phát hiện" |
| FR-033 | MOD-03 | Gắn cờ tin cậy cho từng biển và trạng thái duyệt cho lượt nhận diện | Should | Biển có `score` < `VNTSR_AUTO_ACCEPT_SCORE` (0,60 `[GIẢ ĐỊNH]`) có `trusted = false`; lượt có ít nhất một biển như vậy có `review_status = needs_review`, ngược lại `auto` |
| FR-034 | MOD-03, MOD-06 | Người dùng phản hồi đúng / sai cho từng biển | Should | `PATCH /history/{run_id}/items/{item_id}` lưu `correct` / `wrong` hoặc xoá phản hồi; khi mọi biển chưa tin cậy đã có phản hồi thì lượt chuyển `reviewed`; chỉ chủ sở hữu hoặc admin thao tác được |
| FR-040 | MOD-04 | So sánh 2–4 model trên cùng một ảnh | Must | Trả kết quả từng model kèm số phát hiện và thời gian, lưu thành các lượt chung `compare_group`; số model ngoài 2–4 hoặc trùng nhau → `INVALID_MODEL_COUNT`; một model lỗi không làm hỏng kết quả model khác (đạt: trả `errors[]`, GAP-01 đã đóng) |
| FR-050 | MOD-05 | Nhận diện thời gian thực từ webcam trình duyệt qua WebSocket `/realtime` | Should | Hộp vẽ đè lên luồng video; hiển thị FPS đo được; tắt webcam giải phóng thiết bị; khung hình không tạo bản ghi lịch sử; token sai bị từ chối |
| FR-051 | MOD-05 | Nhận diện tệp video ngắn | Should | Video ≤ 50 MB được xử lý theo bước khung hình cấu hình được; trả phát hiện theo khung; vượt giới hạn bị từ chối. **Chưa cài đặt** (GAP-02); cách làm `[CHƯA GIẢI QUYẾT]` |
| FR-060 | MOD-06 | Lưu lịch sử mỗi lượt nhận diện ảnh (model, phiên bản model, tham số, kết quả, thời gian) | Must | Sau FR-030 thành công có đúng 1 bản ghi lịch sử thuộc về người gọi; một lần so sánh N model tạo N bản ghi |
| FR-061 | MOD-06 | Xem, lọc, xoá lịch sử của mình; admin xem được tất cả | Must | User A không đọc/xoá được lịch sử của user B (mã hiện trả 403); lọc theo model, loại, trạng thái duyệt, lớp, khoảng ngày; phân trang ở server |
| FR-062 | MOD-06 | Thống kê: số lượt theo ngày, theo model, theo lớp biển, theo trạng thái duyệt | Should | Tổng trong biểu đồ bằng số bản ghi lịch sử trong phạm vi quyền và khoảng thời gian lọc |
| FR-063 | MOD-06 | Xuất lịch sử ra CSV | Could | File CSV UTF-8 có BOM, mỗi dòng một biển, đúng bộ lọc và phạm vi quyền của người gọi |
| FR-070 | MOD-07 | Bảng kết quả thực nghiệm đọc từ `artifacts/reports/summary.json` | Must | Giá trị hiển thị trùng từng chữ số với file JSON nguồn; chưa có file → API trả 404 `REPORT_NOT_READY` và giao diện hiển thị "chờ kết quả thực nghiệm", **không** hiển thị số giả; model `source = external` hiển thị tách riêng kèm cảnh báo |
| FR-071 | MOD-07 | Biểu đồ so sánh: mAP theo model, mAP so với độ trễ, AP theo lớp, AP theo kích thước | Should | Mỗi biểu đồ ghi nguồn file và `data_hash` |
| FR-080 | MOD-08 | Liệt kê registry model kèm metadata (kiến trúc, họ, định dạng, imgsz, nguồn thực nghiệm) | Must | Mỗi model trỏ được tới thực nghiệm sinh ra nó hoặc ghi rõ "tham chiếu bên ngoài" |
| FR-081 | MOD-08 | Admin bật/tắt model | Must | Model tắt không xuất hiện trong danh sách chọn của user và bị từ chối khi gọi suy luận |
| FR-082 | MOD-08 | Admin đặt model mặc định | Must | Luôn có đúng 1 model mặc định đang bật; không tắt được model mặc định (`CANNOT_DISABLE_DEFAULT`); không bỏ mặc định mà thiếu model thay thế (`DEFAULT_REQUIRED`); không đặt model đang tắt làm mặc định (`MODEL_DISABLED`) |
| FR-090 | Chung | Health check | Must | `GET /api/v1/health` trả trạng thái ứng dụng, phiên bản, số model sẵn sàng, model đang nạp; trạng thái DB và thiết bị suy luận **chưa có** (GAP-04) |

## 6. Yêu cầu phi chức năng

Mọi ngưỡng về hiệu năng mô hình là **mục tiêu** `[GIẢ ĐỊNH]`, sẽ được chốt lại sau khi có baseline E01. Cách đo chi tiết ở [docs/07](07_experiment_and_evaluation.md).

| ID | Loại | Yêu cầu và điều kiện đo | Ưu tiên | Nhãn |
| --- | --- | --- | :---: | --- |
| NFR-001 | Chất lượng mô hình | Model tốt nhất đạt mAP@0.5 ≥ 0,60 và mAP@0.5:0.95 ≥ 0,40 trên tập **test** (622 ảnh), đo bằng pycocotools | Should | `[GIẢ ĐỊNH]` mục tiêu, chưa có kết quả |
| NFR-002 | Độ trễ suy luận | Model mặc định: p95 ≤ 150 ms cho một lần `engine.predict` (tiền xử lý + suy luận + hậu xử lý), batch 1, trên RTX 3050 Laptop 4 GB, đo theo giao thức `ml.benchmark` (200 ảnh val, 10 lần khởi động) | Should | `[GIẢ ĐỊNH]` |
| NFR-003 | Thời gian thực | MOD-05 đạt ≥ 10 FPS hiển thị với model cỡ nano trên GPU mục tiêu | Should | `[GIẢ ĐỊNH]` |
| NFR-004 | Tài nguyên | Mọi run huấn luyện hoàn thành không lỗi hết bộ nhớ trên 4 GB VRAM; khi phục vụ, số model nạp đồng thời bị giới hạn bởi `VNTSR_MAX_LOADED_MODELS` (mã đặt mặc định 4 = số model tối đa của `/compare`, F-17; LRU có test `tests/unit/test_model_cache.py`) và không gây lỗi hết bộ nhớ khi so sánh 4 model | Must | `[GIẢ ĐỊNH]`; VRAM khi phục vụ chưa đo (GAP-07) |
| NFR-005 | Tái lập | Seed cố định 42; mọi tham số trong `ml/configs/*.yaml`; mỗi run ghi `run_meta.json`; `prepare_data` chạy lại cho cùng `data_hash` | Must | `[ĐÃ XÁC MINH]` cơ chế đã có trong code |
| NFR-006 | Trung thực số liệu | 100% số liệu ở MOD-07 và dự định đưa vào khóa luận truy vết được tới file trong `artifacts/reports/` và `run_meta.json` | Must | |
| NFR-007 | Bảo mật | Mật khẩu lưu dạng băm có salt; JWT có hạn, cấu hình được (đề xuất ≤ 60 phút khi không phải demo; mã đặt mặc định 720 phút); secrets chỉ qua biến môi trường, không dùng giá trị mặc định trong mã khi chạy ngoài máy cục bộ; không có secrets trong repo | Must | `[ĐỀ XUẤT]` thời hạn; GAP-05 |
| NFR-008 | Kiểm soát upload | Giới hạn kích thước và loại file kiểm tra ở server bằng nội dung thật (không tin phần mở rộng); tên file do server sinh | Must | |
| NFR-009 | Triển khai | Khởi động bằng một lệnh trên Windows 11; sẵn sàng phục vụ ≤ 60 giây; hoạt động không cần Internet khi demo | Must | `[GIẢ ĐỊNH]` ngưỡng 60 s |
| NFR-010 | Dự phòng | Khi không có GPU (`VNTSR_DEVICE=auto` hoặc `cpu`), suy luận ảnh vẫn chạy bằng CPU (bản PyTorch hoặc bản ONNX / OpenVINO) với cảnh báo về tốc độ | Should | |
| NFR-011 | Bảo trì | `pytest` qua 100%; độ phủ lõi (`vntsr/`, `backend/app/`) ≥ 70%; `ruff check` không lỗi | Should | `[GIẢ ĐỊNH]` ngưỡng 70% |
| NFR-012 | Giao diện | Tiếng Việt có dấu; đủ 4 trạng thái loading / empty / error / success ở mỗi màn hình; dùng được ở bề rộng ≥ 1024 px | Must | |
| NFR-013 | License và ghi công | Ứng dụng và README ghi nguồn VNTS (CC BY-SA 4.0), Ultralytics (AGPL-3.0), tác giả mô hình tham chiếu nếu có | Must | |
| NFR-014 | Logging | Log có mã yêu cầu, thời gian xử lý, model; không ghi mật khẩu, token, nội dung ảnh | Must | Đạt — BE-02 (log JSON có `request_id`, `ms`, `user_id`, `model_id`); `test_NFR014_logs_and_audit_hold_no_password_token_or_image` (QA-01) |
| NFR-015 | Ngân sách huấn luyện | Mỗi run ≤ khoảng 75 phút trên phần cứng mục tiêu | Should | `[GIẢ ĐỊNH]` theo PIPELINE_STATE, kiểm chứng bằng `duration_min`; E07 (20 epoch, khoảng 7 phút mỗi epoch theo chú thích config) nhiều khả năng vượt mức này |

## 7. Bảo mật, quyền riêng tư, phân quyền

Tóm tắt (chi tiết ở [docs/14](14_security_privacy_and_responsible_ai.md)): hai vai trò; kiểm tra quyền ở server; ảnh người dùng tải lên có thể chứa khuôn mặt và biển số nên chỉ lưu cục bộ, người dùng xoá được lịch sử của mình (FR-061).

## 8. Mở rộng và bảo trì

- Thêm kiến trúc mới = thêm một mục trong `ml/configs/experiments.yaml` (và một lớp engine nếu là họ mới), không sửa luồng huấn luyện.
- Thêm họ kiến trúc = thêm một lớp trong `vntsr/engines` tuân theo giao diện `Engine` và một nhánh trong `create_engine`; định dạng export của họ Ultralytics dùng chung `UltralyticsEngine`.
- Không đặt mục tiêu chịu tải nhiều người dùng đồng thời (demo một máy).

## 9. Ràng buộc pháp lý, license, đạo đức

| Thành phần | License | Hệ quả |
| --- | --- | --- |
| Dữ liệu VNTS | CC BY-SA 4.0 | Phải ghi công, nêu thay đổi, phần phái sinh phát hành cùng license ([R-23](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) |
| Ultralytics (YOLOv8, YOLO11, YOLO26, RT-DETR) | AGPL-3.0 hoặc Enterprise | Phù hợp mục đích học thuật; AGPL-3.0 bao trùm cả mô hình huấn luyện ra; thương mại hoá mà không mở mã cần Enterprise License ([R-12](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) |
| Mô hình tham chiếu Kaggle (X01) | Notebook chưa xác định; trọng số nền AGPL-3.0 | `[CHƯA GIẢI QUYẾT]` đã tích hợp để chạy cục bộ; phải xác minh license trước khi đưa file trọng số vào gói nộp |

Đạo đức: hệ thống không dùng cho quyết định an toàn giao thông; kết quả sai phải được nêu rõ là có thể xảy ra (xem [docs/14](14_security_privacy_and_responsible_ai.md)).

## 10. Bảng liên kết yêu cầu ↔ test

Mã test được đặt trước để step 07 truy vết. Cột vị trí ghi file **đã có** tại ảnh chụp 2026-12-06 khi biết, còn lại là `[ĐỀ XUẤT]`. Các test hiện có đặt tên theo mã quy tắc nghiệp vụ `BR-xxx`, chưa mang mã `TC-xxx`; việc gắn mã TC vào từng test và xác nhận độ phủ là việc của step 07.

| Yêu cầu | Test | Loại | Vị trí dự kiến |
| --- | --- | --- | --- |
| FR-001 | TC-001 kiểm tra đầu ra `prepare_data`; TC-002 không cảnh nào nằm ở hai tập | Data | `tests/data/` |
| FR-002, FR-004 | TC-003 smoke run từng họ kiến trúc | Model smoke | `tests/ml/` (đánh dấu `gpu`) |
| FR-003 | TC-004 hàng đợi bỏ qua run `done` | Unit | `tests/ml/` |
| FR-005 | TC-005 bộ đánh giá cho AP = 1 khi dự đoán trùng nhãn, AP = 0 khi rỗng | Unit | `tests/ml/` |
| FR-006 | TC-006 đầu ra ONNX khớp PyTorch trong sai số cho phép | Integration | `tests/ml/` |
| FR-007 | TC-007 báo cáo sinh lại cho cùng nội dung; schema hợp lệ | Unit | `tests/ml/` |
| FR-008 | TC-008 mô hình tham chiếu mang `source = external`, `comparable = false`, có nguồn + tác giả, không được chọn làm model khuyến nghị | API + Unit | `tests/api/`, `tests/unit/` |
| FR-010 – FR-014 | TC-010 … TC-013 đăng ký, đăng nhập, ma trận 401/403; TC-014 thao tác nhạy cảm tạo dòng audit | API | `tests/api/test_auth_rbac.py` (có; TC-014 chưa có) |
| FR-020, FR-021 | TC-020, TC-021 danh mục 52 lớp | API + Unit | `tests/api/` (vị trí cần rà ở step 07) |
| FR-030 – FR-034 | TC-030 … TC-032 nhận diện ảnh và input lỗi; TC-033 cờ tin cậy và trạng thái duyệt; TC-034 phản hồi đúng / sai | API + Integration | `tests/api/test_detection.py` (có) |
| FR-040 | TC-040 so sánh, cô lập lỗi từng model | API | `tests/api/test_detection.py` (phần số model và nhóm so sánh đã có; cô lập lỗi chưa có) |
| FR-050, FR-051 | TC-050 WebSocket khung hình; TC-051 video | API + thủ công | `tests/api/test_detection.py` (TC-050 có; TC-051 chưa có) |
| FR-060 – FR-063 | TC-060 … TC-062 lịch sử, cô lập dữ liệu, thống kê; TC-063 xuất CSV đúng phạm vi quyền | API | `tests/api/test_history_stats_models.py` (có; độ phủ từng TC cần rà ở step 07) |
| FR-070, FR-071 | TC-070 số hiển thị trùng file nguồn; TC-071 trạng thái chưa có số liệu | API | `tests/api/test_experiments.py` |
| FR-080 – FR-082 | TC-080 … TC-082 registry, bật/tắt, mặc định | API | `tests/api/test_history_stats_models.py` (có) |
| FR-090 | TC-090 health | API | `tests/api/` (vị trí cần rà ở step 07) |
| NFR-001 – NFR-004 | TC-100 … TC-103 đối chiếu số đo với ngưỡng | Model regression / Performance | báo cáo đánh giá |
| NFR-005 | TC-104 `prepare_data` chạy lại cho cùng `data_hash`; `run_meta.json` đủ trường | Data + Unit | `tests/data/`, `tests/ml/` |
| NFR-006 | TC-105 mỗi số ở MOD-07 và mỗi bảng, hình có file nguồn và `data_hash` | Rà soát + API | `tests/api/test_experiments.py`, danh sách kiểm tra M7 |
| NFR-007, NFR-008 | TC-110, TC-111 bảo mật và upload | Security | `tests/api/` |
| NFR-009 | TC-106 khởi động một lệnh, health sẵn sàng trong 60 giây, chạy khi ngắt mạng | Thủ công có ghi thời gian | danh sách kiểm tra M7 |
| NFR-010 | TC-107 đặt thiết bị CPU, nhận diện ảnh vẫn trả kết quả | Integration | `tests/api/test_detection.py` hoặc test nhãn `slow` |
| NFR-011 | TC-108 `pytest` qua, báo cáo độ phủ, `ruff check` sạch | Tự động | lệnh kiểm tra cục bộ |
| NFR-012 | TC-109 danh sách kiểm tra 4 trạng thái cho từng màn hình | Thủ công | danh sách kiểm tra M7 |
| NFR-013 | TC-112 trang giới thiệu và README có ghi công, license | Rà soát | danh sách kiểm tra M8 |
| NFR-014 | TC-113 log có `request_id`, không chứa mật khẩu hay token | Integration | `tests/api/` |
| NFR-015 | TC-114 `duration_min` của từng run so với ngân sách | Rà soát | `run_meta.json` |

## 11. Câu hỏi mở (đã dùng mặc định, không chặn tiến độ)

1. Hạn nộp và lịch bảo vệ khóa luận? — Mặc định: lập lộ trình theo công sức, không theo ngày `[CHƯA GIẢI QUYẾT]`.
2. Có được đưa mô hình tham chiếu Kaggle vào sản phẩm không? — Hiện trạng: X01 **đã** được tích hợp và đang là model duy nhất trong registry; license của notebook chưa xác minh. Mặc định: giữ để chạy cục bộ, hiển thị tách riêng kèm cảnh báo, không đưa file trọng số vào gói nộp cho tới khi rõ license `[CHƯA GIẢI QUYẾT]`.
3. Có cần người dùng tự đăng ký hay chỉ admin tạo tài khoản? — Mặc định: cho tự đăng ký (FR-010) vì là demo `[GIẢ ĐỊNH]`.
4. Ngưỡng NFR-001 có cần theo yêu cầu của giảng viên hướng dẫn? — Mặc định: giữ mục tiêu hiện tại, chốt lại sau E01 `[GIẢ ĐỊNH]`.
5. Thời hạn token 720 phút, tài khoản `demo` có mật khẩu mẫu, và ngưỡng tin cậy 0,60 trong mã có được chấp nhận cho bản demo không? — Mặc định: chấp nhận cho demo cục bộ, đổi khi chạy trên mạng dùng chung `[GIẢ ĐỊNH]`.
6. Nhận diện tệp video (FR-051) có cần không, và làm ở server hay ở trình duyệt? — Mặc định: giữ mức Should, quyết định ở step 06 `[CHƯA GIẢI QUYẾT]`.
7. Giới hạn trang khóa luận 60 hay 60–70 trang (hai văn bản trong `docs/BM Khóa luận tốt nghiệp/` khác nhau)? — Mặc định: theo biểu mẫu mới, 60 trang ± 10% `[CHƯA GIẢI QUYẾT]`.

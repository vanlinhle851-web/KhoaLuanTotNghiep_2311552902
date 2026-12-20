# GLOSSARY — Thuật ngữ nghiệp vụ ↔ tên trong code · VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 · Nguồn sự thật `[ĐÃ XÁC MINH]`: đọc trực tiếp `backend/app/`, `vntsr/`, `ml/`, `tests/`, `docs/api/openapi.json`.
> Quy tắc: **một khái niệm — một tên**. Tên ở cột "Tên trong code" là tên dùng trong class, bảng, cột, API. Cột "Không dùng" liệt kê tên dễ gây nhầm.

## 1. Miền nhận diện (MOD-03, 04, 05, 06)

| Thuật ngữ nghiệp vụ | Tên trong code | Bảng / cột / file | API | Định nghĩa | Ví dụ | Không dùng |
| --- | --- | --- | --- | --- | --- | --- |
| Lượt nhận diện | `DetectionRun` | `detection_runs` | `POST /detect`, `GET /history/{run_id}` | Một lần chạy **một model** trên **một ảnh** của một người dùng, đã lưu vào CSDL | Lượt #128, model `E05_yolo11s`, 2 biển | "phiên", "request", "run" đứng một mình (trùng với run huấn luyện) |
| Loại lượt | `kind` | `detection_runs.kind` (CHECK `image` / `compare` / `snapshot`) | form `kind`, bộ lọc `kind` | Nguồn gốc lượt: ảnh tải lên, một nhánh của lần so sánh, khung hình chủ động lưu | `snapshot` | "type" |
| Biển đã phát hiện | `DetectionItem` (bản ghi) · `Detection` (value object từ engine) | `detection_items` | `items[]`, `detections[]` (WebSocket) | Một hộp bao + lớp + điểm tin cậy do model trả về | P.130, 0,45, `[300, 200, 340, 240]` | "object", "box" (chỉ là toạ độ), "kết quả" |
| Điểm tin cậy | `score` | `detection_items.score` (làm tròn 4 chữ số) | `score` | Xác suất model gán cho một phát hiện, 0–1 | 0,91 | "confidence" (docs/01 mục 2 dùng ở ví dụ — lệch tên), "độ chính xác" |
| Ngưỡng tin cậy | `conf` | `detection_runs.conf` | form `conf`, query `conf` | Ngưỡng lọc phát hiện khi suy luận, trong [0,05; 0,95] (BR-DET-02) | 0,30 | "score threshold", "confidence" |
| Ngưỡng IoU | `iou` | `detection_runs.iou` | form `iou` | Ngưỡng NMS, trong [0,1; 0,9], mặc định 0,7 (BR-DET-02) | 0,7 | — |
| Ngưỡng vận hành | `operating_conf` | `registry.json` → `models[].operating_conf` | trường của `GET /models` | Ngưỡng `conf` mặc định của từng model = ngưỡng F1 tốt nhất trên validation (BR-ML-03) | 0,2 | "ngưỡng mặc định" (dễ nhầm với 0,25) |
| Ngưỡng tự chấp nhận | `auto_accept_score` | `config.py`, biến `VNTSR_AUTO_ACCEPT_SCORE` (mặc định 0,60) | — | Ngưỡng nghiệp vụ tách "tin cậy" và "cần kiểm tra" (BR-DET-05). **Khác** ngưỡng tin cậy `conf` | 0,60 | "threshold" không kèm ngữ cảnh |
| Tin cậy / cần kiểm tra | `trusted` | `detection_items.trusted` | `trusted` | `true` khi `score ≥ auto_accept_score` tại thời điểm nhận diện (giá trị được chốt khi lưu) | `false` với 0,45 | "verified" |
| Trạng thái duyệt | `review_status` | `detection_runs.review_status` (CHECK `auto` / `needs_review` / `reviewed`) | `review_status`, bộ lọc | Vòng đời duyệt của lượt nhận diện — SM-001 | `needs_review` | "status" |
| Phản hồi | `feedback` | `detection_items.feedback` (CHECK null / `correct` / `wrong`) | `PATCH /history/{run_id}/items/{item_id}` | Xác nhận đúng / sai của con người cho một biển (human-in-the-loop, BR-DET-06) | `wrong` | "review", "label" |
| Nhóm so sánh | `compare_group` | `detection_runs.compare_group` (uuid hex 32 ký tự) | `compare_group` | Mã gom các lượt cùng một lần so sánh, dùng chung một file ảnh | `5f0c…` | "batch" |
| Khung hình thời gian thực | (không có thực thể — không lưu) | — | `WS /realtime` (binary JPEG) | Một ảnh gửi qua WebSocket, chỉ trả kết quả, không ghi lịch sử (BR-RT-01) | — | "frame đã lưu" |
| Khung hình đã lưu | `DetectionRun` có `kind = snapshot` | `detection_runs` | `POST /detect` với `kind=snapshot` | Khung người dùng chủ động giữ lại từ màn hình thời gian thực | — | "ảnh chụp" |
| Lịch sử | danh sách `DetectionRun` | `detection_runs` | `GET /history` | Các lượt nhận diện trong phạm vi quyền của người gọi (BR-HIS-01) | — | "log" (dành cho nhật ký thao tác) |
| Phạm vi dữ liệu | hàm `scoped()`, trường `scope` | — | query `mine`, trường `scope` = `mine` / `all` | Tập dòng một người được thấy: của mình hoặc toàn hệ thống | `mine` | — |
| Độ trễ suy luận | `latency_ms` | `detection_runs.latency_ms` | `latency_ms` | Thời gian `engine.predict` (tiền xử lý + mạng + hậu xử lý), **không** gồm chờ khoá và nạp model | 22,7 | "thời gian phản hồi" |

## 2. Miền model và danh mục (MOD-02, MOD-08)

| Thuật ngữ nghiệp vụ | Tên trong code | Bảng / cột / file | API | Định nghĩa | Ví dụ | Không dùng |
| --- | --- | --- | --- | --- | --- | --- |
| Biển báo (lớp biển) | phần tử của `load_catalog()`; `class_id`, `class_code` | `vntsr/data/signs.json`; `detection_items.class_id`, `class_code` | `GET /signs`, `GET /signs/{class_id}` | Một trong 52 lớp cố định; `id` 0–51 trùng chỉ số lớp trong nhãn dữ liệu | id 2 = `P.102` "Cấm đi ngược chiều" | "nhãn", "loại biển" |
| Nhóm biển | `group`, `group_name`, `GROUP_COLORS` | `signs.json` | `GET /signs?group=` | `cam` 23 · `nguy_hiem` 18 · `hieu_lenh` 4 · `chi_dan` 3 · `phu` 3 · `khac` 1 | `cam` | "category" (COCO dùng cho lớp) |
| Model | spec (dict trong registry), `model_id` | `artifacts/models/registry.json`; `detection_runs.model_id` | `GET /models` | Một bộ trọng số suy luận được (đã huấn luyện hoặc export) | `E05_yolo11s`, `X01_ref_yolo11m_kaggle`, `E05_yolo11s@onnx` | "weights", "mô hình AI" chung chung |
| Registry model | `ModelService.registry()` | `registry.json` (do `ml.make_report` sinh) | — | Danh sách model phục vụ; chỉ giữ mục có file trọng số tồn tại | — | "danh sách model" khi nói về bảng `model_settings` |
| Cấu hình vận hành model | `ModelSetting` | `model_settings(model_id, enabled, is_default, updated_at, updated_by)` | `PATCH /admin/models/{model_id}` | Trạng thái bật/tắt và mặc định do admin quản lý — SM-002 | `enabled=true, is_default=false` | — |
| Model mặc định | `is_default`, `default_id()` | `model_settings.is_default` | `is_default` | Model dùng khi người gọi không chỉ định `model_id`; luôn đúng một (BR-MDL-01) | — | "model chính" |
| Model khuyến nghị | `recommended` | `registry.json`, `summary.json.recommended` | `recommended` | Model pipeline chọn theo `selection_rule` trên validation (BR-ML-06); **không** đồng nghĩa mặc định | — | "model tốt nhất" |
| Model tham chiếu | `source = "external"`, `comparable = false` | `ml/configs/external_models.yaml` | `source`, `comparable`, `provenance` | Model bên thứ ba, không dùng để so sánh công bằng | `X01_ref_yolo11m_kaggle` | "baseline" (baseline là E01) |
| Phiên bản model | `model_version` | `detection_runs.model_version` | `model_version`, `version` | `<model_id>-<8 ký tự đầu data_hash>` (BR-ML-07) | `E05_yolo11s-83fba409` | — |
| Engine | `Engine`, `UltralyticsEngine`, `FasterRCNNEngine` | `vntsr/engines/` | — | Model đã nạp, giao diện `predict` thống nhất cho mọi họ kiến trúc | — | "predictor" |

## 3. Miền tài khoản (MOD-01)

| Thuật ngữ nghiệp vụ | Tên trong code | Bảng / cột | API | Định nghĩa | Ví dụ | Không dùng |
| --- | --- | --- | --- | --- | --- | --- |
| Tài khoản (người dùng) | `User` | `users` | `/auth/*`, `/admin/users` | Danh tính đăng nhập bằng `username` + mật khẩu | `demo` | "member", "account" |
| Vai trò | `role` | `users.role` (CHECK `admin` / `user`) | `role` | Nhóm quyền; kiểm ở server bằng `current_user` / `require_admin` | `admin` | "quyền" (quyền là action) |
| Khoá tài khoản | `is_active = false` | `users.is_active` | `PATCH /admin/users/{user_id}` | Tài khoản không đăng nhập được, token cũ bị từ chối — SM-003 | — | "xoá tài khoản" (không có chức năng xoá) |
| Token | JWT HS256 (`create_token`, `decode_token`) | — | `access_token`, header `Authorization: Bearer` | Phiên đăng nhập, hạn `VNTSR_TOKEN_MINUTES` (720 phút) | — | "session" |
| Nhật ký thao tác | `AuditLog`, hàm `audit()` | `audit_logs(user_id, action, target, detail, created_at)` | (chưa có endpoint đọc) | Dấu vết thao tác nhạy cảm | `admin.model.update` | "history", "log" |
| Envelope lỗi | `AppError` | — | `{"error": {"code", "message", "details"}}` | Định dạng lỗi thống nhất; `code` là thứ frontend và test dựa vào | `MODEL_DISABLED` | — |

## 4. Miền nghiên cứu (pipeline `ml/`, MOD-07)

| Thuật ngữ nghiệp vụ | Tên trong code | File | Định nghĩa | Ví dụ | Không dùng |
| --- | --- | --- | --- | --- | --- |
| Thực nghiệm | mục trong `experiments` | `ml/configs/experiments.yaml` | Một cấu hình huấn luyện đổi đúng một yếu tố so với `parent` | `E02_yolov8n_noflip` | — |
| Run huấn luyện | `run_meta.json` (`status` = `running` / `done` / `failed`) | `artifacts/experiments/<exp>/` | Một lần chạy `ml.train` của một thực nghiệm | — | "lượt" (dành cho lượt nhận diện) |
| Cảnh | `scene` | `data/processed/vnts/manifest.json` | Nhóm khung hình liên tiếp gần giống nhau; đơn vị chia tập (BR-ML-01) | 237 cảnh | "video", "clip" |
| Phiên bản dữ liệu | `data_hash` | `manifest.json`, `dataset_stats.json`, `run_meta.json` | SHA-1 của (tên, tập, sha1 ảnh, sha1 nhãn) mọi file | `83fba409…` | — |
| Bảng tổng hợp | `summary.json` | `artifacts/reports/` | Toàn bộ số liệu thực nghiệm cho dashboard và khóa luận | — | "báo cáo" chung chung |
| Thống kê dữ liệu | `dataset_stats.json` | `artifacts/reports/data/` | Số liệu kiểm kê và chia tập | — | — |
| Điểm vận hành | `operating_point` | `metrics_<split>.json` | P / R / F1 tại ngưỡng vận hành | conf 0,2 | — |
| Model so sánh công bằng | `comparable = true` | `summary.json`, `registry.json` | Model `fine-tuned` trên cách chia theo cảnh của dự án | E01…E10 | — |

## 5. Tên lệch đã phát hiện

| # | Khái niệm | Lệch | Tên chuẩn chọn |
| --- | --- | --- | --- |
| G-1 | Điểm tin cậy | docs/01 (bảng Input / Output) ví dụ dùng `confidence` và `box` dạng object; code và docs/13 dùng `score` và `box` dạng mảng | `score`, `box: [x1, y1, x2, y2]` (theo code) |
| G-2 | "run" | Vừa là lượt nhận diện (`DetectionRun`) vừa là run huấn luyện (`run_meta.json`) | "Lượt nhận diện" và "run huấn luyện" — luôn viết đủ |
| G-3 | Endpoint phản hồi | Nằm dưới `/history/...` nhưng quy tắc mang tiền tố `BR-DET` | Giữ đường dẫn; nghiệp vụ thuộc MOD-03 (xem MODULE_PLAN) |
| G-4 | `MODEL_DISABLED` | Một mã lỗi cho hai quy tắc (BR-DET-03 khi suy luận, BR-MDL-03 khi đặt mặc định) | Giữ, phân biệt bằng endpoint |

# 11 · Chiến lược kiểm thử

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/01](01_requirements.md#10-bảng-liên-kết-yêu-cầu--test), [docs/07](07_experiment_and_evaluation.md), [docs/10](10_implementation_roadmap.md)
>
> **Hiện trạng** (ảnh chụp 2026-12-06): `pytest --collect-only` thu thập được **78 test** `[ĐÃ XÁC MINH]`: `tests/api/test_auth_rbac.py` (28), `tests/api/test_detection.py` (23), `tests/api/test_history_stats_models.py` (13), `tests/data/test_dataset.py` (5), `tests/unit/test_ml_core.py` (9). Người điều phối báo 78 test đều qua; step 01 **không tự chạy** bộ test nên kết quả qua / trượt chưa được kiểm chứng độc lập ở đây. Tên test hiện gắn mã quy tắc nghiệp vụ `BR-xxx` (chưa có tài liệu định nghĩa), **chưa** gắn mã `TC-xxx` của bảng truy vết ở docs/01; việc nối hai hệ mã là việc của step 07. Phần còn lại của tài liệu là kế hoạch.

## 1. Nguyên tắc

- Test chạy được **không cần GPU và không cần bộ dữ liệu đầy đủ** phải là mặc định, để chạy nhanh và không tranh GPU với hàng đợi huấn luyện. Test cần GPU hoặc dữ liệu thật được đánh dấu riêng.
- Test API chạy trên ứng dụng thật với SQLite tạm, **không mock** tầng nghiệp vụ; engine dùng một engine giả có kết quả xác định cho test nhanh, và một nhóm test tích hợp dùng model thật.
- Một test thất bại phải chỉ ra được yêu cầu bị vi phạm (tên test chứa mã TC).

## 2. Phân loại và đánh dấu `[ĐỀ XUẤT]`

Marker **đã khai báo** trong `pyproject.toml`: `e2e` (giao diện bằng Playwright, cần server đang chạy) và `slow` (cần trọng số hoặc dữ liệu thật); mặc định `pytest` chạy với `-m 'not e2e and not slow'`. Bảng dưới là phân loại đề xuất, cần đối chiếu lại với hai marker này.

| Marker pytest | Ý nghĩa | Khi chạy |
| --- | --- | --- |
| (không marker) | Nhanh, không GPU, không dữ liệu lớn | Mỗi lần sửa mã |
| `data` | Cần `data/processed/vnts/` | Sau khi chạy `prepare_data` |
| `gpu` | Cần GPU rảnh | Khi hàng đợi không chạy |
| `model` | Cần checkpoint trong `artifacts/models/` | Sau M4 |
| `slow` | Trên 30 giây | Trước khi chốt milestone |

## 3. Unit test

| Đối tượng | Nội dung kiểm tra | TC |
| --- | --- | --- |
| `vntsr.catalog` | Đủ 52 lớp; `id` liên tục 0–51; mã không trùng; mọi nhóm thuộc 6 nhóm hợp lệ; `get_sign` ngoài phạm vi báo lỗi | TC-020 |
| `ml.prepare_data` (hàm thuần) | `read_labels` bắt đủ 4 loại lỗi; `build_scenes` cắt đúng theo ngưỡng, đổi kích thước, độ dài tối đa; `stratified_group_split` không tách một cảnh ra hai tập và tái lập theo seed | TC-001, TC-002 |
| `ml.common` | `load_experiment` gộp đúng `defaults` và `train_args`; mã không tồn tại báo lỗi | TC-004 |
| `ml.run_queue` | Bỏ qua run có `status: done` (dùng thư mục tạm, thay lệnh huấn luyện bằng lệnh giả) | TC-004 |
| `ml.evaluate` | Dự đoán trùng nhãn cho AP = 1; dự đoán rỗng cho AP = 0; quy đổi toạ độ đúng cho ảnh 960×540 và 540×960 | TC-005 |
| `vntsr.engines` | Quy đổi hộp letterbox về ảnh gốc; cắt hộp trong biên ảnh; lọc theo `conf` | TC-030 |
| Backend | Băm và kiểm tra mật khẩu; tạo và giải mã token; kiểm tra loại file bằng nội dung | TC-110, TC-111 |

## 4. Data validation test (marker `data`)

- Tổng số ảnh trong ba tập = 3.216; train 2.016, val 578, test 622 (khớp `manifest.json`).
- Không `scene` nào xuất hiện ở hai tập (TC-002).
- Train có đủ 52 lớp; mọi `category_id` trong 0–51; mọi hộp nằm trong kích thước ảnh.
- `data_hash` trong `manifest.json` bằng giá trị trong `dataset_stats.json`.
- Số ảnh trong `annotations_{split}.json` bằng số ảnh trong thư mục tương ứng.

## 5. Model smoke test (marker `gpu`)

- `python -m ml.train --exp <ID> --smoke` cho một đại diện mỗi họ: E01 (YOLO), E07 (RT-DETR), E08 (Faster R-CNN) → kết thúc `status: done`, có `run_meta.json` đúng schema (TC-003).
- Engine nạp checkpoint và suy luận một ảnh mẫu, trả danh sách đúng schema.

## 6. Model regression test (marker `model`)

Mục đích: phát hiện việc sửa mã engine hoặc tiền xử lý làm thay đổi kết quả.

- **Golden set**: 20 ảnh cố định từ val kèm kết quả tham chiếu của model mặc định, lưu sau khi chốt model `[ĐỀ XUẤT]`.
- Điều kiện qua: số phát hiện và lớp trùng tham chiếu; toạ độ lệch không quá 2 px; mAP@0.5:0.95 trên val không giảm quá 0,005 so với giá trị đã ghi trong `artifacts/reports/` `[GIẢ ĐỊNH]` cho ngưỡng.
- Bản export (ONNX) so với PyTorch trên golden set: cùng số phát hiện ở ngưỡng vận hành, lệch toạ độ không quá 2 px (TC-006).

## 7. API test

Dùng `TestClient` của FastAPI với cơ sở dữ liệu SQLite tạm cho mỗi phiên test (đã cài ở `tests/conftest.py`: thư mục tạm, registry giả 5 model, engine giả trả kết quả cố định, `VNTSR_DEVICE=cpu`, không cần GPU). Mã lỗi và đường dẫn trong bảng dưới theo [docs/13](13_api_and_interface_contracts.md).

| Nhóm | Nội dung chính | TC |
| --- | --- | --- |
| Xác thực | Đăng ký trùng tên → 409 `USERNAME_TAKEN`; mật khẩu ngắn hoặc thiếu chữ / số → 422; đăng nhập sai → 401; token hết hạn → 401; tài khoản bị khoá → 403 `ACCOUNT_LOCKED` | TC-010, TC-011 |
| Phân quyền | Chạy **toàn bộ ma trận quyền** ở [docs/14](14_security_privacy_and_responsible_ai.md#3-quyền-truy-cập): mỗi endpoint × (không token, user, admin) | TC-012, TC-013 |
| Danh mục | 52 mục; lọc nhóm `cam` trả 23; 404 cho id sai | TC-020, TC-021 |
| Nhận diện | Ảnh hợp lệ → schema đúng; file lớn → 400 `FILE_TOO_LARGE`; sai loại → 400 `UNSUPPORTED_MEDIA`; ảnh hỏng → 400 `INVALID_IMAGE`; model tắt → 400 `MODEL_DISABLED`; model lạ → 404; ảnh không biển → danh sách rỗng; cờ `trusted` và `review_status`; phản hồi đúng / sai | TC-030 … TC-034 |
| So sánh | 2–4 model khác nhau, chung `compare_group` và chung ảnh; 1, 5 model hoặc trùng mã → 400 `INVALID_MODEL_COUNT`; một model lỗi không làm hỏng model khác (chưa đạt, GAP-01) | TC-040 |
| Thời gian thực | WebSocket `/realtime`: khung hình hợp lệ trả `result` và **không** tạo bản ghi lịch sử; token sai bị đóng với mã 4401; tệp video (chưa có, GAP-02) | TC-050, TC-051 |
| Lịch sử | Tạo đúng 1 bản ghi sau nhận diện; user A không thấy dữ liệu user B (403); xoá; phân trang; xuất CSV theo đúng phạm vi quyền | TC-060, TC-061, TC-063 |
| Thống kê | Tổng khớp số bản ghi | TC-062 |
| Thực nghiệm | Số trả về trùng file nguồn; thiếu file → 404 `REPORT_NOT_READY`, không có số giả | TC-070, TC-071 |
| Model | Liệt kê; bật/tắt; đúng một model mặc định; không tắt được model mặc định | TC-080 … TC-082 |
| Health | 200 và đủ trường | TC-090 |

## 8. UI test

- Bắt buộc: kiểm thử thủ công theo kịch bản UC-01 … UC-08 trên máy demo, có danh sách kiểm tra và ảnh chụp màn hình (cũng là hình F8 của khóa luận).
- Tuỳ chọn (Could): test thành phần bằng công cụ test của hệ sinh thái Vite và một kịch bản đầu-cuối tự động; công cụ và phiên bản chốt ở step 03 `[CHƯA GIẢI QUYẾT]`.

## 9. Performance test

- Benchmark mô hình theo giao thức ở [docs/07](07_experiment_and_evaluation.md#12-đo-độ-trễ-thông-lượng-bộ-nhớ) → đối chiếu NFR-002, NFR-004 (TC-101, TC-103).
- Độ trễ đầu-cuối của `POST /api/v1/detect` trên máy demo: 50 yêu cầu tuần tự sau khởi động, báo cáo p50, p95.
- FPS của MOD-05 đo trong trình duyệt trong 60 giây (TC-102).
- Không test tải nhiều người dùng (ngoài phạm vi).

## 10. Security test

- Ma trận 401 / 403 (mục 7).
- Upload: file thực thi đổi đuôi thành `.jpg` bị từ chối; tên file có ký tự đường dẫn không ảnh hưởng nơi lưu; ảnh kích thước cực lớn bị từ chối trước khi giải mã toàn bộ (TC-111).
- Không lộ `password_hash` trong bất kỳ phản hồi nào; thông báo đăng nhập sai không tiết lộ tài khoản có tồn tại hay không.
- Rà secrets trong repo trước mỗi lần commit (tìm chuỗi khoá, file `.env`).

## 11. Dữ liệu biên và khả năng phục hồi

| Tình huống | Kỳ vọng |
| --- | --- |
| Ảnh 1×1, ảnh rất dọc, ảnh xám, PNG có kênh alpha, JPEG có hướng EXIF | Xử lý được hoặc trả lỗi 4xx rõ ràng, không lỗi 500 (ảnh có cạnh dưới 32 px → 400 `INVALID_IMAGE_SIZE`) |
| `conf` = 0,05 và 0,95; `conf` ngoài khoảng | Hợp lệ ở biên; ngoài khoảng → 400 `INVALID_THRESHOLD` |
| Thiếu file model của một mục trong registry | Model đó bị loại khỏi danh sách; hệ thống vẫn khởi động |
| Không có GPU | Chuyển sang CPU; health báo đúng thiết bị (chưa có, GAP-04) |
| Thiếu `summary.json` | API trả 404 `REPORT_NOT_READY`; MOD-07 hiển thị "chờ kết quả thực nghiệm" |
| Hàng đợi huấn luyện bị ngắt giữa chừng | Chạy lại bỏ qua run đã xong; run dở được chạy lại từ đầu và ghi đè metadata |

## 12. CI

Không dùng CI trên dịch vụ ngoài (chưa được cấp quyền dùng GitHub). Thay thế `[ĐỀ XUẤT]`: một lệnh kiểm tra cục bộ chạy `ruff check`, `pytest` (không marker) và `npm run build`; chạy trước mỗi commit. Khi được phép dùng GitHub có thể chuyển nguyên lệnh này thành workflow (step 08).

## 13. Lệnh test (PowerShell, thư mục gốc dự án)

```powershell
pytest                             # mặc định: bỏ qua nhãn e2e và slow (cấu hình trong pyproject.toml)
pytest -m slow                     # cần trọng số hoặc dữ liệu thật
pytest -m e2e                      # giao diện, cần server đang chạy (chưa có test)
ruff check .
```

Cấu hình pytest và ruff đã có trong `pyproject.toml`. `tests/data/test_dataset.py` cần `data/processed/vnts/`; cách các test này xử lý khi thiếu dữ liệu chưa được rà trong step 01.

## 14. Test theo giai đoạn và quy tắc nghiệm thu

| Milestone | Test phải qua |
| --- | --- |
| M1 | Unit catalog, TC-090, `ruff check`, `npm run build` |
| M2 | Data validation (mục 4) |
| M3 | Smoke E01, TC-005 |
| M4 | Smoke từng họ, TC-004, TC-005 |
| M5 | Unit engine, TC-006, TC-007 |
| M6 | API test của module vừa làm + toàn bộ test nhanh |
| M7 | Toàn bộ, gồm regression, performance, security |

Kiểm chứng các yêu cầu phi chức năng không thuộc nhóm hiệu năng và bảo mật (TC-104 … TC-109, TC-112 … TC-114) dùng kết hợp test tự động và danh sách kiểm tra thủ công ở M7, M8; chi tiết từng mã ở [docs/01](01_requirements.md#10-bảng-liên-kết-yêu-cầu--test). Mô hình tham chiếu (FR-008) có TC-008.

**Qua / không qua:** một milestone chỉ được coi là xong khi các test bắt buộc của nó qua và output lệnh được lưu làm bằng chứng. Test bị bỏ qua (`skip`) vì thiếu GPU hoặc dữ liệu phải được chạy bù trước M7. Không sửa test để "cho qua"; nếu yêu cầu thay đổi thì cập nhật docs/01 trước.

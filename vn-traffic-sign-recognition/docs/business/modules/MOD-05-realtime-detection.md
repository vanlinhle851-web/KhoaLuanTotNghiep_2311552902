# MOD-05 · realtime-detection — Nhận diện thời gian thực

> Trạng thái: IN PROGRESS (backend đã có và còn phát hiện F-02, F-07; frontend đang triển khai) · Epic: — · Mốc: M6 · Phụ thuộc: MOD-01, MOD-03, MOD-08 · Cập nhật 2026-12-06 (code lúc 01:23)

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](../BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Trách nhiệm

Chịu trách nhiệm: phiên WebSocket nhận khung hình JPEG từ webcam, trả kết quả nhận diện từng khung, cho đổi model / ngưỡng giữa phiên, **không** ghi khung hình vào lịch sử.
Không thuộc trách nhiệm: lưu một khung hình (client gọi `POST /detect` với `kind = snapshot` của MOD-03); nhận diện tệp video (FR-051, chưa cài đặt — Q-13).
Actor: Người dùng, Quản trị viên, Engine suy luận.

## 2. Nghiệp vụ chủ quản

| Loại | Mã | Tên | Nguồn |
| --- | --- | --- | --- |
| BP | BP-005 | Nhận diện thời gian thực và lưu khung hình | [BUSINESS_PROCESSES](../BUSINESS_PROCESSES.md) |
| BR | BR-RT-01 | Khung hình thời gian thực không ghi lịch sử | [BUSINESS_RULES](../BUSINESS_RULES.md) |
| SM | — | | |
| RM | — | | |

Áp dụng lại: BR-DET-01 (ảnh), BR-DET-02 (ngưỡng), BR-DET-03 (model), BR-IAM-03 (tài khoản khoá — chỉ lúc bắt tay).

## 3. Dữ liệu

Không ghi CSDL, không ghi file. Đọc `users` (xác thực), `model_settings` + registry (phân giải model).

## 4. API

| Giao thức | Path | Action quyền | BR | Trong docs/13 |
| --- | --- | --- | --- | --- |
| WebSocket | `/api/v1/realtime?token=<JWT>&model_id=<id>&conf=<số>` | `detection:realtime` | BR-RT-01 | Có (ngoài OpenAPI) |

| Chiều | Thông điệp | Ý nghĩa |
| --- | --- | --- |
| Server → client | `{"type": "ready", "model_id", "conf", "user"}` | Sau bắt tay và sau mỗi lần đổi cấu hình thành công |
| Client → server | Khung nhị phân (JPEG) | Một khung hình; khung rỗng bị bỏ qua |
| Client → server | Văn bản JSON `{"model_id"?, "conf"?}` | Đổi model / ngưỡng |
| Server → client | `{"type": "result", "model_id", "latency_ms", "image_w", "image_h", "detections": [...]}` | Kết quả một khung |
| Server → client | `{"type": "error", "code", "message"}` | Lỗi; lúc bắt tay thì kèm đóng kết nối mã 4401 (chưa xác thực) hoặc 4400 (lỗi khác) |

## 5. Màn hình (đang triển khai — agent frontend)

| Route | Tên | Action | Quyền |
| --- | --- | --- | --- |
| `/realtime` | Webcam, vẽ hộp theo khung, đổi model / ngưỡng, nút lưu khung hình | `detection:realtime`, `detection:create` (`kind = snapshot`), `model:read` | Đã đăng nhập |

File hiện có: `frontend/src/features/realtime/RealtimePage.tsx`; chưa kiểm chứng mức hoàn thiện. Client phải tự điều tiết tốc độ gửi (ADR-013).

## 6. Quyền (trích PERMISSION_MATRIX)

`detection:realtime`: token trong query string, kiểm bằng `user_from_token` **chỉ lúc bắt tay**; model kiểm lúc bắt tay và lúc đổi cấu hình (P-2).

## 7. Sự kiện và job

Không ghi audit, không có job. Mỗi phiên giữ một phiên CSDL riêng (`SessionLocal`) đến khi đóng.

## 8. AI

| Hạng mục | Hiện trạng |
| --- | --- |
| Cách gọi | Mỗi khung một lần `model_service.predict` trong thread pool; dùng chung khoá suy luận với `POST /detect`, `POST /compare` |
| Ngưỡng | `conf` lúc bắt tay hoặc `operating_conf` của model; `iou` mặc định 0,7 |
| Cờ tin cậy | Mỗi phát hiện có `trusted` (cùng ngưỡng 0,60) nhưng không có trạng thái duyệt vì không lưu |
| Khi lỗi | Lỗi ảnh / suy luận của một khung → thông điệp `error`, phiên tiếp tục |
| Chưa đo | Số khung / giây thật trên phần cứng mục tiêu (NFR-003) |

## 9. Test

| Loại | Phạm vi | Test hiện có (`tests/api/test_detection.py`) |
| --- | --- | --- |
| Integration | BP-005, BR-RT-01 | `test_realtime_websocket_flow_BR_RT_01` |
| Integration | Quyền | `test_realtime_rejects_bad_token` |

E2E giao diện (marker `e2e`, cần server đang chạy và Playwright; **chưa chạy trong phiên soạn tài liệu này**): `tests/e2e/test_ui_smoke.py``::test_realtime_streams_fake_camera_frames_over_websocket`.

Cần thêm: tài khoản bị khoá lúc bắt tay → 4401; model bị tắt lúc bắt tay → 4400; đổi cấu hình giữa phiên (model lạ, `conf` sai) → `error` và phiên còn sống; văn bản JSON không phải object (`[1]`, `"x"`) không làm rớt kết nối (F-07); khoá tài khoản giữa phiên (F-02, sau khi chốt Q-14).

## 10. Rủi ro và câu hỏi mở

- **F-02:** khoá tài khoản hoặc tắt model giữa phiên không có tác dụng với phiên đang mở (Q-14).
- **F-07:** `detect.py:72-79` bắt `AppError`, `ValueError`, `TypeError`; văn bản JSON là mảng hoặc chuỗi gây `AttributeError` ở `cfg.get` → kết nối rớt.
- Token trong URL WebSocket có thể vào log truy cập (GAP-10, ADR-013).
- Q-13: FR-051 video.

## 11. Trạng thái từng phần

| Phần | Trạng thái | Prompt | Bằng chứng |
| --- | --- | --- | --- |
| Backend | DONE, còn phát hiện | 03 | `backend/app/routers/detect.py:realtime`; 2 test ở mục 9 nằm trong `88 passed` |
| AI | IN PROGRESS (chưa đo NFR-003) | 04 | Bảng mục 8 |
| Frontend | IN PROGRESS | 05 | Agent khác đang làm |

## 12. Module DoD (cổng module)

| # | Tiêu chí | Đạt | Bằng chứng |
| :-: | --- | :-: | --- |
| 1 | Mọi BR có mã trong code + test mang mã | ✔ | BR-RT-01: chú thích trong `detect.py:realtime`, test `test_realtime_websocket_flow_BR_RT_01` |
| 2 | Ràng buộc DB | NOT APPLICABLE | Không ghi dữ liệu |
| 3 | Giao thức khớp docs/13 | ✔ | docs/13 mục thời gian thực |
| 4 | Test quyền | Một phần | Token sai có test; tài khoản khoá, giữa phiên chưa có |
| 5 | Chuyển trạng thái | NOT APPLICABLE | |
| 6 | Audit log | NOT APPLICABLE | Không ghi dữ liệu |
| 7 | Màn hình | ☐ | Đang triển khai |
| 8 | Integration + E2E | Một phần | Integration chạy qua; E2E đã có trong `tests/e2e/test_ui_smoke.py` nhưng chưa có bằng chứng chạy |
| 9 | Bằng chứng trong file này | ✔ | Mục 9, 11 |

# Kiến trúc hệ thống VN-TSR

> Step 02 · prompt 1/2 (System Diagrams). Chế độ (b): dự án **đã có code** → mọi sơ đồ được đối chiếu với mã nguồn; thành phần chỉ được ghi **Existing** khi đã có code chạy và có test/kiểm chứng.
> Cập nhật: 2026-12-06. Nguồn quyết định: `docs/16_architecture_decision_records.md` (ADR-001…023).

## 1. Danh mục sơ đồ

| Mã | Sơ đồ | File | Nguồn Mermaid (`diagrams/`) | Trạng thái |
|---|---|---|---|---|
| D01 | Ngữ cảnh hệ thống | [SYSTEM_CONTEXT.md](SYSTEM_CONTEXT.md) | `d01_system_context.mmd` | Existing |
| D02 | Kiến trúc tổng thể | [HIGH_LEVEL_ARCHITECTURE.md](HIGH_LEVEL_ARCHITECTURE.md) | `d02_system_architecture.mmd` | Existing (SPA Partial) |
| D03a/b | Thành phần ứng dụng web / pipeline ML | [COMPONENT_ARCHITECTURE.md](COMPONENT_ARCHITECTURE.md) | `d03a_components_web.mmd`, `d03b_components_ml.mmd` | Existing (SPA Partial) |
| D04a–e | Luồng nghiệp vụ: nhận diện, so sánh, duyệt kết quả AI, quản trị model, thực nghiệm ML | [BUSINESS_PROCESS_FLOWS.md](BUSINESS_PROCESS_FLOWS.md) | `d04a…d04e_*.mmd` | Existing |
| D05a–g | Tuần tự: đăng nhập, nhận diện, so sánh, WebSocket, phản hồi, lịch sử/CSV, kết quả thực nghiệm | [SEQUENCE_DIAGRAMS.md](SEQUENCE_DIAGRAMS.md) | `d05a…d05g_*.mmd` | Existing |
| D06a/b | Luồng dữ liệu ML / ứng dụng + ranh giới tin cậy | [DATA_FLOW_DIAGRAMS.md](DATA_FLOW_DIAGRAMS.md) | `d06a_*.mmd`, `d06b_*.mmd` | Existing |
| D07 | ERD | [DATABASE_ERD.md](DATABASE_ERD.md) | `d07_database_erd.mmd` | Existing |
| D08a/b | Triển khai hiện tại / đề xuất | [DEPLOYMENT_ARCHITECTURE.md](DEPLOYMENT_ARCHITECTURE.md) | `d08a_*.mmd`, `d08b_*.mmd` | Existing / **Proposed** |
| D09 | Xác thực và phân quyền | [AUTHENTICATION_FLOW.md](AUTHENTICATION_FLOW.md) | `d09_auth_flow.mmd` | Existing |
| D10a–e | Chuyển trạng thái: duyệt lượt, phản hồi, tài khoản, model, lượt huấn luyện | [STATE_TRANSITIONS.md](STATE_TRANSITIONS.md) | `d10a…d10e_*.mmd` | Existing |
| D11a/b | Xử lý lỗi và phục hồi | [ERROR_RECOVERY.md](ERROR_RECOVERY.md) | `d11a_*.mmd`, `d11b_*.mmd` | Existing |
| D12a/b | Hiệu năng và mở rộng | [SCALABILITY_ARCHITECTURE.md](SCALABILITY_ARCHITECTURE.md) | `d12a_*.mmd`, `d12b_*.mmd` | Existing / **Proposed** |

Thiết kế CSDL chi tiết: [`docs/database/`](../database/README.md).

## 2. Bảng kiểm kê thành phần

| ID | Thành phần | Lớp | Trách nhiệm | Công nghệ | Vào | Ra | Phụ thuộc | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| C01 | SPA | Frontend | Giao diện 8 module, route guard, gọi API | React 18, Vite, TS, Tailwind, TanStack Query, Recharts | Thao tác người dùng, ảnh, camera | Yêu cầu REST/WS | C02 | Partial |
| C02 | FastAPI app | Backend | Định tuyến `/api/v1`, CORS, envelope lỗi, phục vụ tĩnh | FastAPI, uvicorn | HTTP/WS | JSON, file | C03–C08 | Existing |
| C03 | Auth & RBAC | Backend | Đăng ký, đăng nhập, JWT, phân quyền, quản trị người dùng | PyJWT, bcrypt | Thông tin đăng nhập, token | Token, 401/403 | C08 | Existing |
| C04 | Model service | Backend | Đọc registry, đồng bộ `model_settings`, LRU engine, khoá suy luận | Python, threading | Model id, ảnh | Detection, độ trễ | C05, C09 | Existing |
| C05 | Lõi suy luận `vntsr.engines` | Lõi dùng chung | Bọc Ultralytics / torchvision thành một giao diện `predict` | Ultralytics, torchvision, PyTorch, ONNX/OpenVINO | Ảnh BGR, ngưỡng | Danh sách Detection | GPU/CPU, C09 | Existing |
| C06 | Detection service | Backend | Kiểm tra ảnh/ngưỡng, so sánh đa model, lưu lượt + ảnh, cờ tin cậy | OpenCV, SQLAlchemy | Ảnh, tham số | Lượt nhận diện | C04, C08, C10 | Existing |
| C07 | History & Stats | Backend | Lịch sử phân trang/lọc, phản hồi, xoá, xuất CSV, thống kê | SQLAlchemy | Bộ lọc | JSON, CSV | C08, C10 | Existing |
| C08 | CSDL ứng dụng | Dữ liệu | 5 bảng giao dịch | SQLite | SQL | Dòng dữ liệu | — | Existing |
| C09 | Kho artifacts | Dữ liệu | Trọng số, registry, báo cáo, hình | File JSON/PNG/PT | Ghi bởi C11 | Đọc bởi C02, C04 | — | Existing |
| C10 | Kho ảnh tải lên | Dữ liệu | Ảnh của lượt nhận diện | Hệ thống file | Ảnh JPEG | File | — | Existing |
| C11 | Pipeline ML | Ngoại tuyến | Chuẩn bị dữ liệu, huấn luyện, đánh giá, benchmark, export, báo cáo | Ultralytics, torchvision, pycocotools, matplotlib | `data/raw/vnts` | `artifacts/` | C05, GPU | Existing |
| C12 | Danh mục biển báo | Lõi dùng chung | 52 lớp, nhóm, mô tả, biển có hướng | JSON | — | Thông tin lớp | — | Existing |
| C13 | Reverse proxy, TLS, systemd | Hạ tầng | Phục vụ qua Internet | Nginx, systemd | HTTPS | HTTP nội bộ | C02 | **Proposed** |

## 3. Kiểm tra sơ đồ

- **Cú pháp và render:** toàn bộ 37 khối Mermaid trong `docs/architecture/*.md` (31) và `docs/00…17` (6) được trích ra và render bằng `@mermaid-js/mermaid-cli` 11 (trình duyệt Edge headless) ngày 2026-12-06: **37/37 render thành công**. Đã xem trực quan D02, D03a, D07.
- **Đối chiếu với code:** mã lỗi, tên hàm, chỉ mục, ràng buộc trong sơ đồ được kiểm lại bằng cách đọc `backend/app/**` và `frontend/src/**`. Các chỗ lệch phát hiện khi đối chiếu đã được **sửa trong code** (không sửa sơ đồ cho khớp code sai):
  1. Xoá lượt nhận diện xoá file ảnh **trước** khi COMMIT → đổi thứ tự (ADR-023).
  2. `/compare`: một model lỗi làm hỏng cả yêu cầu, các lượt trước vẫn bị ghi → cô lập lỗi từng model, ghi một transaction (ADR-022, GAP-01 đóng).
  3. Thống kê quét lặp nhiều lần → một lượt quét (đo trước/sau ở `docs/database/QUERY_OPTIMIZATION.md`).
- **Đối chiếu với CSDL:** ERD viết theo `models.py`; `docs/database/TABLE_DICTIONARY.md` sinh tự động từ metadata; `tests/unit/test_schema.py` kiểm khoá, chỉ mục, CHECK, CASCADE.
- **Đối chiếu triển khai:** D08a khớp `backend/app/main.py` và `frontend/vite.config.ts` (cổng 8000/5173, proxy `/api` có `ws: true`). D08b là đề xuất.

## 4. Quyết định kiến trúc còn mở

| Vấn đề | Đề xuất | Tham chiếu |
|---|---|---|
| Token WebSocket và ảnh lịch sử đi qua query string (có thể lộ trong log truy cập) | Gửi token trong tin nhắn đầu tiên của WebSocket; ảnh lịch sử dùng URL ký ngắn hạn | GAP-10 `docs/13` |
| `/reports` phục vụ công khai | Chấp nhận (chỉ số liệu thực nghiệm, không có dữ liệu cá nhân) hoặc chỉ mở `/reports/figures`, `/reports/signs` | GAP-10 |
| Migration có phiên bản | Alembic khi có dữ liệu thật | ADR-021, `docs/database/DATA_MIGRATION.md` |
| Secret và mật khẩu seed mặc định | **Đã làm (BE-01):** `VNTSR_ENV=production` từ chối khởi động nếu còn giá trị mặc định | GAP-05 |
| Registry đổi khi server đang chạy; quyền trong phiên realtime | **Đã quyết:** đồng bộ lười theo `mtime` (ADR-024); kiểm lại mỗi 2 giây (ADR-025) | F-01, F-02 |
| Tách dịch vụ suy luận | Chỉ khi cần nhiều worker / nhiều luồng camera | D12b |

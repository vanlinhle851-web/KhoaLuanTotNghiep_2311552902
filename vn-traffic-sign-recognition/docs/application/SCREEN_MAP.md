# SCREEN_MAP — Màn hình ↔ route ↔ endpoint ↔ quyền

Giao diện web VN-TSR (`frontend/`, React 18 + Vite + TypeScript + Tailwind + React Router + TanStack Query + Recharts).
Mọi lời gọi API dùng đường dẫn tương đối `/api/v1/...` (client tập trung: `frontend/src/lib/api/client.ts`, hàm gọi: `frontend/src/lib/api/endpoints.ts`); WebSocket dựng từ `location`. Không có dữ liệu giả trong mã nguồn.

Ảnh chụp trong `docs/application/screenshots/` được chụp bằng Playwright ngày 2026-12-06 trên bản build (`frontend/dist`) do FastAPI phục vụ, backend tạm chạy CPU với CSDL tạm. Tiền tố `m-` là khung nhìn 360 px.

## 1. Bảng màn hình

| # | Màn hình | Route | File chính | Endpoint dùng | Quyền | Ảnh chụp |
|---|---|---|---|---|---|---|
| — | Đăng nhập | `/login` | `features/auth/AuthPages.tsx` | `POST /auth/login`, `GET /signs` (ảnh minh hoạ) | Khách (đã đăng nhập thì chuyển về `/detect`) | `01-login.png`, `m-login.png` |
| — | Đăng ký | `/register` | `features/auth/AuthPages.tsx` | `POST /auth/register` | Khách | `01-register.png` |
| 01 | Nhận diện ảnh (trang chính) | `/detect` (`/` chuyển về đây) | `features/detect/DetectPage.tsx` | `GET /models`, `POST /detect` (`kind=image`), `PATCH /history/{run}/items/{item}`, `GET /history/{run}/image?token=`, `GET /signs` | Đã đăng nhập | `02-detect-empty.png`, `02-detect-result.png`, `m-detect-result.png` |
| 02 | So sánh đa kiến trúc | `/compare` | `features/compare/ComparePage.tsx` | `GET /models`, `POST /compare` (2–4 model; `errors[]` hiện thành thẻ lỗi theo từng model) | Đã đăng nhập | `03-compare-initial.png`, `03-compare-result.png`, `m-compare.png` |
| 03 | Nhận diện thời gian thực | `/realtime` | `features/realtime/RealtimePage.tsx` | `WS /realtime?token=&model_id=&conf=`, `GET /models`, `POST /detect` (`kind=snapshot`, nút "Lưu khung hình") | Đã đăng nhập | `04-realtime-initial.png`, `04-realtime-running.png`, `m-realtime.png` |
| 04 | Kết quả nghiên cứu | `/experiments` (`?tab=dataset\|tradeoff\|training\|classes\|studies`) | `features/experiments/*` | `GET /experiments/summary`, `GET /experiments/dataset`, ảnh tĩnh `/reports/...` (hình của từng run) | Đã đăng nhập | `05-experiments-*.png`, `m-experiments*.png` |
| 05 | Danh mục biển báo | `/catalog` (`?sign=<id>` mở chi tiết) | `features/catalog/CatalogPage.tsx` | `GET /signs?q=&group=` (tìm kiếm + lọc nhóm ở server; chi tiết lấy từ chính danh sách), ảnh `/reports/signs/{id}.jpg`, `GET /experiments/dataset` (số mẫu theo tập, chỉ khi đã đăng nhập) | Công khai | `06-catalog.png`, `06-catalog-guest.png`, `06-catalog-detail.png`, `m-catalog.png` |
| 06 | Lịch sử nhận diện | `/history` (bộ lọc và trang nằm trên URL; `?run=<id>` mở chi tiết) | `features/history/HistoryPage.tsx` | `GET /history` (phân trang + lọc ở server, `mine=true` cho quản trị), `GET /history/{id}`, `GET /history/{id}/image?token=`, `DELETE /history/{id}`, `PATCH /history/{run}/items/{item}`, `GET /history/export.csv` | Đã đăng nhập (người dùng: lượt của mình; quản trị: toàn hệ thống hoặc "Của tôi", có cột người dùng) | `07-history.png`, `07-history-detail.png`, `07-history-admin.png`, `m-history.png` |
| 07 | Thống kê | `/stats` | `features/stats/StatsPage.tsx` | `GET /stats/overview?days=&mine=` | Đã đăng nhập (quản trị chọn được phạm vi) | `08-stats.png`, `08-stats-admin.png`, `m-stats.png` |
| 08 | Quản trị · Model | `/admin` | `features/admin/AdminPage.tsx` | `GET /models`, `PATCH /admin/models/{id}` (`enabled`, `is_default`) | Chỉ quản trị viên | `09-admin-models.png` |
| 08 | Quản trị · Người dùng | `/admin?tab=users` | `features/admin/AdminPage.tsx` | `GET /admin/users?q=&page=&page_size=`, `PATCH /admin/users/{id}` (`role`, `is_active`) | Chỉ quản trị viên | `09-admin-users.png` |
| — | Không có quyền | `/admin` với tài khoản thường | `app/guards.tsx` | — (server vẫn trả 403 cho `/admin/*`) | — | `09-admin-forbidden.png` |
| — | Không tìm thấy trang | `*` | `app/guards.tsx` | — | — | — |

Khung chung (`app/AppShell.tsx`): thanh điều hướng trái (thu thành ngăn kéo dưới 1024 px — `m-menu.png`), đầu trang có tên + vai trò + nút Đăng xuất, ô trạng thái máy chủ gọi `GET /health` mỗi 30 giây (hiện phiên bản API, số model, thiết bị suy luận; 503 → "Máy chủ chưa sẵn sàng").

## 2. Phân quyền ở giao diện

| Lớp | Cách làm | File |
|---|---|---|
| Khách | Chỉ thấy Danh mục + nút Đăng nhập; vào route cần đăng nhập thì chuyển tới `/login` và quay lại sau khi đăng nhập | `app/guards.tsx` (`RequireAuth`, `GuestOnly`) |
| Người dùng | Thấy 7 mục; không thấy mục Quản trị; gõ thẳng `/admin` nhận trang "Bạn không có quyền truy cập trang này" | `app/guards.tsx` (`RequireAdmin`), `app/AppShell.tsx` |
| Quản trị viên | Thêm mục Quản trị, cột người dùng ở Lịch sử, chọn phạm vi ở Lịch sử và Thống kê | `features/admin`, `features/history`, `features/stats` |
| Token | Lưu `localStorage` (`vntsr.token`), tự gắn `Authorization: Bearer`; HTTP 401 hoặc WebSocket đóng mã 4401 → đăng xuất và về `/login` kèm thông báo | `lib/api/client.ts`, `lib/auth/AuthContext.tsx` |

Giao diện chỉ ẩn/hiện cho tiện; quyền do server quyết định (E2E kiểm tra `GET /admin/users` trả 403 với tài khoản thường).

## 3. Thành phần của trang Kết quả nghiên cứu

| Tab | Thành phần | Trường trong `GET /experiments/summary` | Khi thiếu dữ liệu |
|---|---|---|---|
| Tổng quan & xếp hạng | 4 ô số, bảng xếp hạng (sắp xếp, chuyển validation/test, nhãn Baseline / Khuyến nghị / "Tham chiếu – không so sánh công bằng", chi tiết + nguồn gốc model), biểu đồ mAP theo model, nhận định + ghi chú, môi trường | `experiments[]`, `recommended`, `selection_rule`, `findings[]`, `notes[]`, `environment`, `generated_at` | Chưa có số đo của tập đang chọn → khung giải thích; ô trống hiện "—" |
| Bộ dữ liệu | Tóm tắt, phân bố lớp, cỡ hộp, các tập, lớp vắng mặt, cặp ảnh gần trùng | `GET /experiments/dataset` (dự phòng `summary.dataset`) | `REPORT_NOT_READY` → "Chưa có báo cáo bộ dữ liệu" |
| Chính xác – tốc độ | Biểu đồ độ chính xác – độ trễ, AP theo cỡ vật thể, bảng tối ưu triển khai | `experiments[].latency`, `val/test.ap_small…`, `deployment[]` | Chưa benchmark → ẩn biểu đồ, hiện "Chưa có benchmark độ trễ" |
| Huấn luyện | Đường cong huấn luyện chồng nhiều model, thư viện hình của từng run (phóng to) | `experiments[].curves`, `experiments[].figures`, `train` | "Chưa có nhật ký huấn luyện (results.csv)…", "Chưa có hình nào được sao chép vào báo cáo" |
| Theo lớp biển | Bảng + thanh AP từng lớp, lọc theo nhóm, sắp xếp | `per_class[model]` | "Chưa có kết quả đánh giá theo lớp cho model nào" |
| Kiểm chứng giả thuyết | Tắt lật ngang với biển có hướng; ảnh hưởng của cách chia dữ liệu | `direction_study`, `leakage_study` | Mỗi phần có lời giải thích khi báo cáo chưa có |

## 4. Kiểm thử đầu-cuối

`tests/e2e/test_ui_smoke.py` (Python Playwright, `@pytest.mark.e2e`, URL lấy từ `VNTSR_E2E_URL`, mặc định `http://localhost:8000`).

```bash
python -m pytest tests/e2e -m e2e -vv                      # 12 test chỉ đọc/tự dọn dẹp, 2 test bị bỏ qua
VNTSR_E2E_MUTATING=1 python -m pytest tests/e2e -m e2e -vv # thêm 2 test tắt model / khoá tài khoản — chỉ dùng với backend tạm
```

| Test | Luồng |
|---|---|
| `test_guest_is_redirected_to_login` | Khách vào `/history` → `/login` |
| `test_login_shows_server_error_for_wrong_password` | Thông báo lỗi của server khi sai mật khẩu |
| `test_register_validates_like_server_before_sending` | Form đăng ký chặn dữ liệu sai trước khi gọi API |
| `test_demo_detects_image_gives_feedback_and_finds_run_in_history` | demo tải `0510.jpg` → danh sách biển → Đúng / bỏ phản hồi (`{"feedback": null}`) → Lịch sử có lượt → chi tiết → xoá có xác nhận |
| `test_compare_runs_models_side_by_side_or_explains_requirement` | So sánh ≥ 2 model, mỗi model một ô (kết quả hoặc thẻ lỗi) |
| `test_experiments_page_shows_leaderboard_from_real_report` | Bảng xếp hạng khớp số model của API, sắp xếp, chi tiết, các tab |
| `test_catalog_is_public_and_lists_52_signs` | Khách thấy 52 biển, tìm kiếm ở server, chi tiết biển |
| `test_regular_user_cannot_open_admin` | Không có mục Quản trị, `/admin` bị chặn, API trả 403 |
| `test_admin_opens_admin_page_and_sees_models_and_users` | Trang Quản trị, lỗi nghiệp vụ `CANNOT_DISABLE_DEFAULT`, danh sách người dùng |
| `test_stats_page_renders_real_numbers` | Trang Thống kê với số liệu thật |
| `test_realtime_streams_fake_camera_frames_over_websocket` | Camera giả của Chromium → khung hình qua WebSocket thật → FPS → Dừng |
| `test_admin_history_scope_toggle_applies_to_list_and_csv_export` | Phạm vi "Của tôi" gửi `mine=true` cho cả danh sách và CSV |
| `test_realtime_shows_reason_and_stops_when_model_is_disabled_mid_session` (cần `VNTSR_E2E_MUTATING=1`) | Model bị tắt giữa phiên → hiện lý do, không gửi tiếp khung hình, không tự kết nối lại |
| `test_realtime_signs_out_without_reconnect_loop_when_account_is_locked` (cần `VNTSR_E2E_MUTATING=1`) | Tài khoản bị khoá giữa phiên → mã đóng 4401 → về `/login`, không kết nối lại |

## 5. Chạy giao diện

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxy /api (kèm WebSocket) và /reports sang http://localhost:8000
npm run typecheck  # tsc --noEmit
npm run build      # tsc --noEmit && vite build -> frontend/dist (FastAPI phục vụ tại / sau khi khởi động lại)
```

Backend ở cổng khác: đặt `VNTSR_BACKEND_URL` trước `npm run dev`, ví dụ `VNTSR_BACKEND_URL=http://127.0.0.1:8765 npm run dev`.

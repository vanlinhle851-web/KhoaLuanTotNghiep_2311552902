# Chỉ mục, mẫu truy vấn và tối ưu (có số đo)

## 1. Mẫu truy vấn thật và chỉ mục phục vụ

| # | Truy vấn (endpoint) | Điều kiện / sắp xếp | Chỉ mục dùng | Ghi chú |
|---|---|---|---|---|
| Q1 | Lịch sử của tôi `GET /history` (user) | `user_id = ?` ORDER BY `created_at` DESC, LIMIT/OFFSET | `ix_runs_user_created (user_id, created_at)` | Phân trang ở server, `page_size ≤ 100` |
| Q2 | Lịch sử toàn hệ thống (admin) | ORDER BY `created_at` DESC | `ix_detection_runs_created_at` | |
| Q3 | Lọc theo model / trạng thái duyệt / loại | `model_id = ?`, `review_status = ?`, `kind = ?` | `ix_detection_runs_model_id` | `review_status`, `kind` có ít giá trị → không đánh chỉ mục riêng |
| Q4 | Lọc theo biển báo | `id IN (SELECT run_id FROM items WHERE class_id = ?)` | `ix_detection_items_class_id`, `ix_detection_items_run_id` | |
| Q5 | Lọc theo khoảng ngày | `created_at >= ? AND created_at < ?` | `ix_detection_runs_created_at` / `ix_runs_user_created` | |
| Q6 | Chi tiết lượt + các biển | PK + `run_id = ?` | PK, `ix_detection_items_run_id` | `selectinload` tránh N+1 |
| Q7 | Nhóm so sánh | `compare_group = ?` | `ix_detection_runs_compare_group` | |
| Q8 | Thống kê `/stats/overview` | GROUP BY trên runs và items trong phạm vi quyền | `ix_runs_user_created` + `ix_detection_items_run_id` (user); quét bảng (admin) | Xem mục 3 |
| Q9 | Xuất CSV | Như Q1–Q5, toàn bộ dòng | như trên | Một truy vấn có `selectinload` |
| Q10 | Đăng nhập | `lower(username) = ?` | — (quét bảng `users`, nhỏ) | Xem rủi ro R2 |

## 2. Phương pháp đo

- Script: `scripts/bench_db.py` (có trong repo, chạy lại được). Dữ liệu **tổng hợp**: 50.000 lượt, 135.767 biển, 22 người dùng, rải đều 90 ngày, seed 42; file CSDL 24,5 MB.
- Gọi **endpoint thật** qua FastAPI `TestClient` trong cùng tiến trình (đúng router + truy vấn ORM, không tính thời gian mạng), một luồng, mỗi ca 15 lần, lấy p50/p95.
- Máy: Windows 11, Python 3.11.9; trong lúc đo GPU và CPU đang chạy huấn luyện ở nền nên số đo có nhiễu — chỉ dùng để so sánh tương đối và kiểm tra bậc độ lớn, **không** suy ra năng lực phục vụ cho môi trường thật.
- Kết quả thô: `docs/database/perf_before_optimization.json` và `docs/database/perf_results.json`.

## 3. Tối ưu đã làm: thống kê một lượt quét

**Vấn đề (đo được):** `/stats/overview` của admin mất **1.026 ms** (p50). Mã cũ chạy riêng từng truy vấn `COUNT`, `AVG`, `GROUP BY` trên một subquery join `detection_items ⋈ detection_runs` → bảng biển bị quét 4 lần, bảng lượt 4 lần.

**Thay đổi** (`backend/app/routers/history.py::stats`):
1. Bảng lượt: một `GROUP BY model_id, review_status` lấy `COUNT`, `SUM(latency_ms)`, `SUM(n_detections)` → suy ra tổng lượt, độ trễ trung bình, theo model, theo trạng thái duyệt.
2. Bảng biển: một `GROUP BY class_id` với `SUM(CASE …)` cho số biển không tin cậy, số phản hồi đúng/sai → suy ra tổng biển, theo lớp, theo nhóm, độ chính xác được xác nhận.
3. Admin xem toàn hệ thống: đọc thẳng `detection_items`, **không join**.

**Kiểm chứng tính đúng:** `tests/api/test_history_stats_models.py::test_admin_stats_reconcile_with_independent_computation` so mọi con số với phép tính độc lập bằng Python trên toàn bộ bản ghi; `test_RM_stats_reconcile_with_known_data` giữ nguyên và vẫn đạt.

## 4. Kết quả (p50 / p95, ms)

| Ca | Trước | Sau |
|---|---|---|
| `GET /history` trang 1 (user) | 11,3 / 20,7 | 13,6 / 17,3 |
| `GET /history` trang 1 (admin) | 14,1 / 21,2 | 14,2 / 19,5 |
| `GET /history` trang 200 (admin) | 15,8 / 30,1 | 15,3 / 22,4 |
| Lọc model + trạng thái duyệt (admin) | 38,1 / 94,8 | 36,7 / 45,4 |
| Lọc theo biển `class_id` (admin) | 43,1 / 79,0 | 41,8 / 49,7 |
| Lọc khoảng 7 ngày (admin) | 12,9 / 30,1 | 11,5 / 16,5 |
| **`/stats/overview` (user)** | **75,7 / 130,6** | **36,5 / 48,8** |
| **`/stats/overview` (admin, toàn hệ thống)** | **1.025,6 / 1.147,8** | **573,4 / 611,8** |
| `/history/export.csv` (user, ~2.300 lượt) | 433,6 / 512,4 | 415,6 / 543,2 |

Các ca lịch sử không đổi mã nên chênh lệch giữa hai lần đo là nhiễu. Thống kê giảm ~44% (admin) và ~52% (user).

## 5. Điều chưa tối ưu và đề xuất

| Mục | Hiện trạng | Đề xuất (khi cần) |
|---|---|---|
| Thống kê admin 573 ms ở 50k lượt | Vẫn quét toàn bảng (GROUP BY không có chỉ mục bao phủ) | Bảng tổng hợp theo ngày cập nhật khi ghi, hoặc materialized view khi lên PostgreSQL |
| Xuất CSV toàn bộ | Dựng cả file trong bộ nhớ | Ghi dòng dần (generator) + giới hạn khoảng ngày |
| `ix_detection_runs_user_id` | Thừa — đã có `ix_runs_user_created` bắt đầu bằng `user_id` | Bỏ `index=True` ở cột `user_id` khi chuyển sang migration có phiên bản |
| R2: so khớp tên đăng nhập không phân biệt hoa thường | Chỉ kiểm ở service; UNIQUE ở CSDL phân biệt hoa thường | Chỉ mục UNIQUE trên `lower(username)` |
| “Đúng một model mặc định” | Kiểm ở service | Partial unique index `WHERE is_default` |

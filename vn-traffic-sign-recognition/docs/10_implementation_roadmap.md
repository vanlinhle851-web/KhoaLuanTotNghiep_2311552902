# 10 · Lộ trình triển khai

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/02](02_feasibility_study.md), [docs/09](09_codebase_structure.md), [docs/11](11_testing_strategy.md), [docs/17](17_project_readiness_checklist.md)
>
> Hạn nộp khóa luận chưa được cung cấp `[CHƯA GIẢI QUYẾT]`, nên lộ trình tính theo **công sức** (ngày công, `[GIẢ ĐỊNH]`) và thứ tự phụ thuộc, không theo ngày lịch. Step 01–04 và step 05 đang chạy xen kẽ để tận dụng thời gian GPU (theo PIPELINE_STATE).

## 1. Tổng quan

```mermaid
flowchart LR
    M0["M0 Yêu cầu và thiết kế"] --> M1["M1 Môi trường và khung mã"]
    M1 --> M6["M6 Ứng dụng web 8 module"]
    M2["M2 Dữ liệu"] --> M3["M3 Baseline E01"]
    M3 --> M4["M4 Huấn luyện và đánh giá E02-E10"]
    M4 --> M5["M5 Tối ưu triển khai, engine, báo cáo"]
    M5 --> M6
    M6 --> M7["M7 Kiểm thử và cổng chất lượng"]
    M7 --> M8["M8 Đóng gói, README, tài liệu vận hành"]
```

| Milestone | Step pipeline | Trạng thái 2026-12-06 (theo [docs/09](09_codebase_structure.md#1-hiện-trạng-mã-nguồn)) | Công sức ước lượng |
| --- | :---: | --- | :---: |
| M0 | 01, 02 | IN PROGRESS | 2–3 ngày |
| M1 | 03, 04 | IN PROGRESS (đã có `.gitignore`, `pyproject.toml`, `requirements.txt`, `.env.example`, backend chạy được, 78 test thu thập được, khung frontend đang viết, một commit cục bộ `ce5a7bc`; chưa build frontend) | 2 ngày |
| M2 | 05 | Phần lớn đã xong (có bằng chứng); còn việc rà soát | 0,5 ngày |
| M3 | 05 | Gần xong: E01 `done`, mAP@0.5 val = 0,596 (bộ đo thống nhất, `summary.json`) vượt tiêu chí dừng; còn đối chiếu với số của Ultralytics và test đơn vị cho bộ đánh giá | 1 ngày |
| M4 | 05 | IN PROGRESS (hàng đợi đã xếp; `ml/train_frcnn.py`, `ml/evaluate.py` đã có; E02 `done`, E04 đang chạy, còn 8 run trong hàng đợi gồm E11) | 3–4 ngày + khoảng 12 giờ GPU |
| M5 | 05 | IN PROGRESS (engine, export, benchmark, make_report, figures, finalize, ensemble đã có mã; đã có `summary.json` và 8 hình; chưa có bản export và số đo benchmark; X01 đã tích hợp) | 4–5 ngày |
| M6 | 06 | IN PROGRESS (backend 8 module đã có mã và test API; frontend mới có một phần (auth, detect, compare, realtime); còn các chênh lệch GAP-01 … GAP-12 ở [docs/13](13_api_and_interface_contracts.md#9-chênh-lệch-giữa-mã-hiện-có-và-yêu-cầu)) | 10–14 ngày |
| M7 | 07 | NOT STARTED | 3 ngày |
| M8 | 08, 09 | NOT STARTED | 2 ngày |

## 2. Chi tiết từng milestone

### M0 · Chốt yêu cầu và thiết kế

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Bộ 18 tài liệu nhất quán; thiết kế chi tiết (ERD, sơ đồ, ADR) |
| Công việc | Step 01 (tài liệu này); step 02: kiến trúc chi tiết, hoàn thiện hợp đồng API, chốt các ADR đang ở trạng thái đề xuất |
| Đầu vào → đầu ra | PIPELINE_STATE, số liệu dữ liệu → `docs/00`–`docs/17`, `docs/architecture/` |
| Phụ thuộc | Không |
| Definition of Done | Không còn lỗi Critical mở trong bảng kiểm tra chéo; người dùng duyệt danh sách quyết định |
| Test bắt buộc | Kiểm tra chéo tài liệu (link, Mermaid, mã FR/NFR) |
| Rủi ro | Quyết định còn mở về mô hình tham chiếu, thư viện xác thực |
| Điều kiện chuyển | Các câu hỏi mở đã có mặc định được chấp nhận |

### M1 · Môi trường và khung mã

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Môi trường tái lập được; khung backend, frontend, test chạy được |
| Công việc | Tạo file dependency ghim phiên bản, `.env.example`; xử lý các quan sát ở [docs/08](08_environment_and_setup.md#7-quan-sát-về-môi-trường-hiện-tại); khung FastAPI có health check; khung Vite + React; cấu hình pytest, ruff; bổ sung `.gitignore`; issue nháp cục bộ (step 04) |
| File / module | `pyproject.toml`, `requirements.txt`, `.env.example`, `backend/app/main.py`, `backend/app/config.py`, `frontend/`, `tests/` |
| Phụ thuộc | M0 |
| Definition of Done | `pip check` sạch; `pytest` chạy được (ít nhất test health và catalog); `npm run build` thành công; `GET /api/v1/health` trả 200 |
| Test bắt buộc | TC-090, test đơn vị cho `vntsr.catalog` |
| Rủi ro | RK-07 xung đột gói |
| Điều kiện chuyển | Mọi lệnh ở [docs/08](08_environment_and_setup.md#6-kiểm-tra-môi-trường-và-smoke-test) chạy được |

### M2 · Chuẩn bị dữ liệu

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Dữ liệu đã chia, chống rò rỉ, có phiên bản |
| Đã có | `ml/prepare_data.py`, `data/processed/vnts/`, `dataset_stats.json` |
| Còn lại | Rà bằng mắt 12 cặp gần trùng train~test; viết data test tự động; đưa thống kê kích thước hộp theo imgsz vào báo cáo; viết data card (step 05) |
| Definition of Done | Tiêu chí chấp nhận ở [docs/06](06_dataset_and_data_pipeline.md#12-tiêu-chí-chấp-nhận-dataset) đạt hết |
| Test bắt buộc | TC-001, TC-002 |
| Rủi ro | RK-03 |
| Điều kiện chuyển | `data_hash` cố định; nếu rà soát dẫn tới chia lại thì **mọi** run phải chạy lại |

### M3 · Baseline

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | E01 hoàn thành và được kiểm tra hợp lệ |
| Công việc | Chờ run E01; chạy `ml.evaluate` (đã có mã) cho E01 trên val; đối chiếu số đo thống nhất với số của Ultralytics; viết test đơn vị cho bộ đánh giá |
| Đầu ra | `artifacts/models/E01_yolov8n_base/best.pt`, `run_meta.json`, metric val |
| Phụ thuộc | M2 |
| Definition of Done | `run_meta.json` có `status: done`; ba sanity check ở [docs/07](07_experiment_and_evaluation.md#2-thực-nghiệm-baseline) đạt |
| Test bắt buộc | TC-003 (smoke), TC-005 (bộ đánh giá) |
| Rủi ro | RK-02; tiêu chí dừng ở [docs/02](02_feasibility_study.md#10-tiêu-chí-tiếp-tục-hoặc-dừng) |
| Điều kiện chuyển | mAP@0.5 val ≥ 0,30 và bộ đánh giá đã được tin cậy |

### M4 · Huấn luyện và đánh giá đa kiến trúc

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | E02–E10 và E11 hoàn thành; có bảng so sánh trên val; test chạy một lần |
| Công việc | Smoke run E07, E08, E10 trước khi hàng đợi tới lượt (`ml/train_frcnn.py` đã có, chưa có bằng chứng chạy); chạy hàng đợi; đánh giá thống nhất; phân tích lỗi; chốt model; chạy test |
| Đầu ra | `artifacts/models/<ID>/`, `artifacts/reports/eval/<ID>/`, `artifacts/reports/summary.json` |
| Phụ thuộc | M3 |
| Definition of Done | Mỗi thực nghiệm có `status: done` hoặc lý do thất bại được ghi nhận; `summary.json` có đủ dòng; nhật ký lần chạy test |
| Test bắt buộc | TC-003, TC-004, TC-005 |
| Rủi ro | RK-01, RK-04 |
| Điều kiện chuyển | Đã chọn model mặc định theo [docs/07](07_experiment_and_evaluation.md#13-quy-tắc-chọn-mô-hình) |

### M5 · Tối ưu triển khai, engine và báo cáo

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Lớp engine thống nhất; bản export; bảng benchmark; số liệu và hình cho khóa luận |
| Công việc | Chạy `ml.export`, `ml.benchmark`, `ml.make_report --figures` (đã có mã) cho các model đã huấn luyện; bổ sung đo VRAM; xác minh license của mô hình tham chiếu X01 (đã tích hợp và đã đánh giá trên val) |
| Đầu ra | `best.onnx` và các bản export khác, `artifacts/reports/benchmark/`, `artifacts/reports/figures/` |
| Phụ thuộc | M4 |
| Definition of Done | Bảng benchmark có ít nhất PyTorch và ONNX; mức giữ mAP được đo; mọi bảng và hình ở [docs/07](07_experiment_and_evaluation.md#18-bảng-và-hình-cần-sinh-cho-khóa-luận) sinh lại được bằng lệnh |
| Test bắt buộc | TC-006, TC-007, test đơn vị engine |
| Rủi ro | RK-05, RK-06 |
| Điều kiện chuyển | Engine nạp được model mặc định và trả kết quả đúng schema |

### M6 · Ứng dụng web 8 module

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Mọi FR mức Must của MOD-01 … MOD-08 đạt nghiệm thu |
| Thứ tự module `[ĐỀ XUẤT]` | MOD-01 → MOD-02 → MOD-08 → MOD-03 → MOD-06 → MOD-07 → MOD-04 → MOD-05 (xác thực và dữ liệu nền trước; module phụ thuộc engine sau) |
| File / module | `backend/app/routers/*`, `backend/app/services/*`, `frontend/src/features/*` |
| Phụ thuộc | M1; M5 cho các module dùng engine; MOD-07 cần số liệu từ M4, M5 |
| Definition of Done | Mỗi module: API theo [docs/13](13_api_and_interface_contracts.md), giao diện đủ 4 trạng thái, test API qua, dữ liệu thật không mock |
| Test bắt buộc | TC-010 … TC-082 |
| Rủi ro | RK-09; phình phạm vi giao diện |
| Điều kiện chuyển | Chạy trọn luồng UC-01 → UC-08 bằng tay trên máy demo |

### M7 · Kiểm thử và cổng chất lượng

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Xác nhận đạt yêu cầu; bảo mật cơ bản; không hồi quy mô hình |
| Công việc | Hoàn thiện bộ test; đo NFR; rà bảo mật theo [docs/14](14_security_privacy_and_responsible_ai.md); kiểm tra truy vết số liệu (NFR-006) |
| Definition of Done | `pytest` qua 100%; bảng đối chiếu FR/NFR có bằng chứng; không còn lỗi mức cao |
| Test bắt buộc | Toàn bộ; TC-100 … TC-114 |
| Điều kiện chuyển | Báo cáo cổng chất lượng được lưu |

### M8 · Đóng gói, README, tài liệu vận hành

| Mục | Nội dung |
| --- | --- |
| Mục tiêu | Người khác cài và chạy được theo hướng dẫn; tài liệu vận hành cục bộ |
| Công việc | README (step 08); script khởi động một lệnh; hướng dẫn sao lưu; gói nộp khóa luận (mã, dữ liệu gốc, trọng số, số liệu) |
| Definition of Done | Làm theo README trên một thư mục sạch chạy được ứng dụng; danh sách file nộp đầy đủ |
| Ghi chú | Không đẩy lên GitHub, không deploy server khi chưa được cấp quyền (PIPELINE_STATE) |

Milestone "giám sát và bảo trì" của mẫu chuẩn **không áp dụng**: dự án không vận hành dài hạn; phần giám sát tối thiểu nằm trong M8.

## 3. Điểm kiểm soát gắn với rủi ro

| Sau milestone | Kiểm tra | Nếu không đạt |
| --- | --- | --- |
| M3 | Tiêu chí dừng baseline; độ tin cậy bộ đánh giá | Dừng, sửa trước khi chạy M4 |
| M4 | Số thực nghiệm hoàn thành; có model đạt NFR-001 không | Tiếp tục; ghi nhận, điều chỉnh mục tiêu bằng ADR |
| M5 | Ít nhất một định dạng tối ưu chạy được | Dùng engine PyTorch cho web app |
| M6 | Đủ FR Must | Cắt các FR Should/Could theo phương án MVP ở [docs/02](02_feasibility_study.md#9-phương-án-mvp-chi-phí-thấp-nhất) |

## 4. Việc sau cùng: báo cáo khóa luận

Viết báo cáo 5 chương **sau** M8, dùng bảng và hình sinh tự động; ánh xạ chương ↔ nguồn nội dung ở [docs/00](00_project_overview.md#10-liên-hệ-với-báo-cáo-khóa-luận). Việc này nằm ngoài pipeline step 01–09.

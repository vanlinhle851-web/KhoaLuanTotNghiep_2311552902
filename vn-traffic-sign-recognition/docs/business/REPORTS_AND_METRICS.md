# Báo cáo và chỉ số (RM) — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 (code lúc 01:23) · Nguồn `[ĐÃ XÁC MINH]`: `backend/app/routers/history.py:stats`, `export_csv`; `backend/app/routers/experiments.py`; `ml/evaluate.py`, `ml/benchmark.py`, `ml/make_report.py`, `ml/prepare_data.py`; file thật `artifacts/reports/summary.json` (bản 01:03).
> Tài liệu này định nghĩa **cách tính**, không ghi giá trị đo. Giá trị thật nằm trong CSDL và trong `artifacts/reports/`.

## Phần A — Thống kê sử dụng (`GET /api/v1/stats/overview`)

### Quy ước chung cho RM-001 … RM-011

| Thuộc tính | Giá trị |
| --- | --- |
| Nguồn | Bảng `detection_runs` (R), `detection_items` (I) nối `I.run_id = R.id`; `users` cho RM-007. Tính bằng SQL ở mỗi request (mỗi bảng quét một lần bằng `GROUP BY`), không có bảng tổng hợp |
| Phạm vi quyền | `stats:read`. `user`: chỉ `R.user_id = người gọi`. `admin`: toàn hệ thống; `mine=true` → chỉ của admin. Trường `scope` trả `mine` hoặc `all` (BR-HIS-01) |
| Kỳ | **Toàn thời gian** cho mọi chỉ số, **trừ RM-011** (`by_day`) dùng cửa sổ `days` (1–90, mặc định 14). Tham số `days` không lọc các chỉ số khác |
| Múi giờ | **UTC**. `created_at` lưu UTC không kèm múi giờ; ranh giới ngày là 00:00 UTC (07:00 giờ Việt Nam) |
| Tập dữ liệu | Mọi `kind` (`image`, `compare`, `snapshot`) đều được tính; một lần so sánh N model thành công góp N lượt |
| Ảnh hưởng của xoá | Lượt bị xoá (xoá cứng) biến mất khỏi mọi chỉ số, kể cả phản hồi đã ghi |
| Độ tươi | Tức thời (đọc CSDL ở mỗi request) |
| Test đối soát chung | `tests/api/test_history_stats_models.py::test_RM_stats_reconcile_with_known_data` (dữ liệu biết trước: 3 lượt, 5 biển), `::test_admin_stats_reconcile_with_independent_computation` (so với phép tính độc lập trên toàn bộ bản ghi), `::test_admin_stats_scope_all_vs_mine` |

### Bảng chỉ số

| RM | Trường | Định nghĩa | Công thức (trên phạm vi quyền) | Làm tròn | Đối soát / test |
| --- | --- | --- | --- | --- | --- |
| RM-001 | `total_runs` | Tổng số lượt nhận diện | `COUNT(R)` | — | Bằng `total` của `GET /history` cùng phạm vi, không bộ lọc. Có test (cả hai test đối soát) |
| RM-002 | `total_detections` | Tổng số biển đã phát hiện | `COUNT(I)` | — | Bằng `SUM(R.n_detections)`; bằng tổng `by_class[].count`. Có test |
| RM-003 | `avg_latency_ms` | Độ trễ suy luận trung bình mỗi lượt | `SUM(R.latency_ms) / COUNT(R)`; 0 khi chưa có lượt | 1 chữ số | Có test (`test_admin_stats_reconcile_with_independent_computation`) |
| RM-004 | `low_confidence_items` | Số biển dưới ngưỡng tự chấp nhận lúc nhận diện | `COUNT(I WHERE I.trusted = false)` | — | Có test. Lưu ý: `trusted` chốt lúc lưu, không tính lại khi đổi ngưỡng |
| RM-005 | `review` | Số lượt theo trạng thái duyệt | `COUNT(R) GROUP BY R.review_status`, luôn đủ ba khoá `auto`, `needs_review`, `reviewed` | — | Tổng ba giá trị = RM-001. Có test |
| RM-006 | `feedback.correct`, `feedback.wrong`, `feedback.confirmed_precision` | Số biển được xác nhận đúng / sai, và tỉ lệ đúng trong số đã phản hồi | `correct = COUNT(I WHERE feedback = 'correct')`; `wrong` tương tự; `confirmed_precision = correct / (correct + wrong)`, `null` khi chưa có phản hồi | 4 chữ số | Có test cho `correct`, `wrong`; `confirmed_precision` có trong test dữ liệu biết trước |
| RM-007 | `users` | Tổng số tài khoản (gồm cả tài khoản bị khoá) | `COUNT(users)`; `null` với `user` | — | Bằng `total` của `GET /admin/users`. Test chỉ khẳng định `>= 2` và `null` với `user` |
| RM-008 | `by_class[]` | Số biển và điểm tin cậy trung bình theo lớp | `COUNT(I), SUM(I.score) / COUNT(I) GROUP BY I.class_id`, sắp theo `count` giảm dần rồi `class_id`; kèm `code`, `name_vi`, `group` từ danh mục | `avg_score` 4 chữ số | Tổng `count` = RM-002. Có test cho `count` và `avg_score` |
| RM-009 | `by_group[]` | Số biển theo nhóm biển | Cộng `by_class[].count` theo `group`; kèm `group_name`, `color` | — | Tổng `count` = RM-002. Có test tổng. Thứ tự theo lần xuất hiện đầu trong `by_class`, **không** sắp theo `count` |
| RM-010 | `by_model[]` | Số lượt, độ trễ trung bình, số biển trung bình mỗi lượt theo model | `COUNT(R), SUM(R.latency_ms) / COUNT, SUM(R.n_detections) / COUNT GROUP BY R.model_id`, sắp theo số lượt giảm dần | 1 và 2 chữ số | Tổng `runs` = RM-001. Có test cho `runs`; hai giá trị trung bình chưa có test |
| RM-011 | `by_day[]` | Số lượt và số biển theo ngày trong `days` ngày gần nhất | Với mỗi ngày `d` từ `hôm nay (UTC) − (days − 1)` đến hôm nay: `runs = COUNT(R WHERE date(R.created_at) = d)`, `detections = SUM(R.n_detections)`; ngày không có dữ liệu trả 0 | — | Luôn đúng `days` phần tử. Có test (7 phần tử, tổng khớp). Chưa có test cho lượt nằm ngoài cửa sổ |

### Ghi chú diễn giải (phải hiển thị trên giao diện hoặc trong khóa luận)

- **RM-006 không phải precision của model.** Mẫu là các biển người dùng tự chọn phản hồi (thiên về biển điểm thấp), không có phản hồi cho biển bị bỏ sót. Tên hiển thị đề xuất: "Tỉ lệ xác nhận đúng trong các biển đã phản hồi". Số đo chất lượng model chính thức là RM-021 … RM-025.
- **RM-003, RM-010** là thời gian `engine.predict` trên máy đang chạy web, gồm mọi model và mọi kích thước ảnh; không thay cho benchmark RM-026.
- **Kỳ không đồng nhất:** thẻ tổng (RM-001 … RM-010) là toàn thời gian, biểu đồ theo ngày (RM-011) theo cửa sổ. Tổng `by_day` chỉ bằng RM-001 khi mọi lượt nằm trong cửa sổ (Q-06).
- `date()` trong RM-011 là hàm của SQLite; đổi hệ quản trị CSDL phải viết lại.

### RM-012 · File xuất lịch sử (`GET /api/v1/history/export.csv`)

| Thuộc tính | Giá trị |
| --- | --- |
| Định nghĩa | Mỗi dòng là một biển đã phát hiện; lượt không có biển góp một dòng có `ten_bien = "(không phát hiện biển)"` |
| Cột (17) | `run_id`, `thoi_gian_utc`, `nguoi_dung`, `model`, `anh`, `loai`, `ma_bien`, `ten_bien`, `nhom`, `do_tin_cay`, `x1`, `y1`, `x2`, `y2`, `tin_cay` (`có` / `cần kiểm tra`), `phan_hoi`, `do_tre_ms` |
| Nguồn | `detection_runs` ⨝ `detection_items` ⨝ `users`; tên và nhóm biển từ danh mục |
| Bộ lọc | `model_id`, `kind`, `review_status`, `class_id`, `date_from`, `date_to` — cùng hàm `apply_filters` với `GET /history`. Lọc `class_id` chọn **lượt** có lớp đó, rồi xuất mọi biển của lượt |
| Phạm vi quyền | `history:export` — `user`: của mình; `admin`: toàn hệ thống (không có `mine`) |
| Múi giờ | UTC (`thoi_gian_utc`, ISO đến giây) |
| Định dạng | CSV UTF-8 có BOM, tên file `vntsr_history.csv`, sắp theo `run_id` tăng dần, không giới hạn số dòng |
| Đối soát | Số dòng = số biển + số lượt không có biển trong cùng bộ lọc; số `run_id` khác nhau = `total` của `GET /history` cùng bộ lọc |
| Test | `tests/api/test_history_stats_models.py::test_export_csv_respects_scope_and_has_bom` (BOM, phạm vi, tên cột; chưa kiểm số dòng, bộ lọc, dòng "không phát hiện biển") |

---

## Phần B — Kết quả nghiên cứu (`GET /api/v1/experiments/summary`, `GET /api/v1/experiments/dataset`)

### Quy ước chung cho RM-020 … RM-031

| Thuộc tính | Giá trị |
| --- | --- |
| Nguồn | File do pipeline sinh: `artifacts/reports/summary.json` (gom từ `eval/<model_id>/metrics_<split>.json`, `benchmark/*.json`, `run_meta.json`, `results.csv`) và `artifacts/reports/data/dataset_stats.json`. Backend trả **nguyên văn**, không tính lại (BR-EXP-01⊕) |
| Phạm vi quyền | `experiment:read` — mọi tài khoản đã đăng nhập, không có điều kiện theo dòng. Lưu ý: cùng file đọc được công khai qua `/reports/…` (PERMISSION_MATRIX P-1) |
| Kỳ | Không có kỳ; mỗi số gắn với một `model_id`, một `split` (`val` hoặc `test`) và một `data_hash` |
| Múi giờ | Các mốc `generated_at`, `evaluated_at`, `measured_at`, `started`, `finished` là **giờ máy cục bộ**, không kèm múi giờ, khác quy ước UTC của CSDL |
| Độ tươi | Bằng lần chạy `python -m ml.make_report` gần nhất (`summary.generated_at`) |
| Tập đánh giá | `val` 578 ảnh, `test` 622 ảnh (chia theo cảnh, seed 42). mAP chỉ tính trên các lớp **có nhãn trong tập đó** (`n_classes`) |
| Hiện trạng file (bản 01:03 ngày 2026-12-06) | 3 model: `E01_yolov8n_base`, `E02_yolov8n_noflip` (`fine-tuned`, `comparable = true`), `X01_ref_yolo11m_kaggle` (`external`). `recommended = E01_yolov8n_base`. Mọi model mới có số `val`; `test = null`, `latency = {}`, `deployment = []`, `leakage_study = null`; `direction_study` đã có |

### Bảng chỉ số

| RM | Trường trong `summary.json` | Định nghĩa | Công thức / cách tính | Nguồn code | Test đối soát |
| --- | --- | --- | --- | --- | --- |
| RM-020 | `dataset.*` (và toàn bộ `GET /experiments/dataset`) | Thống kê bộ dữ liệu: `n_images`, `n_boxes`, `n_classes`, `n_scenes`, `image_sizes`, `splits.<tập>.{images, boxes, scenes, class_boxes}`, `box_side_px`, `box_size_share`, `near_duplicate_pairs_across_splits`, `classes[]`, `classes_missing_in`, `validation.*`, `data_hash` | Đếm trực tiếp trên dữ liệu đã chia | `ml/prepare_data.py:main` | `tests/data/test_dataset.py::test_schema_and_counts`, `::test_manifest_hash_reproducible`, `::test_splits_disjoint_by_image_and_by_scene`, `::test_labels_valid_and_train_has_all_classes`, `::test_coco_annotations_match_yolo_labels` |
| RM-021 | `experiments[].val` / `.test` → `map50`, `map50_95`, `map75` | Độ chính xác trung bình theo chuẩn COCO | pycocotools `COCOeval(bbox)`; dự đoán lấy ở `conf = 0,001`, NMS IoU 0,7, tối đa 300 hộp / ảnh (`eval_settings` trong file đánh giá); trung bình trên các lớp có nhãn trong tập | `ml/evaluate.py:evaluate_model`; `ml/make_report.py:eval_block` | Chưa có test đầu-cuối (đề xuất: AP = 1 khi dự đoán trùng nhãn, AP = 0 khi rỗng) |
| RM-022 | `ap_small`, `ap_medium`, `ap_large`, `ar100` | AP theo cỡ vật thể và recall trung bình tối đa 100 hộp | Các thống kê tương ứng của `COCOeval`; cỡ theo diện tích hộp nhãn (ngưỡng mặc định của pycocotools: 32² và 96² pixel) | như trên | Chưa có |
| RM-023 | `precision`, `recall`, `f1`, `conf` | P / R / F1 **vi mô** tại điểm vận hành | Ghép tham lam theo điểm, **cùng lớp**, IoU ≥ 0,5; quét `conf` từ 0,05 đến 0,95 bước 0,05; `P = TP / số dự đoán ≥ conf`, `R = TP / số nhãn`, `F1 = 2PR / (P + R)`. `conf` vận hành = ngưỡng F1 tốt nhất trên **validation**; số đo của `test` dùng lại ngưỡng đó (ngoại lệ sai: xem F-06) | `ml/evaluate.py:match_same_class`, `evaluate_model` | `tests/unit/test_ml_core.py::test_match_same_class_greedy_by_score`, `::test_iou_matrix` (phần ghép cặp; chưa có test cho việc lấy ngưỡng từ validation) |
| RM-024 | `per_class.<model_id>.rows[]` → `ap50_95`, `ap50`, `precision`, `recall`, `n_gt` | Chất lượng theo từng lớp biển | AP theo lớp từ pycocotools; P / R theo lớp tại `conf` vận hành. Ưu tiên số của `test`, không có thì `val` (trường `split` cho biết) | `ml/evaluate.py:evaluate_model`; `ml/make_report.py:build` | Chưa có |
| RM-025 | (file `eval/<model_id>/confusion_<split>.npy` → hình `best_confusion_matrix.png`) | Ma trận nhầm lẫn 53 × 53 (52 lớp + nền) | Tại `conf` vận hành, IoU ≥ 0,5; hàng = lớp thật, cột = lớp dự đoán; có ô cho bỏ sót và báo nhầm | `ml/evaluate.py:confusion`; `ml/figures.py` | `tests/unit/test_ml_core.py::test_confusion_matrix_counts_misclass_miss_and_false_alarm` |
| RM-026 | `experiments[].latency.{gpu, gpu_fp16, cpu}` → `ms_mean`, `ms_p50`, `ms_p95`, `fps`, `hardware`; `size_mb`, `params_m`, `gflops` | Hiệu năng suy luận đo thật | Mặc định 200 ảnh, batch 1, `conf = 0,25`, IoU 0,7, sau 10 lượt khởi động; thời gian end-to-end của `engine.predict`; `fps = 1000 / ms_mean`; `size_mb` = dung lượng trọng số | `ml/benchmark.py:bench`, `model_complexity`, `size_mb` | Chưa có. Số chỉ có nghĩa khi máy rảnh lúc đo. **Hiện chưa có số** (`latency = {}`) |
| RM-027 | `experiments[].curves`, `experiments[].train` | Đường cong huấn luyện và thông tin run: `epochs_max`, `epochs_ran`, `best_epoch`, `duration_min`, `batch`, `seed`, `train_args`, `started`, `finished` | Đọc `results.csv` của run và `run_meta.json` | `ml/make_report.py:read_curves`, `build` | Chưa có |
| RM-028 | `recommended`, `selection_rule`, `findings[]`, `experiments[].comparable` | Model khuyến nghị và chênh lệch giữa thực nghiệm con – cha | `comparable` = `source = fine-tuned` **và** cách chia theo cảnh. Khuyến nghị: trong các model `comparable` có số validation, lấy `map50_95` validation cao nhất, ưu tiên nhóm có `latency.gpu.fps ≥ 30` nếu nhóm đó không rỗng (BR-ML-06⊕). `findings[].delta = map50_95(val, con) − map50_95(val, cha)`, làm tròn 4 chữ số | `ml/make_report.py:build` | Chưa có |
| RM-029 | `deployment[]` → `variant`, `format`, `device`, `precision`, `size_mb`, `ms_p50`, `ms_p95`, `fps`, `map50`, `map50_95` | So sánh các định dạng triển khai | Mỗi file benchmark một dòng; mAP lấy từ đánh giá của đúng biến thể đó (`test`, không có thì `val`), `null` nếu biến thể chưa được đánh giá | `ml/make_report.py:build`; `ml/export.py` | Chưa có. **Hiện rỗng** |
| RM-030 | `direction_study` → `models.<id>.{directional_map50_95, other_map50_95, mirror_swaps, mirror_swaps_total}`, `delta_directional`, `delta_other` | Nghiên cứu hướng (giả thuyết H1): tắt lật ngang có giúp các biển có hướng không | So model gốc với model `fliplr = 0`, trên validation. mAP nhóm = trung bình `ap50_95` của các lớp có mặt trong tập, chia theo cờ `directional` của danh mục. `mirror_swaps` = số lần nhầm giữa hai biển là ảnh gương (`cm[a, b] + cm[b, a]` từ ma trận nhầm lẫn tại ngưỡng vận hành). `delta = ablation − baseline` | `ml/make_report.py:direction_study` | Chưa có. Ghi chú trong file: một seed duy nhất, chênh lệch vài điểm % có thể nằm trong nhiễu |
| RM-031 | `leakage_study` → `scene_split`, `random_split` (mỗi bên: `model_id`, `val`, `test`, `near_duplicate_pairs`) | Nghiên cứu rò rỉ: cùng kiến trúc và siêu tham số, chỉ khác cách chia (theo cảnh so với ngẫu nhiên theo ảnh) | Mỗi model được chấm trên val / test của chính cách chia của nó; chỉ có khi tồn tại một run dùng cách chia ngẫu nhiên và run cha của nó | `ml/make_report.py:build` | Chưa có. **Hiện `null`** |

Khối `environment` của `summary.json` (phiên bản Python, torch, ultralytics, CPU, GPU, VRAM) là mô tả môi trường, không phải chỉ số.
Bản CSV cho khóa luận: `artifacts/reports/tables/model_comparison.csv` (25 cột, UTF-8 có BOM) sinh từ cùng dữ liệu với RM-021, 022, 023, 026, 027. Hình: `artifacts/reports/figures/*.png` kèm `figures_index.json`.

### Ghi chú diễn giải

- **Model `external` (X..)** được huấn luyện theo cách chia của tác giả gốc; ảnh val / test của dự án có thể đã nằm trong tập train của họ. Số của chúng chỉ để tham khảo (`comparable = false`, ghi trong `summary.notes`). Giao diện và khóa luận phải hiển thị cảnh báo này cạnh con số.
- **Hiện mới có số validation.** Khi `test = null`, giao diện không được trình bày số validation dưới nhãn "test"; kết luận cuối của khóa luận phải chờ số `test`.
- `registry.json → models[].metrics` (hiện ở `GET /models`) là bản sao của RM-021 … RM-023 cho từng model: số `test` nếu có, không thì `val`; trường `split` cho biết.
- `latency_eval_ms` trong file đánh giá chỉ để tham khảo (đo ở `conf = 0,001`); số độ trễ chính thức là RM-026.

## Tổng hợp khoảng trống đối soát

| Nhóm | Đã có test | Chưa có |
| --- | --- | --- |
| RM-001 … RM-006, RM-008, RM-009, RM-010 (số lượt), RM-011 | `test_RM_stats_reconcile_with_known_data`, `test_admin_stats_reconcile_with_independent_computation` | Lượt ngoài cửa sổ `days`; đối soát sau khi xoá lượt; hai giá trị trung bình của RM-010 |
| RM-007 | Chỉ `>= 2` | Bằng đúng `total` của `GET /admin/users` |
| RM-012 | BOM, phạm vi, tên cột | Số dòng, bộ lọc, dòng lượt không có biển, vô hiệu hoá ô công thức (F-03) |
| RM-020 | 5 test dữ liệu | — |
| RM-021 … RM-031 (trừ RM-025) | Chỉ các hàm con (IoU, ghép cặp) | Test cho `ml.make_report.build` trên bộ file giả: chọn khuyến nghị, loại model `external`, `delta`, truyền đúng số từ file đánh giá sang `summary.json` |

# Báo cáo bàn giao — Step 01 · 01-documentation-blueprint (VN-TSR)

**Trạng thái tổng:** DONE về phần tài liệu (18 file `docs/00` → `docs/17`); cổng chuyển step còn **1 tiêu chí chờ người dùng** (duyệt danh sách quyết định và giả định, mục 2 dòng 5).

- Ngày lập: 2026-12-06. Ảnh chụp mã nguồn mà bộ tài liệu phản ánh: **2026-12-06 01:01**, cập nhật bổ sung lúc **01:07** cho kết quả E02 (theo `artifacts/reports/summary.json` sinh lúc 01:03).
- Lưu ý quan trọng `[ĐÃ XÁC MINH]`: trong lúc step 01 được soạn, mã của các step sau (pipeline `ml/`, `vntsr/engines/`, `backend/app/`, `frontend/`, `tests/`) đã được viết song song và thay đổi nhiều lần. Vì vậy bộ tài liệu này **không** còn là "tài liệu trước khi viết code" mà là tài liệu đã đối chiếu với mã đang có; mọi chỗ mã khác với yêu cầu ban đầu được ghi thành chênh lệch (GAP) chứ không âm thầm sửa bên nào.
- Số liệu trong báo cáo chỉ lấy từ `artifacts/reports/summary.json` và `artifacts/reports/data/dataset_stats.json`. Mọi thứ chưa đo ghi `[CHƯA GIẢI QUYẾT]`.

## 1. Bảng hạng mục

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Sinh 18 tài liệu `docs/00` → `docs/17` | DONE | 18 file, tổng 3.107 dòng, file ngắn nhất 90 dòng (`wc -l`); bảng kiểm kê ở mục 3 |
| Đối chiếu tài liệu với mã đang có | DONE | `docs/09` mục 1 (ảnh chụp 01:01); `docs/13` viết lại theo `backend/app/` và `docs/api/openapi.json` |
| Kiểm tra chéo (`docs-consistency-review`) | DONE | Script kiểm tra: 0 link hỏng, 0 placeholder, 48 yêu cầu đều có TC, 6 khối Mermaid qua kiểm tra tĩnh; bảng lỗi ở mục 4 |
| Nghiên cứu và xác minh nguồn | DONE (có nguồn chưa xác minh được, đã gắn nhãn) | `docs/03`: 35 nguồn R-01 … R-35, mỗi nguồn có trạng thái xác minh; danh sách chưa xác minh ở mục 7 |
| ADR | DONE | `docs/16`: 19 ADR (ADR-001 … ADR-019) |
| `README.md` gốc của dự án | NOT APPLICABLE | Người điều phối chỉ định để lại cho step 08 |
| Chạy lại bộ test | NOT APPLICABLE (ngoài phạm vi, GPU đang bận) | Chỉ chạy `pytest --collect-only`: thu được 78 test; việc 78 test đều qua là thông tin từ người điều phối, tôi **không** tự chạy lại |
| Người dùng duyệt quyết định và giả định | BLOCKED (chờ người dùng) | Danh sách ở mục 8 và `docs/17` mục 14 |

## 2. Tiêu chí qua step (exit gate của step 01)

| # | Tiêu chí | Kết quả | Bằng chứng |
| :---: | --- | --- | --- |
| 1 | Đủ 18 file trong `docs/`, không file nào rỗng, không còn placeholder `[PROJECT_...]` | ĐẠT | Kiểm kê 18/18; không file nào dưới 90 dòng; tìm `[PROJECT_`, `TODO`, `TBD` trong 18 file không có kết quả |
| 2 | Mọi yêu cầu có ID `FR-xxx` / `NFR-xxx` và tiêu chí nghiệm thu đo được | ĐẠT | `docs/01`: 33 FR + 15 NFR = 48 mã; mỗi mã có tiêu chí nghiệm thu và một TC trong bảng truy vết; không FR web nào thiếu endpoint trong `docs/13` |
| 3 | Bảng lỗi không nhất quán không còn lỗi `Critical` ở trạng thái OPEN | ĐẠT | Mục 4: 0 Critical OPEN; còn 4 dòng Major OPEN cần quyết định của người dùng |
| 4 | Mọi nguồn tham khảo có trạng thái xác minh, không có nguồn bịa | ĐẠT | `docs/03`: 35 nguồn đều có cột trạng thái; nguồn không mở được ghi rõ là chưa xác minh (mục 7), không điền nội dung thay |
| 5 | Người dùng đã duyệt danh sách quyết định và giả định quan trọng | CHƯA ĐẠT | Không hỏi lại người dùng theo chỉ định; các câu hỏi mở đã có mặc định và nằm ở `docs/01` mục 11, `docs/17` mục 14 |

## 3. Kiểm kê 18 file

| File | Dòng | Ghi chú |
| --- | :---: | --- |
| `docs/00_project_overview.md` | 123 | Mục tiêu, phạm vi, trạng thái các step |
| `docs/01_requirements.md` | 184 | 33 FR, 15 NFR, bảng truy vết FR → TC, 7 câu hỏi mở |
| `docs/02_feasibility_study.md` | 96 | Khả thi, rủi ro, tiêu chí dừng |
| `docs/03_research_and_references.md` | 129 | 35 nguồn có trạng thái xác minh |
| `docs/04_system_architecture.md` | 273 | 4 sơ đồ Mermaid; ERD 5 bảng theo mã |
| `docs/05_ai_model_design.md` | 184 | Ma trận E01 – E11, X01, giả thuyết H1 – H4 |
| `docs/06_dataset_and_data_pipeline.md` | 228 | VNTS, chia theo cảnh, chống rò rỉ |
| `docs/07_experiment_and_evaluation.md` | 240 | Giao thức đo theo mã, kết quả đã có, quy tắc chọn model |
| `docs/08_environment_and_setup.md` | 162 | Phiên bản thật, lệnh PowerShell / bash |
| `docs/09_codebase_structure.md` | 188 | Ảnh chụp mã nguồn, cây thư mục, quy tắc import |
| `docs/10_implementation_roadmap.md` | 157 | M0 – M8, Definition of Done |
| `docs/11_testing_strategy.md` | 135 | Kiểm kê 78 test, khoảng trống kiểm thử |
| `docs/12_deployment_and_mlops.md` | 107 | Demo cục bộ, versioning, rollback |
| `docs/13_api_and_interface_contracts.md` | 295 | Hợp đồng API theo mã; GAP-01 … GAP-12 |
| `docs/14_security_privacy_and_responsible_ai.md` | 146 | Bảo mật theo mã, license, điểm hở |
| `docs/15_troubleshooting_and_operations.md` | 90 | Triệu chứng → nguyên nhân → khắc phục |
| `docs/16_architecture_decision_records.md` | 214 | 19 ADR |
| `docs/17_project_readiness_checklist.md` | 156 | Trạng thái từng hạng mục kèm bằng chứng |

## 4. Bảng lỗi không nhất quán

Mức độ là đánh giá của người soạn tài liệu.

| ID | Tài liệu | Mô tả mâu thuẫn | Mức độ | Cách xử lý | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| C-01 | 06, 15 ↔ `dataset_stats.json` | Tỉ lệ kích thước hộp ghi hai giá trị khác nhau (58,1% so với 46,7%) | Major | Giữ 46,7% nhỏ / 45,2% trung bình / 8,1% lớn theo `dataset_stats.json`; bỏ mọi ghi chú và cột quy đổi | FIXED |
| C-02 | 03, 05, 07, 14, 16 ↔ `ml/configs/external_models.yaml` | Mô hình tham chiếu được mô tả là YOLO11n / YOLO11s; thực tế là YOLO11m (`X01_ref_yolo11m_kaggle`) | Major | Sửa toàn bộ theo cấu hình; notebook thứ hai ghi "không dùng" | FIXED |
| C-03 | 05, 07 ↔ `ml/configs/experiments.yaml` | Ngân sách E07, E10 và độ phân giải E08 trong tài liệu khác cấu hình hiện tại | Major | Cập nhật (E07 20 epoch, E10 40 epoch, E08 540 / 960); thêm ADR-017 và bảng yếu tố gây nhiễu ở `docs/07` | FIXED |
| C-04 | 05, 07, 09 ↔ mã | Thiếu E11 (chia ngẫu nhiên), giả thuyết H4, `ml/ensemble.py`, `ml/finalize.py` | Major | Bổ sung; thêm ADR-019 | FIXED |
| C-05 | 13 ↔ `backend/app/` | Hợp đồng API đề xuất ban đầu khác mã (đường dẫn, mã lỗi, WebSocket) | Major | Viết lại `docs/13` theo mã; phần còn lệch với yêu cầu ghi thành GAP | FIXED |
| C-06 | 04, 12 ↔ `backend/app/models.py` | Tên bảng `detections`, `models` không tồn tại trong mã | Minor | Đổi thành `detection_runs`, `detection_items`, `model_settings`; registry là file JSON (ADR-015) | FIXED |
| C-07 | 14, 16 ↔ mã | Tài liệu đề xuất Argon2; mã dùng `bcrypt` | Minor | Cập nhật, ghi trong ADR-010 | FIXED |
| C-08 | 07 | Mã hình H1 – H8 trùng với mã giả thuyết H1 – H4 | Minor | Đổi mã hình thành F1 – F8 | FIXED |
| C-09 | 01 ↔ 11, 13 | Một số yêu cầu chưa có TC; mã có chức năng chưa có FR (audit log, cờ tin cậy, phản hồi đúng / sai, xuất CSV) | Major | Thêm FR-014, FR-033, FR-034, FR-063 và các TC tương ứng | FIXED |
| C-10 | 04, 09, 12 | Trạng thái `frontend/` ghi "Kế hoạch" trong khi thư mục đã có mã | Minor | Sửa thành "có một phần, chưa build" | FIXED |
| C-11 | 05, 07, 09, 17 ↔ `summary.json` | Tài liệu ghi E02 chưa có đánh giá; `summary.json` (01:03) đã có | Minor | Thêm số của E02 và khối `direction_study` vào `docs/07` | FIXED |
| C-12 | 01 ↔ mã | GAP-01, 02, 05, 10: so sánh model không cô lập lỗi từng model; chưa có endpoint video (FR-051); token 720 phút cùng khóa bí mật và mật khẩu mặc định; `/reports` công khai và token WebSocket nằm trong query string | Major | Cần quyết định sửa mã hay sửa yêu cầu | OPEN |
| C-13 | 01 ↔ mã | GAP-03, 04, 06, 07, 08, 09, 12 (chi tiết ở `docs/13` mục 9) | Minor | Như trên | OPEN |
| C-14 | 03, 14 ↔ thực tế | X01 đã được tích hợp và là model mặc định khi registry chỉ có nó, trong khi license notebook chưa xác minh | Major | Xác minh license trước khi đưa trọng số vào gói nộp (ADR-006) | OPEN |
| C-15 | 01 ↔ `summary.json` | NFR-001 đặt mục tiêu trên **test** (mAP@0.5 ≥ 0,60; mAP@0.5:0.95 ≥ 0,40) là `[GIẢ ĐỊNH]`; chưa có số đo test nào | Major | Chốt lại ngưỡng sau khi có đủ kết quả val; đo test một lần khi đã chốt model | OPEN |
| C-16 | `PIPELINE_STATE.md` ↔ mã | Xem mục 6 (file này ngoài phạm vi sửa của step 01) | Major | Người điều phối cập nhật | OPEN |

Không có dòng `Critical` nào ở trạng thái OPEN.

## 5. Kết quả thực nghiệm đã trích vào tài liệu

Nguồn: `artifacts/reports/summary.json` (sinh lúc 2026-12-06 01:03), tập **val** của dự án (578 ảnh, 44 lớp có mẫu), làm tròn 3 chữ số.

| Model | mAP@0.5 | mAP@0.5:0.95 | Ghi chú |
| --- | :---: | :---: | --- |
| E01 YOLOv8n (baseline) | 0,596 | 0,459 | 50 epoch chạy, tốt nhất ở epoch 35 |
| E02 YOLOv8n `fliplr=0` | 0,598 | 0,453 | 58 epoch chạy, tốt nhất ở epoch 43 |
| X01 YOLO11m (tham chiếu của bên thứ ba) | 0,969 | 0,717 | **Không dùng để so sánh công bằng**: ảnh val / test của dự án có thể nằm trong tập train của tác giả |

- H1 (tắt lật ngang): nhóm 13 lớp có hướng tăng 0,017, nhóm 31 lớp còn lại giảm 0,016, toàn bộ giảm 0,006 (mAP@0.5:0.95, một seed). **Chưa kết luận được** `[CHƯA GIẢI QUYẾT]`.
- Kết quả trên test, benchmark độ trễ / FPS, export ONNX / OpenVINO / TensorRT, thực nghiệm rò rỉ E11, E03 – E10: **chưa có** `[CHƯA GIẢI QUYẾT]`.

## 6. Mâu thuẫn giữa `PIPELINE_STATE.md` và mã nguồn

1. Ma trận trong STATE là E01 – E10; mã có thêm `E11_yolov8n_randsplit`, giả thuyết H4 và biến thể dữ liệu `data/processed/vnts_random`.
2. `ml/ensemble.py` (WBF) và `ml/finalize.py` không có trong STATE.
3. Mục "Việc kế tiếp" của STATE (viết `train_frcnn`, `evaluate`, engine) đã cũ: các file này đã tồn tại.
4. Mô hình tham chiếu thực tế là YOLO11m (`X01_ref_yolo11m_kaggle`), không phải YOLO11n / YOLO11s; notebook thứ hai không có trọng số nên không dùng. Trọng số được tích hợp trước khi xác minh license.
5. Ngân sách đổi giữa chừng: E07 còn 20 epoch, E10 còn 40 epoch, E08 chạy ở 540 / 960 (ngang nhóm 960 chứ không ngang run cha E02). Tham số của từng run phải đọc từ `run_meta.json` của chính run đó.
6. Thứ tự hàng đợi khác E01 → E10 (`queue.txt`: E01, E02, E04, E11, E03, E05, E09, E08, E06, E10, E07).
7. `run_meta.json` của E01, E02 có `git_commit: null` (chạy trước commit `ce5a7bc`).
8. STATE không nhắc tới các cặp ảnh gần trùng giữa các split (30 / 12 / 10 cặp) và việc 487 / 622 ảnh test của dự án nằm trong danh sách train của tác giả bộ dữ liệu.
9. Các lựa chọn backend trong mã không có trong bản tóm tắt quyết định của STATE: `bcrypt`, token 720 phút, WebSocket cho webcam, registry dạng file JSON, tối đa 3 model nạp cùng lúc, ngưỡng 30 FPS khi chọn model, ngưỡng tin cậy 0,60, mật khẩu mẫu cho tài khoản seed.
10. Mã và test tham chiếu các mã `BR-xxx` nhưng chưa có tài liệu định nghĩa (`docs/business/` trống); test chưa gắn mã TC.
11. Giới hạn trang khóa luận: 60 trang ± 10% (biểu mẫu mới) so với 60 – 70 trang (văn bản cũ).
12. `requirements.txt` để `pyyaml`, `pycocotools` không ghim phiên bản.

## 7. Nguồn chưa xác minh được

Các nguồn sau không mở được nội dung đầy đủ hoặc chỉ thấy qua kết quả tìm kiếm; trong `docs/03` đều ghi rõ trạng thái này:

- Trang Kaggle của VNTS (nội dung và license; chỉ đọc được tiêu đề) và hai notebook Kaggle (nội dung, license).
- R-30 (ICTC 2024), R-31 (FDSE 2019), R-35 (TT100K, CVPR 2016), trang CVPR 2024 của RT-DETR, TSD-YOLO (IET 2024), Zalo AI Challenge 2020, GTSRB / GTSDB.
- Văn bản chính thức QCVN 41:2024 / Thông tư 51/2024/TT-BGTVT.
- Trang định nghĩa chính thức AP small / medium / large của COCO.
- Tài liệu React / Tailwind / Recharts; văn bản license của torchvision / PyTorch.

## 8. Giả định còn mở và quyết định chờ xác nhận

- Hạn nộp và lịch bảo vệ `[CHƯA GIẢI QUYẾT]`: lộ trình lập theo công sức.
- License notebook của X01 `[CHƯA GIẢI QUYẾT]`: mặc định chỉ chạy cục bộ, hiển thị tách riêng kèm cảnh báo.
- Ngưỡng NFR-001 `[GIẢ ĐỊNH]`: chốt lại sau khi có đủ kết quả val.
- Token 720 phút, mật khẩu mẫu của tài khoản seed, ngưỡng tin cậy 0,60, ngưỡng 30 FPS `[GIẢ ĐỊNH]`: chấp nhận cho demo cục bộ.
- FR-051 (video) `[CHƯA GIẢI QUYẾT]`: giữ mức Should, quyết định ở step 06.
- Giới hạn trang khóa luận `[CHƯA GIẢI QUYẾT]`: mặc định 60 trang ± 10%.
- Quyết định cho từng GAP-01 … GAP-12; duyệt các ADR ghi "Accepted theo mã" (007, 010, 011, 013, 015, 016, 018, 019).

## 9. Phần chưa kiểm chứng

- Không tự chạy bộ test (chỉ đếm 78 test bằng `--collect-only`).
- Sơ đồ Mermaid mới qua kiểm tra tĩnh, chưa render.
- `ml/figures.py`, `ml/finalize.py`, `ml/ensemble.py` và mã `frontend/` mới đọc phần mô tả đầu file / cấu trúc thư mục, chưa đọc hết.
- Mã tiếp tục thay đổi sau ảnh chụp (commit `35bd340` lúc 01:04); các thay đổi sau 01:07 chưa được phản ánh.

## 10. Thông tin bàn giao

- **File đã tạo / sửa:** 18 file `docs/00_*.md` … `docs/17_*.md` và báo cáo này. Không sửa mã, `PIPELINE_STATE.md`, `data/`, `artifacts/`; không commit; không cài gói; không chạy lệnh dùng GPU.
- **Lệnh để tự kiểm tra lại** (bash, chạy ở thư mục gốc dự án):

  ```bash
  ls docs/[01][0-9]_*.md | wc -l                      # mong đợi 18
  wc -l docs/[01][0-9]_*.md                           # không file nào rỗng
  grep -n "\[PROJECT_" docs/[01][0-9]_*.md            # mong đợi không có kết quả
  grep -o "N\?FR-[0-9]\{3\}" docs/01_requirements.md | sort -u | wc -l   # mong đợi 48
  grep -c "^## ADR-[0-9]\{3\}" docs/16_architecture_decision_records.md   # mong đợi 19
  python -m pytest --collect-only -q                  # mong đợi 78 test, không dùng GPU
  ```

- **Skills đã dùng:** `engineering-guardrails` (toàn phiên), `requirements-engineering` (docs 00 – 02), `technical-research-verification` (docs 03, 05, 06, 08), `docs-consistency-review` (kiểm tra chéo cuối step).
- **Bước tiếp theo đề xuất:** (1) người dùng duyệt mục 8; (2) người điều phối cập nhật `PIPELINE_STATE.md` theo mục 6; (3) commit cục bộ bộ `docs/`; (4) step 02 dùng `docs/04`, `docs/13`, `docs/16` làm đầu vào; khi hàng đợi thực nghiệm xong, cập nhật lại bảng kết quả ở `docs/07` mục 1 từ `summary.json`.

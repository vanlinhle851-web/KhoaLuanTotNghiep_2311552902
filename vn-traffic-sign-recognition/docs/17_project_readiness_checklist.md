# 17 · Checklist sẵn sàng của dự án

> Step 01 · Cập nhật: 2026-12-06 · Skill: `docs-consistency-review` · **Rà lại ở step 07 (QA-01, HEAD `6d40ae8`)**: các dòng có trỏ tới [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) là trạng thái mới nhất.
>
> Trạng thái: `NOT STARTED` · `IN PROGRESS` · `BLOCKED` (kèm lý do) · `DONE` (kèm bằng chứng kiểm tra lại được) · `NOT APPLICABLE` (kèm lý do). Không đánh dấu `DONE` khi chưa có bằng chứng.
>
> Mọi trạng thái lấy theo **ảnh chụp mã nguồn 2026-12-06 01:01** ([docs/09](09_codebase_structure.md#1-hiện-trạng-mã-nguồn)). Mã của các step sau được viết song song với bộ tài liệu nên bảng này cần được rà lại khi bắt đầu mỗi step.

## 1. Yêu cầu

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Bài toán, Input/Output được định nghĩa | DONE | [docs/01](01_requirements.md) mục 2 |
| FR/NFR có mã và tiêu chí nghiệm thu | DONE | [docs/01](01_requirements.md) mục 5, 6: 33 FR (FR-001 … FR-090), 15 NFR (NFR-001 … NFR-015) |
| Phạm vi trong / ngoài | DONE | [docs/00](00_project_overview.md) mục 6 |
| Đối chiếu yêu cầu với mã đã có | IN PROGRESS | 12 chênh lệch GAP-01 … GAP-12 ở [docs/13](13_api_and_interface_contracts.md#9-chênh-lệch-giữa-mã-hiện-có-và-yêu-cầu), chờ quyết định sửa mã hay sửa yêu cầu |
| Ngưỡng hiệu năng mô hình được chốt | IN PROGRESS | Đang là mục tiêu `[GIẢ ĐỊNH]`; baseline E01 đã có số trên val, cần người dùng chốt lại NFR-001 |
| Người dùng duyệt quyết định và giả định | IN PROGRESS | Chờ duyệt danh sách trong báo cáo bàn giao step 01 |
| Hạn nộp, lịch bảo vệ | BLOCKED | Chưa được cung cấp |

## 2. Dữ liệu

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Dữ liệu gốc đã tải và giữ nguyên | DONE | `data/raw/vnts/archive/` (ảnh, nhãn, `classes.txt`, `split_dataset/`) |
| Xác thực ảnh và nhãn | DONE | `dataset_stats.json`: 0 ảnh hỏng, 0 lỗi nhãn, 0 trùng tuyệt đối |
| Chia theo cảnh có phân tầng | DONE | `manifest.json`, `dataset_stats.json`: 2.016 / 578 / 622; `data_hash 83fba409…` |
| Annotation COCO cho bộ đánh giá | DONE | `data/processed/vnts/annotations_{train,val,test}.json` |
| Biến thể chia ngẫu nhiên cho nghiên cứu rò rỉ (E11) | DONE | `data/processed/vnts_random/`, `artifacts/reports/data_random/dataset_stats.json` (2.001 / 598 / 617) |
| Rà soát cặp gần trùng giữa các tập | NOT STARTED | Còn 12 cặp train~test cần xem bằng mắt |
| Data test tự động | DONE | `tests/data/test_dataset.py` (5 test) pass trên `data/processed/vnts` thật — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2 |
| Minh chứng license CC BY-SA 4.0 từ trang Kaggle | NOT STARTED | Trang không đọc được bằng công cụ tự động; cần chụp màn hình |
| Đối chiếu mã biển với QCVN 41:2024 | NOT STARTED | [docs/06](06_dataset_and_data_pipeline.md) mục 3 |

## 3. Nghiên cứu

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Danh mục tham khảo có trạng thái xác minh | DONE | [docs/03](03_research_and_references.md) mục 5: 35 mục, ghi rõ mục nào cần xác minh |
| So sánh hướng tiếp cận và ứng viên | DONE | [docs/03](03_research_and_references.md) mục 2, 4 |
| License của dữ liệu, mã, trọng số | IN PROGRESS | Ultralytics và CC BY-SA đã đọc; license notebook của mô hình tham chiếu X01 và trọng số torchvision chưa xác minh |
| Nguồn còn "cần xác minh" được xử lý | NOT STARTED | R-30, R-31, R-35 và bảng 5.6 của docs/03 |
| Đủ tài liệu trong 5 năm cho Chương 2 | IN PROGRESS | 11 mục có năm công bố từ 2021 trở đi (R-07, R-08, R-09, R-10, R-24, R-28, R-29, R-30, R-32, R-33, R-34), chưa tính tài liệu web; cần bổ sung khi viết khóa luận |

## 4. Kiến trúc

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Kiến trúc tổng thể, luồng dữ liệu, luồng suy luận | DONE | [docs/04](04_system_architecture.md), đã đối chiếu với mã backend và pipeline |
| Mô hình dữ liệu | DONE (theo mã) | ERD ở [docs/04](04_system_architecture.md) mục 7 khớp `backend/app/models.py` (5 bảng); chưa có migration |
| Thiết kế chi tiết từng module (sơ đồ tuần tự, quy tắc nghiệp vụ BR) | NOT STARTED | Step 02, step 06; `docs/business/modules/` còn trống |
| ADR cho quyết định lớn | IN PROGRESS | [docs/16](16_architecture_decision_records.md): 19 ADR; 8 ADR `Accepted theo mã` chưa có người duyệt tường minh (007, 010, 011, 013, 015, 016, 018, 019); còn mở: license ở ADR-006, thời hạn token ở ADR-011, ngưỡng ở ADR-016 và ADR-018 |
| Hợp đồng API | DONE (theo mã) | [docs/13](13_api_and_interface_contracts.md) khớp `docs/api/openapi.json` (21 thao tác) và kênh WebSocket |

## 5. Môi trường

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Phiên bản Python, torch, ultralytics, GPU được xác minh | DONE | `run_meta.json`; `pip list`; `nvidia-smi` (driver 610.62) |
| File dependency ghim phiên bản | DONE (còn `pyyaml`, `pycocotools` chưa ghim) | Cài venv sạch theo `requirements.txt` → 182 passed, 1 skipped — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2; lỗ hổng đã biết của bản ghim: S-02 (chờ duyệt nâng cấp) |
| `.env.example` | DONE | File ở thư mục gốc; nội dung ở [docs/08](08_environment_and_setup.md) mục 8 |
| Môi trường ảo, `pip check` sạch | IN PROGRESS | venv sạch dùng được; môi trường dev cài lẫn 3 gói OpenCV (S-13, chờ duyệt gỡ) — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4 |
| ONNX Runtime GPU, OpenVINO, TensorRT chạy được | NOT STARTED | Mới xác minh là đã cài; chưa có lần export nào |
| Môi trường frontend | DONE | `npm run build` (tsc + vite) thành công; `npm audit`: S-04 (nâng major chờ duyệt) — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4 |

## 6. Mô hình

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Thiết kế mô hình, baseline, ứng viên | DONE | [docs/05](05_ai_model_design.md); `ml/configs/experiments.yaml` (E01 … E11) |
| Trọng số pretrained | DONE | 6 / 6 file Ultralytics trong `artifacts/pretrained/`; trọng số torchvision tự tải khi chạy E08 |
| Pipeline huấn luyện Ultralytics | DONE | E01, E02 có `run_meta.json` với `status: done` |
| Pipeline huấn luyện Faster R-CNN | IN PROGRESS | `ml/train_frcnn.py` có; chưa có bằng chứng smoke run E08 |
| Lớp engine suy luận | DONE (chưa có test riêng) | `vntsr/engines/`; đã dùng để đánh giá E01 và X01 |
| Mô hình tham chiếu Kaggle | IN PROGRESS | `X01_ref_yolo11m_kaggle` đã tích hợp và đánh giá trên val; license notebook `[CHƯA GIẢI QUYẾT]` |

## 7. Thực nghiệm

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Kế hoạch thực nghiệm và giao thức đo | DONE | [docs/07](07_experiment_and_evaluation.md) |
| Baseline E01 | DONE (huấn luyện + đánh giá val) | `artifacts/reports/summary.json`: mAP@0.5 = 0,596, mAP@0.5:0.95 = 0,459 trên val; còn đối chiếu với số của Ultralytics |
| E02 | DONE (huấn luyện + đánh giá val) | `artifacts/reports/summary.json` (01:03): mAP@0.5 = 0,598, mAP@0.5:0.95 = 0,453 trên val; H1 chưa kết luận được (một seed, xem [docs/07](07_experiment_and_evaluation.md#1-trạng-thái-và-nguyên-tắc)) |
| E03 – E11 | IN PROGRESS | E04, E11 xong (E11: val mAP@0.5:0.95 = 0,7218, xác nhận H4); E03 đang chạy; E05, E09, E08, E06, E10, E07 trong `queue.txt` |
| Bộ đánh giá thống nhất | DONE (chưa có test đơn vị chứng minh AP = 1 / AP = 0) | `ml/evaluate.py`; `artifacts/reports/eval/` |
| Đánh giá trên test | NOT STARTED | Chỉ sau khi chốt model |
| Benchmark triển khai | NOT STARTED | `ml/export.py`, `ml/benchmark.py` có mã; `artifacts/reports/benchmark/` chưa tồn tại |
| Bảng và hình cho khóa luận | IN PROGRESS | `summary.json`, `tables/model_comparison.csv`, 8 hình trong `figures/`; sẽ đầy đủ khi các run xong |

## 8. Codebase

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Cấu trúc thư mục được ghi lại | DONE | [docs/09](09_codebase_structure.md) |
| Lõi `vntsr` | DONE | `vntsr/catalog.py`, `vntsr/data/signs.json`, `vntsr/engines/` |
| Pipeline `ml` | DONE (phần đã chạy); IN PROGRESS (export, benchmark, finalize, ensemble chưa chạy) | [docs/09](09_codebase_structure.md) mục 4 |
| Backend | DONE | 8 module DONE ở step 06; QA-01 sửa thêm S-05 … S-08 — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4 |
| Frontend | DONE | Build được; E2E 14 passed trên backend tạm — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2 |
| Commit git | DONE (cục bộ) | Mọi thay đổi đã commit cục bộ trên `master`; chưa push (chưa được cấp quyền) |

## 9. Testing

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Chiến lược kiểm thử và bảng truy vết | DONE | [docs/11](11_testing_strategy.md); ma trận thật: [quality-gate-2026-12-06-traceability.md](reports/quality-gate-2026-12-06-traceability.md) (48/48 mã) |
| Test tự động | DONE | 196 test (unit 43, API 134, data 5, E2E 14); venv sạch 182 passed + 1 skipped; E2E 14 passed — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2 |
| Độ phủ lõi ≥ 70 % (NFR-011) | DONE | `backend/app` + `vntsr` 91,1 % — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2 |
| `ruff check .` sạch | DONE | [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2 |
| Must FR/NFR có bằng chứng | IN PROGRESS | 18/32 PASS (NFR-013 chuyển FAIL → PASS sau DOC-01: chân trang UI có test E2E, `README.md`, `LICENSE`); NOT TESTED FR-004, FR-006; NFR-009 còn PARTIAL chỉ vì chưa thử ngắt mạng thật (script một lệnh đã có, OPS-01) — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §3 |
| Hồi quy model trên tập test | NOT STARTED | Chờ `ml.finalize` và ML-04 — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §6 |
| Test flaky | IN PROGRESS | E2E treo 1/6 lần chạy đủ bộ (mở trình duyệt), chưa tái hiện — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §2 |
| Kiểm tra chéo tài liệu | DONE | Báo cáo `docs/pipeline/reports/step-01-documentation-blueprint.md` |

## 10. Deployment

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Kế hoạch đóng gói, rollback, sao lưu | DONE | [docs/12](12_deployment_and_mlops.md) |
| Backend khởi động được | DONE | `/health` 200 sau 9,41 / 10,49 / 10,01 s, nhận diện thật khi chặn Internet (NFR-009) — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §5 |
| Script khởi động một lệnh | DONE | `scripts\start.cmd` (OPS-01): sẵn sàng sau 10,15 / 10,50 / 10,06 s (script tự đo), 15,8 / 15,8 / 14,9 s tính từ lúc gõ lệnh; chống chạy trùng đã thử — [VPS_OPERATIONS](deployment/VPS_OPERATIONS.md) A2 |
| Diễn tập rollback mã + khôi phục backup | DONE (máy demo) | `git worktree` về `fe97b09` rồi về HEAD: 400 → 413 chứng minh đổi mã thật; `backup_db.py` backup/verify/restore khôi phục tài khoản bị xoá — [VPS_OPERATIONS](deployment/VPS_OPERATIONS.md) A4 |
| Triển khai server | NOT STARTED (có tài liệu đề xuất) | Chưa có VPS/quyền. Đã có `deploy/` (systemd, Nginx, timer sao lưu, `install_ubuntu.sh` dry-run mặc định) và [VPS_OPERATIONS](deployment/VPS_OPERATIONS.md) phần B; chặn bởi quyết định giấy phép AGPL-3.0 khi phục vụ qua mạng |
| Đẩy lên GitHub | NOT APPLICABLE | Chưa được cấp quyền; chỉ làm cục bộ |
| Sao lưu `artifacts/models/`, `artifacts/experiments/` | NOT STARTED | Nên làm ngay sau đợt huấn luyện đầu |

## 11. Bảo mật

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Phân tích rủi ro và ma trận quyền | DONE | [docs/14](14_security_privacy_and_responsible_ai.md) |
| `.gitignore` chặn secrets, dữ liệu, trọng số | DONE | `.gitignore` có `.env`, `*.pt`, `artifacts/external/`, `artifacts/pretrained/`, `backend/storage/` (đọc file lúc 01:07) |
| Xác thực, phân quyền, kiểm soát upload | DONE | JWT (S-05), upload theo nội dung + chống bom giải nén (S-06), giới hạn thân request trước xác thực (S-07) đã sửa có test — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4 |
| Quét secrets (code + lịch sử git) | DONE | 21 commit, không có secret thật — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4 S-01 |
| Quét lỗ hổng dependency | DONE (còn việc) | Python S-02 High, S-03 Low; npm S-04 Medium — nâng cấp chờ duyệt |
| OWASP API Top 10 | DONE | Từng mục có kết quả — [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4 |
| Rà soát bảo mật độc lập | DONE (step 07) | [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md) §4; còn mở S-02, S-03, S-04, S-09 … S-14 |
| Quyết định license mã nguồn dự án | NOT STARTED | Step 08 |

## 12. Tài liệu

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| 18 file `docs/00` – `docs/17` | DONE | Liệt kê thư mục `docs/`; kết quả kiểm kê trong báo cáo bàn giao |
| README gốc | DONE | `README.md` + `LICENSE` + `assets/` (DOC-01, step 08): số liệu lấy từ `artifacts/reports/summary.json`; 3 SVG và 5 sơ đồ Mermaid đã render kiểm tra; làm theo mục cài đặt bước 5 chạy được backend + giao diện (2026-12-06). Chưa đẩy lên GitHub (chưa có quyền) |
| Tài liệu AI (`docs/ai/`) | IN PROGRESS | Có `DATA_CARD.md`, `EXPERIMENT_LOG.md`, `ERROR_ANALYSIS.md`; còn EVALUATION_REPORT, MODEL_CARD, REGRESSION_THRESHOLDS (ML-04) |
| Tài liệu nghiệp vụ (`docs/business/`) | DONE | 10 file + 8 đặc tả module `docs/business/modules/MOD-01 … MOD-08`; BR-DET-01 cập nhật ở QA-01 |
| Đồng bộ PIPELINE_STATE với mã | IN PROGRESS | Tỉ lệ kích thước hộp đã được người điều phối sửa; còn thiếu E11, `ml/ensemble.py`, mô hình tham chiếu X01 và các điều chỉnh ngân sách trong bản tóm tắt quyết định |

## 13. Nghiệm thu

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| Tiêu chí nghiệm thu định lượng | DONE | [docs/01](01_requirements.md), [docs/07](07_experiment_and_evaluation.md) mục 17 |
| Đối chiếu FR/NFR với kết quả thực tế | DONE (tạm thời) | [quality gate 2026-12-06](reports/quality-gate-2026-12-06.md): NO-GO tạm thời, điều kiện GO ở §8 |
| Gói nộp khóa luận (mã, dữ liệu gốc, trọng số, số liệu) | IN PROGRESS | `scripts/package_submission.py` (THS-01) đã dựng gói và tái lập được `data_hash`; dựng lại sau khi hàng đợi xong |

## 14. Xác nhận cần có từ người dùng hoặc người điều phối

- [ ] Quyết định cho từng chênh lệch GAP-01 … GAP-12 (sửa mã hay sửa yêu cầu).
- [ ] Duyệt các ADR `Accepted theo mã` (007, 010, 011, 013, 015, 016, 018, 019).
- [ ] Xác minh license notebook của X01 trước khi đưa trọng số vào gói nộp (ADR-006).
- [ ] Chốt lại ngưỡng NFR-001 sau baseline E01.
- [ ] Chấp nhận hay đổi: token 720 phút, mật khẩu mẫu của tài khoản seed, ngưỡng tin cậy 0,60, ngưỡng 30 FPS.
- [ ] Cập nhật PIPELINE_STATE cho khớp mã (E11, ensemble, X01, ngân sách E07 / E08 / E10).
- [x] Commit bộ docs/00–17 (cục bộ).
- [ ] Duyệt nâng cấp web stack (S-02): fastapi 0.165.2, starlette 1.10.0, python-multipart 0.0.34, PyJWT 2.15.0, anyio 4.16.0, urllib3 2.8.0, certifi 2026.11.20 — đã chạy thử 182 passed.
- [ ] Duyệt nâng cấp major npm (S-04) và gỡ gói OpenCV thừa trong môi trường dev (S-13).
- [ ] Chọn license dự án tương thích AGPL-3.0 (Ultralytics). Ghi công VNTS / Ultralytics / torchvision / X01 đã làm (DOC-01); `LICENSE` hiện là All Rights Reserved cho phần tác giả viết + liệt kê giấy phép bên thứ ba. Còn chờ quyết: có chuyển sang AGPL-3.0 khi công khai repo hoặc cho người khác dùng qua mạng không.
- [ ] Có dọn dữ liệu demo trong CSDL thật trước khi nộp không (`python scripts/purge_storage.py --yes`).

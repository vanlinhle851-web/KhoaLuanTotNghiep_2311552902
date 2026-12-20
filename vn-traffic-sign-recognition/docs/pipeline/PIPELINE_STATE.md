# PIPELINE STATE — VN-TSR (Nhận diện biển báo giao thông Việt Nam)

> File điều phối của /autopilot. AI đọc file này đầu tiên mỗi phiên. Người dùng được sửa mục "Cấu hình" và "Quyền đã cấp".

## Thông tin
- Tên dự án: **VN-TSR** — Nghiên cứu tối ưu đa kiến trúc Deep Learning trong hệ thống nhận diện biển báo giao thông Việt Nam
- Tên repo (kebab-case): `vn-traffic-sign-recognition`
- Ý tưởng (nguyên văn người dùng): "Nghiên cứu tối ưu đa kiến trúc Deep Learning trong hệ thống nhận diện biển báo giao thông Việt Nam … nên xây web app … lấy các models huấn luyện sẵn có tham số kèm các kết quả đầu ra của mô hình huấn luyện để bỏ báo cáo cho nó thực". Báo cáo khóa luận viết SAU khi dự án xong, theo mẫu `docs/BM Khóa luận tốt nghiệp/` (ĐH Nguyễn Tất Thành, Khoa CNTT, 5 chương, ≤ 60 trang).
- Có thành phần AI: CÓ — phát hiện + phân loại biển báo (object detection), so sánh nhiều kiến trúc, tối ưu triển khai.
- Thư mục pipeline: `.claude/pipeline/` · Skills: `.claude/skills/`
- Bắt đầu: 2026-12-05 · Cập nhật lần cuối: 2026-12-06 01:30
- Yêu cầu bổ sung của người dùng (2026-12-05): **"Ưu tiên dùng các models có sẵn"** và **vẫn tải dataset về để nộp thầy** → giữ nguyên `data/raw/vnts/` (không xoá), cuối dự án đóng gói kèm split + manifest.

## Cấu hình
- Chế độ: AUTO

## Quyền đã cấp
| Hành động | Trạng thái | Ghi chú |
|---|---|---|
| Tạo repo GitHub PRIVATE, push | CHO PHÉP (2026-12-06, người dùng: "Đẩy code github … theo prompt") | Repo PRIVATE `TruongTanNghia/vn-traffic-sign-recognition`, nhánh `main`. Không `--force`; đổi sang public phải hỏi lại |
| Tạo labels, milestones, issues | TỪ CHỐI (mặc định) | Issue nháp trong `issue-drafts/` |
| Tải dữ liệu/model lớn, huấn luyện dài | CHO PHÉP trong phạm vi yêu cầu | Người dùng yêu cầu model có tham số + kết quả huấn luyện thật. Đã tải VNTS 793 MB (Kaggle, CC BY-SA 4.0) + trọng số pretrained COCO (< 100 MB/model). Mỗi run ≤ ~75 phút trên RTX 3050 4 GB. |
| Thay đổi server (deploy) | KHÔNG DEPLOY | Step 09 chỉ tạo tài liệu + script |

## Bản tóm tắt quyết định kỹ thuật (nguồn cho mọi tài liệu)

### Bài toán & dữ liệu `[ĐÃ XÁC MINH]` bằng `python -m ml.prepare_data`
- Bài toán: **object detection** một bước — định vị và phân loại biển báo trong ảnh/khung hình giao thông Việt Nam, **52 lớp**.
- Dữ liệu: **VNTS – Vietnam Traffic Signs** (Kaggle `maitam/vietnamese-traffic-signs`, giấy phép CC BY-SA 4.0), 3.216 ảnh JPG (đa số 960×540, một phần 1920×1080 và ảnh dọc), nhãn YOLO, **8.334 hộp**, 25 ảnh không có biển.
- Đặc điểm: mất cân bằng mạnh (P.130: 1.071 hộp … W.233: 3 hộp); **46,7% hộp nhỏ hơn 32 px**, 45,2% trung bình, 8,1% lớn (tính theo kích thước thật của từng ảnh); ảnh là **khung hình liên tiếp trích từ video** → nguy cơ rò rỉ nếu chia ngẫu nhiên.
- Chia tập: gom 237 "cảnh" (cắt khi chênh lệch thumbnail > 30 hoặc đổi kích thước, tối đa 40 khung/cảnh) → chia **theo cảnh có phân tầng lớp**, seed 42: train 2.016 ảnh / val 578 / test 622 (62,7 / 18,0 / 19,3%). Train đủ 52 lớp; val 44/52; test 42/52 (các lớp hiếm < 3 cảnh không thể có mặt ở cả ba tập). `data_hash = 83fba4093c34…`
- Danh mục lớp: `vntsr/data/signs.json` (mã, tên Việt/Anh, nhóm: cấm 23 · nguy hiểm 18 · hiệu lệnh 4 · chỉ dẫn 3 · phụ 3 · khác 1, mô tả tóm lược).

### Ma trận thực nghiệm (`ml/configs/experiments.yaml`) — mục tiêu, chưa phải kết quả
| ID | Kiến trúc | Họ | imgsz | Giả thuyết |
|---|---|---|---|---|
| E01 | YOLOv8n (mặc định, có lật ngang) | CNN một giai đoạn, anchor-free | 640 | Baseline |
| E02 | YOLOv8n, `fliplr=0` | 〃 | 640 | H1: tắt lật ngang vì biển có tính hướng trái/phải |
| E03 | YOLOv8s | 〃 | 640 | H2a: tăng dung lượng |
| E04 | YOLO11n | 〃 (C3k2 + C2PSA) | 640 | H2b |
| E05 | YOLO11s | 〃 | 640 | H2c |
| E06 | YOLO26n | End-to-end, không NMS | 640 | H2d |
| E07 | RT-DETR-L | Transformer | 640 | H2e |
| E08 | Faster R-CNN MobileNetV3-L FPN | Hai giai đoạn (torchvision) | 640–1152 | H2f |
| E09 | YOLO11n | | 960 | H3: độ phân giải cho biển nhỏ |
| E10 | YOLO11s | | 960 | H3b (40 epoch, batch 4 — giới hạn VRAM) |
| E11 | YOLOv8n, chia **ngẫu nhiên theo ảnh** (`data/processed/vnts_random`) | 〃 | 640 | H4: đo mức thổi phồng số đo do rò rỉ khung hình gần trùng (không đưa vào bảng xếp hạng, ADR-019) |
| X01 | YOLO11m của bên thứ ba (Kaggle duchung03, huấn luyện theo cách chia của họ) | tham chiếu | 640 | Model có sẵn đã huấn luyện trên VNTS — chỉ tham khảo, `comparable=false` (ADR-006): 487/622 ảnh test của dự án nằm trong danh sách train của cách chia gốc do tác giả bộ dữ liệu cung cấp |
- Ngân sách thực tế khác mặc định: E07 RT-DETR-L 20 epoch batch 4; E08 Faster R-CNN min_size 540 / max_size 960, 30 epoch; E10 40 epoch batch 4 (ADR-017). Tham số từng run đọc trong `artifacts/experiments/<id>/run_meta.json`.
- Thứ tự hàng đợi (sửa được khi đang chạy, `artifacts/experiments/_queue/queue.txt`): E01 → E02 → E04 → E11 → E03 → E05 → E09 → E08 → E06 → E10 → E07.
- Bổ sung: `ml/ensemble.py` (Weighted Boxes Fusion kết hợp đa kiến trúc từ dự đoán đã lưu), `ml/finalize.py` (đánh giá val → chọn model → test một lần → benchmark → export → báo cáo).
- Tất cả fine-tune từ trọng số pretrained COCO (transfer learning). Chọn model trên **validation**; **test chỉ chạy một lần** ở bước đánh giá cuối bằng **bộ đánh giá thống nhất pycocotools** (mAP@0.5, mAP@0.5:0.95, AP theo lớp, AP small/medium/large) cho mọi họ kiến trúc.
- Tối ưu triển khai: export ONNX / OpenVINO / TensorRT-FP16 (nếu môi trường cho phép), đo độ trễ p50/p95, FPS, kích thước, mức giữ mAP.
- Phần cứng `[ĐÃ XÁC MINH]`: Windows 11, Python 3.11.9, RTX 3050 Laptop 4 GB, torch 2.6.0+cu124, ultralytics 8.4.115.

### Ứng dụng web `[ĐÃ XÁC MINH — có code + test]`
- Backend: **FastAPI** + SQLAlchemy + **SQLite** (demo một máy; ADR ghi lý do không dùng PostgreSQL) + JWT. Suy luận qua lớp engine thống nhất `vntsr/engines` (Ultralytics PyTorch, torchvision, ONNX Runtime).
- Frontend: **React 18 + Vite + TypeScript + Tailwind CSS + Recharts**; build tĩnh do FastAPI phục vụ (chạy một lệnh).
- Lựa chọn trong code (ADR-010…016, 020–023): bcrypt; JWT 720 phút; webcam qua WebSocket; registry model là file JSON do pipeline sinh; tối đa 3 model nạp đồng thời (LRU); ngưỡng tin cậy nghiệp vụ 0,60 → `needs_review` + phản hồi đúng/sai; quy tắc chọn model khuyến nghị = mAP@0.5:0.95 val cao nhất, ưu tiên ≥ 30 FPS; tài khoản seed `admin`/`demo` chỉ cho demo; so sánh đa model cô lập lỗi từng model.
- Mã quy tắc `BR-*` trong code/test được định nghĩa ở `docs/business/BUSINESS_RULES.md` (step 06, đang soạn).
- Module: MOD-01 Tài khoản & phân quyền (admin / user) · MOD-02 Danh mục biển báo (tra cứu 52 lớp) · MOD-03 Nhận diện ảnh (chọn model, ngưỡng) · MOD-04 So sánh đa kiến trúc trên cùng ảnh · MOD-05 Nhận diện thời gian thực (webcam / video) · MOD-06 Lịch sử & thống kê · MOD-07 Bảng kết quả thực nghiệm (số liệu thật từ `artifacts/reports/`) · MOD-08 Quản trị model (bật/tắt, đặt mặc định).

### Cấu trúc thư mục
`vntsr/` (lõi dùng chung: catalog, engines) · `ml/` (chuẩn bị dữ liệu, huấn luyện, đánh giá, benchmark, sinh báo cáo) · `backend/app/` · `frontend/` · `tests/` · `data/` (không commit) · `artifacts/{experiments,models}` (không commit) · `artifacts/reports/` (số liệu + hình cho dashboard và khóa luận, có commit) · `docs/`.

## Tiến độ
| Step | Trạng thái | Prompt đã chạy | Bằng chứng cổng step | Báo cáo |
|:-:|---|---|---|---|
| 01 | DONE (chờ người dùng duyệt giả định — không chặn) | 01-documentation-blueprint | 18 tài liệu `docs/00…17`, 48 yêu cầu FR/NFR có test case, 19 ADR, 0 link hỏng | `docs/pipeline/reports/step-01-documentation-blueprint.md` |
| 02 | DONE | 01-system-diagrams, 02-database-architecture | 31 sơ đồ (37 khối Mermaid toàn bộ docs render 37/37), ADR-020…023, `docs/database/` có số đo hiệu năng + diễn tập backup/restore; 3 lỗi code phát hiện khi đối chiếu đã sửa + test | `docs/pipeline/reports/step-02-architecture-design.md` |
| 03 | DONE | (làm cùng step 05/06) | git cục bộ, `.gitignore`, `pyproject.toml`, `requirements.txt`, `.env.example`, cấu trúc `vntsr/ ml/ backend/ frontend/ tests/`, môi trường đã kiểm (Python 3.11.9, torch 2.6.0+cu124, GPU thấy được), `pytest` 88 đạt | `docs/08_environment_and_setup.md` |
| 04 | DONE (chế độ A — chỉ bản nháp) | 01-github-issue-engineering | 16 issue nháp 14 mục, truy vết FR/NFR → issue, WBS (render đạt), kịch bản `gh` idempotent dry-run | `issue-drafts/README.md` |
| 05 | IN PROGRESS | 01-ai-model-development (A, B, C xong; D hàng đợi đang chạy) | `dataset_stats.json`; E01, E02, E04, E11 xong + chấm val (E11 xác nhận H4: +0,2684); E03 đang chạy; X01 chấm val; phân tích H1 (`direction_study`); ML-05 phân tích lỗi; THS-01 gói nộp (tái lập `data_hash` từ gói đã kiểm); E11 chạy lại lần 3 | |
| 06 | IN PROGRESS | 01 phân tích nghiệp vụ + 02 chia module (agent phụ, xong); 03 backend: BE-01/02/04 + sửa F-01…F-17 (14 sửa/sửa một phần, 3 mở); 05 frontend: xong (agent phụ; `tsc` sạch, build đạt, E2E 14/14 trên backend thật), FE-01/02/05 đã sửa | `pytest` 134 đạt (14 E2E/slow bỏ qua); `docs/business/` 19 file; kiểm bằng uvicorn thật (health, log, chặn production) | `docs/pipeline/reports/step-06-business-analysis.md`, `step-06-module-slicing-plan.md` |
| 07 | IN PROGRESS (A–E xong; F chờ `ml.finalize`) — kết luận tạm **NO-GO** | 01-quality-gate-audit | 196 test (venv sạch 182 passed + 1 skip, E2E 14 passed), lõi phủ 91,1 %, ruff sạch; ma trận 48/48 (Must 17 PASS); 4 lỗi bảo mật tìm thấy và đã sửa có test (S-05…S-08); NFR-009 đo 9,4–10,5 s | `docs/reports/quality-gate-2026-12-06.md`, `docs/reports/quality-gate-2026-12-06-traceability.md` |
| 08 | DONE (đẩy GitHub PRIVATE 2026-12-06; README cần cập nhật số khi chạy xong hàng đợi) | 01-readme-generator | `README.md` (số liệu từ `summary.json`, 5 sơ đồ Mermaid render 5/5, 2 hình kết quả thật), `LICENSE` (All Rights Reserved + giấy phép bên thứ ba), 3 SVG động render kiểm tra; thử README bước 5: build + uvicorn + đăng nhập + `/detect` thật đạt | `issue-drafts/DOC-01.md` §14 |
| 09 | IN PROGRESS (phần không cần server xong; triển khai thật chờ VPS + quyền + giấy phép) | 01-vps-deployment | `scripts\start.cmd` (NFR-009: 10,06–10,50 s), diễn tập rollback + khôi phục trên máy demo, `deploy/` (systemd, Nginx, timer, `install_ubuntu.sh` dry-run), `docs/deployment/VPS_OPERATIONS.md`, ADR-026; sửa S-15 | `issue-drafts/OPS-01.md` §14 |

## Tiến độ module (step 06)
| Module | Phụ thuộc | Backend (03) | AI (04) | Frontend (05) | Cổng module | Bằng chứng |
|---|---|---|---|---|---|---|
| MOD-01 IAM | — | DONE (+audit đăng nhập sai) | — | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `tests/api/test_auth_rbac.py`, F-10/12/13 |
| MOD-02 Danh mục biển | — | DONE | — | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `GET /signs` |
| MOD-08 Quản trị model | MOD-01, PIPE | DONE (F-01 đã sửa, ADR-024) | — | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `test_F01_*` |
| MOD-03 Nhận diện ảnh | MOD-01, 02, 08 | DONE (F-09, F-16 đã sửa) | DONE (engine thật, ngưỡng tin cậy 0,60) | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `tests/api/test_detection.py` |
| MOD-04 So sánh đa model | MOD-03 | DONE (cô lập lỗi, ADR-022) | DONE | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `test_compare_isolates_failing_model_FR_040` |
| MOD-05 Realtime | MOD-03 | DONE (F-02, F-07 đã sửa, ADR-025) | DONE | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `test_F02_*`, `test_F07_*` |
| MOD-06 Lịch sử & thống kê | MOD-03 | DONE (F-03, F-08, F-11) | — | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `tests/api/test_history_stats_models.py` |
| MOD-07 Kết quả thực nghiệm | PIPE | DONE (F-14; F-04 chờ Q-07) | — | DONE | chưa (cổng module: rà E2E + UAT ở step 07) | `GET /experiments/*` |

## Đang làm
- Step 05 giai đoạn D: hàng đợi huấn luyện chạy nền, tách khỏi phiên (`python -m ml.run_queue`, PID trong `_queue/queue.pid`). Từ E03, mỗi run xong `ml.train` tự gọi `ml.post_run` (chấm val + chấm bù run đã xong chưa chấm → `ml.make_report --figures` → `ml.experiment_log`); nhật ký `docs/ai/EXPERIMENT_LOG.md` sinh tự động từ file kết quả.
- Step 06: frontend xong và đã commit (`frontend/`, `tests/e2e/`, `docs/application/SCREEN_MAP.md` + 37 ảnh chụp); phát hiện FE-01…FE-11 phân loại ở `docs/business/BR_COVERAGE.md` mục 4.3.
- Việc kế tiếp: step 04 (issue nháp cục bộ), `docs/ai/*` (khi có đủ kết quả), sau hàng đợi chạy `python -m ml.finalize` lúc GPU rảnh; step 07 quality gate, 08 README, 09 tài liệu triển khai.

## Chốt đang chờ người dùng
- Nâng cấp web stack (S-02, High): fastapi 0.165.2, starlette 1.10.0, python-multipart 0.0.34, PyJWT 2.15.0, anyio 4.16.0, urllib3 2.8.0, certifi 2026.11.20 — đã chạy thử ở HEAD: 182 passed. Chưa áp dụng vì Luật 5 (nâng cấp hàng loạt cần hỏi).
- Nâng cấp major npm (S-04: react-router 7, vite 8, zod 4) và gỡ 2 gói OpenCV thừa trong môi trường dev (S-13).
- License dự án: `LICENSE` hiện là All Rights Reserved (mặc định của bộ thương hiệu) + liệt kê VNTS CC BY-SA 4.0, Ultralytics AGPL-3.0, torchvision BSD-3, X01 chưa rõ. Cần người dùng chốt: giữ riêng tư, hay chuyển AGPL-3.0 khi công khai/cho người khác dùng qua mạng.
- README ghi tác giả Trương Tấn Nghĩa theo bộ thương hiệu, trong khi thư mục dự án tên "Doan-Linh": cần xác nhận tên sinh viên đứng tên khóa luận.
- Có dọn dữ liệu demo trong CSDL thật trước khi nộp không (`python scripts/purge_storage.py --yes`).
- Đề xuất issue cho S-09 (rate limit đăng nhập), BE-03 (token ra khỏi URL), FR-030 (server có cắt hộp ra ngoài ảnh không).

## Giả định quan trọng
- [GIẢ ĐỊNH] Dự án phục vụ khóa luận tốt nghiệp ĐH Nguyễn Tất Thành (theo biểu mẫu trong `docs/`); demo chạy trên một laptop, không cần triển khai server thật.
- [GIẢ ĐỊNH] Thứ tự step 01–04 và 05 chạy xen kẽ để tận dụng thời gian GPU; số liệu audit dữ liệu thật được đưa ngược vào tài liệu step 01.
- [GIẢ ĐỊNH] "Model huấn luyện sẵn / ưu tiên model có sẵn" = (1) chỉ dùng **kiến trúc có sẵn** fine-tune từ trọng số pretrained chính thức (không tự thiết kế mạng, không huấn luyện từ đầu) ngay trên máy này để mọi số liệu là kết quả chạy thật, tái lập được; (2) tích hợp thêm một model **đã huấn luyện sẵn trên VNTS** của bên thứ ba (X01) làm tham chiếu có ghi nguồn — số đo của X01 không so sánh công bằng.
- [CHƯA GIẢI QUYẾT] Giấy phép notebook Kaggle của X01 chưa xác minh được (trang yêu cầu đăng nhập); X01 được ghi nguồn đầy đủ và chỉ dùng cho mục đích học thuật.
- [GIẢ ĐỊNH] Không dùng VPS cho tới khi người dùng cấp quyền. GitHub: chỉ được push vào repo private đã tạo; label/issue vẫn chưa có quyền.

## Nhật ký (mới nhất ở trên)

- 2026-12-06 20:10 — **Step 08 bước 6: đẩy lên GitHub** theo `01-readme-generator` + skill `github-publishing`. Trước khi đẩy: quét secret toàn bộ 30 commit (chỉ có mật khẩu mẫu dev trong `.env.example`/`config.py`, production từ chối), không có `.env`, không file > 50 MB (lớn nhất 3,6 MB, cả lịch sử 23,8 MiB), không file cấu hình cá nhân. README: thêm mục 🎓 Báo cáo khóa luận, sửa "hàng đợi đang chạy" → tạm dừng 7/11 (4ecf419). Đổi nhánh `master` → `main`, `gh repo create --private --push`, thêm 10 topic. Xác minh bằng `gh repo view`: PRIVATE, `main`, HEAD khớp `origin/main`; README render trên GitHub: 13/13 anchor mục lục đúng, 4 loại callout, 3 khối `<details>`.
- 2026-12-06 19:30 — **Bản nháp báo cáo khóa luận** `docs/thesis/KLTN_VN-TSR.docx` (+ PDF, nguồn ở `docs/thesis/src/`). Dựng trên biểu mẫu NTTU; 73 trang (từ Ch1 đến hết TLTK là 53 trang); 5 chương, 32 tài liệu IEEE, 3 phụ lục. Mọi số lấy từ `artifacts/reports/`, chỉ trên val. Còn tô vàng: thông tin SV/GVHD, ngày; khung kết quả E06/E07/E08/E10, test, tốc độ (chờ chạy tiếp hàng đợi + `ml.finalize`); SV cần tự xem lại kiểm tra nhãn 16/24. Dựng lại theo `docs/thesis/README.md`.
- 2026-12-06 18:26 — **Dừng hàng đợi theo yêu cầu người dùng (máy nóng, GPU 72 °C):** `taskkill /T /F` PID 5896 lúc ~18:25, ngay sau khi E09 xong (dừng sớm ở epoch 50, patience 15; val mAP@0.5:0.95 0,5036; H3 +0,027 so với E04) và `post_run` đã ghi xong báo cáo (18:24:57). E08 vừa bắt đầu thì bị dừng, chưa tạo thư mục run; `status.json` còn ghi E08 `running` (không ảnh hưởng: `is_done` đọc `run_meta.json`). Sau khi dừng: GPU 0 %, 0 MiB, 55 °C. **Sao lưu model** `backups/models-20261206-1825/` (37 file, 175,1 MB, SHA-256 khớp; `MANIFEST.json`). Còn lại chưa chạy: E08, E06, E10, E07; chạy tiếp bằng `python -m ml.run_queue` (bỏ qua run đã `done`). Khuyến nghị tạm vẫn là E05 (0,5113).
- 2026-12-06 16:58 — **Step 09 OPS-01 (không có server):** script khởi động một lệnh `scripts\start.cmd` đo 3 lần 10,06–10,50 s (NFR-009 PARTIAL → PASS phần script); diễn tập rollback bằng `git worktree` (400 → 413 chứng minh đổi mã) và backup → restore; đo RAM 848 MB với 4 model trên CPU. Phát hiện + sửa **S-15** (mật khẩu seed rỗng qua được BE-01, 747cc0d). `deploy/` + `docs/deployment/VPS_OPERATIONS.md` là đề xuất, chưa chạy trên server. Hàng đợi: E03 xong 16:52 (val mAP@0.5:0.95 0,4836 → khuyến nghị tạm E03; fd8eb8e), E05 đang chạy.
- 2026-12-06 16:42 — **Step 08 DOC-01 (cục bộ):** `README.md` + `LICENSE` + `assets/` (banner, workflow, chữ ký SVG động; logo). Mọi số trong README lấy từ `summary.json`; 4/11 thực nghiệm xong, E03 đang chạy (epoch 42/60). Render kiểm tra 3 SVG + 5 Mermaid; làm theo README bước 5 chạy được backend + giao diện + `/detect` thật. NFR-013 FAIL → PASS (chân trang UI + README + LICENSE). Chưa push (chưa có quyền).
- 2026-12-06 16:30 — **Step 07 QA-01 giai đoạn A–E** (`docs/reports/quality-gate-2026-12-06.md`, kết luận tạm NO-GO). Truy vết 48/48 FR/NFR (agent phụ) rồi lấp vế thiếu: Must PASS 8 → 17. **Lỗi thật tìm thấy và đã sửa, mỗi lỗi có test đỏ khi gỡ bản sửa:** JWT thiếu `sub` → 500 / thiếu `exp` → vĩnh viễn (286910d); upload chỉ tin `Content-Type` (TIFF lọt qua) + bom giải nén PNG 7,7 KB → 183 MiB (fb8444f, header khớp 3.216/3.216 ảnh); FastAPI phân tích multipart **trước** xác thực, 200 MB không token được nhận hết → middleware 413 (6d40ae8); FR-007 `data_hash` theo từng model (6628919, E11 = ec725bff); X01 tách khỏi bảng xếp hạng (fe97b09). Tài liệu: `VNTSR_MAX_LOADED_MODELS` mặc định 4, NFR-014 đạt, docs/13 mã lỗi, docs/17. Còn: S-02 chờ duyệt nâng cấp, FR-004/FR-006 chờ E08 + finalize, NFR-013 ở step 08.
- 2026-12-06 15:00 — **Sự cố hàng đợi lần 2:** tiến trình hàng đợi (PID 16340) nhận `^C` lúc 14:37:57 (E11 dừng ở epoch 36/60; `queue3.out` chỉ có `^C`). Không phải do agent frontend (lệnh `Stop-Process` cuối của nó lúc 14:34:22 nhắm đúng PID server tạm và kiểm lại thấy hàng đợi còn sống); Windows Event Log không có sự kiện → **chưa rõ nguồn tín hiệu** `[CHƯA GIẢI QUYẾT]`. Thư mục dở dang chuyển sang `_aborted/E11_yolov8n_randsplit_dung-1437`. Khởi chạy lại với `CREATE_NEW_PROCESS_GROUP` (Windows tắt Ctrl+C cho cả nhóm tiến trình), log `_queue/queue4.out`; E11 chạy lại từ đầu.
- 2026-12-06 14:55 — Step 06 frontend: agent phụ bàn giao, đã rà và commit (5936409): `tsc --noEmit` sạch, `npm run build` đạt (kiểm lại), E2E 14 passed trên bản build do FastAPI phục vụ; ảnh chụp nén PNG 256 màu (18,7 → 5,4 MB). 11 phát hiện backend FE-01…FE-11: sửa FE-01 (id không tái dùng ở CSDL mới + ảnh `no-cache`), FE-02 (thời gian có múi giờ UTC), FE-05 (`deployment[].split`); còn lại phân loại ở BR_COVERAGE 4.3 (2b9f61a). `pytest` 134 đạt.
- 2026-12-06 14:45 — THS-01 gói nộp (`scripts/package_submission.py`, 966601f): 151 file, 775,9 MB; zip dataset gốc tự kiểm SHA-1 6.432 ảnh + nhãn; `sha256sum -c` đạt. **Nghiệm thu:** giải nén gói → `prepare_data` → trùng `data_hash` cả hai cách chia. **Phát hiện khi nghiệm thu:** cách chia phụ thuộc thứ tự khoá `ratios` trong YAML (khoá sắp ABC → 6 ảnh đổi tập val ↔ test); đã sửa (`ordered_splits`), dữ liệu đang dùng không đổi, test hồi quy thất bại trên code cũ. Cần chạy lại script sau khi hàng đợi xong.
- 2026-12-06 14:35 — ML-05 phân tích lỗi (E04, E01 trên val, từ dự đoán đã lưu): recall biển nhỏ 0,58 vs lớn 0,68; lớp hiếm 0,27; 228/529 bỏ sót là "dưới ngưỡng". **Phát hiện chất lượng nhãn:** mẫu ngẫu nhiên 24/69 "báo nhầm nền" điểm cao của E04 → 16 là biển thật thiếu nhãn (nhãn không nhất quán giữa các khung; ảnh 1515 không có nhãn dù có biển) → precision/mAP tuyệt đối là cận dưới; ghi vào DATA_CARD mục 6. Nhật ký thực nghiệm `docs/ai/EXPERIMENT_LOG.md` sinh tự động.
- 2026-12-06 14:19 — **Sự cố hàng đợi:** tiến trình `ml.run_queue` chết lúc ~01:39 cùng phiên làm việc bị ngắt (E11 dừng ở epoch 9/60; GPU rảnh ~12,5 giờ). Thư mục dở dang chuyển sang `artifacts/experiments/_aborted/E11_yolov8n_randsplit_dung-0139` (giữ làm bằng chứng, không dùng số liệu). Khởi chạy lại hàng đợi **tách khỏi phiên** (`Win32_Process.Create`, PID trong `_queue/queue.pid`, log `_queue/queue3.out`) để không chết theo phiên; E11 chạy lại từ đầu. Dừng hàng đợi: `taskkill /PID <pid> /T /F`.
- 2026-12-06 14:15 — Step 06 vòng sửa backend: BE-01 (production từ chối secret mặc định — uvicorn thật thoát mã 3), BE-02 (log JSON có `request_id`; phát hiện khi chạy thật: log không được in dưới uvicorn và token trong query bị uvicorn ghi nguyên văn → đã sửa, kiểm lại token xuất hiện 0 lần), BE-04 (health có DB/thiết bị). Sửa F-01, 02, 03, 05, 06, 07, 09, 14, 16; sửa một phần F-08, 10, 11, 12, 13, 17; còn mở F-04 (Q-07), F-15 (step 07). ADR-024 (đồng bộ registry khi đang chạy), ADR-025 (realtime kiểm lại mỗi 2 giây). `ml.common.write_json` ghi nguyên tử. `pytest`: 119 đạt.
- 2026-12-06 14:00 — Tài liệu nghiệp vụ step 06 (agent phụ): `docs/business/` (BP 12, BR 35, SM 3, RM 1–12 và 20–31, 8 module), 17 phát hiện code F-01…F-17, câu hỏi mở Q-01…15.
- 2026-12-06 01:33 — E04 (YOLO11n) xong (35,0 phút, chạy đủ 60/60 epoch, best epoch 58 → **chạm trần ngân sách, có thể chưa hội tụ**): val mAP50-95 **0,4769** / mAP50 0,6272 / APs 0,4098 / F1 0,693 @0,25. H2b: +0,0234 so với E02 (cùng nano, cùng fliplr=0) trong cùng ngân sách 60 epoch. Model khuyến nghị hiện tại theo quy tắc chọn trên val: E04.
- 2026-12-06 01:30 — Step 02 xong: `docs/architecture/` (12 nhóm sơ đồ, 31 sơ đồ), `docs/database/`; sửa code: `/compare` cô lập lỗi từng model (FR-040), xoá lượt xoá file sau COMMIT, `/stats/overview` một lượt quét (admin 1.026 → 573 ms ở 50k lượt); thêm `tests/unit/test_schema.py`, `scripts/bench_db.py`, `scripts/backup_db.py`.
- 2026-12-06 01:07 — Step 01 xong (agent phụ): 18 tài liệu, 48 FR/NFR, 19 ADR, GAP-01…12.
- 2026-12-06 01:04 — E02 xong (41,9 phút, best epoch 43): val mAP50-95 0,4535 / mAP50 0,5983 (E01: 0,4595 / 0,5955). H1: nhóm biển có hướng +0,017, nhóm còn lại −0,016, nhầm cặp gương 10 → 7 (một seed — chưa kết luận).
- 2026-12-06 00:16 — E01 xong (37 phút, dừng sớm epoch 50, best 35): val mAP50-95 0,4595 / mAP50 0,5955 (bộ chấm pycocotools thống nhất).
- 2026-12-05 — Tích hợp X01 (YOLO11m của bên thứ ba): val mAP50 0,969 / mAP50-95 0,717 — không công bằng: 487/622 ảnh test của dự án nằm trong danh sách train của cách chia gốc của bộ dữ liệu, và X01 huấn luyện trên chính VNTS.
- 2026-12-05 — Smoke run E01 (1 epoch, 10% dữ liệu) chạy thông pipeline train trong 1,33 phút.
- 2026-12-05 — `python -m ml.prepare_data`: 3.216 ảnh / 8.334 hộp / 237 cảnh; split 2.016/578/622; 0 ảnh hỏng, 0 lỗi nhãn.
- 2026-12-05 — Tải VNTS từ Kaggle về `data/raw/vnts/` (793 MB).
- 2026-12-05 — Cài pipeline (51 mục) vào `.claude/`; kiểm tra môi trường: Python 3.11.9, RTX 3050 4 GB, torch 2.6.0+cu124.

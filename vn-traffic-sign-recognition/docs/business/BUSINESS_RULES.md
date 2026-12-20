# Business rules (BR) — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06 · Nguồn `[ĐÃ XÁC MINH]`: comment `# BR-…` trong `backend/app/` (grep), tên test trong `tests/` (`pytest --collect-only`), và đọc mã từng hàm. Bảng quyết định BR-MDL được sinh bằng cách gọi API thật trên CSDL tạm của bộ test (27 tổ hợp).
>
> **Hai nhóm mã:**
> - **CÓ TRONG CODE** — 15 mã đã nằm trong comment và tên test. Không được đổi số.
> - **ĐỀ XUẤT (⊕)** — 20 mã cho hành vi nghiệp vụ **đã có trong code** nhưng chưa mang mã. Việc cần làm: bổ sung comment `# BR-…` và đặt / đổi tên test (danh sách ở BR_COVERAGE.md). Chưa được duyệt thì coi là đề xuất.
>
> Tiền tố theo module: `IAM` MOD-01 · `CAT` MOD-02 · `DET` MOD-03 · `CMP` MOD-04 · `RT` MOD-05 · `HIS` MOD-06 · `EXP` MOD-07 · `MDL` MOD-08 · `ML` pipeline nghiên cứu.
> Số **BR-DET-04 đang trống trong code**; tài liệu này đề xuất dùng cho quy tắc lưu lượt nhận diện. Nếu số 04 đã được dành cho quy tắc khác, đổi đề xuất sang BR-DET-08.

## 1. Bảng tổng hợp

Đường dẫn rút gọn: `auth.py`, `catalog.py`, `detect.py`, `history.py`, `experiments.py` nằm trong `backend/app/routers/`; `detection_service.py`, `model_service.py` trong `backend/app/services/`; còn lại trong `backend/app/`.

### 1.1 Mã có trong code

| ID | Tên | Loại | Lớp thực thi | Cài đặt (file:hàm) | Mã lỗi (HTTP) | BP | Nguồn | Test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BR-IAM-01 | Tên đăng nhập duy nhất, không phân biệt hoa thường | CONSTRAINT | Router (truy vấn `lower()`) + DB `unique` (phân biệt hoa thường) | `auth.py:register`; `models.py:User.username` | `USERNAME_TAKEN` (409) | BP-001 | FR-010 | `test_BR_IAM_01_username_unique_case_insensitive` |
| BR-IAM-02 | Định dạng tên đăng nhập, độ mạnh mật khẩu | VALIDATION | API schema | `schemas.py:RegisterIn` (+ `strong`) | `VALIDATION_ERROR` (422) | BP-001 | FR-010 | `test_BR_IAM_02_register_validation` (5 ca) |
| BR-IAM-03 | Tài khoản bị khoá không đăng nhập được, token cũ mất hiệu lực | WORKFLOW | Router + dependency | `auth.py:login`; `deps.py:user_from_token` | `ACCOUNT_LOCKED` (403); `UNAUTHENTICATED` (401) | BP-001, BP-011 | FR-013 | `test_BR_IAM_03_locked_account_cannot_login_or_use_token` |
| BR-IAM-04 | Admin không tự khoá, không tự hạ quyền | AUTHORIZATION | Router | `auth.py:patch_user` | `CANNOT_MODIFY_SELF` (400) | BP-011 | FR-013 | `test_BR_IAM_04_admin_cannot_lock_or_demote_self` |
| BR-DET-01 | Ảnh tải lên hợp lệ | VALIDATION | Service (+ gợi ý UI ở `frontend/src/lib/hooks.ts`) | `detection_service.py:decode_image` | `UNSUPPORTED_MEDIA`, `EMPTY_FILE`, `FILE_TOO_LARGE`, `INVALID_IMAGE`, `INVALID_IMAGE_SIZE` (400) | BP-002, 004, 005 | FR-032, NFR-008 | `test_BR_DET_01_invalid_uploads` (4 ca), `test_BR_DET_01_image_too_small`, `test_upload_content.py` (15 ca: chữ ký, header, bom giải nén, WebSocket) |
| BR-DET-02 | Ngưỡng `conf`, `iou` trong khoảng; mặc định theo model | VALIDATION | Service | `detection_service.py:validate_thresholds` | `INVALID_THRESHOLD` (400) | BP-002, 004, 005 | FR-030, FR-032 | `test_BR_DET_02_threshold_out_of_range` (4 ca), `test_BR_DET_02_threshold_boundaries_accepted` (2 ca) |
| BR-DET-03 | Chỉ dùng model trong registry và đang bật; bỏ trống → mặc định | CONSTRAINT | Service | `model_service.py:resolve`, `default_id` | `NOT_FOUND` (404), `MODEL_DISABLED` (400), `MODEL_UNAVAILABLE` (503) | BP-002, 004, 005 | FR-032, FR-081 | `test_BR_DET_03_unknown_model_404`, `test_BR_DET_03_disabled_model_rejected` |
| BR-DET-05 | Cờ tin cậy từng biển và trạng thái duyệt khởi tạo | DERIVATION | Service | `detection_service.py:build_run`, `detection_payload`; `config.py:auto_accept_score` | — | BP-002, 004 | FR-033 | `test_BR_DET_05_trusted_flag_and_review_status` |
| BR-DET-06 | Phản hồi đủ cho mọi biển chưa tin cậy → `reviewed` | WORKFLOW | Router | `history.py:feedback` | `NOT_FOUND` (404), `FORBIDDEN` (403), `VALIDATION_ERROR` (422) | BP-003 | FR-034 | `test_BR_DET_06_feedback_moves_run_to_reviewed` |
| BR-CMP-01 | So sánh cần 2–4 model khác nhau | VALIDATION | Router | `detect.py:compare` | `INVALID_MODEL_COUNT` (400) | BP-004 | FR-040 | `test_BR_CMP_01_model_count_must_be_2_to_4_distinct` (4 ca) |
| BR-RT-01 | Khung hình thời gian thực không ghi lịch sử | CONSTRAINT | Router (không có lệnh ghi) | `detect.py:realtime` | — | BP-005 | FR-050 | `test_realtime_websocket_flow_BR_RT_01` |
| BR-HIS-01 | Người dùng chỉ thấy dữ liệu của mình; admin thấy tất cả | AUTHORIZATION | Bộ lọc truy vấn + policy theo bản ghi | `history.py:scoped`, `get_run` | `FORBIDDEN` (403) | BP-003, 007, 008 | FR-061, FR-012 | `test_BR_HIS_01_user_sees_only_own_runs_admin_sees_all` |
| BR-MDL-01 | Luôn có đúng một model mặc định | CONSTRAINT | Router + service khi khởi động (không có ràng buộc DB) | `catalog.py:patch_model`; `model_service.py:sync_settings` | `DEFAULT_REQUIRED` (400) | BP-010 | FR-082 | `test_BR_MDL_01_exactly_one_default` |
| BR-MDL-02 | Không tắt model mặc định | CONSTRAINT | Router | `catalog.py:patch_model` | `CANNOT_DISABLE_DEFAULT` (400) | BP-010 | FR-082 | `test_BR_MDL_02_cannot_disable_default` |
| BR-MDL-03 | Model đang tắt không thể làm mặc định | CONSTRAINT | Router | `catalog.py:patch_model` | `MODEL_DISABLED` (400) | BP-010 | FR-082 | `test_BR_MDL_03_disabled_model_cannot_become_default` |

### 1.2 Mã đề xuất (⊕) — hành vi đã có trong code, chưa mang mã

| ID | Tên | Loại | Lớp thực thi | Cài đặt (file:hàm) | Mã lỗi (HTTP) | BP | Nguồn | Test hiện có (tên chưa chứa mã) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BR-IAM-05 ⊕ | Endpoint không công khai cần token hợp lệ; `/admin/*` cần vai trò `admin` | AUTHORIZATION | Dependency | `deps.py:current_user`, `require_admin` | `UNAUTHENTICATED` (401), `FORBIDDEN` (403) | mọi BP | FR-012 | `test_matrix_anonymous_gets_401` (12 ca), `test_matrix_user_gets_403_on_admin_endpoints` (3 ca), `test_matrix_admin_allowed`, `test_public_endpoints_need_no_token` |
| BR-IAM-06 ⊕ | Tự đăng ký luôn nhận vai trò `user` | DERIVATION | Router (không nhận `role` từ client) | `auth.py:register` | — | BP-001 | FR-010 | **Chưa có** phép khẳng định trực tiếp |
| BR-IAM-07 ⊕ | Sai tên hoặc mật khẩu trả cùng một lỗi | VALIDATION | Router | `auth.py:login` | `INVALID_CREDENTIALS` (401) | BP-001 | FR-011 | `test_login_wrong_password_401` (chỉ ca sai mật khẩu) |
| BR-DET-04 ⊕ | Mỗi lượt nhận diện thành công lưu đúng một bản ghi kèm `model_id`, `model_version`, ngưỡng, độ trễ; ảnh lưu bằng tên do server sinh | DERIVATION | Service | `detection_service.py:build_run`, `persist_runs`, `save_image` | — | BP-002, 004 | FR-060, NFR-008 | `test_detect_happy_path_persists_run` |
| BR-DET-07 ⊕ | `POST /detect` chỉ nhận `kind` = `image` hoặc `snapshot` | VALIDATION | Router + DB CHECK `ck_runs_kind` | `detect.py:detect` | `VALIDATION_ERROR` (422) | BP-002, BP-005 | FR-050 | `test_F09_kind_snapshot_accepted_invalid_kind_422_BR_DET_07` |
| BR-CMP-02 ⊕ | Các lượt của một lần so sánh chung `compare_group`, chung một file ảnh, `kind = compare` | DERIVATION | Router + service | `detect.py:compare`; `detection_service.py:run_compare`, `persist_runs` | — | BP-004 | FR-040, FR-060 | `test_compare_runs_share_group_and_image` |
| BR-CMP-03 ⊕ | Cô lập lỗi từng model khi so sánh: model lỗi được báo trong `errors[]`, model thành công vẫn được lưu; mọi model đều lỗi thì trả lỗi và không lưu gì | WORKFLOW | Service | `detection_service.py:run_compare` (chú thích trong code ghi `FR-040`, chưa ghi mã BR) | `INFERENCE_FAILED` (500), `MODEL_LOAD_FAILED` (503) khi mọi model đều lỗi | BP-004 | FR-040 | `test_compare_isolates_failing_model_FR_040` |
| BR-HIS-02 ⊕ | Xoá lượt là xoá cứng; file ảnh chỉ xoá khi không còn lượt nào tham chiếu | CONSTRAINT | Router | `history.py:delete_run` | — | BP-007 | FR-061 | `test_delete_own_run`, `test_compare_runs_share_group_and_image` |
| BR-HIS-03 ⊕ | CSV theo đúng bộ lọc và phạm vi quyền, UTF-8 có BOM, mỗi dòng một biển, lượt không có biển vẫn có một dòng | DERIVATION | Router | `history.py:export_csv` | — | BP-007 | FR-063 | `test_export_csv_respects_scope_and_has_bom` (chưa kiểm dòng "không phát hiện biển", chưa kiểm bộ lọc) |
| BR-MDL-04 ⊕ | Người dùng chỉ thấy model đang bật; admin thấy tất cả; phản hồi không lộ `path` | AUTHORIZATION | Router + service | `catalog.py:models`; `model_service.py:list` | — | BP-010 | FR-080, FR-081 | `test_BR_DET_03_disabled_model_rejected` (phần danh sách), `test_models_response_hides_filesystem_path` |
| BR-MDL-05 ⊕ | Chỉ model có file trọng số mới được phục vụ; nạp tối đa `max_loaded_models` (3) theo LRU; một suy luận tại một thời điểm | CONSTRAINT (tài nguyên) | Service | `model_service.py:registry`, `engine`, `predict` | `MODEL_LOAD_FAILED` (503), `INFERENCE_FAILED` (500) | BP-002, 004, 005 | NFR-004 | **Chưa có** |
| BR-CAT-01 ⊕ | Danh mục gồm đúng 52 lớp, `id` 0–51 trùng chỉ số lớp của dữ liệu; `class_id` ngoài phạm vi bị từ chối | CONSTRAINT | File dữ liệu + router + kiểm tra trong pipeline | `vntsr/catalog.py:load_catalog`, `get_sign`; `catalog.py:sign`; `ml/prepare_data.py:main` (assert) | `NOT_FOUND` (404) | BP-006 | FR-020, FR-021 | `test_catalog_52_signs_filter_and_search`, `test_catalog_integrity` |
| BR-EXP-01 ⊕ | Số liệu nghiên cứu chỉ đọc từ file do pipeline sinh; chưa có file thì báo chưa sẵn sàng, không trả số thay thế | CONSTRAINT | Router | `experiments.py:_load` | `REPORT_NOT_READY` (404) | BP-009 | FR-070, NFR-006 | `test_experiments_endpoints` |
| BR-ML-01 ⊕ | Chia train / val / test theo cảnh: không cảnh, ảnh hay nội dung ảnh nào nằm ở hai tập | CONSTRAINT | Pipeline | `ml/prepare_data.py:build_scenes`, `stratified_group_split` | — | BP-012 | FR-001, ADR-002 | `test_splits_disjoint_by_image_and_by_scene`, `test_scenes_cut_on_visual_change_size_change_and_max_len`, `test_group_split_keeps_scenes_whole_and_spreads_classes` |
| BR-ML-02 ⊕ | Dòng nhãn hợp lệ: 5 cột, lớp 0–51, toạ độ trong [0, 1], rộng và cao > 0 | VALIDATION | Pipeline | `ml/prepare_data.py:read_labels` | (ghi vào `validation.label_errors`) | BP-012 | FR-001 | `test_read_labels_reports_errors`, `test_labels_valid_and_train_has_all_classes` |
| BR-ML-03 ⊕ | Tập test không dùng để huấn luyện, chọn checkpoint hay chọn ngưỡng; ngưỡng vận hành lấy từ validation | WORKFLOW | Pipeline | `ml/train.py`, `ml/train_frcnn.py:train_frcnn` (chỉ đọc `val`); `ml/evaluate.py:evaluate_model` | — | BP-012 | FR-005, ADR-005 | **Chưa có** |
| BR-ML-04 ⊕ | Mọi họ kiến trúc được chấm bằng cùng một bộ đánh giá (cùng engine, `conf = 0,001`, pycocotools) | CALCULATION | Pipeline | `ml/evaluate.py:evaluate_model`, `iou_matrix`, `match_same_class`, `confusion` | — | BP-012 | FR-005 | `test_iou_matrix`, `test_match_same_class_greedy_by_score`, `test_confusion_matrix_counts_misclass_miss_and_false_alarm` (chưa có test đầu-cuối AP = 1 / AP = 0) |
| BR-ML-05 ⊕ | Chỉ run `status = done` và có file trọng số mới vào `summary.json` / `registry.json` | CONSTRAINT | Pipeline | `ml/make_report.py:build` | — | BP-012 | FR-007, NFR-006 | **Chưa có** |
| BR-ML-06 ⊕ | Model khuyến nghị = mAP@0.5:0.95 validation cao nhất trong các model `comparable`, ưu tiên model ≥ 30 FPS trên GPU; model `external` không tham gia | DERIVATION | Pipeline | `ml/make_report.py:build` | — | BP-012, BP-010 | FR-007, FR-008, ADR-006 | **Chưa có** |
| BR-ML-07 ⊕ | `data_hash` tái lập được; phiên bản model = `<model_id>-<8 ký tự đầu data_hash>` | DERIVATION | Pipeline | `ml/prepare_data.py:main`; `ml/make_report.py:build` | — | BP-012 | NFR-005 | `test_manifest_hash_reproducible` (phần `data_hash`); phần `version` chưa có |

Kiểm tra: không BR nào chỉ có lớp gợi ý UI. BR loại CONSTRAINT không có ràng buộc DB tương ứng: BR-IAM-01 (unique của DB phân biệt hoa thường), BR-MDL-01, 02, 03 — lý do và đề xuất ở mục 4.

## 2. Chi tiết các mã có trong code

### BR-IAM-01 · Tên đăng nhập duy nhất, không phân biệt hoa thường

- **Phát biểu:** Khi đăng ký, nếu đã có tài khoản mà `lower(username)` trùng, hệ thống từ chối với `USERNAME_TAKEN` (409).
- **Hợp lệ:** chưa có `linh_01` → đăng ký `linh_01` thành công (201).
- **Vi phạm:** đã có `other_user`, đăng ký `OTHER_USER` → 409.
- **Lớp:** truy vấn `func.lower(User.username)` trong `register`. Cột có `unique=True` nhưng **phân biệt hoa thường**, nên DB không chặn được hai request đồng thời tạo `Demo` và `demo`.

### BR-IAM-02 · Định dạng tên đăng nhập và độ mạnh mật khẩu

- **Phát biểu:** `username` 3–50 ký tự thuộc `A-Z a-z 0-9 _ . -`; `password` 8–72 ký tự, có ít nhất một chữ cái và một chữ số; `full_name` ≤ 100 ký tự. Vi phạm → 422 `VALIDATION_ERROR` kèm `details[]`.
- **Hợp lệ:** `user_x1` / `Abcdef12`.
- **Vi phạm:** `ab` (ngắn) · `bad name` (dấu cách) · `short1` (7 ký tự) · `onlyletters` (thiếu số) · `1234567890` (thiếu chữ).

### BR-IAM-03 · Tài khoản bị khoá

- **Phát biểu:** Tài khoản `is_active = false` đăng nhập đúng mật khẩu bị từ chối với `ACCOUNT_LOCKED` (403); mọi request mang token đã cấp trước đó bị từ chối với `UNAUTHENTICATED` (401).
- **Hợp lệ:** admin mở khoá (`is_active = true`) → đăng nhập lại bình thường; token cũ còn hạn dùng lại được.
- **Vi phạm:** `to_lock` bị khoá → `POST /auth/login` trả 403; `GET /auth/me` bằng token cũ trả 401.
- **Ghi chú:** sai mật khẩu trên tài khoản bị khoá vẫn trả `INVALID_CREDENTIALS` (kiểm mật khẩu trước). Phiên WebSocket đang mở **không** bị ngắt (xem báo cáo phát hiện).

### BR-IAM-04 · Admin không tự khoá, không tự hạ quyền

- **Phát biểu:** Khi `user_id` trong đường dẫn là chính admin đang gọi và thân có `is_active = false` hoặc `role` khác `admin` → 400 `CANNOT_MODIFY_SELF`.
- **Hợp lệ:** admin A khoá hoặc hạ quyền admin B; admin tự gửi `{"role": "admin"}` hoặc `{"is_active": true}`.
- **Vi phạm:** admin tự gửi `{"is_active": false}` hoặc `{"role": "user"}`.
- **Hệ quả:** luôn còn ít nhất một admin đang hoạt động (chính người thao tác).

### BR-DET-01 · Ảnh tải lên hợp lệ

- **Phát biểu:** Chỉ nhận ảnh có `Content-Type` JPEG / PNG / WebP / BMP (nếu client có gửi), không rỗng, ≤ `VNTSR_MAX_UPLOAD_MB` (10 MB), **nội dung** mang chữ ký đầu file JPEG / PNG / WebP / BMP, OpenCV giải mã được, cạnh ngắn ≥ 32 px và cạnh dài ≤ `VNTSR_MAX_IMAGE_SIDE` (4096 px).
- **Thứ tự kiểm và mã lỗi:** loại file theo `Content-Type` `UNSUPPORTED_MEDIA` → rỗng `EMPTY_FILE` → dung lượng `FILE_TOO_LARGE` → chữ ký + header `INVALID_IMAGE` → kích thước **đọc từ header, trước khi giải mã** `INVALID_IMAGE_SIZE` → giải mã `INVALID_IMAGE` → kích thước ảnh đã giải mã `INVALID_IMAGE_SIZE`.
- **Hợp lệ:** JPEG 960×540, 200 KB.
- **Vi phạm:** `text/plain` · 0 byte · 10 MB + 1 byte · byte rác mang `image/jpeg` · TIFF mang `image/jpeg` (→ `INVALID_IMAGE`) · PNG 16×16 · PNG 4100×40 · PNG 1-bit 8000×8000 chỉ 7,7 KB (→ `INVALID_IMAGE_SIZE` mà không giải mã).
- **Ghi chú:** `Content-Type` do client khai nên không đủ; định dạng được quyết định theo chữ ký đầu file (`detection_service.sniff_image`), áp dụng cả cho khung WebSocket (không có `Content-Type`). Kiểm kích thước từ header trước để chặn bom giải nén: trước bản sửa QA-01, PNG 7,7 KB nói trên bị giải mã ra 183 MiB rồi mới bị từ chối, và TIFF mang `image/jpeg` vẫn được nhận. Đã đối chiếu header với kết quả giải mã trên 3.216 ảnh VNTS: khớp 3.216/3.216 (`tests/api/test_upload_content.py`).

### BR-DET-02 · Ngưỡng tin cậy và ngưỡng IoU

- **Phát biểu:** `conf` ∈ [0,05; 0,95], `iou` ∈ [0,1; 0,9] (bao gồm hai đầu), làm tròn 3 chữ số. Bỏ trống `conf` → `operating_conf` của model, không có thì 0,25; bỏ trống `iou` → 0,7. Ngoài khoảng → 400 `INVALID_THRESHOLD`.
- **Hợp lệ:** `conf = 0,05`; `conf = 0,95`; bỏ trống với model có `operating_conf = 0,3` → lượt ghi `conf = 0,3`.
- **Vi phạm:** `conf = 0,04`; `conf = 0,96`; `iou = 0,05`; `iou = 0,95`.

### BR-DET-03 · Model dùng để suy luận

- **Phát biểu:** `model_id` phải có trong registry (có file trọng số) và không bị tắt. Bỏ trống → model có `is_default` và `enabled`.
- **Mã lỗi:** không có trong registry → 404 `NOT_FOUND`; đang tắt → 400 `MODEL_DISABLED`; bỏ trống mà không có model mặc định sẵn sàng → 503 `MODEL_UNAVAILABLE`.
- **Hợp lệ:** bỏ trống → dùng `fake_b` (mặc định); sau khi admin đổi mặc định sang `fake_a` → dùng `fake_a`.
- **Vi phạm:** `model_id = khong_ton_tai` → 404; `fake_e` đã tắt → 400.
- **Ghi chú:** model chưa có dòng `model_settings` được coi là đang bật.

### BR-DET-05 · Cờ tin cậy và trạng thái duyệt khởi tạo

- **Phát biểu:** Với mỗi biển, `trusted = (score ≥ auto_accept_score)`; ngưỡng mặc định 0,60. Lượt có **ít nhất một** biển `score < auto_accept_score` khởi tạo ở `needs_review`; ngược lại (kể cả không có biển nào) khởi tạo ở `auto`.
- **Hợp lệ / ví dụ:** biển 0,91 và 0,45 với `conf = 0,3` → `trusted = [true, false]`, lượt `needs_review`. Cùng ảnh với `conf = 0,8` → chỉ còn biển 0,91 → `auto`.
- **Bảng quyết định:**

| # | Số biển | Điểm thấp nhất so với ngưỡng 0,60 | `trusted` từng biển | `review_status` khởi tạo | Kiểm chứng |
| :-: | --- | --- | --- | --- | --- |
| 1 | 0 | — | — | `auto` | Chạy thử (`conf = 0,95`); chưa có test |
| 2 | ≥ 1 | Mọi biển ≥ 0,60 | Tất cả `true` | `auto` | `test_BR_DET_05_…` (ca `conf = 0,8`) |
| 3 | ≥ 1 | Có biển < 0,60 | Biển < 0,60 là `false`, còn lại `true` | `needs_review` | `test_BR_DET_05_…` (ca `conf = 0,3`) |
| 4 | ≥ 1 | Đúng bằng 0,60 | `true` | `auto` | Đọc mã (`>=`); chưa có test giá trị biên |

- **Ghi chú:** `trusted` được chốt lúc lưu; đổi `VNTSR_AUTO_ACCEPT_SCORE` về sau không tính lại các lượt cũ. So sánh dùng điểm gốc, còn điểm lưu được làm tròn 4 chữ số (0,59996 lưu thành 0,6 nhưng `trusted = false`).

### BR-DET-06 · Phản hồi đưa lượt sang `reviewed`

- **Phát biểu:** Mỗi lần ghi phản hồi cho một biển: nếu lượt đang `auto` thì giữ `auto`; nếu không, lượt là `needs_review` khi còn ít nhất một biển `trusted = false` chưa có phản hồi, ngược lại là `reviewed`.
- **Bảng quyết định** (P = số biển chưa tin cậy còn thiếu phản hồi **sau** thao tác):

| # | Trạng thái hiện tại | Thao tác | P sau thao tác | Trạng thái mới | Kiểm chứng |
| :-: | --- | --- | :-: | --- | --- |
| 1 | `auto` | Ghi / đổi / xoá phản hồi trên bất kỳ biển nào | (không xét) | `auto` | Chạy thử; chưa có test |
| 2 | `needs_review` | Ghi phản hồi cho biển chưa tin cậy, vẫn còn biển khác thiếu | ≥ 1 | `needs_review` | Đọc mã; chưa có test (engine giả chỉ có một biển điểm thấp) |
| 3 | `needs_review` | Ghi phản hồi cho biển chưa tin cậy cuối cùng | 0 | `reviewed` | `test_BR_DET_06_…` |
| 4 | `needs_review` | Ghi phản hồi cho biển đã tin cậy | ≥ 1 | `needs_review` | Đọc mã |
| 5 | `needs_review` | Xoá phản hồi | ≥ 1 | `needs_review` | Đọc mã |
| 6 | `reviewed` | Đổi `correct` ↔ `wrong`, hoặc ghi phản hồi cho biển đã tin cậy | 0 | `reviewed` | Đọc mã |
| 7 | `reviewed` | Xoá phản hồi của một biển chưa tin cậy | ≥ 1 | `needs_review` | `test_BR_DET_06_…` |
| 8 | `reviewed` | Xoá phản hồi của biển đã tin cậy | 0 | `reviewed` | Đọc mã |

- **Lỗi:** giá trị khác `correct` / `wrong` / null → 422; biển không thuộc lượt → 404; lượt của người khác → 403 (BR-HIS-01).

### BR-CMP-01 · Số model khi so sánh

- **Phát biểu:** `model_ids` sau khi tách theo dấu phẩy và bỏ phần rỗng phải có 2–4 mã, không trùng nhau; vi phạm → 400 `INVALID_MODEL_COUNT`.
- **Hợp lệ:** `fake_a,fake_b,fake_c`.
- **Vi phạm:** `fake_a` (1) · `fake_a,fake_a` (trùng) · 5 mã. Chuỗi rỗng bị chặn sớm hơn ở tầng form → 422.

### BR-RT-01 · Khung hình thời gian thực không ghi lịch sử

- **Phát biểu:** Xử lý khung qua `WS /realtime` không tạo `detection_runs`, không lưu file. Muốn lưu phải gọi `POST /detect` với `kind = snapshot`.
- **Kiểm chứng:** tổng `GET /history?mine=true` trước và sau một phiên WebSocket bằng nhau.

### BR-HIS-01 · Phạm vi dữ liệu lịch sử

- **Phát biểu:** Người dùng `user` chỉ đọc, xoá, phản hồi, lấy ảnh, xuất, thống kê trên lượt có `user_id` của mình. `admin` thao tác trên mọi lượt; với `mine = true` (ở `GET /history`, `GET /stats/overview`) admin chỉ thấy của mình.
- **Hai cơ chế:** danh sách / thống kê / xuất dùng bộ lọc `scoped()` (dữ liệu người khác đơn giản là không xuất hiện); truy cập theo `run_id` dùng `get_run()` → lượt của người khác trả **403 `FORBIDDEN`**, lượt không tồn tại trả 404.
- **Hợp lệ:** `other_user` xem lượt của mình; admin xem lượt của `demo`.
- **Vi phạm:** `other_user` gọi `GET` / `DELETE` / `PATCH items` / `GET image` trên lượt của `demo` → 403.
- **Ghi chú:** docs/14 ghi quy ước 404 để không lộ sự tồn tại; code và test dùng 403 (Q-04).

### BR-MDL-01, BR-MDL-02, BR-MDL-03 · Model mặc định

- **BR-MDL-01:** Hệ thống luôn có đúng một model mặc định. Bỏ cờ mặc định của model đang mặc định → 400 `DEFAULT_REQUIRED`. Đặt model khác làm mặc định thì model cũ tự bỏ cờ. Khi khởi động, nếu số model mặc định đang bật khác 1 thì chọn lại: model `recommended`, không có thì model đầu tiên.
- **BR-MDL-02:** Tắt model đang mặc định, hoặc gửi đồng thời `enabled = false` và `is_default = true` → 400 `CANNOT_DISABLE_DEFAULT`.
- **BR-MDL-03:** Đặt mặc định cho model đang tắt (không bật trong cùng yêu cầu) → 400 `MODEL_DISABLED`.
- **Thứ tự kiểm trong code:** BR-MDL-02 → BR-MDL-01 → áp `enabled` → BR-MDL-03.
- **Bảng quyết định đầy đủ** `[ĐÃ XÁC MINH]` — 3 trạng thái × 3 giá trị `enabled` × 3 giá trị `is_default`; "—" là không gửi trường. Trạng thái: `ENABLED` = bật, không mặc định · `DEFAULT` = bật, mặc định · `DISABLED` = tắt.

| # | Trạng thái | `enabled` | `is_default` | Kết quả | Trạng thái sau | Model mặc định | Quy tắc |
| :-: | --- | :-: | :-: | --- | --- | --- | --- |
| 1 | ENABLED | — | — | 200 | ENABLED | giữ | |
| 2 | ENABLED | — | true | 200 | DEFAULT | chuyển sang model này | BR-MDL-01 |
| 3 | ENABLED | — | false | 200 | ENABLED | giữ | |
| 4 | ENABLED | true | — | 200 | ENABLED | giữ | |
| 5 | ENABLED | true | true | 200 | DEFAULT | chuyển sang model này | BR-MDL-01 |
| 6 | ENABLED | true | false | 200 | ENABLED | giữ | |
| 7 | ENABLED | false | — | 200 | DISABLED | giữ | |
| 8 | ENABLED | false | true | 400 `CANNOT_DISABLE_DEFAULT` | ENABLED | giữ | BR-MDL-02 |
| 9 | ENABLED | false | false | 200 | DISABLED | giữ | |
| 10 | DEFAULT | — | — | 200 | DEFAULT | giữ | |
| 11 | DEFAULT | — | true | 200 | DEFAULT | giữ | |
| 12 | DEFAULT | — | false | 400 `DEFAULT_REQUIRED` | DEFAULT | giữ | BR-MDL-01 |
| 13 | DEFAULT | true | — | 200 | DEFAULT | giữ | |
| 14 | DEFAULT | true | true | 200 | DEFAULT | giữ | |
| 15 | DEFAULT | true | false | 400 `DEFAULT_REQUIRED` | DEFAULT | giữ | BR-MDL-01 |
| 16 | DEFAULT | false | — | 400 `CANNOT_DISABLE_DEFAULT` | DEFAULT | giữ | BR-MDL-02 |
| 17 | DEFAULT | false | true | 400 `CANNOT_DISABLE_DEFAULT` | DEFAULT | giữ | BR-MDL-02 |
| 18 | DEFAULT | false | false | 400 `CANNOT_DISABLE_DEFAULT` | DEFAULT | giữ | BR-MDL-02 (kiểm trước BR-MDL-01) |
| 19 | DISABLED | — | — | 200 | DISABLED | giữ | |
| 20 | DISABLED | — | true | 400 `MODEL_DISABLED` | DISABLED | giữ | BR-MDL-03 |
| 21 | DISABLED | — | false | 200 | DISABLED | giữ | |
| 22 | DISABLED | true | — | 200 | ENABLED | giữ | |
| 23 | DISABLED | true | true | 200 | DEFAULT | chuyển sang model này | BR-MDL-01 |
| 24 | DISABLED | true | false | 200 | ENABLED | giữ | |
| 25 | DISABLED | false | — | 200 | DISABLED | giữ | |
| 26 | DISABLED | false | true | 400 `CANNOT_DISABLE_DEFAULT` | DISABLED | giữ | BR-MDL-02 |
| 27 | DISABLED | false | false | 200 | DISABLED | giữ | |

Dòng có test tự động: 7 (`test_BR_DET_03_disabled_model_rejected`), 2 (`test_switch_default_model_changes_detection_default`), 12 (`test_BR_MDL_01_…`), 16 (`test_BR_MDL_02_…`), 20 (`test_BR_MDL_03_…`); dòng 22 được gọi trong phần dọn dẹp của test nhưng không có phép khẳng định. Các dòng còn lại mới được kiểm bằng lần chạy sinh bảng, chưa nằm trong bộ test — đề xuất một test `parametrize` 27 dòng.

**Ngoại lệ đã biết của bảng:** model có trong registry nhưng **chưa có dòng `model_settings`** (registry đổi khi server đang chạy) được danh sách coi là ENABLED, nhưng dòng 2 lại trả 400 `MODEL_DISABLED` vì thuộc tính `enabled` của đối tượng mới chưa có giá trị trước khi ghi DB. Đây là lỗi, không phải quy tắc.

## 3. Chi tiết ngắn cho mã đề xuất

| ID | Ví dụ hợp lệ | Ví dụ vi phạm / biên | Ghi chú |
| --- | --- | --- | --- |
| BR-IAM-05 ⊕ | `demo` gọi `GET /history` kèm token → 200 | Không token → 401; `demo` gọi `GET /admin/users` → 403 | Vai trò đọc từ CSDL ở mỗi request, không lấy từ JWT |
| BR-IAM-06 ⊕ | Đăng ký `probe_u` → `user.role = "user"` (đã chạy thử) | Gửi thêm `"role": "admin"` trong thân → bị bỏ qua (schema không có trường này) | Chỉ `PATCH /admin/users/{id}` đổi được vai trò |
| BR-IAM-07 ⊕ | — | Sai mật khẩu, hoặc tên không tồn tại → cùng 401 `INVALID_CREDENTIALS` | Ca tên không tồn tại chưa có test |
| BR-DET-04 ⊕ | Một `POST /detect` → một lượt, `model_version = fake_b-test`, file trong `uploads/<YYYYMM>/<uuid>.jpg` | Suy luận lỗi → không có lượt, không có file | Tên file gốc chỉ lưu ở `image_name` (cắt 200 ký tự) |
| BR-DET-07 ⊕ | `kind = snapshot` → 200, lượt `snapshot` (đã chạy thử) | `kind = compare` / `video` → 422 `VALIDATION_ERROR` | Đã thống nhất 422 như mọi lỗi validation (F-09, 2026-12-06) |
| BR-CMP-02 ⊕ | 3 model → 3 lượt chung `compare_group`, chung `image_path` | — | Bỏ trống `conf` → mỗi model dùng ngưỡng vận hành riêng, nên các lượt có thể khác `conf` |
| BR-CMP-03 ⊕ | 3 model, `fake_b` lỗi → 200, 2 lượt chung một ảnh, `errors = [{model_id: fake_b, code: INFERENCE_FAILED, …}]` | Cả 3 model lỗi → 500 `INFERENCE_FAILED`, không lượt, không file | Chỉ lỗi nạp / suy luận (`AppError`) được cô lập; model tắt, model lạ, ngưỡng sai vẫn từ chối cả yêu cầu trước khi suy luận |
| BR-HIS-02 ⊕ | Xoá lần lượt 3 lượt của một lần so sánh → file ảnh chỉ mất sau lượt thứ ba | — | Không có thùng rác, không khôi phục được |
| BR-HIS-03 ⊕ | `other_user` xuất → mọi dòng có `nguoi_dung = other_user` | — | 17 cột; thời gian là UTC; ô văn bản chưa được vô hiệu hoá công thức |
| BR-MDL-04 ⊕ | Admin thấy `fake_e` đã tắt | `demo` không thấy `fake_e` | — |
| BR-MDL-05 ⊕ | Nạp model thứ 4 → model ít dùng nhất bị gỡ | File trọng số không còn → model biến mất khỏi registry | Số model nạp (3) nhỏ hơn số model tối đa một lần so sánh (4) |
| BR-CAT-01 ⊕ | `GET /signs/2` → `P.102` | `GET /signs/52` → 404 | Pipeline dừng nếu danh mục lệch `classes.txt` |
| BR-EXP-01 ⊕ | Có `summary.json` → trả nguyên văn | Thiếu `dataset_stats.json` → 404 `REPORT_NOT_READY` | — |
| BR-ML-01 ⊕ | 237 cảnh, mỗi cảnh thuộc đúng một tập | Một cảnh có khung ở cả train và test → test dữ liệu thất bại | Cắt cảnh: chênh lệch thumbnail > 30, đổi kích thước ảnh, hoặc đủ 40 khung |
| BR-ML-02 ⊕ | `0 0.5 0.5 0.1 0.1` | `99 …` (lớp ngoài phạm vi) · `1 1.5 …` (toạ độ > 1) · 3 cột · rộng = 0 | Dòng lỗi bị bỏ, không làm dừng pipeline |
| BR-ML-03 ⊕ | Chấm `test` → `operating_point.source = "validation"` | Chấm `test` khi chưa có `metrics_val.json` → code **tự lấy ngưỡng F1 tốt nhất trên chính test** nhưng vẫn ghi `source = "validation"` | Điểm cần sửa — xem báo cáo phát hiện |
| BR-ML-04 ⊕ | Hai hộp trùng nhau → IoU = 1 | Dự đoán sai lớp → tính là báo nhầm | P / R / F1 vi mô tại IoU 0,5 |
| BR-ML-05 ⊕ | Run `done` + có `best.pt` → vào bảng | Run `failed`, hoặc smoke run → không vào | — |
| BR-ML-06 ⊕ | Có model ≥ 30 FPS → chọn trong nhóm đó | Chỉ có model `external` → `recommended = null` | Quy tắc ghi trong `summary.json.selection_rule` |
| BR-ML-07 ⊕ | Chạy lại `prepare_data` → cùng `data_hash` | — | `version` trong registry: `X01_ref_yolo11m_kaggle-83fba409` |

## 4. Nhận xét về lớp thực thi

| Quy tắc | Hiện trạng | Đề xuất `[ĐỀ XUẤT]` |
| --- | --- | --- |
| BR-IAM-01 | Chỉ kiểm ở router; `unique` của DB phân biệt hoa thường | Thêm chỉ mục duy nhất trên `lower(username)` và bắt `IntegrityError` → 409 |
| BR-MDL-01 | Không có ràng buộc DB; hai admin thao tác đồng thời có thể tạo hai dòng mặc định (được sửa ở lần khởi động kế tiếp) | Chỉ mục duy nhất một phần `WHERE is_default` (SQLite hỗ trợ), hoặc chấp nhận vì demo một người dùng |
| BR-DET-05, BR-DET-06 | `review_status` được gán ở hai nơi (`build_run` khi tạo, `feedback` khi phản hồi) | Gom vào một hàm trong `detection_service` (xem STATE_MACHINES) |
| BR-MDL-01, 02, 03; BR-IAM-04; BR-CMP-01 | Logic nằm trong router, chưa tách service / policy | Chấp nhận ở quy mô hiện tại; tách khi thêm quy tắc |
| Mã HTTP | Vi phạm trạng thái (`MODEL_DISABLED`, `CANNOT_DISABLE_DEFAULT`, `DEFAULT_REQUIRED`) dùng 400 thay vì 409 | Đã ghi nhận ở docs/13 GAP-08; `code` mới là hợp đồng |

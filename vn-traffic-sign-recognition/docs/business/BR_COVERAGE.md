# BR COVERAGE — VN-TSR

> Step 06 · Bảng truy vết BR → code → test → UAT · Ảnh chụp code và test lúc **01:23 ngày 2026-12-06** (code backend đang được sửa song song; chạy lại lệnh ở mục 6 trước khi dùng bảng này để chấm cổng).
> Bằng chứng: `python -X utf8 -m pytest -o addopts="" -m "not e2e and not slow" -q` → `88 passed, 11 deselected in 7.00s`; `python -X utf8 -m pytest --collect-only -q -o addopts=""` → `99 tests collected`.
> Đường dẫn rút gọn: `auth.py`, `catalog.py`, `detect.py`, `history.py`, `experiments.py` nằm trong `backend/app/routers/`; `detection_service.py`, `model_service.py` trong `backend/app/services/`; `test_auth_rbac.py`, `test_detection.py`, `test_history_stats_models.py` trong `tests/api/`.
> UAT: chưa có kịch bản nào (prompt 08 của step 06 chưa chạy) → cột UAT ghi "chưa có" cho mọi dòng.

## 1. Tổng hợp

| Nhóm | Số BR | Có mã trong code | Có test mang mã BR | Có test nhưng không mang mã | Chưa có test |
| --- | :-: | :-: | :-: | :-: | :-: |
| Có trong code | 15 | 15 | 15 | 0 | 0 |
| Đề xuất (⊕) | 20 | 0 | 0 | 14 (4 trong đó chỉ phủ một phần) | 6 |
| **Cộng** | **35** | 15 | 15 | 14 | 6 |

Trạng thái dùng trong bảng: **ĐỦ** = có mã trong code + test mang mã chạy qua · **ĐỦ, THIẾU CA** = như trên nhưng còn ca biên chưa có test (mục 5) · **CÓ TEST, THIẾU MÃ** = hành vi có test nhưng code và tên test chưa ghi mã BR · **PHỦ MỘT PHẦN** = test chỉ khẳng định một phần phát biểu · **THIẾU TEST**.

## 2. BR đã có mã trong code (15)

| BR | Code (file:hàm · dòng chú thích) | Test (file::test) | UAT | Trạng thái |
| --- | --- | --- | --- | --- |
| BR-IAM-01 | `auth.py:register` · dòng 19 | `test_auth_rbac.py::test_BR_IAM_01_username_unique_case_insensitive` | chưa có | ĐỦ |
| BR-IAM-02 | `backend/app/schemas.py:RegisterIn.strong` · dòng 15 | `test_auth_rbac.py::test_BR_IAM_02_register_validation` (5 ca) | chưa có | ĐỦ |
| BR-IAM-03 | `auth.py:login` · dòng 35; `backend/app/deps.py:user_from_token` | `test_auth_rbac.py::test_BR_IAM_03_locked_account_cannot_login_or_use_token` | chưa có | ĐỦ, THIẾU CA |
| BR-IAM-04 | `auth.py:patch_user` · dòng 63 | `test_auth_rbac.py::test_BR_IAM_04_admin_cannot_lock_or_demote_self` | chưa có | ĐỦ |
| BR-DET-01 | `detection_service.py:decode_image` · dòng 34 | `test_detection.py::test_BR_DET_01_invalid_uploads` (4 ca), `::test_BR_DET_01_image_too_small` | chưa có | ĐỦ, THIẾU CA |
| BR-DET-02 | `detection_service.py:validate_thresholds` · dòng 23 | `test_detection.py::test_BR_DET_02_threshold_out_of_range` (4 ca), `::test_BR_DET_02_threshold_boundaries_accepted` (2 ca) | chưa có | ĐỦ, THIẾU CA |
| BR-DET-03 | `model_service.py:resolve` · dòng 75; `default_id` | `test_detection.py::test_BR_DET_03_unknown_model_404`, `::test_BR_DET_03_disabled_model_rejected` | chưa có | ĐỦ, THIẾU CA |
| BR-DET-05 | `detection_service.py:build_run` · dòng 75; `backend/app/config.py` · dòng 27 | `test_detection.py::test_BR_DET_05_trusted_flag_and_review_status` | chưa có | ĐỦ, THIẾU CA |
| BR-DET-06 | `history.py:feedback` · dòng 124 | `test_detection.py::test_BR_DET_06_feedback_moves_run_to_reviewed` | chưa có | ĐỦ, THIẾU CA |
| BR-CMP-01 | `detect.py:compare` · dòng 36 | `test_detection.py::test_BR_CMP_01_model_count_must_be_2_to_4_distinct` (4 ca) | chưa có | ĐỦ, THIẾU CA |
| BR-RT-01 | `detect.py:realtime` · dòng 52 | `test_detection.py::test_realtime_websocket_flow_BR_RT_01` | chưa có | ĐỦ |
| BR-HIS-01 | `history.py:scoped` · dòng 25; `get_run` | `test_history_stats_models.py::test_BR_HIS_01_user_sees_only_own_runs_admin_sees_all` | chưa có | ĐỦ, THIẾU CA |
| BR-MDL-01 | `catalog.py:patch_model` · dòng 53; `model_service.py:sync_settings` · dòng 38 | `test_history_stats_models.py::test_BR_MDL_01_exactly_one_default` | chưa có | ĐỦ, THIẾU CA (F-01) |
| BR-MDL-02 | `catalog.py:patch_model` · dòng 51 | `test_history_stats_models.py::test_BR_MDL_02_cannot_disable_default` | chưa có | ĐỦ |
| BR-MDL-03 | `catalog.py:patch_model` · dòng 58 | `test_history_stats_models.py::test_BR_MDL_03_disabled_model_cannot_become_default` | chưa có | ĐỦ, THIẾU CA (F-01) |

## 3. BR đề xuất (⊕) — hành vi đã có trong code, chưa mang mã (20)

| BR | Code (file:hàm) | Test hiện có (file::test) | UAT | Trạng thái |
| --- | --- | --- | --- | --- |
| BR-IAM-05 ⊕ | `backend/app/deps.py:current_user`, `require_admin` | `test_auth_rbac.py::test_matrix_anonymous_gets_401` (12 ca), `::test_matrix_user_gets_403_on_admin_endpoints` (3 ca), `::test_matrix_admin_allowed`, `::test_public_endpoints_need_no_token` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-IAM-06 ⊕ | `auth.py:register` (gán `role="user"`) | — | chưa có | THIẾU TEST |
| BR-IAM-07 ⊕ | `auth.py:login` | `test_auth_rbac.py::test_login_wrong_password_401` | chưa có | PHỦ MỘT PHẦN (thiếu ca tên không tồn tại) |
| BR-DET-04 ⊕ | `detection_service.py:build_run`, `persist_runs`, `save_image` | `test_detection.py::test_detect_happy_path_persists_run` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-DET-07 ⊕ | `detect.py:detect` (kiểm `kind`) | — | chưa có | THIẾU TEST |
| BR-CMP-02 ⊕ | `detect.py:compare`; `detection_service.py:run_compare` | `test_detection.py::test_compare_runs_share_group_and_image` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-CMP-03 ⊕ | `detection_service.py:run_compare` (chú thích ghi `FR-040`) | `test_detection.py::test_compare_isolates_failing_model_FR_040` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-HIS-02 ⊕ | `history.py:delete_run` | `test_history_stats_models.py::test_delete_own_run`; `test_detection.py::test_compare_runs_share_group_and_image` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-HIS-03 ⊕ | `history.py:export_csv` | `test_history_stats_models.py::test_export_csv_respects_scope_and_has_bom` | chưa có | PHỦ MỘT PHẦN (thiếu bộ lọc, số dòng, dòng lượt không có biển) |
| BR-MDL-04 ⊕ | `catalog.py:models`; `model_service.py:list` | `test_history_stats_models.py::test_models_response_hides_filesystem_path`; `test_detection.py::test_BR_DET_03_disabled_model_rejected` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-MDL-05 ⊕ | `model_service.py:registry`, `engine`, `predict` | — | chưa có | THIẾU TEST |
| BR-CAT-01 ⊕ | `vntsr/catalog.py:load_catalog`, `get_sign`; `catalog.py:sign` | `test_history_stats_models.py::test_catalog_52_signs_filter_and_search`; `tests/unit/test_ml_core.py::test_catalog_integrity` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-EXP-01 ⊕ | `experiments.py:_load` | `test_history_stats_models.py::test_experiments_endpoints` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-ML-01 ⊕ | `ml/prepare_data.py:build_scenes`, `stratified_group_split` | `tests/data/test_dataset.py::test_splits_disjoint_by_image_and_by_scene`; `tests/unit/test_ml_core.py::test_scenes_cut_on_visual_change_size_change_and_max_len`, `::test_group_split_keeps_scenes_whole_and_spreads_classes` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-ML-02 ⊕ | `ml/prepare_data.py:read_labels` | `tests/unit/test_ml_core.py::test_read_labels_reports_errors`; `tests/data/test_dataset.py::test_labels_valid_and_train_has_all_classes` | chưa có | CÓ TEST, THIẾU MÃ |
| BR-ML-03 ⊕ | `ml/evaluate.py:evaluate_model`; `ml/train.py`, `ml/train_frcnn.py` | — | chưa có | THIẾU TEST (và có lỗi F-06) |
| BR-ML-04 ⊕ | `ml/evaluate.py:evaluate_model`, `iou_matrix`, `match_same_class`, `confusion` | `tests/unit/test_ml_core.py::test_iou_matrix`, `::test_match_same_class_greedy_by_score`, `::test_confusion_matrix_counts_misclass_miss_and_false_alarm` | chưa có | PHỦ MỘT PHẦN (thiếu test đầu-cuối AP = 1 / AP = 0) |
| BR-ML-05 ⊕ | `ml/make_report.py:build` | — | chưa có | THIẾU TEST |
| BR-ML-06 ⊕ | `ml/make_report.py:build` | — | chưa có | THIẾU TEST |
| BR-ML-07 ⊕ | `ml/prepare_data.py:main`; `ml/make_report.py:build` | `tests/data/test_dataset.py::test_manifest_hash_reproducible` | chưa có | PHỦ MỘT PHẦN (thiếu phần `version`) |

Việc cần làm cho cả 20 mã: thêm chú thích `# BR-…` tại hàm nêu ở cột Code và đổi / đặt tên test chứa mã (ví dụ `test_BR_CMP_03_compare_isolates_failing_model`). Đây là **đề xuất**, chưa được thực hiện — tài liệu này không sửa code.

## 4. Phát hiện về code và trạng thái xử lý

### 4.1 Trạng thái (cập nhật sau khi sửa, 2026-12-06)

Bằng chứng chung: `python -X utf8 -m pytest` → `119 passed, 11 deselected`; test hồi quy ở `tests/api/test_step06_fixes.py`, `tests/api/test_ops.py`, `tests/unit/test_ml_opconf.py`.

| Mã | Trạng thái | Đã làm | Test |
| --- | --- | --- | --- |
| F-01 | **Đã sửa** | Dòng `model_settings` mới có `enabled=True, is_default=False`; tự đồng bộ khi registry đổi (ADR-024) | `test_F01_set_default_on_model_without_settings_row`, `test_F01_registry_change_resyncs_without_restart` |
| F-02 | **Đã sửa** | Kiểm lại token/tài khoản/model mỗi 2 giây, đóng 4401/4400 (ADR-025) | `test_F02_realtime_closes_when_account_locked`, `test_F02_realtime_closes_when_model_disabled` |
| F-03 | **Đã sửa** | `csv_safe`: thêm `'` trước ô bắt đầu bằng `= + - @`, tab, CR | `test_F03_csv_cells_starting_with_formula_are_escaped` |
| F-04 | Mở | Chờ Q-07 | — |
| F-05 | **Đã sửa** | `spa()` trả 404 JSON cho `api/...` | `test_F05_unknown_api_path_is_json_404_even_with_spa`; kiểm bằng uvicorn thật có `frontend/dist` |
| F-06 | **Đã sửa** | `ml.evaluate.operating_conf`: chấm tập khác `val` khi chưa có số validation → lỗi; `source` = `self` / `validation` / `given`; dùng chung cho `ml.ensemble` | `tests/unit/test_ml_opconf.py` (4 test) |
| F-07 | **Đã sửa** | Văn bản WS không phải object → `VALIDATION_ERROR`, giữ phiên | `test_F07_realtime_non_object_json_keeps_connection` |
| F-08 | **Đã sửa một phần** | Ảnh lịch sử nhận header `Authorization` (ưu tiên), vẫn nhận `?token=` cho `<img>`; token trong log uvicorn được che. Đưa token ra khỏi URL: BE-03 | `test_F08_history_image_accepts_authorization_header`, `test_uvicorn_access_log_token_is_redacted_GAP_10` |
| F-09 | **Đã sửa** | `kind` sai → 422 `VALIDATION_ERROR` có `details.field = kind` | `test_F09_kind_snapshot_accepted_invalid_kind_422_BR_DET_07` |
| F-10 | **Đã sửa một phần** | Hai yêu cầu đăng ký trùng tên đồng thời → 201 + 409 (trước: 500). Còn mở: UNIQUE ở CSDL phân biệt hoa thường; "đúng một mặc định" chưa có ràng buộc CSDL | `test_F10_concurrent_register_same_username_gives_one_201_one_409` |
| F-11 | **Đã sửa một phần** | `export.csv` có `mine`; admin + `mine` → `users = null`, `scope = mine`; bỏ `datetime.utcnow()`. Còn mở: `days` chỉ áp cho `by_day` (Q-06), `func.date` chỉ chạy trên SQLite | `test_F11_admin_mine_scope_for_export_and_stats` |
| F-12 | **Đã sửa một phần** | Đăng nhập sai ghi audit `auth.login_failed` (không ghi mật khẩu); production chặn secret mặc định (BE-01). Còn mở: giới hạn số lần đăng nhập sai, token 720 phút | `test_FR_014_failed_login_and_admin_actions_are_audited`, `test_production_refuses_default_secrets_BE_01` |
| F-13 | **Đã sửa một phần** | Phản hồi thiếu trường `feedback` → 422 (bỏ phản hồi phải gửi `null` — frontend đã gửi đúng như vậy); `PATCH` user không có trường nào → 422. Còn mở: thoát `%`/`_` trong tìm kiếm, bcrypt 72 byte | `test_F13_feedback_requires_field_null_clears`, `test_F13_patch_user_with_empty_body_is_rejected` |
| F-14 | **Đã sửa** | Handler `Exception` chung → 500 `INTERNAL_ERROR` kèm `details.request_id`, không lộ chi tiết; `summary.json` hỏng → 503 `REPORT_NOT_READY`; pipeline ghi JSON nguyên tử (`ml.common.write_json`) | `test_F14_unhandled_error_returns_envelope_without_internals`, `test_corrupt_summary_returns_503_not_500`, `test_write_json_is_atomic_and_leaves_no_temp_file` |
| F-15 | Mở | Khai `response_model` — làm cùng contract test ở step 07 | — |
| F-16 | **Đã sửa** | `trusted`/`review_status` so trên điểm đã làm tròn; thư mục ảnh theo tháng UTC; đọc tối đa giới hạn + 1 byte | `test_F16_trusted_flag_uses_stored_rounded_score`, `test_F16_oversize_upload_rejected_before_full_read` |
| F-17 | **Đã sửa một phần** | `max_loaded_models` = 4 = số model tối đa của so sánh. Còn mở: đo VRAM (step 07) | — |

### 4.2 Bảng phát hiện gốc (bản 01:25, giữ nguyên để truy vết)

Mọi dòng đã được kiểm lại lúc 01:25 bằng cách gọi API trên CSDL tạm với engine giả của `tests/conftest.py` (không GPU, không đụng CSDL thật), trừ dòng ghi "đọc code".

| Mã | Mức | File : dòng | Vấn đề | Đề xuất sửa | Test nên thêm |
| --- | --- | --- | --- | --- | --- |
| F-01 | Cao | `catalog.py:48-58`; `model_service.py:27-54`; `backend/app/main.py:init_db` | `ModelSetting(model_id=…)` mới tạo có `enabled = None` trước khi flush → `PATCH {"is_default": true}` trên model có trong registry nhưng chưa có dòng `model_settings` trả 400 `MODEL_DISABLED` (gửi kèm `"enabled": true` thì 200). Gốc rễ: `sync_settings` chỉ chạy lúc khởi động, trong khi `registry()` đọc lại file khi `mtime` đổi — pipeline vừa thêm E01, E02 lúc 01:03. Hệ quả thứ hai: model mặc định biến mất khỏi registry → `POST /detect` không chọn model trả 503 cho tới khi khởi động lại | Tạo dòng với `enabled=True, is_default=False`; gọi `sync_settings` khi `registry()` phát hiện `mtime` đổi | `test_BR_MDL_03_new_registry_model_without_row_can_become_default`; `test_BR_MDL_01_default_reassigned_when_default_leaves_registry` |
| F-02 | Trung bình | `detect.py:56-66` (bắt tay), vòng lặp `67-90` | Phiên `WS /realtime` chỉ kiểm tài khoản và model lúc bắt tay: khoá tài khoản + tắt model giữa phiên, khung kế tiếp vẫn trả `result` | Kiểm lại `user.is_active` và `model_service.resolve` theo chu kỳ (mỗi N khung hoặc mỗi vài giây), đóng 4401 / gửi `error` | `test_BR_IAM_03_realtime_session_closed_after_lock`; `test_BR_DET_03_realtime_rejects_model_disabled_mid_session` |
| F-03 | Trung bình | `history.py:79-85` (`export_csv`) | Chèn công thức vào CSV: `image_name` do người dùng đặt (ví dụ `=HYPERLINK(1).jpg`) được ghi nguyên văn; file mở bằng Excel | Thêm `'` trước ô văn bản bắt đầu bằng `=`, `+`, `-`, `@`, tab | `test_BR_HIS_03_csv_neutralizes_formula_cells` |
| F-04 | Trung bình | `backend/app/main.py:61-62` | `/reports/*` phục vụ tĩnh không kiểm quyền: `GET /reports/summary.json` trả 200 không cần token, trong khi `GET /experiments/summary` cần đăng nhập (GAP-10) | Chốt Q-07; nếu cần bảo vệ thì chỉ mount `figures/`, `signs/` hoặc phục vụ qua router có `current_user` | `test_reports_static_requires_login` (hoặc test khẳng định chỉ thư mục hình là công khai) |
| F-05 | Trung bình | `backend/app/main.py:66-71` (`spa`) | Khi có `frontend/dist`, đường dẫn API không tồn tại (`/api/v1/khong-ton-tai`) trả **200 `text/html`** (index.html) thay vì 404 JSON. (Kiểm ở lần chạy thử trước 01:00 với app có `dist`; `main.py` không đổi từ 00:05) | Trong `spa`, nếu `path` bắt đầu bằng `api/` hoặc `reports/` thì trả 404 theo envelope | `test_unknown_api_path_returns_json_404_when_dist_exists` |
| F-06 | Trung bình | `ml/evaluate.py:165-168`, `187` (đọc code) | Chấm `--split test` khi chưa có `metrics_val.json`: ngưỡng vận hành lấy theo F1 tốt nhất **trên chính tập test**, nhưng file kết quả vẫn ghi `operating_point.source = "validation"` — vi phạm BR-ML-03 và ghi sai nguồn gốc số liệu | Dừng với lỗi rõ ràng khi thiếu số validation, hoặc ghi `source = "self"` | `test_BR_ML_03_test_split_requires_validation_threshold` |
| F-07 | Thấp – Trung bình | `detect.py:72-79` | Thông điệp văn bản là JSON nhưng không phải object (`[1]`, `"x"`) gây `AttributeError` ở `cfg.get` (khối `except` chỉ bắt `AppError`, `ValueError`, `TypeError`) → kết nối rớt. Số (`5`) thì được bắt | Kiểm `isinstance(cfg, dict)`, nếu không thì gửi `error` `VALIDATION_ERROR` | `test_realtime_non_object_config_returns_error_and_keeps_session` |
| F-08 | Thấp | `history.py:98-100` (`history_image`) | Chỉ nhận token qua `?token=`; header `Authorization` hợp lệ → 401. Token nằm trong URL | Nhận cả header (ưu tiên header), giữ query cho thẻ `<img>` | `test_history_image_accepts_authorization_header` |
| F-09 | Thấp | `detect.py:24-25` | `kind` sai trả HTTP **400** với `code = VALIDATION_ERROR`; mọi nơi khác `VALIDATION_ERROR` là 422. Chưa có test cho `kind = snapshot` và `kind` sai | Dùng `Literal["image", "snapshot"]` cho tham số form (FastAPI tự trả 422) | `test_BR_DET_07_kind_snapshot_accepted_and_invalid_kind_rejected` |
| F-10 | Thấp | `auth.py:19-21`; `backend/app/models.py` (`users.username`, `model_settings`) (đọc code) | BR-IAM-01 chỉ kiểm ở router; `unique` của DB phân biệt hoa thường; hai yêu cầu đồng thời → `IntegrityError` không được bắt (500). BR-MDL-01 không có ràng buộc DB | Chỉ mục duy nhất trên `lower(username)`, bắt `IntegrityError` → 409; chỉ mục duy nhất một phần `WHERE is_default` | `test_BR_IAM_01_db_rejects_case_variant_username` |
| F-11 | Thấp | `history.py:140`, `178-184`, `191`; `66-68` | `days` chỉ áp cho `by_day`; admin + `mine=true` vẫn trả `users` dù `scope = "mine"`; `datetime.utcnow()` đã bị đánh dấu lỗi thời; `func.date` chỉ chạy trên SQLite; `export_csv` không có `mine`; `by_group` không sắp theo `count` | Chốt Q-06; trả `users = null` khi `mine`; dùng `datetime.now(timezone.utc)`; thêm `mine` cho CSV | `test_RM_011_runs_outside_window_excluded_from_by_day`; `test_stats_mine_hides_user_count` |
| F-12 | Thấp | `backend/app/config.py` (mặc định); `auth.py:31-39` (đọc code) | Token 720 phút; `secret_key`, mật khẩu `admin` / `demo` có giá trị mặc định (GAP-05); không giới hạn số lần đăng nhập sai; đăng nhập sai không ghi audit; chưa test nào kiểm dòng `audit_logs` (FR-014) | Bắt buộc đặt biến môi trường khi không chạy cục bộ; ghi audit `auth.login_failed`; thêm test audit | `test_FR_014_sensitive_actions_write_audit_rows` |
| F-13 | Thấp | `auth.py:59-72`; `backend/app/schemas.py:52-54`; `auth.py:48-55` | `PATCH /admin/users/{id}` với thân `{}` trả 200 và vẫn ghi audit; `PATCH …/items/{id}` với thân `{}` **xoá** phản hồi (mặc định `None`); tìm người dùng bằng `ilike` không thoát ký tự `%`, `_`; bcrypt cắt mật khẩu ở 72 byte (hai mục cuối: đọc code) | Từ chối thân rỗng (422); bắt buộc trường `feedback` (cho phép `null` tường minh); thoát ký tự đại diện | `test_feedback_requires_explicit_field`; `test_patch_user_empty_body_rejected` |
| F-14 | Thấp | `backend/app/errors.py`; `experiments.py:16-20` (đọc code) | Không có handler cho `Exception` chung → lỗi 500 ngoài dự kiến không theo envelope; `summary.json` hỏng → 500 trần | Thêm handler trả `INTERNAL_ERROR`; bắt `JSONDecodeError` → `REPORT_NOT_READY` | `test_experiments_corrupt_report_returns_envelope` |
| F-15 | Thấp | `detect.py`, `history.py`, `catalog.py:models`; `backend/app/schemas.py:56-92` | Router không khai `response_model` → OpenAPI có schema phản hồi rỗng cho `/detect`, `/compare`, `/history*`, `/stats/overview`, `/models`; `ItemOut`, `RunOut`, `Page` được định nghĩa nhưng không dùng | Khai `response_model` (thêm trường `errors` cho so sánh) | Contract test so `docs/api/openapi.json` với app |
| F-16 | Thấp | `detection_service.py:53`, `64`, `76-79`; `detect.py:28`, `42` (đọc code) | Thư mục ảnh đặt theo giờ máy (`datetime.now()`), phần còn lại dùng UTC; đọc cả file vào bộ nhớ rồi mới kiểm dung lượng; `trusted` so điểm chưa làm tròn trong khi điểm lưu đã làm tròn 4 chữ số (0,59996 → lưu 0,6 nhưng `trusted = false`) | Dùng UTC; giới hạn kích thước khi đọc; làm tròn trước khi so | `test_BR_DET_05_score_exactly_at_threshold_is_trusted` |
| F-17 | Thấp | `backend/app/config.py` (`max_loaded_models = 3`); `detect.py:38` (đọc code) | So sánh cho phép 4 model nhưng chỉ giữ 3 trong bộ nhớ → lần so sánh 4 model luôn gỡ / nạp lại (GAP-07); VRAM chưa đo | Đo thật; nâng giới hạn hoặc giới hạn so sánh ở 3 | Đo ở prompt 04 |

Đã được sửa trong lúc soạn tài liệu (không còn là phát hiện): so sánh để lại lượt và ảnh mồ côi khi một model lỗi (sửa 01:15–01:16, có `test_compare_isolates_failing_model_FR_040`); xoá file ảnh trước khi COMMIT (sửa 01:09).

### 4.3 Phát hiện từ vòng làm frontend (2026-12-06)

Frontend agent ghi lại khi nối giao diện với API thật. Mã FE-xx; test ở `tests/api/test_frontend_feedback.py`. Sau khi sửa: `pytest` → 134 passed, 14 deselected.

| Mã | Phát hiện | Trạng thái | Đã làm / lý do |
| --- | --- | --- | --- |
| FE-01 | Xoá lượt mới nhất rồi tạo lượt mới → SQLite cấp lại đúng id; link hoặc ảnh cache của `/history/{id}/image` trỏ sang lượt khác | **Đã sửa** (CSDL mới) | `detection_runs` dùng `sqlite_autoincrement`; ảnh trả `Cache-Control: private, no-cache` (trình duyệt hỏi lại bằng ETag). CSDL đang có không được `create_all` sửa → vẫn có thể tái dùng id, nhưng header no-cache tránh hiển thị nhầm ảnh. Test `test_FE01_…` |
| FE-02 | `created_at` là UTC nhưng trả không kèm múi giờ | **Đã sửa** | `as_utc()` gắn `+00:00` ở `run_to_dict`, `UserOut`, `RunOut`, CSV. Frontend (`parseServerDate`) nhận cả hai dạng nên không phải sửa. Test `test_FE02_…` |
| FE-03 | `/stats/overview` gom theo ngày UTC (lượt lúc 01:00 giờ VN tính vào hôm trước) | Mở | Cần tham số múi giờ; UI đã ghi chú dưới biểu đồ. Gộp với F-11 (`func.date` chỉ chạy trên SQLite) |
| FE-04 | `findings[].from/to` bị làm tròn 4 chữ số | Không sửa | UI đọc số chính xác từ `experiments[]`; `findings` chỉ để hiển thị |
| FE-05 | `deployment[]` lấy mAP "test hoặc val" nhưng không ghi tập | **Đã sửa** | `ml/make_report.py` thêm `split`; áp dụng khi có bản export (ML-04) |
| FE-06 | `params_m`, `gflops` rỗng cho mọi model | Đúng thiết kế | `ml/benchmark.py` điền khi chạy `ml.finalize` sau hàng đợi huấn luyện |
| FE-07 | `details[].message` của lỗi Pydantic là tiếng Anh | Mở | UI dịch các ca phổ biến của form đăng ký; dịch ở server làm cùng F-15 (step 07) |
| FE-08 | Không có endpoint ảnh thu nhỏ; trang Lịch sử tải ảnh gốc cho ô 64 px | Mở | Hiệu năng, không ảnh hưởng đúng sai; ghi cho step 07 |
| FE-09 | `/models` ẩn model đã tắt với người dùng thường → bộ lọc Lịch sử không chọn được model cũ | Mở | Cần endpoint liệt kê `model_id` có trong lịch sử của người dùng |
| FE-10 | `figures_index.json` chỉ có dưới dạng file tĩnh `/reports/figures/` | Không sửa | Phục vụ viết khóa luận, không cần trên giao diện |
| FE-11 | `/health` báo `cuda_available: true` khi `VNTSR_DEVICE=cpu` | Đúng thiết kế | `cuda_available` mô tả phần cứng; thiết bị đang dùng nằm ở `device` |

## 5. Ca còn thiếu cho BR đã có test

| BR | Ca chưa có test | Đã chạy thử |
| --- | --- | --- |
| BR-IAM-03 | Mở khoá rồi đăng nhập lại; hạ quyền admin khác xuống `user` (SM-003) | Chưa |
| BR-DET-01 | Cạnh dài > 4096 px → `INVALID_IMAGE_SIZE`; ca chấp nhận PNG, WebP, BMP | Có (ca > 4096) |
| BR-DET-02 | Biên `iou` 0,1 và 0,9 được chấp nhận; bỏ trống `iou` → 0,7 | Chưa |
| BR-DET-03 | Không có model mặc định sẵn sàng → 503 `MODEL_UNAVAILABLE` | Chưa |
| BR-DET-05 | Ảnh không có biển → `auto`; điểm đúng bằng 0,60 → `trusted` | Có (ca không có biển) |
| BR-DET-06 | Phản hồi trên lượt `auto` không đổi trạng thái; lượt có từ 2 biển chưa tin cậy; xoá phản hồi → về `needs_review` | Có (ca lượt `auto`) |
| BR-CMP-01 | Ca hợp lệ với đúng 2 và đúng 4 model | Chưa |
| BR-HIS-01 | Admin xoá và phản hồi trên lượt của người khác; 401 cho `GET` / `DELETE /history/{id}`, `PATCH …/items/{id}`, ảnh | Chưa |
| BR-MDL-01, 02, 03 | Tham số hoá đủ 27 dòng bảng quyết định (test hiện có khẳng định các dòng 2, 7, 12, 16, 20) | Có (cả 27 dòng, dùng để lập bảng) |

## 6. Lệnh tự kiểm (chạy lại khi code đổi)

```bash
# Mã BR có trong code
grep -rnoE "BR-[A-Z]+-[0-9]{2}" backend vntsr ml --include=*.py | sort -t: -k3
# Tên test hiện có
python -X utf8 -m pytest --collect-only -q -o addopts=""
# Chạy bộ test không cần GPU, không cần server
python -X utf8 -m pytest -o addopts="" -m "not e2e and not slow" -q
```

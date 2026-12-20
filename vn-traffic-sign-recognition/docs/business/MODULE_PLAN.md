# MODULE PLAN — VN-TSR

> Step 06 · prompt 02 · Nguồn: `docs/business/*` (prompt 01), `backend/app/**`, `tests/**`, `docs/10` (mốc M6), `docs/13` · Cập nhật: 2026-12-06 (ảnh chụp code lúc 01:23; code backend đang được sửa song song).
> **Đặc thù:** backend của cả 8 module đã được cài đặt trước khi lập kế hoạch này; bản kế hoạch ghi **hiện trạng thật** và phần việc còn lại, không phải thiết kế mới.
> Quy tắc chọn module tiếp theo: module chưa `DONE` đầu tiên trong bảng có mọi phụ thuộc đã đạt phần backend.

> **Cập nhật 2026-12-06 (sau step 06 vòng sửa lỗi):** các phát hiện F-xx nêu trong file này đã được xử lý hoặc xử lý một phần — trạng thái từng mục và test hồi quy ở [BR_COVERAGE mục 4.1](BR_COVERAGE.md#41-trạng-thái-cập-nhật-sau-khi-sửa-2026-12-06). Phần mô tả phát hiện bên dưới giữ nguyên để truy vết.

## 1. Danh sách module (theo thứ tự thực hiện)

Thứ tự trùng với đề xuất của `docs/10` mục M6: xác thực và dữ liệu nền trước, module dùng engine sau.

| # | Mã | Module (slug) | Phụ thuộc | Cách làm | AI | Epic | Mốc | Ước lượng phần còn lại BE / AI / FE / Test `[ƯỚC LƯỢNG]` | Backend | Frontend | Cổng module |
| :-: | --- | --- | --- | --- | :-: | --- | --- | --- | --- | --- | --- |
| 1 | MOD-01 | Tài khoản và phân quyền (`iam`) | — | VÒNG 03 → 05 | — | — | M6 | S / — / S / S | DONE, còn phát hiện | IN PROGRESS | IN PROGRESS |
| 2 | MOD-02 | Danh mục biển báo (`sign-catalog`) | — | VÒNG 03 → 05 | — | — | M6 | — / — / S / S | DONE | IN PROGRESS | IN PROGRESS |
| 3 | MOD-08 | Quản trị model (`model-admin`) | MOD-01, PIPE | VÒNG 03 → 05 | — | — | M6 | S / — / S / S | DONE, còn phát hiện (F-01) | IN PROGRESS | IN PROGRESS |
| 4 | MOD-03 | Nhận diện ảnh (`image-detection`) | MOD-01, MOD-02, MOD-08 | VÒNG 03 → 04 → 05 | ✔ | — | M6 | S / S / M / S | DONE, còn phát hiện | IN PROGRESS | IN PROGRESS |
| 5 | MOD-06 | Lịch sử và thống kê (`history-stats`) | MOD-01, MOD-02, MOD-03 | VÒNG 03 → 05 cho lịch sử; PROMPT 06 cho thống kê và xuất CSV | — | — | M6 | S / — / M / S | DONE, còn phát hiện | IN PROGRESS | IN PROGRESS |
| 6 | MOD-07 | Kết quả thực nghiệm (`experiment-results`) | MOD-01, PIPE | PROMPT 06 (báo cáo chỉ đọc) | — | — | M6 | S / — / M / S | DONE, còn phát hiện | IN PROGRESS | IN PROGRESS |
| 7 | MOD-04 | So sánh đa kiến trúc (`model-comparison`) | MOD-03, MOD-08 | VÒNG 03 → 04 → 05 | ✔ | — | M6 | — / S / M / S | DONE | IN PROGRESS | IN PROGRESS |
| 8 | MOD-05 | Nhận diện thời gian thực (`realtime-detection`) | MOD-01, MOD-03, MOD-08 | VÒNG 03 → 04 → 05 | ✔ | — | M6 | S / S / M / S | DONE, còn phát hiện | IN PROGRESS | IN PROGRESS |

- **Backend `DONE`** nghĩa là: endpoint đã có và bộ test hiện có chạy qua — `python -X utf8 -m pytest -o addopts="" -m "not e2e and not slow" -q` → `88 passed, 11 deselected in 7.00s` (01:23 ngày 2026-12-06; 11 test bị loại là `tests/e2e/test_ui_smoke.py`). "Còn phát hiện" = có mục trong danh sách F-xx của [BR_COVERAGE.md](BR_COVERAGE.md) mục 4.
- **Frontend `IN PROGRESS`**: một agent khác đang dựng (React, `frontend/src/features/*`); tài liệu này không khẳng định màn hình nào đã xong.
- **Cổng module** chưa module nào đạt: Module DoD mục 1 (mọi BR có mã trong code + test mang mã), mục 7 (màn hình) và mục 8 (E2E — file test đã có, chưa có bằng chứng chạy) chưa đủ bằng chứng.
- **Epic / issue:** quyền tạo issue trên GitHub đang là `TỪ CHỐI` trong `docs/pipeline/PIPELINE_STATE.md`; thư mục `issue-drafts/` chưa tồn tại → cột Epic để trống. `[CHƯA GIẢI QUYẾT]`
- **PIPE** = pipeline nghiên cứu ngoại tuyến `ml/` (step 05). Không phải module của ứng dụng web nhưng là chủ của BP-012, BR-ML-01 … 07 và của các file mà MOD-07, MOD-08 đọc.

## 2. Bảng sở hữu dữ liệu

| Dữ liệu | Chủ sở hữu (ghi) | Module chỉ đọc | Ghi chú |
| --- | --- | --- | --- |
| Bảng `users` | MOD-01 | MOD-06 (tên người dùng trong lịch sử, đếm RM-007) | Seed `admin`, `demo` lúc khởi động (`main.py:init_db`) |
| Bảng `audit_logs` | MOD-01 (hàm `deps.audit`) | — | Mọi module **ghi qua** hàm `audit`; chưa có endpoint đọc (Q-11) |
| File `vntsr/data/signs.json` (52 lớp) | MOD-02 | MOD-03, 04, 05, 06, PIPE (qua `vntsr.catalog`) | Dữ liệu tĩnh, đi kèm mã nguồn |
| Bảng `model_settings` | MOD-08 | MOD-03, 04, 05 (qua `model_service.resolve`) | Đồng bộ với registry lúc khởi động **và** khi `mtime` registry đổi (ADR-024, F-01 đã sửa) |
| Bảng `detection_runs`, `detection_items` | MOD-03 | MOD-06 (đọc, thống kê) | **Ngoại lệ đã biết:** MOD-04 ghi qua `detection_service.run_compare`; MOD-06 **xoá** lượt (`history.py:delete_run`); endpoint phản hồi của MOD-03 nằm trong `routers/history.py` |
| File ảnh `storage/uploads/<YYYYMM>/<uuid>.jpg` | MOD-03 (`detection_service.save_image`) | MOD-06 (trả ảnh, xoá khi không còn lượt tham chiếu) | |
| File `artifacts/models/registry.json`, trọng số trong `artifacts/models/` | PIPE (`ml.make_report`) | MOD-08 | Backend không ghi |
| File `artifacts/reports/**` (`summary.json`, `dataset_stats.json`, hình, bảng) | PIPE | MOD-07; MOD-02 (số mẫu theo lớp, ghép ở giao diện) | Backend trả nguyên văn |

Không có bảng vô chủ: 5 bảng trong `backend/app/models.py` (`users`, `audit_logs`, `model_settings`, `detection_runs`, `detection_items`) đều có chủ. Không có migration; bảng được tạo bằng `Base.metadata.create_all`.

## 3. Đồ thị phụ thuộc (không vòng)

Mũi tên `A --> B` nghĩa là "A cần B có trước".

```mermaid
flowchart LR
    PIPE[PIPE pipeline ml]
    M01[MOD-01 iam]
    M02[MOD-02 sign-catalog]
    M08[MOD-08 model-admin]
    M03[MOD-03 image-detection]
    M04[MOD-04 model-comparison]
    M05[MOD-05 realtime-detection]
    M06[MOD-06 history-stats]
    M07[MOD-07 experiment-results]

    M08 --> M01
    M08 --> PIPE
    M03 --> M01
    M03 --> M02
    M03 --> M08
    M04 --> M03
    M04 --> M08
    M05 --> M01
    M05 --> M03
    M05 --> M08
    M06 --> M01
    M06 --> M02
    M06 --> M03
    M07 --> M01
    M07 --> PIPE
    PIPE --> M02
```

Kiểm tra không vòng: thứ tự tô-pô `MOD-02, MOD-01, PIPE, MOD-08, MOD-03, MOD-04, MOD-05, MOD-06, MOD-07` thoả mọi cạnh. Trong code, chiều import cũng một chiều: `routers/detect.py` và `routers/history.py` → `services/detection_service.py` → `services/model_service.py`; không service nào import router.

## 4. Lịch vòng module

| Module | Chuỗi prompt | Việc còn lại chính |
| --- | --- | --- |
| MOD-01 | 03 (rà) → 05 → cổng | Thêm mã BR-IAM-05 … 07 vào code và test; test audit; màn hình đăng nhập, đăng ký, quản trị người dùng |
| MOD-02 | 03 (rà) → 05 → cổng | Màn hình danh mục và chi tiết biển |
| MOD-08 | 03 (sửa F-01) → 05 → cổng | Đồng bộ `model_settings` khi registry đổi; test tham số hoá theo bảng quyết định 27 dòng; màn hình quản trị model |
| MOD-03 | 03 (rà) → 04 → 05 → cổng | Rà theo skill `ai-feature-integration` (ngưỡng, fallback khi model lỗi); test biên còn thiếu; màn hình nhận diện + phản hồi |
| MOD-06 | 03 (rà) → 05 → cổng; PROMPT 06 cho thống kê, CSV | Chống chèn công thức trong CSV; chốt Q-06; màn hình lịch sử, thống kê |
| MOD-07 | PROMPT 06 | Chốt Q-07 (`/reports` công khai); test cho `ml.make_report`; màn hình kết quả |
| MOD-04 | 03 (rà) → 04 → 05 → cổng | Thêm mã BR-CMP-02, 03 vào code và test; giao diện hiển thị `errors[]`; đo VRAM khi so sánh 4 model |
| MOD-05 | 03 (sửa) → 04 → 05 → cổng | Kiểm lại quyền trong phiên WebSocket; chốt Q-13 (video); màn hình webcam |

## 5. Ước lượng và giả định

- T-shirt: S ≈ 0,5–1 ngày công, M ≈ 2–3 ngày công `[ƯỚC LƯỢNG]`. Chỉ tính **phần còn lại**; phần backend đã viết không tính.
- `[GIẢ ĐỊNH]` Pipeline step 05 tiếp tục sinh `registry.json` và `summary.json` đúng cấu trúc hiện tại (bản 01:03 ngày 2026-12-06 có E01, E02, X01).
- `[GIẢ ĐỊNH]` Demo một người dùng trên máy cục bộ; không cần hàng chờ suy luận hay giới hạn tần suất (GAP-09).
- `[GIẢ ĐỊNH]` Không thêm bảng mới; nếu Q-02 chốt "cần nhãn đúng" thì `detection_items` phải thêm cột và ước lượng MOD-03 tăng lên M.

## 6. Rủi ro kế hoạch

| Rủi ro | Module | Khả năng | Ảnh hưởng | Đối sách |
| --- | --- | --- | --- | --- |
| Registry đổi lúc server đang chạy làm model mới không đặt được mặc định, hoặc mất model mặc định (F-01) | MOD-08, MOD-03 | Cao (pipeline đang chạy song song) | Demo lỗi 400 / 503 | Sửa F-01 trước khi làm màn hình quản trị model |
| Code backend và test thay đổi song song với việc viết tài liệu (`detect.py`, `detection_service.py`, `history.py`, ba file test đổi trong khoảng 01:09–01:22) | Tất cả | Cao | Tài liệu lệch code | Chạy lại lệnh tự kiểm ở báo cáo step 06 trước khi chốt cổng |
| So sánh 4 model khi chỉ nạp được 3 (GAP-07), VRAM 4 GB | MOD-04 | Trung bình | Chậm do nạp / gỡ model liên tục, có thể hết bộ nhớ | Đo thật ở prompt 04; cân nhắc giới hạn 3 model hoặc nâng `VNTSR_MAX_LOADED_MODELS` |
| E2E mới có file (`tests/e2e/test_ui_smoke.py`, 11 test), chưa có bằng chứng chạy; chưa có UAT | Tất cả | Chắc chắn | Cổng module không đạt mục 8 | Chạy `python -m pytest tests/e2e -m e2e -v` khi server và giao diện ổn định, dán kết quả vào spec module |
| Phình phạm vi giao diện (docs/10) | Tất cả | Trung bình | Trễ mốc M6 | Chỉ làm màn hình ứng với FR mức Must trước |
| FR-051 video chưa quyết định (Q-13) | MOD-05 | Trung bình | Thiếu một yêu cầu mức Should | Chốt với GVHD; phương án tách khung ở trình duyệt |

## 7. Bảng phủ (kiểm tra chéo)

| Kiểm tra | Kết quả | Chi tiết |
| --- | --- | --- |
| BP có module chủ | 12 / 12 | BP-001, 011 → MOD-01 · BP-006 → MOD-02 · BP-002, 003 → MOD-03 · BP-004 → MOD-04 · BP-005 → MOD-05 · BP-007, 008 → MOD-06 · BP-009 → MOD-07 · BP-010 → MOD-08 · BP-012 → PIPE |
| BR có module chủ | 35 / 35 | Tiền tố quyết định chủ: `IAM` → MOD-01 · `CAT` → MOD-02 · `DET` → MOD-03 · `CMP` → MOD-04 · `RT` → MOD-05 · `HIS` → MOD-06 · `EXP` → MOD-07 · `MDL` → MOD-08 · `ML` → PIPE |
| SM có module chủ | 3 / 3 | SM-001 → MOD-03 · SM-002 → MOD-08 · SM-003 → MOD-01 |
| RM có module chủ | 24 / 24 | RM-001 … RM-012 → MOD-06 · RM-020 … RM-031 → MOD-07 (số do PIPE sinh) |
| Bảng có chủ | 5 / 5 | Mục 2 |
| Endpoint có module | 21 thao tác REST + 1 WebSocket | MOD-01: 5 · MOD-02: 2 · MOD-03: 2 · MOD-04: 1 · MOD-05: 1 WS · MOD-06: 6 · MOD-07: 2 · MOD-08: 2 · chung: `GET /health` |
| FR mức Must truy được tới module | 23 / 23 | FR-001 … 007 → PIPE · FR-010 … 012 → MOD-01 · FR-020, 021 → MOD-02 · FR-030 … 032 → MOD-03 · FR-040 → MOD-04 · FR-060, 061 → MOD-06 · FR-070 → MOD-07 · FR-080 … 082 → MOD-08 · FR-090 → chung |
| Phụ thuộc vòng | 0 | Mục 3 |

## 8. Module DoD (áp dụng cho mọi module)

| # | Tiêu chí | Ghi chú riêng của dự án |
| :-: | --- | --- |
| 1 | Mọi BR có code ghi mã BR + test có tên chứa mã BR, chạy qua | 20 mã đề xuất (⊕) chưa có trong code; xem BR_COVERAGE |
| 2 | Migration lên / xuống trên CSDL sạch; ràng buộc DB cho BR loại CONSTRAINT | `NOT APPLICABLE` cho migration (dự án dùng `create_all`, SQLite); ràng buộc DB vẫn áp dụng |
| 3 | Endpoint khớp `docs/13`, OpenAPI cập nhật, lỗi trả mã thống nhất | Schema phản hồi trong OpenAPI còn rỗng ở nhiều endpoint (X-09) |
| 4 | Quyền kiểm ở server, test 401 / 403 cho mỗi action; giao diện ẩn / khoá theo quyền | |
| 5 | Chuyển trạng thái chỉ qua một chỗ theo SM; chuyển sai bị chặn và có test | |
| 6 | Audit log cho thao tác ghi quan trọng | Đã ghi; chưa test nào kiểm dòng audit |
| 7 | Màn hình nối API thật, đủ 4 trạng thái, không mock luồng chính | Đang triển khai |
| 8 | Integration test + ít nhất 1 E2E happy path + nhánh lỗi chính | E2E đã có file, chưa có bằng chứng chạy |
| 9 | File spec module ghi bằng chứng; issue liên quan đóng qua PR | Không dùng GitHub → chỉ ghi bằng chứng trong file |

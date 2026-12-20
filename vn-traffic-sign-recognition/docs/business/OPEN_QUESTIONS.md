# Câu hỏi mở — VN-TSR

> Step 06 · prompt 01 · Soạn 2026-12-06.
> Mỗi câu ghi **giả định đang dùng** (chính là hành vi hiện tại của code) để công việc không bị chặn. Trả lời xong thì sửa BR / SM / RM tương ứng và đánh dấu "Đã chốt".

## 1. Nguồn đã phân tích

| Nguồn | Dùng để |
| --- | --- |
| `backend/app/**` (routers, services, models, schemas, deps, errors, config, main) | Hành vi thật của API, mã lỗi, phân quyền |
| `tests/**` (99 test thu thập được lúc 01:23; `88 passed, 11 deselected` — 11 test `e2e` cần server nên không chạy) | Tên test, hành vi đã được khẳng định |
| `vntsr/**`, `ml/**`, `ml/configs/*.yaml` | Engine, danh mục 52 lớp, pipeline nghiên cứu |
| `artifacts/reports/summary.json`, `artifacts/models/registry.json` (bản 01:03 ngày 2026-12-06) | Cấu trúc số liệu thật |
| `docs/01`, `docs/04`, `docs/10`, `docs/13`, `docs/14`, `docs/16`, `docs/api/openapi.json` | Yêu cầu FR / NFR, GAP-01 … GAP-12, ADR |
| Chạy thử trên CSDL test tạm (không GPU, engine giả của `tests/conftest.py`) | Xác minh các hành vi chưa có test |

## 2. Câu hỏi

| Mã | Câu hỏi | Liên quan | Mức | Giả định đang dùng (= code hiện tại) | Ai trả lời |
| --- | --- | --- | --- | --- | --- |
| Q-01 | Ngưỡng tự chấp nhận 0,60 dùng chung cho mọi model có hợp lý không, khi mỗi model có `operating_conf` riêng (E01: 0,15; X01: 0,20) và phân bố điểm của Faster R-CNN khác YOLO? | BR-DET-05, SM-001, RM-004 | Cao | Một ngưỡng toàn cục `VNTSR_AUTO_ACCEPT_SCORE = 0.60`, chốt vào `trusted` lúc lưu | Sinh viên + GVHD |
| Q-02 | Phản hồi "sai" có cần ghi **nhãn đúng** (lớp nào mới đúng) và có cần báo **biển bị bỏ sót** không? Hiện chỉ có `correct` / `wrong` nên dữ liệu phản hồi chưa dùng lại được để huấn luyện | BR-DET-06, RM-006, BP-003 | Cao | Chỉ lưu `correct` / `wrong` / rỗng cho biển đã phát hiện | Sinh viên + GVHD |
| Q-03 | So sánh nhiều model: khi một model lỗi thì trả kết quả các model còn lại hay huỷ toàn bộ? | BR-CMP-03⊕, FR-040, GAP-01 | **Đã chốt trong code (01:16)** | Cô lập lỗi từng model: model lỗi nằm trong `errors[]`, model thành công vẫn được lưu; mọi model đều lỗi → trả lỗi, không lưu gì. Test `test_compare_isolates_failing_model_FR_040`. Còn lại: giao diện phải hiển thị `errors[]` | — |
| Q-04 | Truy cập lượt của người khác trả 403 (lộ sự tồn tại) hay 404? | BR-HIS-01, PERMISSION_MATRIX P-4 | Trung bình | 403 `FORBIDDEN`; test đang khẳng định 403; docs/14 đã ghi nhận | Sinh viên |
| Q-05 | Admin có được **phản hồi đúng/sai** và **xoá** lượt của người khác không? Phản hồi của admin đang được tính chung vào RM-006 của chủ lượt | BR-HIS-01, BR-DET-06 | Trung bình | Được (qua `get_run`); chưa có test khẳng định cho xoá và phản hồi | Sinh viên |
| Q-06 | Tham số `days` của thống kê chỉ áp cho biểu đồ theo ngày, các thẻ tổng là toàn thời gian — có đúng ý không? Ranh giới ngày theo UTC hay giờ Việt Nam? | RM-001 … RM-011 | Trung bình | `days` chỉ áp cho `by_day`; ngày tính theo UTC | Sinh viên |
| Q-07 | Thư mục `/reports` (gồm `summary.json`, hình) có nên công khai không, khi `GET /experiments/*` yêu cầu đăng nhập? | BR-EXP-01⊕, GAP-10, P-1 | Trung bình | Công khai (không kiểm tra); docs/14 xếp rủi ro thấp | Sinh viên |
| Q-08 | Model tham chiếu `X01_ref_yolo11m_kaggle` (`source = external`) có được phép làm model mặc định của ứng dụng không? Giấy phép của trọng số có cho phép dùng trong sản phẩm khóa luận? | BR-MDL-01, BR-MDL-05⊕ | Trung bình | Không cấm; model mặc định lúc khởi tạo là model `recommended`, không có thì model đầu tiên trong registry | Sinh viên + GVHD |
| Q-09 | Xoá lượt là xoá cứng (mất cả phản hồi, thống kê giảm theo). Có cần xoá mềm hoặc giữ số liệu tổng không? | BR-HIS-02⊕, RM-001 … RM-011 | Trung bình | Xoá cứng; ảnh dùng chung của một lần so sánh chỉ bị xoá khi không còn lượt nào tham chiếu | Sinh viên |
| Q-10 | Có cần đổi mật khẩu, đăng xuất phía server (thu hồi token), xoá tài khoản không? | MOD-01, GAP-05 | Trung bình | Chưa có; đăng xuất chỉ là xoá token ở trình duyệt; khoá tài khoản là cách vô hiệu hoá duy nhất | Sinh viên |
| Q-11 | Admin có cần màn hình / endpoint đọc nhật ký thao tác (`audit_logs`) không? FR-014 yêu cầu ghi, chưa yêu cầu đọc | FR-014, MOD-01 | Thấp | Chỉ ghi, đọc trực tiếp trong SQLite | Sinh viên |
| Q-12 | Khi `registry.json` đổi lúc server đang chạy (pipeline vừa sinh model mới), có cần tự đồng bộ `model_settings` không, hay quy ước phải khởi động lại? | BR-MDL-01, BR-MDL-05⊕, BP-012 | **Đã chốt trong code (step 06)** | Tự đồng bộ ở request kế tiếp khi `mtime` registry đổi (ADR-024); F-01 đã sửa, có test. Sinh viên có thể đổi sang quy ước khởi động lại | — |
| Q-13 | FR-051 (nhận diện tệp video, mức Should) có làm trong phạm vi khóa luận không, và làm ở trình duyệt (tách khung gửi qua WebSocket) hay ở server? | FR-051, GAP-02, MOD-05 | Trung bình | Chưa cài đặt; MOD-05 chỉ có webcam qua `WS /realtime` | Sinh viên + GVHD |
| Q-14 | Phiên thời gian thực đang mở có phải bị ngắt khi tài khoản bị khoá hoặc model bị tắt giữa phiên không? | BR-RT-01, BR-IAM-03, P-2 | **Đã chốt trong code (step 06)** | Có: kiểm lại mỗi 2 giây, đóng 4401 (tài khoản/token) hoặc 4400 (model) — ADR-025; F-02 đã sửa, có test | — |
| Q-15 | Có giới hạn số dòng / khoảng thời gian cho file CSV xuất không? | BR-HIS-03⊕, RM-012 | Thấp | Không giới hạn; dựng toàn bộ trong bộ nhớ | Sinh viên |

## 3. Năm câu cần trả lời trước

> Q-03, Q-12, Q-14 đã được chốt trong code (ADR-022, ADR-024, ADR-025); còn lại theo thứ tự ưu tiên:

1. **Q-07** — `/reports` công khai hay chỉ cho người đã đăng nhập (F-04).
2. **Q-08** — model `external` (X01) có được làm mặc định không, và ghi công/giấy phép hiển thị ở đâu.
3. **Q-01** — ngưỡng 0,60 toàn cục; ảnh hưởng trực tiếp tới tỉ lệ "cần kiểm tra" và là điểm hội đồng dễ hỏi.
4. **Q-02** — phạm vi của human-in-the-loop; quyết định có cần đổi schema `detection_items` hay không.
5. **Q-06** — kỳ tính của thống kê; cần chốt trước khi màn hình thống kê hoàn thiện.

## 4. Đối chiếu tài liệu ↔ code (kết quả cross-check)

| Mã | Tài liệu | Code / thực tế | Xử lý đề xuất |
| --- | --- | --- | --- |
| X-01 | `docs/01` FR-040: "một model lỗi không làm hỏng kết quả model khác" (Must) | **Đã khớp từ 01:16:** `detection_service.py:run_compare` cô lập lỗi từng model, phản hồi có `errors[]`; docs/13 đã ghi GAP-01 đóng | Không cần xử lý; thêm mã BR-CMP-03 vào chú thích code |
| X-02 | `docs/01` FR-051 video | Chưa có endpoint (GAP-02) | Chốt Q-13 |
| X-03 | `docs/01` FR-090: health trả trạng thái CSDL và thiết bị | `main.py:health` chỉ trả `status`, `version`, số model, model đang nạp (GAP-04) | Bổ sung hoặc hạ yêu cầu |
| X-04 | `docs/01` UC-02 ghi actor "User" | `GET /signs` công khai, khách cũng xem được; docs/14 đã ghi "công khai trong mã hiện tại" | Sửa UC-02 thành "Khách, User" |
| X-05 | `docs/01` NFR-007: đề xuất JWT ≤ 60 phút | `config.py`: 720 phút; khoá ký và mật khẩu `admin` / `demo` có giá trị mặc định (GAP-05) | Đặt `.env` trước khi demo trên mạng dùng chung |
| X-06 | `docs/01` FR-021: trang chi tiết biển có số mẫu | `GET /signs/{class_id}` không trả số mẫu; giao diện phải ghép từ `GET /experiments/dataset` — endpoint này cần đăng nhập nên **khách không thấy số mẫu** (GAP-03) | Chấp nhận, hoặc đưa số mẫu vào `signs.json` |
| X-07 | `docs/13` GAP-12: "chưa có tài liệu định nghĩa BR" | Đã có `docs/business/BUSINESS_RULES.md` (15 BR có trong code + 19 mã đề xuất) | Đóng GAP-12 khi step 06 prompt 01 được duyệt |
| X-08 | Quy trình step 06 tham chiếu `docs/database/`, `issue-drafts/` | `docs/database/` xuất hiện lúc 01:19–01:22 (sau khi phần lớn tài liệu này được soạn; **chưa đối chiếu** với bảng sở hữu dữ liệu của MODULE_PLAN). `issue-drafts/` chưa tồn tại. Không có migration (`Base.metadata.create_all`) | Đối chiếu `docs/database/TABLE_DICTIONARY.md` với MODULE_PLAN mục 2 ở lần rà kế tiếp; Module DoD mục "migration" chấm `NOT APPLICABLE` kèm lý do |
| X-09 | `docs/api/openapi.json` | `/detect`, `/compare`, `/history*`, `/stats/overview`, `/models` có schema phản hồi rỗng (router không khai `response_model`; `RunOut`, `ItemOut`, `Page` trong `schemas.py` không được dùng) | Khai `response_model` để sinh API client có kiểu |
| X-10 | `docs/13` mục lỗi: `VALIDATION_ERROR` là 422 | ~~`POST /detect` với `kind` sai trả 400~~ — **đã sửa 2026-12-06**: trả 422 (F-09) | Đã thống nhất 422 |

Các điểm lệch được ghi ở lần rà trước (ADR-011 Argon2, ADR-013 HTTP, NFR-004 "2 model", `ml.run_queue --exps`, docs/14 về danh mục và 404) **đã được sửa trong tài liệu** trước 01:10 ngày 2026-12-06; đã kiểm lại bằng grep, không còn lệch.

# 14 · Bảo mật, quyền riêng tư và AI có trách nhiệm

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/01](01_requirements.md), [docs/06](06_dataset_and_data_pipeline.md), [docs/13](13_api_and_interface_contracts.md)
>
> Chỉ nêu các mục phù hợp bối cảnh: ứng dụng demo một máy, không dùng LLM. Tài liệu đã được đối chiếu với mã `backend/app/` tại ảnh chụp 2026-12-06: biện pháp nào **đã có trong mã** được ghi rõ, phần còn lại là `[ĐỀ XUẤT]`. Chưa có đợt rà soát bảo mật độc lập (việc của step 07); mục 12 liệt kê các điểm hở đã thấy khi đọc mã.

## 1. Dữ liệu nhạy cảm

| Dữ liệu | Mức nhạy cảm | Ghi chú |
| --- | --- | --- |
| Ảnh trong bộ VNTS | Thấp đến trung bình | Ảnh đường phố công khai, có thể thấy người đi đường và biển số xe. Dự án dùng theo license của bộ dữ liệu, không trích xuất hay nhận dạng danh tính |
| Ảnh người dùng tải lên | Trung bình | Có thể chứa khuôn mặt, biển số, vị trí. Chỉ lưu cục bộ trên máy chạy ứng dụng (`backend/storage/uploads/`, đã mã hoá lại thành JPEG) |
| Khung hình webcam | Trung bình | **Không lưu** (chỉ xử lý trong bộ nhớ) |
| Tài khoản | Trung bình | Tên đăng nhập, tên hiển thị, mật khẩu đã băm. Không thu email, số điện thoại |
| Nhật ký thao tác (`audit_logs`) | Thấp đến trung bình | Ai làm gì, lúc nào (đăng ký, đăng nhập, đổi quyền, đổi trạng thái model, xuất và xoá lịch sử, phản hồi). Không chứa mật khẩu hay token |
| Thông tin cá nhân trong hồ sơ khóa luận (họ tên, MSSV, điện thoại, email) | Cá nhân | Các biểu mẫu trong `docs/BM Khóa luận tốt nghiệp/` hiện là mẫu trống; khi đã điền thì không đưa bản đã điền vào repo công khai |

## 2. Quyền riêng tư và lưu trữ

- Ảnh tải lên qua MOD-03, MOD-04 được lưu để hiển thị lịch sử; người dùng xoá được từng lượt (FR-061); file ảnh được xoá khi không còn lượt nào tham chiếu (ảnh của một lần so sánh dùng chung cho nhiều lượt) — đã có trong mã.
- Phản hồi đúng / sai của người dùng (FR-034) chỉ dùng cho thống kê trong ứng dụng.
- Không gửi ảnh hay dữ liệu người dùng ra dịch vụ bên ngoài; suy luận chạy hoàn toàn cục bộ (NFR-009).
- Ảnh người dùng **không** được dùng để huấn luyện lại model.
- Thời hạn lưu `[ĐỀ XUẤT]`: không giới hạn trong demo. Dọn trước khi giao máy hoặc nộp sản phẩm: `python scripts/purge_storage.py` (mặc định chỉ chạy thử; `--yes` xoá mọi lượt nhận diện và ảnh trong `storage/uploads/`, giữ tài khoản và cấu hình model; `--audit` xoá cả nhật ký thao tác) `[ĐÃ XÁC MINH]` — `tests/unit/test_purge_storage.py`. Trước 2026-12-06 tài liệu nêu lệnh này nhưng mã chưa có (phát hiện ở quality gate QA-01).
- Ảnh chụp màn hình đưa vào khóa luận nên dùng ảnh từ bộ dữ liệu hoặc ảnh tự chụp không lộ danh tính người khác.

## 3. Quyền truy cập

Hai vai trò; kiểm tra ở server trên từng endpoint bằng dependency `current_user` / `require_admin` (đã có trong mã, có test ma trận trong `tests/api/test_auth_rbac.py`). Ma trận quyền (nguồn cho test TC-012):

| Tài nguyên / hành động | Khách | user | admin |
| --- | :---: | :---: | :---: |
| Đăng ký, đăng nhập, health | Có | Có | Có |
| Xem danh mục biển (MOD-02) | Có (công khai trong mã hiện tại) | Có | Có |
| Nhận diện ảnh, so sánh, thời gian thực (MOD-03, 04, 05) | Không | Có | Có |
| Xem, xoá, xuất CSV lịch sử **của mình**; phản hồi đúng / sai (MOD-06) | Không | Có | Có |
| Xem, xoá lịch sử **của người khác** | Không | Không | Có |
| Thống kê của mình / toàn hệ thống | Không | Của mình | Tất cả |
| Xem kết quả thực nghiệm (MOD-07) | Không | Có | Có |
| Xem danh sách model | Không | Chỉ model đang bật | Tất cả |
| Bật/tắt model, đặt mặc định (MOD-08) | Không | Không | Có |
| Liệt kê, khoá, đổi vai trò người dùng (MOD-01) | Không | Không | Có |

Quy tắc bổ sung (theo mã): truy cập bản ghi của người khác trả **403** `FORBIDDEN` (đề xuất ban đầu là 404 để không tiết lộ sự tồn tại; mã số lượt là số nguyên tăng dần nên 403 cho biết bản ghi có tồn tại, rủi ro thấp trong demo); admin không tự khoá hoặc tự hạ quyền chính mình; tài khoản `admin` và `demo` được tạo từ cấu hình khi khởi động lần đầu; đăng ký công khai luôn tạo vai trò `user`. Ngoại lệ đang có: thư mục tĩnh `/reports` (hình, `summary.json`) truy cập được không cần đăng nhập, xem mục 12.

## 4. Quản lý secrets

| Secret | Nơi lưu | Quy tắc |
| --- | --- | --- |
| Khoá ký JWT (`VNTSR_SECRET_KEY`) | `.env` cục bộ | Sinh ngẫu nhiên ≥ 32 ký tự, không dùng giá trị mẫu. **Hiện trạng (BE-01):** với `VNTSR_ENV=production`, ứng dụng từ chối khởi động nếu còn giá trị mặc định hoặc khoá < 32 ký tự; ở `dev` chỉ cảnh báo |
| Mật khẩu tài khoản `admin`, `demo` ban đầu | `.env` cục bộ | Có giá trị mẫu công khai trong `config.py` và `.env.example`; `VNTSR_ENV=production` từ chối khởi động nếu còn giá trị mẫu (BE-01). Chưa có chức năng đổi mật khẩu |
| Thông tin đăng nhập Kaggle | Ngoài repo (thư mục người dùng) | Không chép vào dự án, không ghi vào tài liệu |

`.gitignore` đã chặn `.env`, `.env.*` (trừ `.env.example`), `*.key`, `*.pem`, `*.db` `[ĐÃ XÁC MINH]`. Trước mỗi commit: rà `git status` và nội dung thay đổi để tìm secrets và file lớn.

## 5. Xác thực

- Mật khẩu: băm có salt bằng `bcrypt` (đã có trong mã, xem ADR-011); không lưu hay ghi log mật khẩu gốc; schema phản hồi không chứa `password_hash`. Quy tắc mật khẩu: 8–72 ký tự, có cả chữ và số.
- JWT: thuật toán HS256, chứa định danh người dùng, vai trò và hạn dùng; người dùng và vai trò được **đọc lại từ cơ sở dữ liệu** ở mỗi yêu cầu nên việc khoá tài khoản hay đổi vai trò có hiệu lực ngay (đã có trong mã). Thời hạn mặc định trong mã là 720 phút; NFR-007 đề xuất rút ngắn khi không phải demo (GAP-05).
- Giới hạn số lần đăng nhập sai liên tiếp (Should) để hạn chế dò mật khẩu: **chưa có** trong mã.
- Thông báo đăng nhập sai dùng chung cho sai tên và sai mật khẩu (đã có); riêng tài khoản bị khoá trả `ACCOUNT_LOCKED` sau khi mật khẩu đã đúng.
- Rủi ro chấp nhận cho demo: không có HTTPS khi chạy `localhost`; token lưu ở trình duyệt. Nếu mở ra mạng khác phải đặt sau reverse proxy có TLS.

## 6. Kiểm soát upload và input không tin cậy

| Rủi ro | Biện pháp |
| --- | --- |
| File độc hại giả dạng ảnh | Đã có: kiểm tra `Content-Type`, giải mã bằng OpenCV, từ chối nếu không giải mã được; ảnh được **mã hoá lại** thành JPEG trước khi lưu nên nội dung gốc không nằm trên đĩa |
| Ảnh cực lớn gây cạn bộ nhớ | Đã có: giới hạn dung lượng (10 MB) và cạnh dài (4096 px). Lưu ý: dung lượng được kiểm tra **sau khi** đọc toàn bộ thân yêu cầu vào bộ nhớ và kích thước được kiểm tra sau khi giải mã; chấp nhận được cho demo, nên chặn sớm hơn nếu mở ra mạng `[ĐỀ XUẤT]` |
| Ghi đè file, thoát thư mục qua tên file | Đã có: server sinh tên file bằng UUID; tên do client gửi chỉ lưu làm nhãn hiển thị (cắt 200 ký tự). Phục vụ bản build frontend có kiểm tra đường dẫn nằm trong thư mục build |
| Luồng khung hình liên tục chiếm GPU | Mỗi khung chịu cùng giới hạn như ảnh; một suy luận tại một thời điểm. Chưa có giới hạn tần suất hay timeout (GAP-09). Xử lý tệp video chưa có (GAP-02) |
| Client chỉ định đường dẫn model | Đã có: chỉ nhận `model_id` thuộc `registry.json`; trường `path` không trả về client |
| Tấn công chèn truy vấn | Dùng ORM với tham số hoá; không ghép chuỗi SQL |
| Nội dung do người dùng nhập hiển thị lại | React thoát ký tự mặc định; không chèn HTML thô |
| Nạp file model không tin cậy | File `.pt` dùng cơ chế tuần tự hoá có thể thực thi mã khi nạp. **Chỉ nạp** checkpoint do dự án huấn luyện và trọng số từ nguồn chính thức; mô hình tham chiếu tải từ Kaggle phải được xem là không tin cậy cho tới khi kiểm tra nguồn, và ưu tiên chuyển sang ONNX trước khi đưa vào web app `[ĐỀ XUẤT]`. **Hiện trạng:** `X01_ref_yolo11m_kaggle/best.pt` (tải từ Kaggle) đã được nạp trực tiếp ở dạng `.pt` khi đánh giá và có thể được web app nạp; đây là rủi ro đã chấp nhận ngầm, cần người dùng xác nhận hoặc thay bằng bản ONNX. Checkpoint Faster R-CNN được nạp với `weights_only=True` (an toàn hơn) |

Rủi ro prompt injection: **không áp dụng** (không dùng LLM, RAG hay agent trong sản phẩm).

## 7. Rủi ro đầu ra sai

| Loại sai | Hậu quả trong bối cảnh dự án | Giảm thiểu |
| --- | --- | --- |
| Bỏ sót biển (đặc biệt biển nhỏ, lớp hiếm) | Người dùng tưởng không có biển | Hiển thị ngưỡng đang dùng; ghi rõ giới hạn trong giao diện |
| Gán nhầm lớp (ví dụ nhầm giới hạn tốc độ 40 và 60) | Thông tin sai về luật | Luôn hiển thị độ tin cậy; trang chi tiết biển ghi "mô tả tóm lược, không thay thế quy chuẩn" |
| Phát hiện thừa trên nền | Gây nhiễu | Ngưỡng `conf` mặc định chọn trên validation |
| Kết quả điểm thấp | Dễ sai | Đã có: biển dưới ngưỡng `VNTSR_AUTO_ACCEPT_SCORE` (0,60) được gắn "cần kiểm tra", người dùng xác nhận đúng / sai (ADR-016) |

**Giới hạn sử dụng (hiển thị trong ứng dụng và README):** hệ thống phục vụ học tập và nghiên cứu; **không** dùng để hỗ trợ lái xe, ra quyết định an toàn giao thông hay xử phạt; kết quả có thể sai.

## 8. Thiên lệch và nhóm bị ảnh hưởng

- **Thiên lệch theo lớp:** dữ liệu mất cân bằng (P.130 có 1.071 hộp, W.233 có 3 hộp); model sẽ tốt hơn nhiều ở lớp phổ biến. Báo cáo AP theo lớp kèm số mẫu, không chỉ báo trung bình.
- **Thiên lệch theo bối cảnh:** dữ liệu từ số ít hành trình; chưa có bằng chứng về hiệu năng ở vùng miền, thời tiết, ban đêm, loại camera khác. Không tuyên bố tổng quát hoá khi chưa đo.
- **Thiên lệch theo kích thước:** biển ở xa (nhỏ) bị bỏ sót nhiều hơn; báo cáo AP theo kích thước.
- Không có thuộc tính con người nào được dự đoán; rủi ro phân biệt đối xử theo nhóm người không áp dụng trực tiếp.

## 9. Trung thực khoa học

Đây là rủi ro đạo đức chính của một khóa luận thực nghiệm:

- Không báo cáo số liệu không do dự án đo; số của nguồn khác phải ghi nguồn và điều kiện.
- Mô hình tham chiếu công khai: ghi nguồn + tác giả, **không** trình bày như kết quả của dự án, **không** so sánh công bằng trên tập test của dự án ([docs/07](07_experiment_and_evaluation.md#14-mô-hình-tham-chiếu-công-khai)).
- Tập test dùng một lần; mọi lần chạy test có nhật ký.
- Kết quả xấu, thực nghiệm thất bại và giới hạn phải được nêu.
- Mọi bảng, hình truy vết được tới artifact (NFR-006).

## 10. License

| Thành phần | License | Nghĩa vụ và rủi ro |
| --- | --- | --- |
| Dữ liệu VNTS | CC BY-SA 4.0 | Ghi công, dẫn link license, nêu thay đổi; phần phái sinh (dữ liệu đã chia lại, và có thể cả các sản phẩm khác tuỳ cách diễn giải) phát hành cùng license. Phù hợp mục đích học thuật |
| Ultralytics (mã, trọng số pretrained, model huấn luyện ra) | AGPL-3.0 | Phù hợp khóa luận. Nếu công bố hoặc cung cấp ứng dụng qua mạng cho người khác thì phải mở mã nguồn toàn bộ theo AGPL-3.0. **Thương mại hoá mà không mở mã cần Enterprise License** |
| torchvision, PyTorch, FastAPI, SQLAlchemy, React và các thư viện khác | Giấy phép mở dễ dãi (cần xác minh từng gói khi lập danh sách dependency) | Giữ thông báo bản quyền |
| Mô hình tham chiếu Kaggle (X01, YOLO11m của `duchung03`) | Notebook: chưa xác định; trọng số nền thuộc Ultralytics (AGPL-3.0) | `[CHƯA GIẢI QUYẾT]` đã dùng cục bộ; không phân phối lại, không đưa file trọng số vào gói nộp khi chưa rõ license; luôn ghi nguồn + tác giả |
| Mã nguồn của dự án | Chưa quyết định | `[CHƯA GIẢI QUYẾT]` do dùng Ultralytics, lựa chọn tương thích tự nhiên là AGPL-3.0; quyết định ở step 08 |
| Văn bản QCVN 41 | Văn bản quy phạm | Chỉ trích dẫn; mô tả trong catalog là diễn giải tóm lược |

Đây là phân tích kỹ thuật, không phải tư vấn pháp lý; trước khi công bố rộng rãi hoặc thương mại hoá cần ý kiến chuyên môn.

## 11. Tổng hợp biện pháp và yêu cầu liên quan

| Biện pháp | Yêu cầu | Kiểm chứng |
| --- | --- | --- |
| Băm mật khẩu, JWT có hạn, secrets qua môi trường | NFR-007 | TC-110 |
| Kiểm soát upload | NFR-008, FR-032 | TC-111, TC-032 |
| Ma trận quyền kiểm tra ở server | FR-012 | TC-012 |
| Cô lập dữ liệu người dùng | FR-061 | TC-061 |
| Không ghi dữ liệu nhạy cảm vào log | NFR-014 | Rà log ở M7 |
| Ghi công và cảnh báo giới hạn | NFR-013 | Kiểm tra giao diện và README |
| Truy vết số liệu | NFR-006 | Kiểm tra ở M7 |

## 12. Điểm hở đã thấy khi đọc mã (2026-12-06)

Chưa phải kết quả kiểm thử bảo mật; là ghi nhận khi đối chiếu mã `backend/app/` với tài liệu này. Mã tương ứng ở [docs/13](13_api_and_interface_contracts.md#9-chênh-lệch-giữa-mã-hiện-có-và-yêu-cầu).

| Điểm | Mức độ trong bối cảnh demo một máy | Đề xuất |
| --- | --- | --- |
| Khoá ký JWT và mật khẩu `admin` / `demo` có giá trị mặc định trong mã | Thấp (production bị chặn — BE-01); trung bình nếu chạy `dev` trên mạng dùng chung | Đặt `VNTSR_ENV=production` khi mở ra mạng; thêm chức năng đổi mật khẩu |
| Token hạn 720 phút (GAP-05) | Thấp | Rút ngắn hoặc ghi nhận là lựa chọn cho demo |
| Thư mục `/reports` công khai, gồm `summary.json` có tên CPU, GPU (GAP-10) | Thấp | Chấp nhận (không có dữ liệu cá nhân) hoặc chỉ mở `figures/` và `signs/` |
| Token WebSocket nằm trong query string (GAP-10) | Thấp – trung bình; cần kiểm tra log truy cập có ghi địa chỉ đầy đủ hay không | Token ngắn hạn riêng cho WebSocket; không lưu log truy cập có query |
| Chưa giới hạn số lần đăng nhập sai, chưa giới hạn tần suất | Thấp | Thêm khi mở ra mạng |
| CORS cho phép mọi phương thức và header với các origin trong `VNTSR_CORS_ORIGINS` | Thấp (danh sách origin mặc định chỉ là máy cục bộ) | Giữ danh sách origin hẹp |
| Nạp file `.pt` tải từ Kaggle (X01) | Trung bình (thực thi mã khi nạp nếu file bị cài mã độc) | Xác nhận nguồn; chuyển sang ONNX; hoặc gỡ khỏi registry |
| Token nằm trong query string (WebSocket, ảnh lịch sử) | Thấp | Đã che `token=***` trong log uvicorn, ảnh nhận header `Authorization`; đưa token ra khỏi URL ở BE-03. Log ứng dụng `vntsr.access` không ghi query (BE-02) |
| Chưa giới hạn số lần đăng nhập sai | Thấp – Trung bình | Đăng nhập sai đã được ghi audit `auth.login_failed` (không ghi mật khẩu); giới hạn tần suất đề xuất ở step 07 |
| CSV xuất lịch sử mở bằng Excel | Thấp | Ô bắt đầu bằng `= + - @` được thêm `'` (chống CSV injection, F-03) |


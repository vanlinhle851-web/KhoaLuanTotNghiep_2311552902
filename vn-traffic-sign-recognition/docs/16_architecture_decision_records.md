# 16 · Nhật ký quyết định kiến trúc (ADR)

> Step 01 · Cập nhật: 2026-12-06 · Các step sau **ghi tiếp** vào file này, không sửa nội dung ADR cũ; quyết định thay đổi thì thêm ADR mới và đánh dấu ADR cũ `Superseded`.
>
> Trạng thái: `Accepted` (đã chốt theo PIPELINE_STATE hoặc yêu cầu người dùng) · `Accepted theo mã` (quyết định đã thể hiện trong mã có sẵn tại ảnh chụp 2026-12-06, chưa có người duyệt tường minh) · `Proposed` (đề xuất của tài liệu, chờ step 02 hoặc người dùng duyệt) · `Open` (chưa giải quyết) · `Superseded`.
>
> Ghi chú: ADR-007, ADR-011, ADR-013 ban đầu là đề xuất của step 01; mã backend và pipeline được viết song song đã chọn phương án khác ở một số điểm. Vì các ADR đó chưa từng ở trạng thái `Accepted`, chúng được cập nhật tại chỗ để phản ánh mã, phương án đề xuất ban đầu vẫn được giữ lại trong mục "Phương án".

## Tóm tắt

| ID | Quyết định | Trạng thái |
| --- | --- | --- |
| ADR-001 | Bài toán là object detection một bước, 52 lớp | Accepted |
| ADR-002 | Dùng VNTS; chia theo cảnh có phân tầng lớp | Accepted |
| ADR-003 | Ưu tiên model có sẵn: chỉ fine-tune kiến trúc có sẵn từ pretrained chính thức | Accepted |
| ADR-004 | Ma trận 10 thực nghiệm trên ba họ kiến trúc, giới hạn cỡ n/s | Accepted |
| ADR-005 | Bộ đánh giá thống nhất pycocotools; chọn trên val; test một lần | Accepted |
| ADR-006 | Model công khai huấn luyện sẵn trên VNTS chỉ là mô hình tham chiếu | Accepted; X01 đã tích hợp; license notebook `Open` |
| ADR-007 | Web app chạy bản PyTorch, ONNX, OpenVINO qua một lớp engine; TensorRT chỉ để benchmark | Accepted theo mã |
| ADR-008 | Backend FastAPI + SQLAlchemy + SQLite | Accepted (theo PIPELINE_STATE, nhãn đề xuất) |
| ADR-009 | Frontend React 18 + Vite + TypeScript + Tailwind CSS + Recharts, build tĩnh do FastAPI phục vụ | Accepted (theo PIPELINE_STATE, nhãn đề xuất) |
| ADR-010 | Monolith một tiến trình; suy luận đồng bộ trong tiến trình | Accepted theo mã |
| ADR-011 | JWT + hai vai trò; băm mật khẩu bằng bcrypt | Accepted theo mã; thời hạn token `Open` |
| ADR-012 | Số liệu báo cáo commit vào git; dữ liệu và trọng số thì không | Accepted |
| ADR-013 | Webcam: gửi khung hình qua WebSocket | Accepted theo mã |
| ADR-014 | Tắt lật ngang cho mọi thực nghiệm từ E02 | Accepted (có điều kiện xem lại) |
| ADR-015 | Registry model là file JSON do pipeline sinh; cơ sở dữ liệu chỉ giữ trạng thái vận hành | Accepted theo mã |
| ADR-016 | Ngưỡng tin cậy nghiệp vụ và vòng phản hồi đúng / sai của người dùng | Accepted theo mã; giá trị ngưỡng `Proposed` |
| ADR-017 | Giảm ngân sách epoch của E07, E10 và chạy E08 ở độ phân giải gốc | Accepted (theo người điều phối) |
| ADR-018 | Quy tắc tự động chọn model khuyến nghị (mAP val cao nhất, ưu tiên ≥ 30 FPS) | Accepted theo mã; ngưỡng FPS `Proposed` |
| ADR-019 | Thêm thực nghiệm E11 chia ngẫu nhiên theo ảnh để đo rò rỉ dữ liệu | Accepted theo mã |
| ADR-020 | Modular monolith không tách lớp repository; truy vấn SQLAlchemy nằm trong service/router | Accepted theo mã (step 02) |
| ADR-021 | Tạo lược đồ bằng `create_all`, chưa dùng Alembic | Accepted theo mã; migration `Proposed` |
| ADR-022 | So sánh đa model cô lập lỗi từng model; các model thành công ghi trong một transaction | Accepted (step 02) |
| ADR-023 | Ghi CSDL trước, thao tác file sau; COMMIT lỗi thì dọn file vừa ghi | Accepted (step 02) |

---

## ADR-001 · Object detection một bước

- **Bối cảnh:** cần định vị và phân loại biển báo trong ảnh hành trình.
- **Vấn đề:** dùng một detector đa lớp hay tách "phát hiện biển" + "phân loại biển".
- **Phương án:** (A) detector đa lớp 52 lớp; (B) detector một lớp + mạng phân loại trên vùng cắt.
- **Quyết định:** A.
- **Lý do:** đề tài là so sánh **kiến trúc phát hiện**; một mô hình đơn giản hoá huấn luyện, đánh giá và triển khai; nhãn sẵn có ở dạng hộp đa lớp.
- **Trade-off:** B có thể phân loại tốt hơn cho biển nhỏ nhờ cắt vùng ở độ phân giải cao.
- **Hệ quả:** độ phân giải đầu vào trở thành yếu tố then chốt (H3).
- **Xem lại khi:** AP small rất thấp ở mọi kiến trúc kể cả imgsz 960.

## ADR-002 · VNTS và chia theo cảnh

- **Bối cảnh:** VNTS có 3.216 ảnh là khung hình liên tiếp từ video; bộ dữ liệu kèm cách chia theo ảnh của tác giả.
- **Vấn đề:** chia ngẫu nhiên theo ảnh gây rò rỉ giữa train và test.
- **Phương án:** (A) dùng cách chia của tác giả; (B) chia ngẫu nhiên theo ảnh; (C) gom cảnh rồi chia theo cảnh có phân tầng lớp.
- **Quyết định:** C, seed 42, tham số trong `ml/configs/dataset.yaml`.
- **Lý do:** đã kiểm tra: 163 / 237 cảnh có khung hình ở cả train và test của tác giả `[ĐÃ XÁC MINH]`; số liệu trên cách chia đó sẽ lạc quan.
- **Trade-off:** tỉ lệ thực 62,7 / 18,0 / 19,3 lệch mục tiêu; val thiếu 8 lớp, test thiếu 10 lớp; số liệu **không** so sánh trực tiếp được với công trình dùng cách chia khác.
- **Hệ quả:** phải báo cáo số lớp tham gia tính mAP; mô hình tham chiếu không so sánh công bằng được (ADR-006).
- **Xem lại khi:** rà soát cặp gần trùng train~test cho thấy rò rỉ thật; khi đó chỉnh ngưỡng cắt cảnh và chạy lại mọi run.

## ADR-003 · Ưu tiên dùng model có sẵn

- **Bối cảnh:** yêu cầu bổ sung của người dùng: ưu tiên model có sẵn; khóa luận cần model có tham số và kết quả huấn luyện thật.
- **Vấn đề:** tự thiết kế mạng, huấn luyện từ đầu, hay dùng kiến trúc và trọng số có sẵn.
- **Phương án:** (A) kiến trúc mới; (B) kiến trúc có sẵn, huấn luyện từ đầu; (C) kiến trúc có sẵn, fine-tune từ trọng số pretrained chính thức (Ultralytics COCO, torchvision COCO); (D) chỉ dùng lại model người khác đã huấn luyện.
- **Quyết định:** C cho mọi thực nghiệm; D chỉ ở vai trò tham chiếu (ADR-006).
- **Lý do:** 2.016 ảnh train không đủ cho A hoặc B; C cho kết quả tái lập được trên máy của dự án; D không kiểm soát được cách chia dữ liệu.
- **Trade-off:** không có đóng góp về kiến trúc; phụ thuộc license của Ultralytics (AGPL-3.0).
- **Hệ quả:** đóng góp của khóa luận là so sánh có kiểm soát và tối ưu triển khai; phải ghi rõ nguồn trọng số pretrained.
- **Xem lại khi:** hội đồng yêu cầu có cải tiến kiến trúc; khi đó bổ sung như một thực nghiệm mở rộng, không thay ma trận.

## ADR-004 · Ma trận thực nghiệm E01–E10

- **Bối cảnh:** GPU 4 GB; cần đại diện ba họ kiến trúc và ba nhóm giả thuyết.
- **Phương án:** (A) chỉ họ YOLO; (B) YOLOv8, YOLO11, YOLO26 cỡ n/s + RT-DETR-L + Faster R-CNN MobileNetV3-L FPN; (C) thêm model cỡ m trở lên, backbone ResNet-50.
- **Quyết định:** B, theo `ml/configs/experiments.yaml`.
- **Lý do:** phủ CNN một giai đoạn, Transformer, hai giai đoạn; vừa VRAM `[GIẢ ĐỊNH]` cho E07, E10; mỗi run trong ngân sách khoảng 75 phút.
- **Trade-off:** ngân sách epoch và độ phân giải hiệu dụng không đồng nhất giữa các họ ([docs/07](07_experiment_and_evaluation.md#4-biến-độc-lập-và-biến-kiểm-soát)); một seed mỗi cấu hình.
- **Xem lại khi:** một thực nghiệm không chạy được trên 4 GB; khi đó ghi nhận như kết quả, không thay bằng model khác một cách âm thầm.

## ADR-005 · Bộ đánh giá thống nhất

- **Vấn đề:** mỗi framework có bộ đo riêng (cách nội suy AP, ngưỡng, hậu xử lý), không so sánh trực tiếp được.
- **Phương án:** (A) dùng số của từng framework; (B) một bộ đo pycocotools trên annotation COCO chung cho mọi model.
- **Quyết định:** B; chọn model trên validation; test chạy một lần.
- **Lý do:** công bằng giữa các họ; có AP theo kích thước; là chuẩn được dùng rộng rãi.
- **Trade-off:** phải viết và kiểm thử lớp chuyển đổi đầu ra cho ba họ; số liệu khác số framework tự in.
- **Hệ quả:** `ml/evaluate.py` và `vntsr/engines` là thành phần then chốt, cần test kỹ (TC-005).

## ADR-006 · Mô hình tham chiếu công khai

- **Bối cảnh:** người dùng muốn tận dụng model công khai đã huấn luyện sẵn trên VNTS; tìm thấy hai notebook Kaggle: `duchung03/yolo11n-vn-traffic-sign-detection` (tên ghi YOLO11n; file `args.yaml` của tác giả cho thấy model thực tế là **YOLO11m**) và `epochandchill/vietnam-traffic-sign-with-yolo11s-map-50-0-98` (YOLO11s, tiêu đề ghi mAP@50 = 0.98 theo cách chia của họ).
- **Vấn đề:** các model này dùng cách chia của tác giả gốc; tập train của họ có thể trùng tập test của dự án.
- **Phương án:** (A) không dùng; (B) dùng như model chính; (C) dùng làm **mô hình tham chiếu** có gắn nhãn, tách khỏi bảng chính, nếu license cho phép.
- **Quyết định:** C. Số đo trên test của dự án cho các model này **không dùng để so sánh công bằng**, chỉ tham khảo, phải ghi nguồn + tác giả.
- **Lý do:** bằng chứng `[ĐÃ XÁC MINH]`: 487 / 622 ảnh test của dự án (78,3%) nằm trong danh sách train của cách chia gốc; thư mục test của notebook `duchung03` khác tập test của dự án.
- **Trade-off:** thêm công kiểm tra license, an toàn khi nạp file (xem [docs/14](14_security_privacy_and_responsible_ai.md#6-kiểm-soát-upload-và-input-không-tin-cậy)) và giao diện phân biệt.
- **Trạng thái tích hợp (2026-12-06):** model của `duchung03` đã tích hợp với mã `X01_ref_yolo11m_kaggle` (`ml/configs/external_models.yaml`, `source: external`, `comparable: false`) và đã được đánh giá trên val của dự án ([docs/07](07_experiment_and_evaluation.md#14-mô-hình-tham-chiếu-công-khai)). Notebook `epochandchill` không có file trọng số trong output nên **không dùng**. License của notebook `duchung03` `[CHƯA GIẢI QUYẾT]`.
- **Hệ quả phát sinh:** khi chưa có model E.., X01 là model duy nhất trong registry nên trở thành model mặc định của web app; phải chuyển mặc định sang model của dự án khi có.
- **Xem lại khi:** license của notebook không cho phép dùng lại hoặc tái phân phối; khi đó gỡ trọng số khỏi gói nộp và chỉ trích dẫn như công trình liên quan.

## ADR-007 · Định dạng triển khai

- **Phương án:** (A) chỉ PyTorch; (B) ONNX + ONNX Runtime; (C) OpenVINO; (D) TensorRT.
- **Quyết định (theo mã):** một lớp `UltralyticsEngine` nạp mọi định dạng của họ Ultralytics (`.pt`, `.onnx`, OpenVINO, TensorRT) qua bộ nạp của thư viện; `FasterRCNNEngine` cho torchvision. `ml.make_report` chỉ đưa bản **ONNX và OpenVINO** vào `registry.json` của web app (khi đã có benchmark); TensorRT chỉ xuất hiện trong benchmark. Đề xuất ban đầu của step 01 là viết engine ONNX Runtime riêng, không phụ thuộc Ultralytics; phương án đó **không** được chọn.
- **Lý do:** tái dùng tiền xử lý và hậu xử lý đã được kiểm chứng của thư viện, tránh sai lệch giữa các định dạng; TensorRT gắn với phiên bản GPU và driver, khó đóng gói.
- **Trade-off:** chạy bản ONNX vẫn cần cài Ultralytics và PyTorch (không giảm được phụ thuộc khi demo); Faster R-CNN không có bản export; không khai thác tốc độ tối đa của TensorRT trong ứng dụng.
- **Xem lại khi:** benchmark cho thấy TensorRT nhanh hơn rõ rệt và build ổn định trên máy demo.

## ADR-008 · FastAPI + SQLAlchemy + SQLite

- **Phương án:** (A) FastAPI + SQLite; (B) FastAPI + PostgreSQL; (C) Django.
- **Quyết định:** A.
- **Lý do không dùng PostgreSQL:** demo một máy, một người dùng tại một thời điểm; SQLite không cần cài dịch vụ, sao lưu bằng chép file, đủ cho lịch sử và thống kê; SQLAlchemy cho phép đổi sang PostgreSQL sau này.
- **Trade-off:** khoá toàn file khi ghi; khoá ngoại phải bật bằng `PRAGMA foreign_keys = ON` trên mỗi kết nối ([R-21](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)); không phù hợp nhiều tiến trình ghi.
- **Xem lại khi:** cần nhiều người dùng đồng thời hoặc triển khai server.

## ADR-009 · Frontend

- **Quyết định:** React 18 + Vite + TypeScript + Tailwind CSS + Recharts; bản build tĩnh do FastAPI phục vụ để chạy bằng một lệnh.
- **Phương án đã cân nhắc:** giao diện dựng sẵn kiểu Streamlit / Gradio (nhanh hơn nhưng khó làm đủ 8 module có phân quyền và giao diện vẽ hộp tuỳ biến); khung giao diện render phía server.
- **Trade-off:** thêm chuỗi công cụ Node; phải build trước khi demo.
- **Cần xác minh ở step 03:** phiên bản cụ thể và tương thích giữa React 18 với bản Vite hiện hành.

## ADR-010 · Monolith, suy luận trong tiến trình

- **Phương án:** (A) một tiến trình FastAPI, suy luận chạy trong thread pool, có bộ đệm model và khoá GPU; (B) hàng đợi tác vụ + tiến trình worker; (C) máy chủ suy luận riêng.
- **Quyết định (theo mã):** A (`model_service`: bộ đệm LRU theo `VNTSR_MAX_LOADED_MODELS`, một khoá nạp model và một khoá suy luận; suy luận gọi qua `run_in_threadpool`).
- **Lý do:** một người dùng; độ trễ suy luận ảnh ngắn; B và C thêm thành phần vận hành không cần thiết.
- **Trade-off:** video dài chặn GPU (giảm bằng giới hạn độ dài); không mở rộng ngang.
- **Xem lại khi:** cần xử lý video dài hoặc nhiều người dùng.

## ADR-011 · Xác thực và phân quyền

- **Quyết định (theo mã):** JWT Bearer (HS256, `PyJWT`), hai vai trò `admin` / `user` kiểm tra ở server bằng dependency; băm mật khẩu bằng `bcrypt` gọi trực tiếp (không qua `passlib`). Thời hạn token mặc định trong mã là 720 phút (`VNTSR_TOKEN_MINUTES`).
- **Phương án:** phiên làm việc bằng cookie phía server; Argon2 qua `argon2-cffi` (đề xuất ban đầu của step 01); `passlib` + `bcrypt`; `python-jose`.
- **Điểm còn mở:** thời hạn token (đề xuất ban đầu ≤ 60 phút, mã đặt 720 phút cho tiện demo); giá trị mặc định của khoá bí mật và mật khẩu tài khoản seed trong `config.py` ([docs/14](14_security_privacy_and_responsible_ai.md)).
- **Lý do:** JWT đã được chốt ở PIPELINE_STATE; chọn một thư viện cho mỗi chức năng để tránh tổ hợp chưa kiểm chứng (`passlib 1.7.4` với `bcrypt 5.0.0`).
- **Xem lại khi:** step 03 kiểm tra thấy thư viện đề xuất có vấn đề trên môi trường thực.

## ADR-012 · Lưu trữ artifact

- **Quyết định:** `data/`, `artifacts/experiments/`, trọng số model **không** commit; `artifacts/reports/` (số liệu + hình) **có** commit.
- **Lý do:** repo nhẹ; số liệu báo cáo cần lịch sử thay đổi và là nguồn cho MOD-07 lẫn khóa luận.
- **Hệ quả:** trọng số phải sao lưu riêng ([docs/12](12_deployment_and_mlops.md#9-sao-lưu-và-khôi-phục)); `artifacts/external/` và `artifacts/pretrained/` đã có trong `.gitignore` (kiểm tra lúc 01:07).

## ADR-013 · Luồng webcam

- **Phương án:** (A) trình duyệt gửi từng khung hình qua HTTP, chỉ gửi khung kế tiếp khi khung trước trả về; (B) WebSocket hai chiều; (C) suy luận ngay trong trình duyệt.
- **Quyết định (theo mã):** B. Kênh `WS /api/v1/realtime`: client gửi khung JPEG dạng binary, server trả JSON kết quả; đổi model và ngưỡng giữa phiên bằng thông điệp văn bản; không lưu khung hình. Đề xuất ban đầu của step 01 là A.
- **Lý do:** tránh chi phí thiết lập yêu cầu cho mỗi khung; một kết nối giữ ngữ cảnh model và ngưỡng.
- **Trade-off:** token đặt trong query string của địa chỉ WebSocket (trình duyệt không gửi được header `Authorization` khi mở WebSocket), có thể lọt vào log truy cập; phía client phải tự điều tiết tốc độ gửi.
- **Xem lại khi:** đo thực tế không đạt NFR-003, hoặc cần giảm rủi ro lộ token (chuyển sang token ngắn hạn dùng một lần cho WebSocket).

## ADR-014 · Tắt lật ngang

- **Bối cảnh:** nhiều lớp biển có tính hướng (rẽ trái / phải, ngoặt trái / phải, thu hẹp trái / phải); lật ngang ảnh đổi ý nghĩa nhưng nhãn giữ nguyên.
- **Quyết định:** `fliplr=0.0` cho E02–E10; E01 giữ mặc định để đo ảnh hưởng (H1).
- **Trade-off:** mất một phép augmentation cho các lớp đối xứng.
- **Lưu ý:** quyết định được áp dụng trước khi có kết quả E02 dựa trên lập luận miền; nếu H1 bị bác bỏ thì ghi nhận và cân nhắc chạy lại các thực nghiệm chính với lật ngang.

---

## ADR-015 · Registry model dạng file

- **Bối cảnh:** web app cần danh sách model kèm metric, ngưỡng vận hành và nguồn gốc; các giá trị này do pipeline `ml/` sinh ra.
- **Phương án:** (A) bảng `models` trong SQLite đồng bộ từ thư mục artifact (đề xuất ban đầu của step 01); (B) file `artifacts/models/registry.json` do `ml.make_report` sinh, cơ sở dữ liệu chỉ có bảng `model_settings` (bật / tắt, mặc định).
- **Quyết định (theo mã):** B.
- **Lý do:** số liệu chỉ có một nguồn (file do pipeline sinh), backend không tự suy ra hay sửa metric; backend không cần import `ml`.
- **Trade-off:** `model_id` trong `detection_runs` không có khoá ngoại; model bị gỡ khỏi registry vẫn còn trong lịch sử dưới dạng chuỗi.
- **Xem lại khi:** cần quản lý model qua giao diện (tải lên, xoá).

## ADR-016 · Ngưỡng tin cậy nghiệp vụ và phản hồi của người dùng

- **Bối cảnh:** kết quả có điểm thấp dễ sai; cần phân biệt kết quả tin được và kết quả cần người xem lại.
- **Quyết định (theo mã):** biển có `score` < `VNTSR_AUTO_ACCEPT_SCORE` (mặc định 0,60) mang `trusted = false`; lượt nhận diện có biển như vậy ở trạng thái `needs_review`; người dùng đánh dấu đúng / sai từng biển; khi mọi biển chưa tin cậy đã có phản hồi thì lượt chuyển `reviewed`. Thống kê báo `confirmed_precision` từ phản hồi.
- **Điểm còn mở:** giá trị 0,60 chưa dựa trên số liệu `[GIẢ ĐỊNH]`; nên chọn lại từ đường cong precision theo `conf` trên val của model mặc định ([docs/07](07_experiment_and_evaluation.md#15-calibration-và-độ-bất-định)). Phản hồi của người dùng **không** được dùng để huấn luyện lại trong phạm vi hiện tại.
- **Trạng thái:** Accepted theo mã; giá trị ngưỡng Proposed.

## ADR-017 · Điều chỉnh ngân sách E07, E08, E10

- **Bối cảnh:** GPU 4 GB; RT-DETR-L mất khoảng 7 phút mỗi epoch theo chú thích trong config.
- **Quyết định (người điều phối, 2026-12-06):** E07 còn 20 epoch (patience 8); E10 còn 40 epoch; E08 chạy ở độ phân giải gốc `min_size` 540, `max_size` 960 thay cho 640 / 1152.
- **Trade-off:** ngân sách không đồng đều giữa các kiến trúc; E08 dùng độ phân giải tương đương nhóm imgsz 960 chứ không phải run cha E02. Cả hai phải được công bố khi so sánh ([docs/07](07_experiment_and_evaluation.md#4-biến-độc-lập-và-biến-kiểm-soát)).
- **Hệ quả:** nếu E07 hoặc E10 dừng ở epoch cuối khi metric còn tăng thì ghi "chưa hội tụ", không kết luận kiến trúc đó kém hơn.
- **Xem lại khi:** còn thời gian GPU sau khi hàng đợi kết thúc.

## ADR-018 · Quy tắc chọn model khuyến nghị

- **Quyết định (theo mã `ml/make_report.py`):** trong các model `comparable` đã có số đo val, chọn mAP@0.5:0.95 cao nhất; khi đã có benchmark thì ưu tiên nhóm đạt ≥ 30 FPS trên GPU ở batch 1. Mô hình tham chiếu không tham gia.
- **Điểm còn mở:** ngưỡng 30 FPS chưa có căn cứ từ yêu cầu (NFR-002 dùng p95 ≤ 150 ms, NFR-003 dùng ≥ 10 FPS) `[GIẢ ĐỊNH]`.
- **Trạng thái:** Accepted theo mã; ngưỡng FPS Proposed.

---

## ADR-019 · Thực nghiệm rò rỉ dữ liệu E11

- **Bối cảnh:** các kết quả công khai trên VNTS (ví dụ notebook Kaggle) rất cao; dữ liệu là khung hình liên tiếp từ video nên chia ngẫu nhiên theo ảnh làm ảnh gần trùng rơi vào cả train lẫn test.
- **Quyết định (theo mã và config):** thêm `E11_yolov8n_randsplit`: cùng kiến trúc và siêu tham số với E02, huấn luyện và chấm trên biến thể chia ngẫu nhiên theo ảnh (`ml/configs/dataset_random.yaml`, cùng tỉ lệ 62,7 / 18,0 / 19,3). `make_report` đánh dấu `split_protocol = random`, `comparable = false` và ghi phép so sánh vào khối `leakage_study`.
- **Lý do:** cho một phép so sánh có kiểm soát (chỉ đổi cách chia) thay vì chỉ dựa vào mô hình tham chiếu X01 vốn khác nhiều yếu tố.
- **Trade-off:** thêm một run vào hàng đợi; phải ngăn số đo của E11 lẫn vào bảng xếp hạng.
- **Hệ quả:** ma trận trong PIPELINE_STATE (E01–E10) cần được cập nhật thêm E11 và giả thuyết H4.
- **Trạng thái:** Accepted theo mã; chưa có kết quả.

## ADR-020 · Không tách lớp repository

- **Bối cảnh:** backend có 5 bảng, 8 module nghiệp vụ, truy vấn đơn giản (lọc theo người dùng, thời gian, model, lớp).
- **Vấn đề:** có cần lớp repository riêng giữa service và ORM như kiến trúc nhiều lớp đầy đủ không.
- **Phương án:** (A) router → service → SQLAlchemy Session trực tiếp; (B) thêm repository cho từng aggregate.
- **Quyết định:** A. Quy tắc phân quyền theo dòng dữ liệu được gom vào một chỗ (`routers/history.py::scoped`, `get_run`).
- **Lý do:** ít mã, dễ đọc cho người chấm khóa luận; SQLAlchemy 2 đã là lớp trừu tượng truy cập dữ liệu; test API phủ đủ đường đi.
- **Trade-off:** đổi CSDL hoặc tái sử dụng truy vấn ở nơi khác phải sửa nhiều file hơn.
- **Hệ quả:** sơ đồ thành phần D03 không có khối repository (`docs/architecture/COMPONENT_ARCHITECTURE.md`).
- **Trạng thái:** Accepted theo mã (step 02).
- **Xem lại khi:** số bảng hoặc số truy vấn dùng chung tăng đáng kể, hoặc chuyển sang PostgreSQL.

## ADR-021 · Tạo lược đồ bằng `create_all`

- **Bối cảnh:** `backend/app/main.py` gọi `Base.metadata.create_all` khi khởi động; chưa có dữ liệu thật cần giữ qua các phiên bản lược đồ.
- **Vấn đề:** dùng Alembic ngay từ đầu hay chưa.
- **Phương án:** (A) `create_all`, xoá file SQLite khi đổi lược đồ trong giai đoạn phát triển; (B) Alembic với migration có phiên bản.
- **Quyết định:** A cho giai đoạn hiện tại.
- **Lý do:** lược đồ còn thay đổi theo step 06; dữ liệu chỉ là dữ liệu demo.
- **Trade-off:** `create_all` không thêm cột vào bảng đã tồn tại → đổi lược đồ phải xoá `backend/storage/vntsr.db`.
- **Hệ quả:** ghi trong `docs/database/DATA_MIGRATION.md` và `docs/15_troubleshooting_and_operations.md`.
- **Trạng thái:** Accepted theo mã; chuyển sang Alembic là `Proposed` khi triển khai lên máy chủ (step 09).
- **Xem lại khi:** có dữ liệu người dùng thật cần giữ.

## ADR-022 · Cô lập lỗi từng model khi so sánh

- **Bối cảnh:** FR-040 yêu cầu một model lỗi không làm hỏng kết quả model khác (GAP-01 ở `docs/13`). Mã cũ ghi từng lượt ngay sau mỗi model nên một model lỗi giữa chừng làm cả yêu cầu lỗi mà các lượt trước vẫn nằm trong lịch sử.
- **Phương án:** (A) tất cả hoặc không; (B) cô lập lỗi: suy luận hết trước, báo model lỗi trong `errors[]`, lưu các model thành công; (C) giữ nguyên.
- **Quyết định:** B (`detection_service.run_compare`). Mọi model đều lỗi → envelope lỗi như cũ, không ghi gì.
- **Lý do:** đúng FR-040; người dùng vẫn so sánh được các model còn lại; lịch sử không có nhóm so sánh dở dang ngoài ý muốn.
- **Trade-off:** phản hồi có thêm trường `errors`; giao diện phải hiển thị thẻ lỗi cho cột model lỗi.
- **Hệ quả:** test `tests/api/test_detection.py::test_compare_isolates_failing_model_FR_040`; sơ đồ D04b, D05c, D11a cập nhật.
- **Trạng thái:** Accepted (step 02).
- **Xem lại khi:** chạy song song nhiều model trên nhiều GPU.

## ADR-023 · Thứ tự ghi CSDL và file ảnh

- **Bối cảnh:** một lượt nhận diện gồm bản ghi CSDL và một file ảnh trên đĩa; hai nơi không cùng transaction.
- **Quyết định:** khi **tạo**: suy luận trước, ghi file, rồi INSERT + COMMIT; COMMIT lỗi → ROLLBACK và xoá file vừa ghi (`detection_service.persist_runs`). Khi **xoá**: COMMIT việc xoá bản ghi trước, chỉ xoá file khi COMMIT thành công và không còn lượt nào dùng chung ảnh (`routers/history.py::delete_run`).
- **Lý do:** không bao giờ có bản ghi trỏ tới file đã mất; trường hợp xấu nhất chỉ là một file mồ côi khi tiến trình chết giữa hai bước.
- **Trade-off:** có thể còn file mồ côi khi tiến trình bị dừng đột ngột → dọn bằng tác vụ đối chiếu định kỳ `[ĐỀ XUẤT]` (step 09).
- **Trạng thái:** Accepted (step 02).

## ADR-024 · Đồng bộ `model_settings` khi registry đổi lúc server đang chạy

- **Bối cảnh:** pipeline nghiên cứu ghi lại `artifacts/models/registry.json` sau mỗi run trong khi web vẫn chạy; `registry()` đã đọc lại file khi `mtime` đổi nhưng `sync_settings` chỉ chạy lúc khởi động → model mới không có dòng cấu hình (đặt mặc định lỗi `MODEL_DISABLED`), model mặc định rời registry → 503 tới khi khởi động lại (phát hiện F-01, câu hỏi Q-12).
- **Phương án:** (a) quy ước khởi động lại sau mỗi lần pipeline ghi registry; (b) theo dõi file bằng watcher nền; (c) đồng bộ lười: request kế tiếp chạm tới model (`list`, `default_id`, `resolve`, `PATCH /admin/models`) thấy `mtime` khác lần đồng bộ trước thì gọi `sync_settings`.
- **Quyết định:** (c), có khoá để chỉ một luồng đồng bộ; dòng cấu hình mới luôn tạo với `enabled=True, is_default=False` tường minh.
- **Lý do:** không thêm tiến trình/thư viện; chi phí mỗi request chỉ là một `stat()` file; BR-MDL-01 (đúng một mặc định) được giữ ngay ở request đầu tiên sau khi registry đổi.
- **Trade-off:** request đầu tiên sau khi registry đổi chậm thêm một lượt ghi CSDL; trọng số bị xoá mà registry không đổi thì chưa được phát hiện cho tới lần đổi registry kế tiếp.
- **Kiểm chứng:** `tests/api/test_step06_fixes.py::test_F01_registry_change_resyncs_without_restart`, `::test_F01_set_default_on_model_without_settings_row`.
- **Trạng thái:** Accepted (step 06, 2026-12-06). Sinh viên có thể đổi sang (a) nếu muốn hành vi tĩnh khi demo.

## ADR-025 · Phiên realtime kiểm lại quyền và model theo chu kỳ

- **Bối cảnh:** `WS /realtime` chỉ kiểm token, tài khoản, model lúc bắt tay; khoá tài khoản hoặc tắt model giữa phiên vẫn được phục vụ tiếp (F-02, câu hỏi Q-14), trái BR-IAM-03 ("token cũ mất hiệu lực") và BR-DET-03.
- **Phương án:** (a) kiểm ở mọi khung (một truy vấn CSDL mỗi khung); (b) kiểm theo chu kỳ thời gian; (c) giữ nguyên, ghi nhận giới hạn.
- **Quyết định:** (b) — ở khung đầu tiên sau mỗi `REALTIME_RECHECK_S` = 2 giây: đọc lại token (cả hạn dùng), trạng thái tài khoản, model; tài khoản/token không hợp lệ → `error` + đóng 4401, model tắt/rời registry → `error` + đóng 4400.
- **Lý do:** chi phí ≤ 1 truy vấn mỗi 2 giây thay vì mỗi khung (~10–30 khung/giây); độ trễ thu hồi quyền tối đa ~2 giây là chấp nhận được cho demo.
- **Trade-off:** trong tối đa 2 giây sau khi khoá vẫn có thể nhận thêm vài khung.
- **Kiểm chứng:** `tests/api/test_step06_fixes.py::test_F02_realtime_closes_when_account_locked`, `::test_F02_realtime_closes_when_model_disabled`.
- **Trạng thái:** Accepted (step 06, 2026-12-06).

## ADR-026 · Cách chạy demo và cách triển khai VPS đề xuất

- **Bối cảnh:** NFR-009 yêu cầu khởi động bằng một lệnh trên Windows, sẵn sàng ≤ 60 s, không cần Internet. Bước triển khai VPS (step 09) chưa có server hay quyền truy cập, nhưng cần tài liệu đủ để triển khai khi được phép (OPS-01).
- **Vấn đề:** chọn cơ chế chạy demo trên laptop và cơ chế quản lý tiến trình cho VPS mà không thêm hạ tầng thừa.
- **Phương án:** demo: (a) script PowerShell chạy uvicorn trực tiếp; (b) Docker Desktop; (c) dịch vụ Windows (NSSM). VPS: (d) systemd + Nginx; (e) Docker Compose; (f) tmux.
- **Quyết định:** (a) `scripts/start.ps1` + `start.cmd` cho demo; (d) systemd + Nginx + `vntsr-backup.timer` cho VPS (đề xuất). Dữ liệu (`/opt/vntsr/data`) tách khỏi mã nguồn (`/opt/vntsr/app`).
- **Lý do:** (a) không cần cài thêm gì, chạy được khi không có mạng, dễ dừng bằng Ctrl+C trong buổi bảo vệ; Docker trên Windows cần thêm lớp ảo hoá và GPU passthrough (docs/12 mục 5). (d) có sẵn trên Ubuntu, tự khởi động lại, log tập trung ở journald, đủ cho một tiến trình một worker; Compose thêm một lớp không cần thiết khi chỉ có một dịch vụ và SQLite.
- **Trade-off:** không có image đóng gói sẵn để chuyển máy; cài trên VPS phải tải PyTorch và các gói từ Internet. Dịch vụ chạy CPU nên chậm hơn demo GPU.
- **Hệ quả:** `deploy/` chứa mẫu systemd/Nginx + `install_ubuntu.sh` (dry-run mặc định). `docs/deployment/VPS_OPERATIONS.md` là tài liệu vận hành. Production từ chối khởi động khi còn secret mặc định hoặc mật khẩu seed ngắn (BE-01, S-15).
- **Kiểm chứng:** demo đo 3 lần 10,06–10,50 s, có chống chạy trùng; rollback (git worktree) và khôi phục backup đã diễn tập trên máy demo. VPS: chỉ `bash -n` + dry-run; chưa chạy `systemd-analyze verify`, `nginx -t`.
- **Trạng thái:** Accepted cho demo; Proposed cho VPS (step 09, 2026-12-06).
- **Xem lại khi:** được cấp VPS (chạy giai đoạn A–G của step 09), hoặc khi cần nhiều worker / GPU trên server (cân nhắc Docker Compose + bộ đệm model dùng chung).

## Mẫu ADR cho các step sau

```markdown
## ADR-0xx · <tên quyết định>
- **Bối cảnh:**
- **Vấn đề:**
- **Phương án:**
- **Quyết định:**
- **Lý do:**
- **Trade-off:**
- **Hệ quả:**
- **Trạng thái:** Proposed | Accepted | Superseded bởi ADR-0yy
- **Xem lại khi:**
```

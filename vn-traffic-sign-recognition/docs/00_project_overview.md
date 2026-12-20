# 00 · Tổng quan dự án VN-TSR

> Step 01 · Discovery & Documentation · Cập nhật: 2026-12-06 · Nguồn sự thật điều phối: [PIPELINE_STATE](pipeline/PIPELINE_STATE.md)
>
> Quy ước nhãn (skill `engineering-guardrails`): `[ĐÃ XÁC MINH]` đã kiểm tra trực tiếp · `[GIẢ ĐỊNH]` hợp lý nhưng chưa kiểm chứng · `[ĐỀ XUẤT]` khuyến nghị kèm lý do · `[CHƯA GIẢI QUYẾT]` câu hỏi mở.

## 1. Tên và mô tả

| Hạng mục | Nội dung |
| --- | --- |
| Tên dự án | **VN-TSR** (Vietnam Traffic Sign Recognition) |
| Tên repo | `vn-traffic-sign-recognition` |
| Đề tài khóa luận | "Nghiên cứu tối ưu đa kiến trúc Deep Learning trong hệ thống nhận diện biển báo giao thông Việt Nam" |
| Đơn vị | Trường Đại học Nguyễn Tất Thành, Khoa Công nghệ thông tin (khóa luận tốt nghiệp) |
| Loại sản phẩm | Nghiên cứu thực nghiệm (so sánh, tối ưu nhiều kiến trúc phát hiện đối tượng) + ứng dụng web minh hoạ chạy trên một máy |
| Lĩnh vực AI | Computer Vision · Object Detection · Deep Learning |

VN-TSR gồm hai phần gắn với nhau:

1. **Phần nghiên cứu**: fine-tune 10 cấu hình thực nghiệm (E01–E10) thuộc ba họ kiến trúc có sẵn (CNN một giai đoạn, Transformer, hai giai đoạn) trên bộ dữ liệu VNTS, đánh giá bằng **một bộ đo thống nhất**, rồi tối ưu triển khai (ONNX / OpenVINO / TensorRT) và đo độ trễ thật trên phần cứng mục tiêu.
2. **Phần ứng dụng**: web app 8 module (MOD-01 … MOD-08) cho phép nhận diện biển báo trên ảnh, video, webcam, so sánh các kiến trúc trên cùng một ảnh và hiển thị **số liệu thực nghiệm thật** lấy từ `artifacts/reports/`.

## 2. Bối cảnh và vấn đề

- Biển báo giao thông Việt Nam tuân theo quy chuẩn quốc gia về báo hiệu đường bộ (QCVN 41, xem [R-24](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)), có hệ thống mã và hình dạng riêng nên mô hình huấn luyện trên dữ liệu nước ngoài không dùng trực tiếp được.
- Ảnh hành trình thực tế có biển **nhỏ**, bị che, ngược sáng; phân bố lớp **mất cân bằng mạnh**. Số liệu thật của bộ dữ liệu dự án nằm ở [docs/06](06_dataset_and_data_pipeline.md).
- Các bài hướng dẫn công khai thường báo cáo một con số mAP của một kiến trúc với cách chia ngẫu nhiên theo ảnh. Khi ảnh là khung hình liên tiếp của video, cách chia đó gây **rò rỉ dữ liệu** và làm số liệu đẹp giả tạo. Khóa luận cần số liệu trung thực, tái lập được, so sánh công bằng giữa nhiều kiến trúc.

**Phát biểu bài toán trong 3 câu:** Sinh viên thực hiện khóa luận (và người học luật giao thông) cần một hệ thống nhận diện biển báo Việt Nam kèm bằng chứng thực nghiệm đáng tin về việc kiến trúc nào phù hợp nhất với phần cứng phổ thông. Hiện nay các so sánh sẵn có dùng cách chia dữ liệu, bộ đo và phần cứng khác nhau nên không so sánh trực tiếp được. Dự án xây một pipeline thực nghiệm thống nhất, chống rò rỉ, trên GPU 4 GB, rồi đưa các mô hình vào một web app để minh chứng.

## 3. Mục tiêu tổng thể

| Mã | Mục tiêu | Đo bằng |
| --- | --- | --- |
| G1 | So sánh công bằng ≥ 3 họ kiến trúc phát hiện đối tượng trên cùng dữ liệu, cùng cách chia, cùng bộ đo | Bảng tổng hợp E01–E10 sinh tự động ([docs/07](07_experiment_and_evaluation.md)) |
| G2 | Kiểm chứng 3 nhóm giả thuyết: H1 (tắt lật ngang), H2 (kiến trúc), H3 (độ phân giải cho biển nhỏ) | Kết quả từng thực nghiệm so với run cha |
| G3 | Tối ưu triển khai và định lượng đánh đổi độ chính xác / tốc độ / kích thước | Bảng benchmark p50/p95, FPS, kích thước, mức giữ mAP |
| G4 | Web app chạy được bằng một lệnh, đủ 8 module, dùng mô hình và số liệu thật | Nghiệm thu FR trong [docs/01](01_requirements.md) |
| G5 | Mọi số liệu, hình trong khóa luận truy vết được tới file artifact và cấu hình sinh ra nó | NFR-006 |

## 4. Đối tượng sử dụng

| Actor | Nhu cầu chính |
| --- | --- |
| Sinh viên thực hiện khóa luận (kiêm quản trị viên) | Chạy thực nghiệm, lấy số liệu và hình cho báo cáo, quản trị model và người dùng |
| Giảng viên hướng dẫn, hội đồng phản biện | Xem demo, kiểm tra tính trung thực và khả năng tái lập của số liệu |
| Người dùng thử nghiệm (người học luật giao thông, người quan tâm) | Tra cứu biển báo, tải ảnh hoặc bật webcam để nhận diện |

## 5. Giá trị thực tiễn

- Một bảng so sánh đa kiến trúc **có kiểm soát** trên dữ liệu biển báo Việt Nam với phần cứng phổ thông (GPU laptop 4 GB), kèm phân tích theo lớp và theo kích thước biển.
- Quy trình chia dữ liệu theo cảnh cho dữ liệu trích từ video, tái sử dụng được cho bộ dữ liệu khác.
- Ứng dụng web làm công cụ tra cứu, minh hoạ và là minh chứng sản phẩm của khóa luận.

## 6. Phạm vi

**Trong phạm vi**

- Phát hiện và phân loại **52 lớp** biển báo có trong bộ VNTS trên ảnh tĩnh, tệp video ngắn và luồng webcam.
- Fine-tune các **kiến trúc có sẵn** từ trọng số pretrained chính thức; đánh giá thống nhất; export và benchmark triển khai.
- Web app 8 module chạy trên một máy Windows 11; hai vai trò `admin` và `user`.
- Sinh tự động bảng số liệu và hình phục vụ báo cáo khóa luận.

**Ngoài phạm vi (lần này)**

- Tự thiết kế kiến trúc mạng mới hoặc huấn luyện từ đầu (xem ADR-003 tại [docs/16](16_architecture_decision_records.md)).
- Thu thập và gán nhãn dữ liệu mới; nhận diện các biển ngoài 52 lớp; đọc nội dung chữ trên biển (OCR).
- Dùng cho hỗ trợ lái xe hoặc bất kỳ ngữ cảnh an toàn thực tế nào (hệ thống chỉ phục vụ học thuật, minh hoạ).
- Triển khai lên server công khai, ứng dụng di động, thiết bị nhúng. Step 09 chỉ tạo tài liệu và script.
- Theo dõi đối tượng qua nhiều khung hình (tracking), ước lượng khoảng cách tới biển.
- Viết báo cáo khóa luận 5 chương: thực hiện **sau** khi dự án hoàn thành, theo biểu mẫu trong `docs/BM Khóa luận tốt nghiệp/`.

**Dễ nhầm là có nhưng không có:** độ chính xác cho biển chưa từng xuất hiện trong dữ liệu; đảm bảo hoạt động ban đêm hoặc mưa lớn (chưa có nhóm dữ liệu riêng để đo).

## 7. Giả định và giới hạn

| # | Nội dung | Nhãn |
| --- | --- | --- |
| A1 | Demo chạy trên một laptop (Windows 11, RTX 3050 Laptop 4 GB), không cần server | `[GIẢ ĐỊNH]` (theo PIPELINE_STATE) |
| A2 | "Model có sẵn" được hiểu là kiến trúc có sẵn, fine-tune từ trọng số pretrained chính thức ngay trên máy này để số liệu là kết quả chạy thật | `[GIẢ ĐỊNH]` đã phản ánh ở ADR-003 |
| A3 | Model công khai huấn luyện sẵn trên VNTS (Kaggle) chỉ là **mô hình tham chiếu**, không dùng để so sánh công bằng | `[CHƯA GIẢI QUYẾT]` về tích hợp, xem ADR-006 |
| A4 | Giấy phép dữ liệu VNTS là CC BY-SA 4.0 | `[ĐÃ XÁC MINH]` theo PIPELINE_STATE; trang Kaggle cần kiểm tra lại bằng mắt trước khi nộp (xem [docs/03](03_research_and_references.md)) |
| A5 | Hạn nộp khóa luận và mốc thời gian chính thức chưa được cung cấp | `[CHƯA GIẢI QUYẾT]`; lộ trình ở [docs/10](10_implementation_roadmap.md) tính theo công sức |
| A6 | Không dùng GitHub hay VPS cho tới khi người dùng cấp quyền | `[GIẢ ĐỊNH]` (theo PIPELINE_STATE) |
| L1 | VRAM 4 GB giới hạn cỡ model, batch và độ phân giải | `[ĐÃ XÁC MINH]` phần cứng |
| L2 | 10/52 lớp không có mẫu trong tập test, 8/52 không có trong tập val nên không đo được AP cho các lớp đó | `[ĐÃ XÁC MINH]` `dataset_stats.json` |

## 8. Định nghĩa thành công

Dự án được coi là thành công khi **tất cả** điều sau có bằng chứng:

1. 10 thực nghiệm E01–E10 (và thực nghiệm rò rỉ E11 bổ sung) có `run_meta.json` trạng thái `done` (hoặc lý do thất bại được ghi nhận và phân tích), và có số đo trên tập test từ bộ đánh giá thống nhất.
2. Có bảng benchmark triển khai cho ít nhất định dạng PyTorch và ONNX của các model được chọn.
3. Mọi FR mức Must trong [docs/01](01_requirements.md) đạt tiêu chí nghiệm thu; bộ test tự động chạy qua.
4. Mọi con số hiển thị ở MOD-07 và dự định đưa vào khóa luận truy vết được tới file trong `artifacts/reports/`.

Ngưỡng hiệu năng mô hình là **mục tiêu** `[GIẢ ĐỊNH]` (NFR-001), không phải cam kết; khóa luận báo cáo trung thực kết quả đo được kể cả khi thấp hơn mục tiêu.

## 9. Các giai đoạn phát triển

| Step pipeline | Nội dung | Milestone ([docs/10](10_implementation_roadmap.md)) | Trạng thái 2026-12-05 |
| :---: | --- | --- | --- |
| 01 | Tài liệu kỹ thuật (bộ tài liệu này) | M0 | IN PROGRESS |
| 02 | Kiến trúc và thiết kế chi tiết | M0 | NOT STARTED |
| 03 | Khởi tạo codebase | M1 | IN PROGRESS (đã có khung `ml/`, `vntsr/`) |
| 04 | Lập kế hoạch issue (nháp cục bộ) | M1 | NOT STARTED |
| 05 | Phát triển mô hình AI | M2 – M5 | IN PROGRESS (dữ liệu xong; tại 2026-12-06 01:01: E01, E02 huấn luyện xong, hàng đợi đang chạy tiếp; bộ đánh giá, engine, báo cáo đã có mã) |
| 06 | Triển khai nghiệp vụ (8 module) | M6 | NOT STARTED |
| 07 | Kiểm thử và cổng chất lượng | M7 | NOT STARTED |
| 08 | README và đóng gói | M8 | NOT STARTED |
| 09 | Tài liệu triển khai, vận hành (không deploy) | M8 | NOT STARTED |

## 10. Liên hệ với báo cáo khóa luận

Biểu mẫu mới của Khoa quy định 5 chương, tối đa 60 trang (sai số 10%), tài liệu tham khảo trong thời hạn 5 năm, trình bày theo chuẩn IEEE `[ĐÃ XÁC MINH]` (đọc `docs/BM Khóa luận tốt nghiệp/Biểu mẫu Khóa luận tốt nghiệp.docx`). Lưu ý: file PDF quy định cũ (2022) trong cùng thư mục ghi 60–70 trang; dự án theo biểu mẫu mới, cần hỏi lại giảng viên hướng dẫn nếu có khác biệt `[CHƯA GIẢI QUYẾT]`.

| Chương khóa luận | Nguồn nội dung trong dự án |
| --- | --- |
| 1. Giới thiệu chung | docs/00, docs/01 |
| 2. Cơ sở lý luận và nghiên cứu liên quan | docs/03, docs/05 (phần kiến trúc) |
| 3. Mô hình lý thuyết và thiết kế giải pháp | docs/04, docs/05, docs/06, docs/13 |
| 4. Thực nghiệm, triển khai và đánh giá | docs/07, docs/08, `artifacts/reports/`, ảnh chụp ứng dụng |
| 5. Kết luận và kiến nghị | Kết quả đo thật + giới hạn ghi ở docs/05, docs/14 |

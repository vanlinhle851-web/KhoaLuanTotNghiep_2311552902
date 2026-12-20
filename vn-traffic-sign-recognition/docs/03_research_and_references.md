# 03 · Nghiên cứu và tài liệu tham khảo

> Step 01 · Cập nhật: 2026-12-06 · Skill: `technical-research-verification` · Liên quan: [docs/05](05_ai_model_design.md), [docs/06](06_dataset_and_data_pipeline.md), [docs/08](08_environment_and_setup.md)
>
> Nguyên tắc: **chỉ trích dẫn nguồn đã mở ra đọc**. Mỗi nguồn có trạng thái xác minh và ngày truy cập. Số liệu trong các nguồn là kết quả của tác giả trên dữ liệu và phần cứng của họ, **không** phải mục tiêu hay kết quả của dự án.

## 1. Câu hỏi nghiên cứu

1. Với biển báo nhỏ (gần một nửa số hộp có cạnh quy đổi < 32 px) và GPU 4 GB, họ kiến trúc phát hiện đối tượng nào cho đánh đổi độ chính xác / tốc độ tốt nhất?
2. Tăng độ phân giải đầu vào và điều chỉnh augmentation theo miền (tắt lật ngang) cải thiện bao nhiêu?
3. Các định dạng triển khai (ONNX, OpenVINO, TensorRT) giảm độ trễ bao nhiêu và có làm giảm độ chính xác không?

## 2. Các hướng tiếp cận hiện có

| Hướng | Đại diện | Ý tưởng chính | Ưu | Nhược với bài toán này |
| --- | --- | --- | --- | --- |
| Hai giai đoạn | Faster R-CNN + FPN [R-02], [R-03] | Mạng đề xuất vùng (RPN) rồi phân loại và hồi quy trên từng vùng | Mốc so sánh kinh điển, ổn định | Chậm hơn; backbone nhẹ (MobileNetV3 [R-04]) giảm độ chính xác |
| Một giai đoạn, CNN | Họ YOLO [R-01]; YOLOv8 [R-09], YOLO11 [R-10], YOLO26 [R-08] | Dự đoán hộp và lớp trực tiếp trên lưới đặc trưng đa tỉ lệ | Nhanh, nhẹ, công cụ huấn luyện và export hoàn chỉnh | Biển rất nhỏ dễ mất ở các tầng đặc trưng bước lớn |
| Transformer đầu-cuối | DETR [R-06], RT-DETR [R-07] | Truy vấn đối tượng + attention, không cần NMS | Ngữ cảnh toàn cục, không NMS | Nặng hơn về tính toán và bộ nhớ; hội tụ chậm hơn trên dữ liệu ít |
| Hai bước tách rời (phát hiện "biển" rồi phân loại) | Cách làm của nhiều hệ thống cũ | Một detector một lớp + một mạng phân loại | Phân loại ở độ phân giải cao | Hai mô hình, lỗi cộng dồn; **không chọn** (ADR-001) |

Các công trình gần đây về biển báo nhỏ đều cải tiến trên nền YOLO và đánh giá trên TT100K [R-35], ví dụ YOLO-TS [R-34] và CSW-YOLO [R-33]. Tổng quan phương pháp và bộ dữ liệu nhận diện biển báo: [R-32].

## 3. Công trình về biển báo giao thông Việt Nam

| Nguồn | Dữ liệu | Mô hình | Điều nguồn chứng minh | Khác biệt so với dự án |
| --- | --- | --- | --- | --- |
| [R-28] Cu và cs., 2024 | 11.138 ảnh, 10 lớp biển nguy hiểm và cảnh báo (tự thu thập) | YOLOv5 | Tác giả báo mAP@0.5 = 0,995 và mAP@0.5:0.95 = 0,836 trên dữ liệu của họ | Một kiến trúc; 10 lớp; mỗi ảnh trung bình một biển |
| [R-29] Tung và cs., 2024 | Tự thu thập trên đường phố Việt Nam (trang tóm tắt không nêu quy mô) | YOLOv5 cải biên, chạy trên Jetson | Khả thi triển khai thời gian thực trên thiết bị nhúng (không có số định lượng ở trang tóm tắt) | Tập trung thiết bị nhúng, một kiến trúc |
| [R-30] Phan và cs., 2024 | VTSDB100, 100 lớp, thu tại TP. Hồ Chí Minh | So sánh YOLOv8, YOLOv9, YOLOv10, YOLOX Nano, RetinaNet, Faster R-CNN; TensorRT + lượng tử hoá trên Jetson Nano | Có tiền lệ so sánh đa kiến trúc và tối ưu triển khai cho biển báo Việt Nam | Chi tiết lấy từ kết quả tìm kiếm, bản toàn văn **cần xác minh** |
| [R-31] Tran và cs., 2019 | Bộ dữ liệu biển báo Việt Nam tự xây dựng | YOLO + k-means cho anchor | Công trình sớm dùng YOLO cho biển báo Việt Nam | Ngoài thời hạn 5 năm; **cần xác minh** bản chính thức |

**Khoảng trống mà dự án nhắm tới** `[ĐỀ XUẤT]`: (1) so sánh nhiều thế hệ YOLO (v8, 11, 26), một detector Transformer và một detector hai giai đoạn trên **cùng** bộ dữ liệu công khai VNTS; (2) cách chia theo cảnh chống rò rỉ cho dữ liệu trích từ video, có định lượng; (3) một bộ đo thống nhất cho mọi họ kiến trúc; (4) đo đánh đổi triển khai trên GPU laptop 4 GB; (5) toàn bộ quy trình tái lập bằng cấu hình. Dự án **không** tuyên bố đề xuất kiến trúc mới.

## 4. So sánh các kiến trúc ứng viên

Số liệu dưới đây là số do nhà phát triển công bố **trên COCO**, dùng để ước lượng tương quan kích thước / chi phí, không phải kết quả của dự án.

| Tiêu chí | YOLOv8n (baseline) | YOLOv8s | YOLO11n | YOLO11s | YOLO26n | RT-DETR-L | Faster R-CNN MobileNetV3-L FPN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Họ | CNN một giai đoạn, anchor-free | như bên | như bên, khối C3k2 + C2PSA | như bên | Đầu ra end-to-end, không NMS | Transformer | Hai giai đoạn |
| mAP 50-95 trên COCO theo nguồn | 37,3 | 44,9 | 39,5 | 47,0 | 40,9 (đầu e2e 40,1) | 53,0 | 32,8 |
| Tham số (triệu) theo nguồn | 3,2 | 11,2 | 2,6 | 9,4 | 2,4 | chưa ghi nhận | 19,4 |
| Nguồn | [R-09] | [R-09] | [R-10] | [R-10] | [R-08], [R-13] | [R-11] | [R-14] |
| License mã và trọng số | AGPL-3.0 | AGPL-3.0 | AGPL-3.0 | AGPL-3.0 | AGPL-3.0 | AGPL-3.0 (bản trong Ultralytics) | BSD (torchvision), cần xác minh license trọng số |
| VRAM huấn luyện trên 4 GB | Đã chạy (khoảng 2,2 GB, batch 16) `[ĐÃ XÁC MINH]` | `[GIẢ ĐỊNH]` vừa ở batch 8 | `[GIẢ ĐỊNH]` | `[GIẢ ĐỊNH]` | `[GIẢ ĐỊNH]` | `[GIẢ ĐỊNH]` vừa ở batch 4, rủi ro RK-01 | `[GIẢ ĐỊNH]` vừa ở batch 4 |
| Độ khó tích hợp | Thấp | Thấp | Thấp | Thấp | Thấp | Thấp (cùng API) | Trung bình (vòng huấn luyện tự viết) |

Tên khối kiến trúc (C2f, C3k2, C2PSA, SPPF, `end2end: True`, `reg_max: 1`, HGStem/HGBlock/AIFI) đã đối chiếu trực tiếp với các file cấu hình model trong gói `ultralytics 8.4.115` đang cài `[ĐÃ XÁC MINH]`.

## 5. Danh mục tài liệu tham khảo

Ngày truy cập của mọi mục: **2026-12-05**. "Trong 5 năm" = xuất bản từ 2021 trở đi (yêu cầu của biểu mẫu khóa luận); paper gốc kinh điển được giữ lại và đánh dấu.

### 5.1 Paper kiến trúc và bộ dữ liệu nền

- **[R-01]** J. Redmon, S. Divvala, R. Girshick, A. Farhadi, "You Only Look Once: Unified, Real-Time Object Detection", arXiv:1506.02640, 2015. <https://arxiv.org/abs/1506.02640>. Loại: paper (kinh điển, ngoài 5 năm). Dùng cho: nền tảng họ YOLO. Trạng thái: `[ĐÃ XÁC MINH]` trang arXiv; hội nghị công bố cần xác minh.
- **[R-02]** S. Ren, K. He, R. Girshick, J. Sun, "Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks", arXiv:1506.01497, 2015. <https://arxiv.org/abs/1506.01497>. Loại: paper (kinh điển). Dùng cho: E08. Trạng thái: `[ĐÃ XÁC MINH]` trang arXiv.
- **[R-03]** T.-Y. Lin, P. Dollár, R. Girshick, K. He, B. Hariharan, S. Belongie, "Feature Pyramid Networks for Object Detection", arXiv:1612.03144, 2016. <https://arxiv.org/abs/1612.03144>. Loại: paper (kinh điển). Dùng cho: FPN trong E08. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-04]** A. Howard và cs., "Searching for MobileNetV3", ICCV 2019, arXiv:1905.02244. <https://arxiv.org/abs/1905.02244>. Loại: paper (ngoài 5 năm). Dùng cho: backbone E08. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-05]** T.-Y. Lin và cs., "Microsoft COCO: Common Objects in Context", arXiv:1405.0312, 2014. <https://arxiv.org/abs/1405.0312>. Loại: paper bộ dữ liệu (kinh điển). Dùng cho: trọng số pretrained, định nghĩa metric. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-06]** N. Carion, F. Massa, G. Synnaeve, N. Usunier, A. Kirillov, S. Zagoruyko, "End-to-End Object Detection with Transformers", arXiv:2005.12872, 2020. <https://arxiv.org/abs/2005.12872>. Loại: paper (ngoài 5 năm). Dùng cho: nền tảng RT-DETR. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-07]** Y. Zhao, W. Lv, S. Xu, J. Wei, G. Wang, Q. Dang, Y. Liu, J. Chen, "DETRs Beat YOLOs on Real-time Object Detection", arXiv:2304.08069 (bản v3: 2024-04-03). <https://arxiv.org/abs/2304.08069>. Loại: paper (trong 5 năm). Dùng cho: E07. Trạng thái: `[ĐÃ XÁC MINH]` trang arXiv; thông tin CVPR 2024, tr. 16965–16974 lấy từ kết quả tìm kiếm trang CVF (trang gốc chặn truy cập tự động), cần xác minh khi trích dẫn.
- **[R-08]** G. Jocher, J. Qiu, M. Liu, S. Lyu, F. C. Akyon, M. E. Kalfaoglu, "Ultralytics YOLO26: Unified Real-Time End-to-End Vision Models", arXiv:2606.03748, 2026. <https://arxiv.org/abs/2606.03748>. Loại: paper (trong 5 năm). Dùng cho: E06. Trạng thái: `[ĐÃ XÁC MINH]`.

### 5.2 Tài liệu chính thức của framework và công cụ

- **[R-09]** Ultralytics, "YOLOv8" (tài liệu mô hình; phát hành 2023-01-10; không có paper chính thức, trích dẫn dạng phần mềm: G. Jocher, A. Chaurasia, J. Qiu, 2023). <https://docs.ultralytics.com/models/yolov8/>. License: AGPL-3.0 / Enterprise. Dùng cho: E01–E03. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-10]** Ultralytics, "YOLO11" (phát hành 2024-09-27; không có paper chính thức, trích dẫn dạng phần mềm: G. Jocher, J. Qiu, 2024). <https://docs.ultralytics.com/models/yolo11/>. License: AGPL-3.0 / Enterprise. Dùng cho: E04, E05, E09, E10. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-11]** Ultralytics, "RT-DETR" (tài liệu mô hình; có `rtdetr-l`, `rtdetr-x`; hỗ trợ train, val, predict, export). <https://docs.ultralytics.com/models/rtdetr/>. Dùng cho: E07. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-12]** Ultralytics, kho mã và trang giấy phép. <https://github.com/ultralytics/ultralytics>, <https://www.ultralytics.com/license>. License: AGPL-3.0 hoặc Enterprise; trang giấy phép nêu AGPL-3.0 bao trùm mã huấn luyện và mô hình sinh ra, và liệt kê nghiên cứu học thuật thuộc diện AGPL-3.0. Dùng cho: [docs/14](14_security_privacy_and_responsible_ai.md). Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-13]** Ultralytics, tài liệu "Train", "Export" và trang mô hình "YOLO26". <https://docs.ultralytics.com/modes/train/>, <https://docs.ultralytics.com/modes/export/>, <https://docs.ultralytics.com/models/yolo26/>. Dùng cho: siêu tham số mặc định, định dạng export (`onnx`, `openvino`, `engine`; tham số `quantize` thay cho `half` / `int8`). Trạng thái: `[ĐÃ XÁC MINH]`; tài liệu mô tả bản mới nhất, giá trị thực dùng lấy từ `args.yaml` của từng run.
- **[R-14]** PyTorch, `torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn`. <https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn.html>. Dùng cho: E08. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-15]** PyTorch, "Previous PyTorch Versions" (lệnh cài torch 2.6.0 + torchvision 0.21.0 với CUDA 12.4). <https://pytorch.org/get-started/previous-versions/>. Dùng cho: [docs/08](08_environment_and_setup.md). Trạng thái: `[ĐÃ XÁC MINH]` một phần (trang dài, chỉ đọc khối v2.6.0).
- **[R-16]** pycocotools trên PyPI (bản 2.0.11; mã nguồn `ppwwyyxx/cocoapi`). <https://pypi.org/project/pycocotools/>. Dùng cho: bộ đánh giá thống nhất. Trạng thái: `[ĐÃ XÁC MINH]`. Định nghĩa chính thức của AP small / medium / large tại trang COCO không đọc được bằng công cụ tự động, cần xác minh tại <https://cocodataset.org/#detection-eval>.
- **[R-17]** ONNX Runtime, "Execution Providers" (CPU, CUDA, TensorRT, OpenVINO). <https://onnxruntime.ai/docs/execution-providers/>. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-18]** OpenVINO, tài liệu chính thức. <https://docs.openvino.ai/2026/index.html>. Trạng thái: `[ĐÃ XÁC MINH]` trang tồn tại; trang hiện mô tả bản 2026.5 trong khi máy cài 2026.1.0.
- **[R-19]** NVIDIA TensorRT, tài liệu chính thức. <https://docs.nvidia.com/deeplearning/tensorrt/latest/index.html>. Trạng thái: `[ĐÃ XÁC MINH]` trang tồn tại; trang mô tả bản 11.5.0 trong khi gói Python trên máy là 10.16.1.11.
- **[R-20]** FastAPI, "Static Files". <https://fastapi.tiangolo.com/tutorial/static-files/>. Dùng cho: phục vụ bản build frontend. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-21]** SQLAlchemy 2.0, phương ngữ SQLite (khoá ngoại cần `PRAGMA foreign_keys = ON`; khoá toàn file). <https://docs.sqlalchemy.org/en/20/dialects/sqlite.html>. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-22]** Vite, "Getting Started" (yêu cầu Node.js 20.19+ hoặc 22.12+). <https://vite.dev/guide/>. Trạng thái: `[ĐÃ XÁC MINH]`.

### 5.3 Giấy phép và quy chuẩn

- **[R-23]** Creative Commons, "Attribution-ShareAlike 4.0 International". <https://creativecommons.org/licenses/by-sa/4.0/deed.en>. Dùng cho: nghĩa vụ với dữ liệu VNTS. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-24]** QCVN 41:2024/BGTVT, Quy chuẩn kỹ thuật quốc gia về báo hiệu đường bộ (ban hành 2024-11-15, hiệu lực 2025-01-01). Bản đã mở: <https://hethongphapluat.com/quy-chuan-ky-thuat-quoc-gia-qcvn-41-2024-bgtvt-ve-bao-hieu-duong-bo/chuong-1>. Dùng cho: phân nhóm biển, đối chiếu mã. Trạng thái: `[ĐÃ XÁC MINH]` tên, số hiệu, ngày và mục lục trên trang thứ cấp; thông tin ban hành kèm Thông tư 51/2024/TT-BGTVT và thay thế QCVN 41:2019/BGTVT lấy từ kết quả tìm kiếm, **cần xác minh trên cổng văn bản chính thức** trước khi trích dẫn. Lưu ý: kết quả tìm kiếm có nhắc một dự thảo thay thế năm 2026, cần kiểm tra quy chuẩn hiện hành tại thời điểm viết khóa luận.

### 5.4 Bộ dữ liệu và mô hình công khai

- **[R-25]** "Vietnam Traffic Signs" (VNTS), Kaggle, `maitam/vietnamese-traffic-signs`. <https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs>. License: CC BY-SA 4.0 theo PIPELINE_STATE và `ml/configs/dataset.yaml`. Dùng cho: toàn bộ dự án. Trạng thái: URL và tiêu đề trang `[ĐÃ XÁC MINH]`; nội dung trang (license, mô tả, tác giả) **không đọc được bằng công cụ tự động**, cần xác minh bằng cách mở trang và chụp màn hình mục License để đưa vào phụ lục. Số liệu dữ liệu dùng trong dự án lấy từ bản đã tải, xem [docs/06](06_dataset_and_data_pipeline.md).
- **[R-26]** Notebook Kaggle `duchung03/yolo11n-vn-traffic-sign-detection`. <https://www.kaggle.com/code/duchung03/yolo11n-vn-traffic-sign-detection>. Dùng cho: mô hình tham chiếu `X01_ref_yolo11m_kaggle`. Trạng thái: URL và tiêu đề `[ĐÃ XÁC MINH]`; file output đã tải về (`artifacts/external/kaggle_duchung03_yolo11n/`) cho thấy tác giả fine-tune **`yolo11m.pt`** (không phải YOLO11n như tên notebook), 70 epoch, imgsz 640 `[ĐÃ XÁC MINH]` qua `args.yaml`; nội dung trang và license **cần xác minh** bằng cách mở trang.
- **[R-27]** Notebook Kaggle `epochandchill/vietnam-traffic-sign-with-yolo11s-map-50-0-98` (YOLO11s; tiêu đề trang ghi mAP@50 = 0.98 theo cách chia của tác giả). <https://www.kaggle.com/code/epochandchill/vietnam-traffic-sign-with-yolo11s-map-50-0-98>. Dùng cho: chỉ nhắc như công trình liên quan (output tải về không có file trọng số nên **không** dùng làm mô hình tham chiếu). Trạng thái: URL và tiêu đề `[ĐÃ XÁC MINH]`; cách chia dữ liệu, license **cần xác minh**.

### 5.5 Công trình về nhận diện biển báo

- **[R-28]** T. T. A. Cu, X. C. Vuong, C. T. Nguyen, T. T. Vu, T. A. Nguyen, "Detection of Vietnamese Traffic Danger and Warning Signs via Deep Learning", *Journal of Engineering Science and Technology*, vol. 19, no. 1, tr. 133–145, 2024. <https://jestec.taylors.edu.my/Vol%2019%20Issue%201%20February%20%202024/19_1_10.pdf>. Trạng thái: `[ĐÃ XÁC MINH]` (đọc bản PDF).
- **[R-29]** P. X. Tung, N. L. Thien, P. V. B. Ngoc, M. H. Vu, "Research and Development of a Traffic Sign Recognition Module in Vietnam", *Engineering, Technology & Applied Science Research*, vol. 14, no. 1, tr. 12740–12744, 2024, DOI 10.48084/etasr.6658. <https://www.etasr.com/index.php/ETASR/article/view/6658>. Trạng thái: `[ĐÃ XÁC MINH]` trang tóm tắt.
- **[R-30]** D. T. Phan, C. T. Nguyen, D. N. M. Dang, "Towards Real-time Vietnamese Traffic Sign Recognition on Embedded Systems", ICTC 2024. Trang thông báo của tác giả: <https://taiduc1001.github.io/news/announcement_1>. Trạng thái: tên bài và hội nghị `[ĐÃ XÁC MINH]`; danh sách tác giả và nội dung lấy từ kết quả tìm kiếm, bản toàn văn **cần xác minh** (đường dẫn PDF trả lỗi 404).
- **[R-31]** A. C. Tran, D. L. Dien, H. X. Huynh, N. H. V. Long, N. C. Tran, "A Model for Real-Time Traffic Signs Recognition Based on the YOLO Algorithm – A Case Study Using Vietnamese Traffic Signs", FDSE 2019, LNCS vol. 11814, tr. 104–116, DOI 10.1007/978-3-030-35653-8_8. Trạng thái: **cần xác minh** (chỉ thấy qua kết quả tìm kiếm; trang dblp chặn truy cập tự động). Ngoài 5 năm.
- **[R-32]** X. R. Lim, C. P. Lee, K. M. Lim, T. S. Ong, A. Alqahtani, M. Ali, "Recent Advances in Traffic Sign Recognition: Approaches and Datasets", *Sensors*, vol. 23, no. 10, 4674, 2023, DOI 10.3390/s23104674. <https://pmc.ncbi.nlm.nih.gov/articles/PMC10223536/>. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-33]** Q. Shen, Y. Li, Y. Zhang, L. Zhang, S. Liu, J. Wu, "CSW-YOLO: A traffic sign small target detection algorithm based on YOLOv8", *PLoS One*, vol. 20, no. 3, e0315334, 2025, DOI 10.1371/journal.pone.0315334. <https://pmc.ncbi.nlm.nih.gov/articles/PMC11925293/>. Trạng thái: `[ĐÃ XÁC MINH]`.
- **[R-34]** J. Chen, H. Huang, R. Zhang, N. Lyu, Y. Guo, H.-N. Dai, H. Yan, "YOLO-TS: Real-Time Traffic Sign Detection with Enhanced Accuracy Using Optimized Receptive Fields and Anchor-Free Fusion", arXiv:2410.17144, 2024. <https://arxiv.org/abs/2410.17144>. Trạng thái: `[ĐÃ XÁC MINH]` trang arXiv.
- **[R-35]** Z. Zhu, D. Liang, S. Zhang, X. Huang, B. Li, S. Hu, "Traffic-Sign Detection and Classification in the Wild", CVPR 2016, tr. 2110–2118 (bộ dữ liệu Tsinghua-Tencent 100K). <https://openaccess.thecvf.com/content_cvpr_2016/html/Zhu_Traffic-Sign_Detection_and_CVPR_2016_paper.html>. Trạng thái: thông tin lấy từ kết quả tìm kiếm, trang gốc chặn truy cập tự động, **cần xác minh**. Ngoài 5 năm.

### 5.6 Nguồn đã tìm thấy nhưng chưa xác minh được (không dùng làm căn cứ)

| Nguồn | Lý do chưa xác minh | Cách xác minh |
| --- | --- | --- |
| TSD-YOLO, *IET Image Processing*, 2024 (biển báo nhỏ trên nền YOLOv8) | Trang DOAJ trả lỗi 403 | Mở DOI 10.1049/ipr2.13141 bằng trình duyệt |
| Bộ dữ liệu Zalo AI Challenge 2020 (biển báo Việt Nam) | Chỉ thấy trang tổng hợp bên thứ ba, số liệu mâu thuẫn | Tìm trang chính thức của cuộc thi |
| GTSRB / GTSDB (bộ dữ liệu biển báo Đức) | Chưa mở nguồn gốc | Mở trang của nhóm tác giả hoặc paper gốc |
| Tài liệu React, Tailwind CSS, Recharts | Chưa mở; phiên bản frontend chốt ở step 03 | Mở trang chính thức khi khởi tạo `frontend/` |
| Một trang bên thứ ba ghi license của một bộ "Vietnam Traffic Signs" là CC0 | Không rõ có cùng bản tải lên với [R-25] không | Đối chiếu trực tiếp với mục License trên trang Kaggle |

## 6. License và điều kiện sử dụng

| Thành phần | License | Điều kiện chính | Ảnh hưởng tới dự án |
| --- | --- | --- | --- |
| Dữ liệu VNTS [R-25] | CC BY-SA 4.0 [R-23] | Ghi công, dẫn link license, nêu thay đổi; phần phái sinh cùng license | Ghi nguồn trong ứng dụng, README, khóa luận; dữ liệu đã chia lại là phần phái sinh |
| Ultralytics [R-12] | AGPL-3.0 / Enterprise | Dùng AGPL-3.0 thì công bố mã nguồn toàn bộ sản phẩm phái sinh, gồm cả mô hình huấn luyện ra | Phù hợp khóa luận; nếu thương mại hoá mà không mở mã cần Enterprise License |
| torchvision, PyTorch | BSD (cần xác minh văn bản license trong repo) | Giữ thông báo bản quyền | Không ràng buộc đáng kể |
| pycocotools [R-16] | FreeBSD theo PyPI | Giữ thông báo bản quyền | Không ràng buộc đáng kể |
| Mô hình tham chiếu [R-26] (X01, YOLO11m) | Notebook: chưa xác định; trọng số nền `yolo11m.pt`: AGPL-3.0 (Ultralytics) | Chưa rõ | `[CHƯA GIẢI QUYẾT]` đã tích hợp vào registry để chạy cục bộ; không phân phối lại file trọng số khi chưa rõ license của notebook |

## 7. Giới hạn đã biết của phần nghiên cứu

- Chưa tìm thấy paper mô tả chính thức bộ VNTS; thông tin về cách thu thập chỉ suy ra từ dữ liệu (tên file tuần tự, khung hình liên tiếp) `[GIẢ ĐỊNH]`.
- Các công trình về biển báo Việt Nam dùng dữ liệu riêng, khác số lớp, nên **không thể** so sánh trực tiếp con số với dự án.
- Khóa luận yêu cầu tài liệu tham khảo trong 5 năm: các mục kinh điển (R-01 đến R-06, R-31, R-35) nên được dùng hạn chế và ưu tiên bổ sung nguồn mới ở Chương 2.

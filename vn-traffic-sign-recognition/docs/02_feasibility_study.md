# 02 · Nghiên cứu khả thi

> Step 01 · Cập nhật: 2026-12-06 · Skill: `requirements-engineering` · Liên quan: [docs/01](01_requirements.md), [docs/06](06_dataset_and_data_pipeline.md), [docs/10](10_implementation_roadmap.md)

## 1. Kết luận

**Khả thi có điều kiện.** Phần dữ liệu và pipeline huấn luyện đã chạy thật trên phần cứng mục tiêu. Điều kiện còn lại: (1) các kiến trúc nặng (RT-DETR-L, YOLO11s ở imgsz 960) hoàn thành được trong 4 GB VRAM và ngân sách thời gian; (2) số lượng mẫu của các lớp hiếm đủ để kết luận ở mức tổng thể (không đủ để kết luận theo từng lớp hiếm). Không cam kết bất kỳ ngưỡng mAP nào trước khi có kết quả thực nghiệm.

## 2. Khả thi kỹ thuật

| Hạng mục | Bằng chứng | Nhãn |
| --- | --- | --- |
| Pipeline dữ liệu | `python -m ml.prepare_data` đã chạy: 3.216 ảnh, 8.334 hộp, 237 cảnh, 0 ảnh hỏng, 0 lỗi nhãn | `[ĐÃ XÁC MINH]` `artifacts/reports/data/dataset_stats.json` |
| Pipeline huấn luyện Ultralytics | Smoke run E01 (1 epoch, 10% dữ liệu) chạy thông trong 1,33 phút; E01 và E02 đã chạy xong đủ (`status: done`), mức dùng VRAM ghi trong log của E01 khoảng 2,2 GB ở batch 16, imgsz 640; E01 đạt mAP@0.5 = 0,596 trên val theo bộ đo thống nhất (`artifacts/reports/summary.json`), vượt tiêu chí dừng 0,30 | `[ĐÃ XÁC MINH]` nhật ký PIPELINE_STATE và `artifacts/experiments/_queue/E01_yolov8n_base.log` |
| Trọng số pretrained | Đã có đủ 6 file trong `artifacts/pretrained/`: `yolov8n.pt`, `yolov8s.pt`, `yolo11n.pt`, `yolo11s.pt`, `yolo26n.pt`, `rtdetr-l.pt`; trọng số Faster R-CNN do torchvision tự tải khi tới lượt E08 | `[ĐÃ XÁC MINH]` liệt kê thư mục |
| Huấn luyện Faster R-CNN | `ml/train_frcnn.py` đã có (viết sau khi hàng đợi khởi động, trước khi tới lượt E08); **chưa thấy bằng chứng smoke run** của E08 | Mã `[ĐÃ XÁC MINH]` có; chạy được hay không `[GIẢ ĐỊNH]` tới khi có `run_meta.json` của E08 |
| Bộ đánh giá thống nhất | `annotations_{split}.json` (COCO) đã sinh; `pycocotools 2.0.11` đã cài; `ml/evaluate.py` đã có và đã chạy thông cho mô hình tham chiếu X01 trên val (`artifacts/reports/eval/X01_ref_yolo11m_kaggle/metrics_val.json`) | `[ĐÃ XÁC MINH]`; chưa có test đơn vị cho bộ đánh giá (TC-005) |
| Export / benchmark | Đã cài `onnxruntime-gpu 1.27.0`, `openvino 2026.1.0`, gói Python `tensorrt 10.16.1.11`; đã có `ml/export.py`, `ml/benchmark.py`; **chưa chạy thử** export nào (`artifacts/reports/benchmark/` chưa tồn tại) | `[GIẢ ĐỊNH]` chạy được; kiểm chứng ở M5 |
| Web app | FastAPI 0.115.6, SQLAlchemy 2.0.36, Node v22.20.0 đã cài; backend `backend/app/` đã có và đã khởi động được (`backend/storage/server.log` ghi các yêu cầu trả 200); đã có test API; **chưa có mã frontend** | `[ĐÃ XÁC MINH]` backend ở mức đọc mã và log; frontend là kế hoạch |
| Model có sẵn để chạy ngay | Mô hình tham chiếu `X01_ref_yolo11m_kaggle` đã nằm trong `registry.json` | `[ĐÃ XÁC MINH]`; license notebook `[CHƯA GIẢI QUYẾT]` |

## 3. Khả thi dữ liệu

- Dữ liệu đã có, đã tải về và được giữ nguyên tại `data/raw/vnts/` để nộp kèm khóa luận. License CC BY-SA 4.0 cho phép dùng và phân phối lại có ghi công.
- **Điểm mạnh:** nhãn sạch (0 lỗi định dạng), không có ảnh trùng tuyệt đối, đủ 52 lớp trong tập train.
- **Điểm yếu đã định lượng** `[ĐÃ XÁC MINH]`:
  - Mất cân bằng mạnh: lớp nhiều nhất 1.071 hộp (P.130), ít nhất 3 hộp (W.233); 13 lớp có dưới 30 hộp.
  - 46,7% hộp có cạnh quy đổi < 32 px ở độ phân giải gốc; khi co ảnh về imgsz 640 tỉ lệ này tăng lên khoảng 78% (xem [docs/06](06_dataset_and_data_pipeline.md#7-phân-bố-kích-thước-hộp)).
  - Ảnh là khung hình liên tiếp từ video nên số "cảnh" độc lập chỉ là 237; tập val thiếu 8 lớp, tập test thiếu 10 lớp.
  - Một số lớp có rất ít mẫu train so với val/test (ví dụ S.505a-XM: 2 / 16 / 7).
- **Hệ quả:** kết luận ở mức tổng thể và theo nhóm kích thước là đáng tin; AP của từng lớp hiếm dao động lớn và phải được trình bày kèm số mẫu.

## 4. Khả thi phần cứng

| Thành phần | Giá trị | Nhãn |
| --- | --- | --- |
| GPU | NVIDIA GeForce RTX 3050 Laptop, 4 GB VRAM, driver 610.62 | `[ĐÃ XÁC MINH]` `nvidia-smi`, `run_meta.json` |
| CPU | AMD64 Family 23 Model 96 (theo `platform.processor()`) | `[ĐÃ XÁC MINH]` `run_meta.json` |
| RAM, dung lượng đĩa trống | Chưa ghi nhận | cần xác minh: `Get-CimInstance Win32_ComputerSystem`, `Get-PSDrive E` |

Ràng buộc 4 GB quyết định thiết kế: chỉ dùng model cỡ n/s, RT-DETR-L ở batch 4, imgsz 960 ở batch 4–8, bật AMP. Cấu hình batch từng thực nghiệm ở [docs/07](07_experiment_and_evaluation.md).

## 5. Chi phí

| Khoản | Ước lượng | Ghi chú |
| --- | --- | --- |
| Phần mềm, dữ liệu | 0 đồng | Toàn bộ mã nguồn mở và dữ liệu công khai |
| Điện toán | Máy cá nhân có sẵn | 10 run × tối đa khoảng 75 phút ≈ 12,5 giờ GPU nếu mọi run dùng hết ngân sách `[GIẢ ĐỊNH]` |
| Công sức | Khoảng 25–35 ngày công cho M1–M8 | Ước lượng thô ở [docs/10](10_implementation_roadmap.md), `[GIẢ ĐỊNH]` |
| Vận hành | 0 đồng | Không deploy server |

## 6. Rủi ro và giảm thiểu

| ID | Rủi ro | Khả năng | Tác động | Giảm thiểu | Gắn milestone |
| --- | --- | :---: | :---: | --- | :---: |
| RK-01 | Hết VRAM ở E07 (RT-DETR-L), E10 (YOLO11s, 960) | Trung bình | Cao | Giảm batch (đã đặt 4), giữ AMP; nếu vẫn lỗi: hạ imgsz hoặc ghi nhận "không khả thi trên 4 GB" như một kết quả | M4 |
| RK-02 | mAP thấp do biển nhỏ và lớp hiếm | Cao | Trung bình | Giả thuyết H3 (imgsz 960); báo cáo AP theo kích thước; không che giấu kết quả thấp | M3, M4 |
| RK-03 | Rò rỉ dữ liệu làm số liệu đẹp giả | Thấp (đã xử lý) | Cao | Chia theo cảnh; đo cặp ảnh gần trùng giữa các tập (còn 12 cặp train~test, cần rà soát thủ công); thực nghiệm E11 đo định lượng mức thổi phồng khi chia ngẫu nhiên | M2 |
| RK-04 | So sánh không công bằng giữa các họ kiến trúc (số epoch, optimizer, tiền xử lý khác nhau) | Trung bình | Cao | Bộ đánh giá thống nhất; nêu rõ khác biệt ngân sách huấn luyện trong báo cáo ([docs/07](07_experiment_and_evaluation.md#4-biến-độc-lập-và-biến-kiểm-soát)) | M4 |
| RK-05 | Mô hình tham chiếu Kaggle đã "thấy" tập test của dự án | Cao (có bằng chứng) | Cao nếu dùng sai | Chỉ dùng tham khảo, tách khỏi bảng chính, ghi cảnh báo (ADR-006) | M5 |
| RK-06 | TensorRT không build được trên Windows với bản đang cài | Trung bình | Thấp | Mức ưu tiên Could; ghi lý do nếu không chạy | M5 |
| RK-07 | Xung đột gói đã cài (`onnxruntime` + `onnxruntime-gpu`; hai bản OpenCV) | Trung bình | Trung bình | Chốt một bản trong file dependency ở step 03; xem [docs/08](08_environment_and_setup.md#7-quan-sát-về-môi-trường-hiện-tại) | M1 |
| RK-08 | Nghĩa vụ license (AGPL-3.0, CC BY-SA 4.0) khi công bố repo | Thấp | Trung bình | Ghi công đầy đủ; nếu công khai thì mở mã theo AGPL-3.0; không thương mại hoá | M8 |
| RK-09 | Thời gian thực trên webcam không đạt 10 FPS | Trung bình | Thấp | Dùng model nano, giảm kích thước khung gửi lên, bỏ khung khi bận | M6 |
| RK-10 | Mã biển trong bộ dữ liệu lệch với quy chuẩn hiện hành | Trung bình | Thấp | Ghi rõ mã theo bộ dữ liệu; đối chiếu QCVN 41:2024 là việc cần làm ([docs/06](06_dataset_and_data_pipeline.md#3-schema-và-quy-ước)) | M6 |

## 7. Nút thắt có thể gặp

1. **Thời gian GPU**: hàng đợi chạy tuần tự; GPU không dùng được cho việc khác trong lúc huấn luyện.
2. **Viết bộ đánh giá thống nhất cho ba họ kiến trúc**: mỗi họ có tiền xử lý và định dạng đầu ra khác nhau; sai lệch quy đổi toạ độ sẽ làm hỏng phép so sánh.
3. **Tích hợp suy luận vào web trên cùng một GPU 4 GB**: phải giới hạn số model nạp đồng thời.

## 8. Giả định cần kiểm chứng sớm

| Giả định | Cách kiểm chứng | Thời điểm |
| --- | --- | --- |
| E07 và E10 chạy vừa 4 GB | Smoke run từng thực nghiệm trước khi vào hàng đợi | Trước M4 |
| Bộ đánh giá pycocotools cho kết quả gần với `val` của Ultralytics trên cùng model | So sánh mAP@0.5 hai cách đo trên E01, giải thích chênh lệch | Đầu M4 |
| Export ONNX giữ được độ chính xác | So đầu ra ONNX với PyTorch trên tập val | M5 |
| 12 cặp gần trùng train~test có phải rò rỉ thật | Xem trực tiếp các cặp ảnh | M2 (bổ sung) |

## 9. Phương án MVP chi phí thấp nhất

Nếu thiếu thời gian: giữ E01, E02, E04, E05, E08 (đủ ba nhóm giả thuyết ở mức tối thiểu khi thêm E09) + đánh giá thống nhất + export ONNX + web app với MOD-01, 02, 03, 07, 08. Các phần Should/Could (webcam, video, OpenVINO, TensorRT, mô hình tham chiếu) có thể lùi mà không phá vỡ khóa luận.

## 10. Tiêu chí tiếp tục hoặc dừng

| Mốc | Điều kiện | Hành động |
| --- | --- | --- |
| Sau M3 (baseline E01) | mAP@0.5 trên val < 0,30 | Dừng mở rộng; rà lại nhãn, cách chia, cấu hình huấn luyện trước khi chạy tiếp |
| Sau M3 | Chênh lệch lớn giữa pycocotools và số đo của Ultralytics không giải thích được | Dừng; sửa bộ đánh giá trước khi so sánh kiến trúc |
| Trong M4 | Một thực nghiệm lỗi hết bộ nhớ sau khi đã giảm batch xuống mức tối thiểu | Ghi nhận là giới hạn phần cứng; không chặn các thực nghiệm khác |
| Sau M4 | Không kiến trúc nào đạt NFR-001 | Tiếp tục; báo cáo trung thực, phân tích nguyên nhân, điều chỉnh mục tiêu có ghi ADR |
| Sau M5 | Không định dạng tối ưu nào chạy được ngoài PyTorch | Web app dùng engine PyTorch; phần tối ưu triển khai báo cáo là hạn chế |

Các ngưỡng trên là `[GIẢ ĐỊNH]` để ra quyết định, không phải dự đoán kết quả.

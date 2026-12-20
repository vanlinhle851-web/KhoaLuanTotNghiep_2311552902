# 05 · Thiết kế mô hình AI

> Step 01 · Cập nhật: 2026-12-06 · Skill: `technical-research-verification` · Liên quan: [docs/03](03_research_and_references.md), [docs/06](06_dataset_and_data_pipeline.md), [docs/07](07_experiment_and_evaluation.md), [docs/16](16_architecture_decision_records.md)
>
> Tại ảnh chụp 2026-12-06 01:01: E01 và E02 đã huấn luyện xong, E04 đang chạy; **E01**, **E02** và mô hình tham chiếu X01 đã có số đo thống nhất trên val (`summary.json` sinh lúc 01:03). Tài liệu này mô tả thiết kế và giả thuyết; số liệu thật nằm ở `artifacts/reports/summary.json` và được trích ở [docs/07](07_experiment_and_evaluation.md#1-trạng-thái-và-nguyên-tắc). Chưa có kết quả test, chưa có benchmark, nên **chưa kết luận** được giả thuyết nào.

## 1. Bài toán học máy

Object detection đa lớp một bước: ánh xạ ảnh RGB → tập `(hộp, lớp, độ tin cậy)` với 52 lớp biển báo. Không tách thành "phát hiện biển" + "phân loại biển" (ADR-001).

## 2. Biểu diễn dữ liệu

| Hạng mục | Họ Ultralytics (E01–E07, E09, E10) | torchvision (E08) |
| --- | --- | --- |
| Nhãn huấn luyện | File YOLO: `class x_center y_center width height` chuẩn hoá về [0, 1] | Chuyển từ cùng nhãn sang hộp pixel `x1, y1, x2, y2`; lớp dịch +1 vì 0 là nền (`ml/train_frcnn.py`, đã có mã) |
| Đầu vào mạng | Letterbox về `imgsz` (640 hoặc 960), giữ tỉ lệ | Độ phân giải gốc: cạnh ngắn `min_size` 540, cạnh dài không quá `max_size` 960. Khi huấn luyện, cạnh ngắn lấy ngẫu nhiên trong {416, 480, 512, 576, 640} (đa tỉ lệ 0,8–1,2 lần, làm tròn xuống bội số 32); khi suy luận dùng đúng 540 |
| Nhãn đánh giá | `annotations_{val,test}.json` định dạng COCO, dùng chung cho mọi họ | như bên |

## 3. Nguyên tắc: ưu tiên dùng model có sẵn

Theo yêu cầu bổ sung của người dùng (ADR-003):

1. **Mọi kiến trúc đều là kiến trúc có sẵn**, fine-tune từ **trọng số pretrained chính thức** trên COCO: Ultralytics (`yolov8n.pt`, `yolov8s.pt`, `yolo11n.pt`, `yolo11s.pt`, `yolo26n.pt`, `rtdetr-l.pt`) và torchvision (`fasterrcnn_mobilenet_v3_large_fpn`, trọng số COCO). Dự án **không** tự thiết kế mạng mới và **không** huấn luyện từ đầu.
2. **Tận dụng model công khai đã huấn luyện sẵn trên chính bộ VNTS** làm **mô hình tham chiếu** nếu license cho phép (mục 6).

Lý do: dữ liệu chỉ có 2.016 ảnh train nên huấn luyện từ đầu không khả thi; kiến trúc có sẵn có công cụ export và được cộng đồng kiểm chứng; đóng góp của khóa luận nằm ở **so sánh có kiểm soát và tối ưu triển khai**, không ở kiến trúc mới.

## 4. Baseline

**E01 — YOLOv8n**, cấu hình mặc định của Ultralytics (có lật ngang), fine-tune từ COCO, imgsz 640. Đây là mốc để mọi thay đổi sau so sánh. Lý do chọn làm baseline: nhỏ nhất, nhanh nhất, pipeline đã chạy thông `[ĐÃ XÁC MINH]` (smoke run).

## 5. Các mô hình ứng viên

Nguồn: `ml/configs/experiments.yaml` `[ĐÃ XÁC MINH]` (đọc lại ngày 2026-12-06, sau khi người điều phối chỉnh ngân sách của E07, E08, E10). Mặc định chung: seed 42, AMP bật, `workers` 4, `device` 0.

| ID | Kiến trúc | Trọng số khởi tạo | imgsz | batch | epochs / patience | Run cha | Thay đổi so với run cha |
| --- | --- | --- | :---: | :---: | :---: | --- | --- |
| E01 | YOLOv8n | `yolov8n.pt` | 640 | 16 | 60 / 15 | (baseline) | |
| E02 | YOLOv8n | `yolov8n.pt` | 640 | 16 | 60 / 15 | E01 | `fliplr=0` |
| E03 | YOLOv8s | `yolov8s.pt` | 640 | 8 | 60 / 15 | E02 | Cỡ model n → s |
| E04 | YOLO11n | `yolo11n.pt` | 640 | 16 | 60 / 15 | E02 | Kiến trúc YOLOv8 → YOLO11 |
| E05 | YOLO11s | `yolo11s.pt` | 640 | 8 | 60 / 15 | E04 | Cỡ model n → s |
| E06 | YOLO26n | `yolo26n.pt` | 640 | 16 | 60 / 15 | E02 | Kiến trúc đầu ra end-to-end |
| E07 | RT-DETR-L | `rtdetr-l.pt` | 640 | 4 | 20 / 8 | E02 | Họ Transformer |
| E08 | Faster R-CNN MobileNetV3-L FPN | `fasterrcnn_mobilenet_v3_large_fpn` (COCO) | 540–960 (độ phân giải gốc) | 4 | 30 / 8 | E02 | Họ hai giai đoạn |
| E09 | YOLO11n | `yolo11n.pt` | 960 | 8 | 60 / 15 | E04 | imgsz 640 → 960 |
| E10 | YOLO11s | `yolo11s.pt` | 960 | 4 | 40 / 15 | E05 | imgsz 640 → 960 |
| E11 | YOLOv8n | `yolov8n.pt` | 640 | 16 | 60 / 15 | E02 | **Cách chia dữ liệu**: ngẫu nhiên theo ảnh (`data/processed/vnts_random`) thay cho chia theo cảnh; vai trò `leakage-study`, không tham gia xếp hạng |

Tên đầy đủ của thực nghiệm trong config: `E01_yolov8n_base`, `E02_yolov8n_noflip`, `E03_yolov8s`, `E04_yolo11n`, `E05_yolo11s`, `E06_yolo26n`, `E07_rtdetr_l`, `E08_frcnn_mnv3`, `E09_yolo11n_960`, `E10_yolo11s_960`, `E11_yolov8n_randsplit`.

E11 được thêm sau bản tóm tắt quyết định của PIPELINE_STATE (ma trận gốc là E01–E10). Nó dùng cùng kiến trúc và siêu tham số với E02, chỉ đổi cách chia dữ liệu, để đo mức thổi phồng mAP do rò rỉ (H4). `ml.make_report` gán `split_protocol = random`, `comparable = false` cho E11 nên nó không tham gia chọn model.

Ngân sách epoch của E07 (20), E08 (30) và E10 (40) thấp hơn mặc định 60 do giới hạn thời gian huấn luyện trên GPU 4 GB (chú thích trong config: RT-DETR-L khoảng 7 phút mỗi epoch). Đây là khác biệt phải công bố khi so sánh, xem [docs/07](07_experiment_and_evaluation.md#4-biến-độc-lập-và-biến-kiểm-soát).

Vì sao **không** chọn model lớn hơn (m, l, x; RT-DETR-X; Faster R-CNN ResNet-50): vượt khả năng 4 GB VRAM ở batch hợp lý và không cần thiết cho mục tiêu so sánh họ kiến trúc `[GIẢ ĐỊNH]`.

## 6. Mô hình tham chiếu bên ngoài

| Mã | Nguồn | Kiến trúc | Thông tin từ file của tác giả | Trạng thái tích hợp |
| --- | --- | --- | --- | --- |
| `X01_ref_yolo11m_kaggle` | Notebook Kaggle `duchung03/yolo11n-vn-traffic-sign-detection` ([R-26](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) | **YOLO11m** (tên notebook ghi "yolo11n" nhưng `args.yaml` của tác giả ghi `model: yolo11m.pt`) | 70 epoch, imgsz 640, batch 16, `fliplr=0.5`, seed 0. `results.csv` của tác giả: epoch cuối mAP@0.5 = 0,988, mAP@0.5:0.95 = 0,821 **trên tập val của tác giả** | `[ĐÃ XÁC MINH]` đã tích hợp: khai báo ở `ml/configs/external_models.yaml`, trọng số ở `artifacts/models/X01_ref_yolo11m_kaggle/best.pt` (38,72 MB), có trong `registry.json` với `source: external`, `comparable: false`. License của notebook `[CHƯA GIẢI QUYẾT]` |
| (không tích hợp) | Notebook Kaggle `epochandchill/vietnam-traffic-sign-with-yolo11s-map-50-0-98` ([R-27](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) | YOLO11s | Tiêu đề notebook ghi mAP@50 = 0.98 theo cách chia của tác giả | **Không dùng**: phần output tải về không có file trọng số (thư mục `artifacts/external/kaggle_epochandchill_yolo11s/` chỉ có dữ liệu). Chỉ nhắc như công trình liên quan |

Số đo của X01 bằng bộ đánh giá thống nhất của dự án `[ĐÃ XÁC MINH]` (file `artifacts/reports/eval/X01_ref_yolo11m_kaggle/metrics_val.json`, đánh giá lúc 2026-12-06 00:01, tập **val** của dự án, 578 ảnh, 1.431 hộp, 44 lớp có mẫu):

| mAP@0.5 | mAP@0.5:0.95 | AP small | AP medium | AP large | Precision / Recall / F1 tại `conf` 0,20 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 0,969 | 0,717 | 0,576 | 0,748 | 0,870 | 0,957 / 0,957 / 0,957 |

> **Cảnh báo bắt buộc đi kèm bảng trên:** X01 được huấn luyện theo cách chia của tác giả gốc (chia theo ảnh). Ảnh val và test của dự án có thể đã nằm trong tập train của tác giả, nên các con số này **không dùng để so sánh công bằng** với E01–E10; chỉ để tham khảo. X01 chưa được đánh giá trên tập test của dự án.

Vai trò của X01: (1) model có sẵn để web app chạy được ngay khi các thực nghiệm chưa xong (hiện là model duy nhất trong `registry.json`; theo logic `sync_settings` của backend, model duy nhất đang bật sẽ được đặt làm mặc định); (2) minh chứng định lượng cho ảnh hưởng của cách chia dữ liệu. Khi đã có model E.., model mặc định phải là model của dự án theo quy tắc ở [docs/07](07_experiment_and_evaluation.md#13-quy-tắc-chọn-mô-hình).

**Quy tắc bắt buộc khi dùng mô hình tham chiếu:**

1. Các model này được huấn luyện với **cách chia dữ liệu của tác giả gốc** (nhiều khả năng chia ngẫu nhiên theo ảnh). Tập train của họ có thể **trùng tập test của dự án**, nên số đo trên test của dự án cho các model này **không dùng để so sánh công bằng**; chỉ để tham khảo.
2. Bằng chứng hỗ trợ `[ĐÃ XÁC MINH]` (kiểm tra ngày 2026-12-05 trên file đã tải):
   - Bộ dữ liệu gốc kèm cách chia của tác giả (`split_dataset/train_files.txt` 2.552 ảnh, `test_files.txt` 639 ảnh). **487 / 622 ảnh test của dự án (78,3%) nằm trong danh sách train của tác giả**; 163 / 237 cảnh của dự án có khung hình ở cả hai phía của cách chia đó.
   - Thư mục `artifacts/external/kaggle_duchung03_yolo11n/dataset_yolov11/test/images` có 323 ảnh, trong đó chỉ 66 ảnh thuộc tập test của dự án (197 thuộc train, 60 thuộc val), tức notebook này dùng một cách chia khác với dự án.
3. Mọi nơi hiển thị (MOD-07, MOD-08, khóa luận) phải ghi **nguồn + tác giả**, gắn nhãn "tham chiếu", tách khỏi bảng xếp hạng chính.
4. License: trọng số nền `yolo11m.pt` thuộc Ultralytics (AGPL-3.0); license của notebook chưa đọc được bằng công cụ tự động `[CHƯA GIẢI QUYẾT]`. X01 **đã** được đưa vào registry trước khi xác minh license; cần mở trang notebook, ghi lại license và ngày xem. Nếu license không cho phép tái phân phối thì gỡ file trọng số khỏi gói nộp và chỉ giữ số đo kèm trích dẫn.
5. Mô hình tham chiếu vẫn đi qua cùng lớp engine và cùng bộ đánh giá để số "tham khảo" được đo đúng cách.

Thứ tự 52 lớp trong `data.yaml` của notebook `duchung03` (tên tiếng Việt) **trùng** thứ tự `name_vi` của `signs.json` `[ĐÃ XÁC MINH]` (so khớp tự động ngày 2026-12-05, bỏ qua ký tự `*`). Engine vẫn ánh xạ theo **tên lớp** chứ không dựa vào thứ tự, nên an toàn cả khi thứ tự khác.

## 7. Lựa chọn mô hình chính và dự phòng

- **Chưa chọn.** Mô hình mặc định của web app được chọn theo quy tắc ở [docs/07](07_experiment_and_evaluation.md#13-quy-tắc-chọn-mô-hình) sau khi có kết quả trên validation.
- Kỳ vọng `[GIẢ ĐỊNH]` (giả thuyết H2c): YOLO11s cân bằng tốt nhất trên GPU 4 GB.
- **Dự phòng:** nếu model cỡ s không đạt NFR-002 thì dùng model cỡ n tốt nhất; nếu không model nào chạy được ở định dạng tối ưu thì web app dùng trực tiếp checkpoint PyTorch.

## 8. Kiến trúc ở mức cần thiết

| Họ | Thành phần chính (đối chiếu file cấu hình trong `ultralytics 8.4.115` và mã torchvision) | Hậu xử lý |
| --- | --- | --- |
| YOLOv8 | Backbone khối C2f + SPPF; neck dạng FPN/PAN; đầu tách rời không anchor; ba mức đặc trưng bước 8, 16, 32 | NMS |
| YOLO11 | Như YOLOv8 nhưng thay C2f bằng C3k2 và thêm C2PSA (attention) sau SPPF | NMS |
| YOLO26 | Khối C3k2 + C2PSA; cấu hình `end2end: True`, `reg_max: 1` (bỏ DFL); tài liệu nêu thêm ProgLoss và STAL cho đối tượng nhỏ ([R-13](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) | Không cần NMS ở đầu one-to-one |
| RT-DETR-L | Backbone HGNet (HGStem, HGBlock), bộ mã hoá lai có AIFI, bộ giải mã Transformer với truy vấn đối tượng | Không NMS |
| Faster R-CNN | Backbone MobileNetV3-Large + FPN, RPN đề xuất vùng, đầu RoI phân loại và hồi quy | NMS |

## 9. Hàm mất mát

| Họ | Thành phần (theo mã nguồn đang cài) `[ĐÃ XÁC MINH]` | Trọng số dùng |
| --- | --- | --- |
| YOLOv8, YOLO11 | Hộp: CIoU; phân phối biên: DFL; lớp: BCE với gán nhãn task-aligned | `box=7.5`, `cls=0.5`, `dfl=1.5` (theo `args.yaml` của E01) |
| YOLO26 | Lớp mất mát end-to-end (`E2ELoss`) kết hợp hai nhánh gán nhãn; không DFL | Mặc định của thư viện |
| RT-DETR | Ghép cặp Hungarian; lớp: varifocal / focal; hộp: L1 + GIoU | Mặc định của thư viện (`class 1`, `bbox 5`, `giou 2`) |
| Faster R-CNN | RPN: BCE (objectness) + smooth L1; RoI: cross-entropy + smooth L1 | Tổng không trọng số (mặc định torchvision) |

Không điều chỉnh loss để xử lý mất cân bằng lớp trong ma trận E01–E10; đây là hướng mở rộng (mục 15).

## 10. Optimizer và lịch learning rate

- **Họ Ultralytics**: `optimizer=auto`. Với dữ liệu này thư viện chọn **AdamW, lr = 0,000179, momentum 0,9** `[ĐÃ XÁC MINH]` (log E01). Theo mã nguồn `ultralytics 8.4.115`: chế độ auto chọn AdamW khi số vòng lặp quy đổi theo `nbs=64` không quá 10.000 và đặt `lr0 = 0,002 × 5 / (4 + nc)`; với 52 lớp cho đúng 0,000179. Vì phép tính dùng `max(batch, nbs)`, **mọi run Ultralytics trong ma trận đều rơi vào AdamW** dù batch khác nhau; gradient được tích luỹ về batch danh nghĩa 64 nên batch 4, 8, 16 có batch hiệu dụng tương đương. Lịch: warmup 3 epoch, giảm tuyến tính tới `lrf=0.01`, tắt mosaic 10 epoch cuối.
- **E08 (torchvision)** `[ĐÃ XÁC MINH]` (đọc `ml/train_frcnn.py`): SGD `lr=0.01`, `momentum=0.9`, `weight_decay=0.0001` theo config; warmup tuyến tính trong `min(500, số vòng lặp của một epoch)` vòng lặp đầu, sau đó giảm cosine về 1% learning rate ban đầu; AMP theo config; **không** tích luỹ gradient (batch thật 4). Augmentation: chỉ biến đổi màu (`ColorJitter`) và đa tỉ lệ, không lật ngang, không mosaic. Checkpoint tốt nhất chọn theo mAP@0.5:0.95 (pycocotools) trên val sau mỗi epoch; dừng sớm theo `patience`.

## 11. Siêu tham số

Giá trị thực dùng của mỗi run nằm trong `artifacts/experiments/<ID>/args.yaml` và `run_meta.json`. Giá trị của E01 `[ĐÃ XÁC MINH]`:

| Nhóm | Giá trị |
| --- | --- |
| Huấn luyện | `epochs=60`, `patience=15`, `batch=16`, `imgsz=640`, `amp=true`, `seed=42`, `deterministic=true`, `nbs=64`, `weight_decay=0.0005`, `warmup_epochs=3.0`, `close_mosaic=10` |
| Augmentation | `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4`, `translate=0.1`, `scale=0.5`, `fliplr=0.5`, `flipud=0.0`, `mosaic=1.0`, `mixup=0.0`, `erasing=0.4`, `auto_augment=randaugment`, `degrees=0.0` |
| Từ E02 trở đi | `fliplr=0.0` (các tham số khác giữ nguyên) |

## 12. Chiến lược transfer learning

Fine-tune **toàn bộ** mạng (`freeze=None`) từ trọng số COCO; đầu phân loại được khởi tạo lại cho 52 lớp. Không đóng băng backbone vì miền dữ liệu (biển báo nhỏ) khác COCO và tập train đủ cho fine-tune model cỡ n/s `[GIẢ ĐỊNH]`. Đóng băng một phần là phương án nếu thấy quá khớp.

## 13. Pipeline suy luận

1. Giải mã ảnh, chuyển RGB.
2. Tiền xử lý theo engine (letterbox về `imgsz` hoặc co giãn theo `min_size` / `max_size`), chuẩn hoá.
3. Suy luận (FP32; FP16 với TensorRT nếu có).
4. Hậu xử lý: lọc theo `conf`, NMS với `iou` nếu kiến trúc cần, giới hạn số hộp.
5. Quy đổi hộp về toạ độ ảnh gốc, cắt trong biên ảnh.
6. Gắn `code`, `name_vi`, `group` từ `vntsr.catalog`.

Cùng pipeline này (`vntsr.engines`) được dùng cho đánh giá, benchmark và web app (xem [docs/04](04_system_architecture.md#5-ranh-giới-huấn-luyện-và-suy-luận)). Engine nhận ảnh BGR và trả `class_id` theo catalog; với model bên ngoài, `UltralyticsEngine` ánh xạ tên lớp của model (mã, tên gốc hoặc tên tiếng Việt) về `class_id` và báo lỗi nếu có lớp lạ. Ngưỡng `conf` vận hành của mỗi model là điểm F1 cao nhất trên validation, do `ml.evaluate` tính và `ml.make_report` ghi vào `registry.json` (`operating_conf`).

## 14. Checkpoint, versioning, tối ưu triển khai

- Checkpoint tốt nhất theo fitness trên validation: `artifacts/models/<ID>/best.pt` (Ultralytics); E08 lưu `best.pth` gồm `arch`, `num_classes`, `min_size`, `max_size`, `epoch`, `state_dict`.
- Bản export: `best.onnx`, `best_openvino_model/`, `best.engine` cạnh checkpoint; mã model của bản export là `<ID>@onnx`, `<ID>@openvino`, `<ID>@engine` (`ml/registry.py`). `ml/export.py` chỉ export họ Ultralytics.
- Phiên bản model = mã thực nghiệm + `data_hash` + phiên bản thư viện (trong `run_meta.json`); chi tiết ở [docs/12](12_deployment_and_mlops.md).

| Kỹ thuật | Quyết định | Lý do |
| --- | --- | --- |
| Export ONNX (chạy bằng ONNX Runtime thông qua lớp nạp model của Ultralytics) | Làm (Must) | Chạy được cả khi không có GPU; một định dạng cho nhiều kiến trúc |
| OpenVINO | Làm (Should) | Đo suy luận CPU tối ưu; gói đã cài |
| TensorRT FP16 | Làm nếu môi trường cho phép (Could) | Giới hạn trên của tốc độ GPU; rủi ro RK-06 |
| Lượng tử hoá INT8 | Để sau (Could) | Cần dữ liệu hiệu chuẩn và đo lại độ chính xác |
| Pruning, distillation | Không làm | Ngoài phạm vi; model đã ở cỡ n/s |
| Kết hợp đa kiến trúc bằng Weighted Boxes Fusion | Có mã (`ml/ensemble.py`), chưa có kết quả; có đưa vào khóa luận hay không `[CHƯA GIẢI QUYẾT]` | Hợp nhất dự đoán đã lưu của nhiều model, chấm bằng cùng bộ đánh giá; không chạy thời gian thực. Chưa có trong PIPELINE_STATE |

Tham số export của bản Ultralytics đang cài dùng `quantize`; cờ cũ `half` / `int8` vẫn được nhận và tự chuyển sang `quantize` kèm cảnh báo `[ĐÃ XÁC MINH]` (đọc `ultralytics/cfg/__init__.py` bản 8.4.115). `ml/export.py` đang gọi `half=True` cho TensorRT. Faster R-CNN (E08) **không** được export trong phạm vi hiện tại; nó chỉ được benchmark ở định dạng PyTorch, phải ghi rõ trong bảng triển khai.

## 15. Giới hạn của mô hình

- Chỉ nhận 52 lớp đã học; biển ngoài danh mục có thể bị bỏ sót hoặc gán nhầm sang lớp gần giống.
- Lớp hiếm (13 lớp dưới 30 hộp) có độ tin cậy thống kê thấp; 10 lớp không đo được trên test.
- Dữ liệu đến từ số ít hành trình video; khả năng tổng quát sang vùng, thời tiết, camera khác chưa được đo.
- Biển rất nhỏ (cạnh quy đổi dưới khoảng 13 px, ngưỡng phân vị 5%) nhiều khả năng khó phát hiện ở imgsz 640 `[GIẢ ĐỊNH]`.
- Chưa xử lý mất cân bằng lớp (lấy mẫu lại, focal loss, copy-paste) trong ma trận hiện tại.

## 16. Giả thuyết cần thực nghiệm

| Mã | Giả thuyết | Thực nghiệm | Tiêu chí bác bỏ `[ĐỀ XUẤT]` |
| --- | --- | --- | --- |
| H1 | Tắt lật ngang cải thiện các lớp phụ thuộc hướng (rẽ trái/phải, ngoặt trái/phải) | E02 so với E01 | AP trung bình của nhóm lớp có hướng không tăng trên val |
| H2a | Tăng dung lượng n → s cải thiện mAP, đổi lại độ trễ | E03 so với E02 | mAP@0.5:0.95 không tăng |
| H2b | YOLO11n cho mAP cao hơn YOLOv8n | E04 so với E02 | Chênh lệch ≤ 0 |
| H2c | YOLO11s là điểm cân bằng tốt nhất trên 4 GB | E05 so với E04 và các model khác | Có model khác trội hơn cả mAP lẫn độ trễ |
| H2d | YOLO26n giữ mAP và giảm độ trễ hậu xử lý | E06 so với E02, E04 | mAP thấp hơn rõ hoặc tổng độ trễ không giảm |
| H2e | RT-DETR-L xử lý biển nhỏ tốt hơn | E07 so với E02 | AP small không cao hơn |
| H2f | Faster R-CNN là mốc hai giai đoạn kém hơn về tốc độ | E08 so với E02 | (mốc so sánh, không có tiêu chí bác bỏ) |
| H3 | imgsz 640 → 960 cải thiện rõ AP cho biển nhỏ | E09 so với E04 | AP small không tăng |
| H3b | Cỡ s + imgsz 960 cho mAP cao nhất trong ngân sách | E10 so với E05, E09 | Không cao nhất |
| H4 | Chia ngẫu nhiên theo ảnh thổi phồng mAP so với chia theo cảnh | E11 so với E02 (mỗi model chấm trên val / test của chính cách chia của nó) | mAP của E11 không cao hơn E02 |

Lưu ý phương pháp: E03–E10 đã dùng `fliplr=0` **trước khi** có kết quả H1, dựa trên lập luận miền (lật ngang biến "rẽ trái" thành "rẽ phải" nhưng nhãn không đổi). Nếu H1 bị bác bỏ thì phải nêu rõ trong báo cáo; xem thêm các khác biệt cần công bố ở [docs/07](07_experiment_and_evaluation.md#4-biến-độc-lập-và-biến-kiểm-soát).

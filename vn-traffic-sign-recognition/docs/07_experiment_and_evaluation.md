# 07 · Kế hoạch thực nghiệm và đánh giá

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/05](05_ai_model_design.md), [docs/06](06_dataset_and_data_pipeline.md), [docs/01](01_requirements.md), [docs/11](11_testing_strategy.md)

## 1. Trạng thái và nguyên tắc

- **Trạng thái tại ảnh chụp 2026-12-06 01:01** `[ĐÃ XÁC MINH]`: E01 và E02 có `status: done` trong `run_meta.json`; E04 đang chạy; thứ tự còn lại theo `artifacts/experiments/_queue/queue.txt`: E11, E03, E05, E09, E08, E06, E10, E07. Đánh giá thống nhất đã có cho **E01**, **E02** và mô hình tham chiếu **X01**, đều trên **val** (cập nhật lúc 01:07 theo `summary.json` mới). **Chưa có** kết quả test, benchmark, export nào (`latency` rỗng, `deployment` rỗng, `leakage_study` = null trong `summary.json`).
- Kết quả đã có (nguồn: `artifacts/reports/summary.json` sinh lúc 2026-12-06 01:03; làm tròn 3 chữ số; tập val của dự án, 578 ảnh, 44 lớp có mẫu):

  | Model | mAP@0.5 | mAP@0.5:0.95 | AP small | AP medium | AP large | P / R / F1 (tại `conf`) | Epoch chạy / tốt nhất | Thời gian |
  | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
  | E01 YOLOv8n (baseline) | 0,596 | 0,459 | 0,405 | 0,484 | 0,536 | 0,691 / 0,650 / 0,670 (0,15) | 50 / 35 | 36,89 phút |
  | E02 YOLOv8n `fliplr=0` | 0,598 | 0,453 | 0,394 | 0,478 | 0,564 | 0,719 / 0,630 / 0,672 (0,15) | 58 / 43 | 41,91 phút |
  | X01 YOLO11m (tham chiếu, **không so sánh công bằng**, mục 14) | 0,969 | 0,717 | 0,576 | 0,748 | 0,870 | 0,957 / 0,957 / 0,957 (0,20) | | |

  Số liệu cho H1 (khối `direction_study` của `summary.json`, tập val, **một seed**): mAP@0.5:0.95 trung bình của 13 lớp có hướng có mặt trong val là 0,429 (E01) và 0,446 (E02), chênh +0,017; của 31 lớp còn lại là 0,472 và 0,457, chênh −0,016; mAP@0.5:0.95 toàn bộ giảm 0,006; số lần nhầm giữa các cặp lớp đối xứng gương là 10 (E01) và 7 (E02). Chính file nguồn ghi chú rằng chênh lệch cỡ này có thể nằm trong nhiễu, nên H1 **chưa kết luận được** `[CHƯA GIẢI QUYẾT]`; cần thêm seed hoặc khoảng tin cậy trước khi viết kết luận.

  Đây là ảnh chụp tại một thời điểm; nguồn sống là `summary.json`. Mọi ô chưa có trong file đó là **chờ kết quả thực nghiệm**. Một run đơn lẻ trên val chưa đủ để kết luận giả thuyết nào.
- Ngoài bảng kết quả ngay trên và bảng ở mục 14 (đều ghi file nguồn), mọi con số trong tài liệu này là **mục tiêu** hoặc **giao thức đo**, không phải kết quả. Kết quả thật nằm trong `artifacts/reports/` và được chép vào `docs/ai/` ở step 05.
- Các mục 7, 12, 13, 16 mô tả **đúng mã đã có** (`ml/evaluate.py`, `ml/benchmark.py`, `ml/make_report.py`) `[ĐÃ XÁC MINH]` bằng cách đọc mã; chỗ nào là đề xuất chưa cài đặt đều ghi `[ĐỀ XUẤT]`.
- Nguyên tắc: baseline trước; mỗi thực nghiệm đổi **một** yếu tố so với run cha; chọn model trên validation; test một lần; mọi thứ ghi lại bằng file.
- **Ưu tiên model có sẵn:** mọi thực nghiệm fine-tune kiến trúc có sẵn từ trọng số pretrained chính thức; model công khai huấn luyện sẵn trên VNTS chỉ được đánh giá như **mô hình tham chiếu** (mục 14).

## 2. Thực nghiệm baseline

**E01_yolov8n_base**: YOLOv8n, trọng số COCO, cấu hình mặc định của Ultralytics, imgsz 640, batch 16, 60 epoch, patience 15, seed 42. Sanity check trước khi tin baseline:

1. Smoke run 1 epoch trên 10% dữ liệu chạy thông (đã đạt, 1,33 phút).
2. Loss giảm trong các epoch đầu; ảnh `train_batch*.jpg` hiển thị hộp đúng vị trí.
3. Bộ đánh giá thống nhất trên val cho mAP@0.5 gần với số của Ultralytics cho cùng checkpoint; chênh lệch phải giải thích được (khác cách nội suy AP, khác ngưỡng). Việc đối chiếu này cho E01 **chưa được ghi nhận** `[CHƯA GIẢI QUYẾT]`: so `val` trong `artifacts/experiments/E01_yolov8n_base/run_meta.json` với `artifacts/reports/eval/E01_yolov8n_base/metrics_val.json`.

Tiêu chí dừng của baseline ([docs/02](02_feasibility_study.md#10-tiêu-chí-tiếp-tục-hoặc-dừng): mAP@0.5 trên val ≥ 0,30) **đạt**: E01 có mAP@0.5 = 0,596 trên val theo bộ đo thống nhất.

## 3. Giả thuyết và ma trận thực nghiệm

Ma trận E01–E10, thực nghiệm rò rỉ E11 và bảng giả thuyết H1, H2a–H2f, H3, H3b, H4: xem [docs/05](05_ai_model_design.md#5-các-mô-hình-ứng-viên) và [docs/05](05_ai_model_design.md#16-giả-thuyết-cần-thực-nghiệm) (không lặp lại ở đây).

```mermaid
flowchart TD
    E01["E01 YOLOv8n mặc định"] --> E02["E02 tắt lật ngang"]
    E02 --> E03["E03 YOLOv8s"]
    E02 --> E04["E04 YOLO11n"]
    E02 --> E06["E06 YOLO26n"]
    E02 --> E07["E07 RT-DETR-L"]
    E02 --> E08["E08 Faster R-CNN MobileNetV3"]
    E04 --> E05["E05 YOLO11s"]
    E04 --> E09["E09 YOLO11n imgsz 960"]
    E05 --> E10["E10 YOLO11s imgsz 960"]
    E02 -.-> E11["E11 YOLOv8n chia ngẫu nhiên - nghiên cứu rò rỉ"]
```

## 4. Biến độc lập và biến kiểm soát

| Loại | Nội dung |
| --- | --- |
| Biến độc lập | Augmentation lật ngang (H1); kiến trúc và cỡ model (H2); độ phân giải đầu vào (H3); cách chia dữ liệu (H4, chỉ E11); định dạng triển khai (phần tối ưu) |
| Biến kiểm soát | Dữ liệu và cách chia (`data_hash`), seed 42, trọng số khởi tạo từ COCO, AMP, phần cứng, phiên bản thư viện, bộ đánh giá, annotation |
| Biến phụ thuộc | mAP@0.5, mAP@0.5:0.95, AP theo lớp, AP theo kích thước, độ trễ, FPS, VRAM, kích thước file |

**Khác biệt không tránh được, phải công bố trong báo cáo** (để so sánh H2 không bị hiểu sai):

| Khác biệt | Chi tiết | Cách xử lý |
| --- | --- | --- |
| Ngân sách epoch | E07: 20 epoch, patience 8; E08: 30 epoch, patience 8; E10: 40 epoch, patience 15; còn lại 60 / 15 (giới hạn thời gian huấn luyện trên GPU 4 GB) | Nêu rõ; báo cáo thêm thời gian huấn luyện và epoch tốt nhất; nếu run dừng ở epoch cuối mà metric còn tăng thì ghi chú "chưa hội tụ" |
| Batch | 16, 8 hoặc 4 tuỳ VRAM | Họ Ultralytics tích luỹ gradient về batch danh nghĩa 64 nên batch hiệu dụng tương đương `[ĐÃ XÁC MINH]` (mã nguồn); E08 không có cơ chế này trừ khi tự cài |
| Optimizer | Họ Ultralytics: AdamW lr 0,000179 (chế độ auto); E08: SGD lr 0,01 | Đây là cấu hình khuyến nghị riêng của từng framework; nêu rõ, không coi là yếu tố thí nghiệm |
| Độ phân giải hiệu dụng của E08 | E08 chạy ở độ phân giải gốc (`min_size=540`, `max_size=960`): ảnh 960×540 giữ nguyên, ảnh 1920×1080 co về 960×540; trong khi run cha E02 (imgsz 640) đưa ảnh về 640×360 | E08 nhìn biển ở độ phân giải tương đương nhóm imgsz 960 (E09, E10), không phải nhóm 640. Khi bàn về H2f phải so E08 với **cả** E02 (run cha) và E09 / E10 (cùng độ phân giải), và nói rõ chênh lệch có phần do độ phân giải |
| Augmentation của E08 | Vòng huấn luyện riêng (`ml/train_frcnn.py`): chỉ `ColorJitter` và huấn luyện đa tỉ lệ; không mosaic, không RandAugment, không lật ngang | Nêu rõ trong mô tả thực nghiệm |
| Tiêu chí chọn checkpoint | Họ Ultralytics: fitness của thư viện trên val; E08: mAP@0.5:0.95 pycocotools trên val | Cả hai đều chỉ dùng val; nêu rõ |
| `fliplr=0` cho E03–E10 | Áp dụng trước khi có kết quả H1 | Xem ghi chú ở [docs/05](05_ai_model_design.md#16-giả-thuyết-cần-thực-nghiệm) |

## 5. Chia tập và quy tắc dùng tập test

- Chia theo cảnh có phân tầng: train 2.016 / val 578 / test 622 ảnh ([docs/06](06_dataset_and_data_pipeline.md#8-chia-train--validation--test-và-chống-rò-rỉ)).
- **Ngoại lệ có chủ ý — E11:** huấn luyện và chấm trên biến thể chia ngẫu nhiên theo ảnh (`data/processed/vnts_random`: train 2.001 / val 598 / test 617 ảnh; số cặp gần trùng giữa các tập là 317 / 300 / 108 so với 30 / 12 / 10 của cách chia theo cảnh, theo `artifacts/reports/data_random/dataset_stats.json`). Số đo của E11 **không** so trực tiếp với các model khác như một thước đo chất lượng; nó chỉ dùng để so với E02 trong khối `leakage_study` của `summary.json` (hiện còn `null`, chờ E11).
- `ml/train.py` **không** dùng test. Dừng sớm, chọn checkpoint, chọn ngưỡng `conf`, chọn model mặc định: chỉ dùng val.
- **Test chạy một lần** cho mỗi model trong danh sách cuối, sau khi đã chốt toàn bộ lựa chọn. `ml.evaluate --split test` ghi `evaluated_at`, model, `data_hash` vào `metrics_test.json` và **bỏ qua** nếu file đã có (chỉ chạy lại khi thêm `--force`); ngưỡng vận hành dùng cho test được lấy từ kết quả val của chính model đó. Nếu buộc phải chạy lại test (sửa lỗi bộ đánh giá) thì ghi rõ lý do; không được dùng kết quả test để quay lại chỉnh model.

## 6. Môi trường thực nghiệm và seed

- Phần cứng và phần mềm: [docs/08](08_environment_and_setup.md); mỗi run tự ghi môi trường vào `run_meta.json` (Python, torch, torchvision, ultralytics, CUDA, GPU, VRAM).
- Seed 42 cho chia dữ liệu và huấn luyện; `deterministic=True`. Trên GPU vẫn có thể còn sai khác nhỏ giữa các lần chạy `[GIẢ ĐỊNH]`.
- **Giới hạn một seed:** mỗi cấu hình chỉ chạy một lần. Khi hai cấu hình chênh nhau ít (đề xuất: dưới 0,01 mAP@0.5:0.95) thì **không** kết luận bên nào hơn; nếu còn thời gian GPU, chạy thêm 2 seed cho hai cấu hình đứng đầu `[ĐỀ XUẤT]`.

## 7. Metric

Bộ đo thống nhất: **pycocotools** (bản 2.0.11 đã cài) trên `annotations_{split}.json`, áp dụng cho mọi họ kiến trúc qua cùng lớp engine. Đã cài đặt ở `ml/evaluate.py`.

| Metric | Định nghĩa | Vai trò |
| --- | --- | --- |
| mAP@0.5:0.95 | AP trung bình trên các ngưỡng IoU 0,50 đến 0,95 bước 0,05, trung bình trên các lớp có mẫu | Metric chính để xếp hạng |
| mAP@0.5 | AP ở IoU 0,50 | Dễ so với công trình khác; dùng cho NFR-001 |
| AP theo lớp | AP@0.5:0.95 và AP@0.5 của từng lớp, kèm số hộp của lớp trong tập | Phân tích lớp hiếm, lớp có hướng |
| AP small / medium / large | Theo diện tích hộp trong annotation: < 32², 32²–96², > 96² pixel (quy ước COCO; cần xác minh định nghĩa tại nguồn chính thức, xem [R-16](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) | Kiểm chứng H2e, H3 |
| Precision, Recall, F1 tại ngưỡng vận hành | Tính gộp trên mọi hộp (micro), ghép cùng lớp ở IoU 0,5, quét `conf` từ 0,05 đến 0,95 bước 0,05; ngưỡng vận hành = `conf` cho F1 cao nhất **trên val** | Hành vi thực tế trong web app |
| mAP@0.75, AR@1 / 10 / 100, AR theo kích thước | Theo COCOeval | Bổ sung, không dùng để xếp hạng |
| Độ trễ p50 / p95, FPS, VRAM đỉnh, kích thước file | Mục 12 | Đánh đổi triển khai |

Quy ước cố định cho mọi model khi tính AP (theo `eval_settings` ghi trong mỗi file metric): ngưỡng `conf` 0,001, IoU của NMS 0,7, engine trả tối đa 300 phát hiện mỗi ảnh, cùng annotation, toạ độ trên ảnh gốc. Trong số đó COCOeval dùng tối đa 100 phát hiện điểm cao nhất mỗi ảnh khi tính AP (mặc định của thư viện; cần xác minh lại bằng test TC-005). Lớp không có mẫu trong tập bị loại khỏi trung bình: mAP val tính trên 44 lớp, mAP test trên 42 lớp, phải ghi kèm khi báo cáo.

Metric validation mà Ultralytics tự ghi (`results.csv`) chỉ dùng để dừng sớm và theo dõi; **không** dùng để so sánh giữa các họ kiến trúc.

## 8. So sánh mô hình và ablation

- Bảng chính: một dòng mỗi thực nghiệm, cột gồm các metric ở mục 7, thời gian huấn luyện, epoch tốt nhất, số tham số.
- Ablation chính là chuỗi run cha–con: E01→E02 (lật ngang), E02→E03 và E04→E05 (cỡ model), E02→E04 và E02→E06 (thế hệ kiến trúc), E04→E09 và E05→E10 (độ phân giải).
- Mỗi so sánh báo cáo chênh lệch tuyệt đối so với run cha, không chỉ số tuyệt đối.

## 9. Phân tích lỗi

Thực hiện trên **val** (để không dùng test cho việc chỉnh sửa):

1. Ma trận nhầm lẫn giữa các lớp; chú ý các cặp dễ nhầm: giới hạn tốc độ 40/50/60/80, cấm rẽ trái/phải, ngoặt trái/phải, cấm đỗ / cấm dừng và đỗ.
2. Phân loại lỗi: bỏ sót (theo kích thước hộp), phát hiện thừa trên nền, đúng vị trí sai lớp, hộp lệch.
3. Xem trực tiếp ít nhất 50 ảnh lỗi nặng nhất của model tốt nhất; ghi nhận lỗi nhãn nếu gặp.
4. So sánh lỗi giữa các họ kiến trúc trên cùng ảnh (cùng là dữ liệu cho MOD-04).

## 10. Đánh giá theo nhóm dữ liệu

| Lát cắt | Cách tính | Mục đích |
| --- | --- | --- |
| Kích thước hộp | AP small / medium / large | H2e, H3 |
| Nhóm biển (`cam`, `nguy_hiem`, `hieu_lenh`, `chi_dan`, `phu`, `khac`) | Trung bình AP các lớp trong nhóm | Trình bày theo nghiệp vụ |
| Lớp có tính hướng | Trung bình AP các lớp trái/phải (danh sách chốt trước khi xem kết quả) | H1 |
| Tần suất lớp | Nhóm lớp theo số hộp train: dưới 30, 30–200, trên 200 | Ảnh hưởng mất cân bằng |
| Độ phân giải ảnh gốc | 960×540 so với 1920×1080 | Ảnh hưởng của việc co ảnh |

Chưa có nhãn điều kiện (ngày/đêm, thời tiết) nên **không** đánh giá được theo điều kiện môi trường; ghi là giới hạn.

## 11. Độ ổn định và tổng quát hoá

- Khoảng cách giữa metric val và test của cùng model là chỉ báo quá khớp vào val.
- Khoảng tin cậy bootstrap theo **cảnh** trên test cho mAP của các model đứng đầu `[ĐỀ XUẤT]` (Could).
- Không có bộ dữ liệu ngoài để đo tổng quát hoá khác miền; kiểm tra định tính bằng vài ảnh tự chụp trong demo, **không** báo cáo thành số liệu.

## 12. Đo độ trễ, thông lượng, bộ nhớ

Giao thức benchmark theo `ml/benchmark.py` (đã có mã, **chưa chạy**):

| Hạng mục | Quy định |
| --- | --- |
| Phần cứng | RTX 3050 Laptop 4 GB và CPU của máy; cắm sạc, không chạy huấn luyện song song |
| Đầu vào | 200 ảnh đầu tiên của val theo thứ tự tên file (`--n-images`), đọc sẵn vào bộ nhớ, batch 1, đúng `imgsz` của model, `conf` 0,25, IoU 0,7 |
| Khởi động | 10 lần suy luận bỏ qua trước khi đo (`--warmup`) |
| Đại lượng | Thời gian **đầu-cuối** của một lần `engine.predict` (tiền xử lý + mạng + hậu xử lý, không gồm giải mã file); trung bình, p50, p95; FPS = 1000 / trung bình (ms); số tham số, GFLOPs (bản PyTorch), kích thước file. Không tách theo giai đoạn |
| Đồng bộ GPU | Không gọi đồng bộ CUDA tường minh; kết quả được chuyển về CPU trong `predict` nên mốc thời gian kết thúc sau khi GPU xong việc `[GIẢ ĐỊNH]` |
| Bộ nhớ | **Chưa đo** trong mã hiện tại; VRAM đỉnh cần bổ sung để kiểm NFR-004 `[ĐỀ XUẤT]` |
| Cấu hình đo | Tổ hợp model × thiết bị (`--devices gpu cpu`) × độ chính xác (`--half` cho FP16 trên GPU); bản export gọi bằng mã `<ID>@onnx`, `<ID>@openvino`, `<ID>@engine` |
| Mức giữ mAP | Chạy `ml.evaluate` cho mã bản export rồi chia mAP@0.5:0.95 cho bản PyTorch, cùng tập val; phép chia chưa được tự động hoá `[ĐỀ XUẤT]` |
| Lặp lại | Mã hiện đo **một lượt**; đề xuất đo 3 lượt và báo cáo trung vị khi số đo sát ngưỡng `[ĐỀ XUẤT]` |
| Điều kiện | Không huấn luyện song song; cắm sạc. Kết quả ghi kèm `hardware`, `env`, `measured_at` |

Định dạng không chạy được trên máy phải được ghi `BLOCKED` kèm thông báo lỗi, không để trống. Hiện `ml.export` ghi trạng thái `failed` kèm lỗi vào `artifacts/reports/benchmark/_export_log.json`; `ml.benchmark` chỉ in lỗi ra màn hình, cần chép vào báo cáo.

## 13. Quy tắc chọn mô hình

1. Chỉ xét các model **huấn luyện trong dự án** (E01–E10) đã hoàn thành.
2. Xếp theo mAP@0.5:0.95 trên **val** (bộ đo thống nhất).
3. **Model khuyến nghị / mặc định của web app** (quy tắc đã cài trong `ml/make_report.py`, ghi vào `summary.json` trường `selection_rule`): mAP@0.5:0.95 trên val cao nhất; khi đã có benchmark thì chỉ xét các model đạt **≥ 30 FPS trên GPU, batch 1**; nếu không model nào đạt 30 FPS thì xét tất cả. Model được chọn mang cờ `recommended` trong `registry.json` và được backend đặt làm mặc định khi chưa có lựa chọn của admin. Ngưỡng 30 FPS là lựa chọn trong mã, chưa có ADR `[GIẢ ĐỊNH]`; NFR-002 (p95 ≤ 150 ms) vẫn là ngưỡng nghiệm thu riêng.
4. **Model "chính xác nhất"** để trình bày: mAP@0.5:0.95 cao nhất trên val, bất kể độ trễ.
5. Hoà nhau trong ngưỡng nhiễu (mục 6): chọn model nhỏ hơn.
6. Sau khi chốt, mới chạy test và báo cáo; **không** đổi lựa chọn theo kết quả test.

## 14. Mô hình tham chiếu công khai

Áp dụng cho `X01_ref_yolo11m_kaggle` ở [docs/05](05_ai_model_design.md#6-mô-hình-tham-chiếu-bên-ngoài) (đã tích hợp; license notebook `[CHƯA GIẢI QUYẾT]`). Notebook thứ hai (`epochandchill`, YOLO11s) không có file trọng số nên không được đánh giá.

- Được đánh giá bằng cùng bộ đo (`python -m ml.evaluate --models X01_ref_yolo11m_kaggle --split val`), nhưng kết quả đặt trong **bảng riêng** có tiêu đề nêu rõ: "Mô hình tham chiếu – huấn luyện với cách chia của tác giả gốc, tập train có thể trùng tập test của dự án – không dùng để so sánh công bằng".
- Ghi nguồn, tác giả, đường dẫn notebook, ngày tải, license (nếu xác định được).
- Báo cáo thêm, nếu tính được, số ảnh test của dự án nằm trong tập train của mô hình tham chiếu; ước lượng hiện có dựa trên cách chia của tác giả bộ dữ liệu: 487 / 622 ảnh (78,3%) `[ĐÃ XÁC MINH]`.
- Con số tác giả tự báo chỉ được trích dẫn như **số do tác giả công bố theo cách chia của họ**, không đặt cạnh số của dự án như thể cùng điều kiện.
- Không tham gia quy tắc chọn mô hình ở mục 13: `make_report` chỉ xét model có `comparable = true`.

Số đo hiện có `[ĐÃ XÁC MINH]` (chép từ file, làm tròn 3 chữ số):

| Model | Nguồn số | Tập | mAP@0.5 | mAP@0.5:0.95 | Ghi chú |
| --- | --- | --- | :---: | :---: | --- |
| X01 (YOLO11m, duchung03) | `artifacts/external/kaggle_duchung03_yolo11n/runs/detect/train/results.csv`, epoch 70 | val **của tác giả** | 0,988 | 0,821 | Số do tác giả tạo ra, bộ đo của Ultralytics |
| X01 (YOLO11m, duchung03) | `artifacts/reports/eval/X01_ref_yolo11m_kaggle/metrics_val.json` | val **của dự án** (578 ảnh, 44 lớp) | 0,969 | 0,717 | Bộ đo thống nhất pycocotools; **không so sánh công bằng** vì ảnh val của dự án có thể nằm trong tập train của tác giả |

Hai dòng trên dùng hai bộ đo và hai tập khác nhau nên cũng **không** so trực tiếp với nhau được. X01 chưa được chạy trên tập test của dự án; nếu chạy thì áp dụng cùng cảnh báo.

Giá trị học thuật của phần này: minh hoạ ảnh hưởng của rò rỉ dữ liệu khi chia ngẫu nhiên theo ảnh trên dữ liệu trích từ video. Phép so sánh **có kiểm soát** cho câu hỏi đó là E11 so với E02 (cùng kiến trúc, cùng siêu tham số, chỉ khác cách chia; giả thuyết H4), không phải X01: X01 khác kiến trúc, khác ngân sách huấn luyện và khác cả cách chia.

## 15. Calibration và độ bất định

Mức ưu tiên Could: vẽ biểu đồ độ tin cậy (confidence so với tỉ lệ đúng ở IoU 0,5) trên val cho model mặc định để chọn ngưỡng hiển thị. Không áp dụng kỹ thuật hiệu chỉnh nào trong phạm vi hiện tại.

## 16. Định dạng lưu kết quả

| File | Nội dung | Trạng thái |
| --- | --- | --- |
| `artifacts/experiments/<ID>/run_meta.json` | Config, seed, dữ liệu, môi trường, thời lượng, metric val tốt nhất | Có (`ml/train.py`) |
| `artifacts/experiments/<ID>/args.yaml`, `results.csv` | Tham số đầy đủ và nhật ký theo epoch (E08: `args.json` và `results.csv` cùng tên cột metric) | Có |
| `artifacts/reports/data/dataset_stats.json` | Thống kê dữ liệu (chia theo cảnh) | Có |
| `artifacts/reports/data_random/dataset_stats.json` | Thống kê biến thể chia ngẫu nhiên (chỉ cho E11) | Có |
| `artifacts/reports/eval/<model_id>/metrics_{val,test}.json` | `eval_settings`, mAP@0.5:0.95, mAP@0.5, mAP@0.75, AP / AR theo kích thước, `best_f1`, `operating_point`, `pr_curve`, `per_class`, `latency_eval_ms` (chỉ tham khảo), `env`, `data` | Có; đã có file cho E01 và X01 trên val |
| `artifacts/reports/eval/<model_id>/predictions_<split>.json`, `confusion_<split>.npy` | Dự đoán thô định dạng COCO; ma trận nhầm lẫn tại ngưỡng vận hành | Có; đã có cho E01 và X01 trên val |
| `artifacts/reports/benchmark/<model_id>__<thiết bị>[_fp16].json` | Kết quả mục 12 | Có mã (`ml/benchmark.py`); chưa có file |
| `artifacts/reports/benchmark/_export_log.json` | Nhật ký export từng định dạng | Có mã (`ml/export.py`); chưa có file |
| `artifacts/reports/summary.json` | Tổng hợp mọi model: dữ liệu, môi trường, `experiments`, `per_class`, `deployment`, `findings`, `recommended` | Có (`ml/make_report.py`); hiện gồm E01 và X01, `recommended = E01_yolov8n_base` (model `comparable` duy nhất đã có số đo) |
| `artifacts/reports/tables/model_comparison.csv` | Bảng so sánh cho khóa luận (UTF-8 có BOM) | Có; hiện hai dòng (E01, X01) |
| `artifacts/reports/figures/*.png`, `figures_index.json` | Hình 300 dpi cho dashboard và khóa luận, kèm chú thích và nguồn số liệu | Có (`ml/figures.py`); hiện 8 hình, mã sinh hình chưa được rà trong step 01 |
| `artifacts/reports/figures/runs/<model_id>/` | Hình do thư viện huấn luyện sinh (đường cong, ma trận nhầm lẫn), chép từ thư mục run | Có |
| `artifacts/models/registry.json` | Danh sách model cho web app | Có (`ml/make_report.py`) |

Mô hình tham chiếu nằm chung các file trên nhưng mang `source: external`, `comparable: false`; bảng và hình cho khóa luận phải tách chúng ra (mục 14).

Mỗi file báo cáo ghi `data_hash`, mã thực nghiệm, thời điểm sinh và phiên bản bộ đánh giá (NFR-006).

## 17. Ngưỡng nghiệm thu

| Yêu cầu | Ngưỡng mục tiêu | Tập / điều kiện | Nhãn |
| --- | --- | --- | --- |
| NFR-001 | mAP@0.5 ≥ 0,60 và mAP@0.5:0.95 ≥ 0,40 cho model tốt nhất | test, pycocotools | `[GIẢ ĐỊNH]` chốt lại sau E01 |
| NFR-002 | p95 ≤ 150 ms / ảnh cho model mặc định | mục 12 | `[GIẢ ĐỊNH]` |
| NFR-003 | ≥ 10 FPS hiển thị ở MOD-05 với model cỡ n | đo trong ứng dụng | `[GIẢ ĐỊNH]` |
| NFR-004 | Không lỗi hết bộ nhớ khi huấn luyện; VRAM suy luận ≤ 2 GB | log run, benchmark | `[GIẢ ĐỊNH]` |
| Mức giữ mAP sau export | ≥ 0,99 so với PyTorch (FP32), ≥ 0,98 (FP16) | val | `[GIẢ ĐỊNH]` |

Không đạt ngưỡng **không** có nghĩa dự án thất bại; phải báo cáo số đo thật và phân tích (xem tiêu chí dừng ở [docs/02](02_feasibility_study.md#10-tiêu-chí-tiếp-tục-hoặc-dừng)).

## 18. Bảng và hình cần sinh cho khóa luận

| Mã | Nội dung | Nguồn | Chương |
| --- | --- | --- | :---: |
| B1 | Thống kê bộ dữ liệu và ba tập | `dataset_stats.json` | 3 |
| B2 | Cấu hình 10 thực nghiệm | `experiments.yaml` | 4 |
| B3 | Kết quả tổng hợp trên val và test | `summary.json` | 4 |
| B4 | AP theo kích thước hộp | `metrics_*.json` | 4 |
| B5 | Benchmark triển khai | `benchmark/*.json`, `summary.json` (`deployment`) | 4 |
| B6 | Mô hình tham chiếu (tách riêng, có cảnh báo) | `eval/X01_ref_yolo11m_kaggle/` | 4 |
| F1 | Phân bố số hộp theo lớp | `dataset_stats.json` | 3 |
| F2 | Phân bố kích thước hộp | `dataset_stats.json` | 3 |
| F3 | Đường cong huấn luyện từng run | `results.csv` | 4 |
| F4 | mAP so với độ trễ (biểu đồ đánh đổi) | `summary.json` + `benchmark/` | 4 |
| F5 | AP theo lớp của model tốt nhất | `metrics_test.json` | 4 |
| F6 | Ma trận nhầm lẫn | `confusion_val.npy` | 4 |
| F7 | Ví dụ phát hiện đúng và sai của các kiến trúc trên cùng ảnh | ứng dụng / script | 4 |
| F8 | Ảnh chụp các màn hình ứng dụng | ứng dụng | 4 |

# Nhật ký thực nghiệm (EXPERIMENT_LOG) — VN-TSR

> **Tệp sinh tự động** bởi `python -m ml.experiment_log` lúc 2026-12-06T18:25:06 — không sửa tay; số liệu lấy từ `artifacts/reports/summary.json` (bộ chấm pycocotools thống nhất cho mọi họ kiến trúc, `ml/evaluate.py`) và `artifacts/experiments/<id>/run_meta.json`.
> Quy tắc chọn model (chỉ trên validation): mAP@0.5:0.95 trên validation cao nhất; ưu tiên model đạt >= 30 FPS (GPU, batch 1) khi đã có benchmark. Tập test chưa được dùng cho bất kỳ quyết định nào.
> Mọi run: một seed (42), fine-tune từ trọng số pretrained COCO chính thức, cùng cách chia theo cảnh (`data_hash` 83fba4093c34…), ngân sách mặc định 60 epoch, early stopping patience 15.

## 1. Bảng thực nghiệm (theo thứ tự hàng đợi)

| ID | Cha | Giả thuyết | Thay đổi so với cha | Trạng thái | Val mAP50-95 | mAP50 | AP nhỏ | F1 @conf | Epoch chạy/tối đa (best) | Phút | Δ mAP50-95 so với cha |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E01_yolov8n_base | — | Baseline: YOLOv8n fine-tune từ COCO với cấu hình mặc định của Ultralytics (có lật ngang). | — (mốc) | xong | 0.4595 | 0.5955 | 0.4053 | 0.670 @0.15 | 50/60 (35) | 36.9 | — |
| E02_yolov8n_noflip | E01_yolov8n_base | H1: tắt lật ngang (fliplr=0) cải thiện các lớp phụ thuộc hướng (rẽ trái/phải, ngoặt trái/phải). | `fliplr`: mặc định → 0.0 | xong | 0.4535 | 0.5983 | 0.3938 | 0.672 @0.15 | 58/60 (43) | 41.9 | -0.0060 |
| E04_yolo11n | E02_yolov8n_noflip | H2b: kiến trúc YOLO11 (C3k2 + C2PSA) cho mAP cao hơn YOLOv8 ở cùng cỡ nano. | `arch`: YOLOv8n → YOLO11n | xong | 0.4769 | 0.6272 | 0.4098 | 0.693 @0.25 | 60/60 (58) ⚠ | 35.0 | +0.0234 |
| E11_yolov8n_randsplit | E02_yolov8n_noflip | H4: chia ngẫu nhiên theo ảnh (khung hình liên tiếp rơi vào cả train và test) thổi phồng mAP so với chia theo cảnh. | chia dữ liệu: `vnts` → `vnts_random` | xong | 0.7218 | 0.9475 | 0.6425 | 0.933 @0.35 | 60/60 (48) | 38.5 | +0.2684 |
| E03_yolov8s | E02_yolov8n_noflip | H2a: tăng dung lượng mô hình (n -> s) cải thiện mAP, đổi lại độ trễ và kích thước. | `arch`: YOLOv8n → YOLOv8s; `batch`: 16 → 8 | xong | 0.4836 | 0.6313 | 0.4106 | 0.733 @0.20 | 56/60 (41) | 74.2 | +0.0302 |
| E05_yolo11s | E04_yolo11n | H2c: YOLO11s là điểm cân bằng độ chính xác / tốc độ tốt nhất trên GPU 4 GB. | `arch`: YOLO11n → YOLO11s; `batch`: 16 → 8 | xong | 0.5113 | 0.6727 | 0.4383 | 0.743 @0.30 | 40/60 (25) | 39.3 | +0.0344 |
| E09_yolo11n_960 | E04_yolo11n | H3: tăng imgsz 640 -> 960 (độ phân giải gốc) cải thiện rõ AP cho biển nhỏ. | `imgsz`: 640 → 960; `batch`: 16 → 8 | xong | 0.5036 | 0.6497 | 0.4337 | 0.718 @0.25 | 50/60 (35) | 51.7 | +0.0268 |
| E08_frcnn_mnv3 | E02_yolov8n_noflip | H2f: detector hai giai đoạn (Faster R-CNN) làm mốc so sánh kinh điển với họ một giai đoạn. | đổi họ kiến trúc: YOLOv8n (`ultralytics`) → Faster R-CNN MobileNetV3-L FPN (`torchvision`), dùng công thức huấn luyện riêng của họ (`ml/train_frcnn.py`: không lật ngang, ColorJitter, đa tỉ lệ); `epochs` 30, `batch` 4; `lr`=0.01, `momentum`=0.9, `weight_decay`=0.0001, `min_size`=540, `max_size`=960 | chờ | — | — | — | — | — | — | — |
| E06_yolo26n | E02_yolov8n_noflip | H2d: YOLO26 (đầu ra end-to-end, không cần NMS) giữ được mAP và giảm độ trễ hậu xử lý. | `arch`: YOLOv8n → YOLO26n | chờ | — | — | — | — | — | — | — |
| E10_yolo11s_960 | E05_yolo11s | H3b: kết hợp mô hình cỡ s và imgsz 960 cho mAP cao nhất trong ngân sách phần cứng. | `imgsz`: 640 → 960; `batch`: 8 → 4; `epochs`: 60 → 40 | chờ | — | — | — | — | — | — | — |
| E07_rtdetr_l | E02_yolov8n_noflip | H2e: detector dựa trên Transformer (RT-DETR) xử lý biển nhỏ tốt hơn nhờ attention toàn cục, đổi lại chi phí tính toán. | `arch`: YOLOv8n → RT-DETR-L; `batch`: 16 → 4; `epochs`: 60 → 20; `patience`: 15 → 8 | chờ | — | — | — | — | — | — | — |

⚠ = best epoch nằm trong 3 epoch cuối của ngân sách. Δ chỉ là chênh lệch một seed — chưa đủ để kết luận khi nhỏ (xem mục 4).

Ghi chú hội tụ:
- `E04_yolo11n`: best epoch 58/60 — chạm trần ngân sách, có thể chưa hội tụ; so sánh chỉ có nghĩa **trong cùng ngân sách epoch**.

## 2. Model tham chiếu của bên thứ ba (không so sánh công bằng)

| ID | Kiến trúc | Val mAP50-95 | mAP50 | Ghi chú |
|---|---|---|---|---|
| X01_ref_yolo11m_kaggle | YOLO11m | 0.7165 | 0.9691 | `comparable = false` — Tác giả fine-tune yolo11m.pt 70 epoch, imgsz 640; kết quả tác giả báo trên tập val của họ: mAP@0.5 = 0.988, mAP@0.5:0.95 = 0.821 (results.csv gốc lưu tại artifacts/external/). |

Lý do không so sánh: model được huấn luyện trên chính VNTS theo cách chia của tác giả gốc; 487/622 ảnh test của dự án nằm trong danh sách train của cách chia gốc (`docs/ai/DATA_CARD.md` mục 6). Số đo cao chủ yếu phản ánh rò rỉ dữ liệu, không phải kiến trúc.

## 3. Nghiên cứu theo giả thuyết

**H1 — biển có hướng và lật ngang** (`summary.direction_study`, validation):

| Model | mAP50-95 nhóm có hướng | mAP50-95 nhóm còn lại | Nhầm cặp gương |
|---|---|---|---|
| E01_yolov8n_base | 0.4290 | 0.4723 | 10 |
| E02_yolov8n_noflip | 0.4456 | 0.4567 | 7 |

Δ nhóm có hướng 0.0166, Δ nhóm còn lại -0.0156. Một seed duy nhất → **chưa kết luận**; cần ≥ 3 seed nếu dùng làm luận điểm chính.

**H4 — rò rỉ do chia ngẫu nhiên** (`summary.leakage_study`):

| Cách chia | Model | Val mAP50-95 | Cặp ảnh gần trùng giữa các tập |
|---|---|---|---|
| scene_split | E02_yolov8n_noflip | 0.4535 | train~val 30 · train~test 12 · val~test 10 (dHash, Hamming ≤ 4) |
| random_split | E11_yolov8n_randsplit | 0.7218 | train~val 317 · train~test 300 · val~test 108 (dHash, Hamming ≤ 4) |

Chia ngẫu nhiên báo mAP50-95 cao hơn **+0.2684** (+59% tương đối). Mỗi model chấm trên val của chính cách chia của nó — đây đúng là con số mà một báo cáo dùng cách chia đó sẽ công bố. Một seed.

## 4. Quyết định và giới hạn

- Model khuyến nghị hiện tại theo quy tắc trên validation: **E05_yolo11s** (sẽ đổi khi hàng đợi chạy xong; chưa có benchmark FPS nên vế ưu tiên ≥ 30 FPS chưa áp dụng).
- Một seed cho mọi run: chênh lệch < ~0,01 mAP50-95 coi là trong nhiễu cho tới khi có nhiều seed.
- Số trên tập **test** chỉ được chạy một lần sau khi chốt model (`python -m ml.finalize`), không dùng để chọn.

## 5. Run bị dừng giữa chừng (không dùng số liệu)

- `artifacts/experiments/_aborted/E11_yolov8n_randsplit_dung-0139` — Tiến trình hàng đợi chết cùng phiên làm việc bị ngắt lúc ~01:39 ngày 2026-12-06 (dừng ở epoch 9/60); chạy lại từ đầu lúc 14:19.
- `artifacts/experiments/_aborted/E11_yolov8n_randsplit_dung-1437` — Tiến trình hàng đợi nhận tín hiệu ^C lúc 14:37:57 ngày 2026-12-06 (dừng ở epoch 36/60), chưa rõ nguồn tín hiệu; chạy lại từ đầu lúc 14:57 trong process group riêng (CREATE_NEW_PROCESS_GROUP).

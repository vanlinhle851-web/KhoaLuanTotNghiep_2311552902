# CHƯƠNG 4. MÔ HÌNH THỰC NGHIỆM, TRIỂN KHAI VÀ ĐÁNH GIÁ

## 4.1 Môi trường và trạng thái thực nghiệm

### 4.1.1 Môi trường

Toàn bộ huấn luyện, đánh giá và chạy ứng dụng được thực hiện trên một máy tính xách tay. Thông tin môi trường trong [[t:env]] được chương trình tự ghi vào tệp siêu dữ liệu của mỗi lần chạy, không nhập tay.

TABLE[t:env]: Môi trường thực nghiệm | artifacts/reports/summary.json (khối environment) | 4,8
| Thành phần | Giá trị |
| GPU | NVIDIA GeForce RTX 3050 Laptop GPU, 4 GB VRAM |
| CPU | AMD x86-64 (AMD64 Family 23 Model 96) |
| Hệ điều hành | Windows 11 Home (nền tảng ghi nhận: Windows-10-10.0.26300) |
| Python, CUDA | Python 3.11.9; CUDA 12.4 |
| Thư viện học sâu | torch 2.6.0+cu124; torchvision 0.21.0+cu124; ultralytics 8.4.115 |
| Bộ đánh giá | pycocotools 2.0.11 |

### 4.1.2 Trạng thái các thực nghiệm

Các thực nghiệm được chạy tuần tự bằng hàng đợi `ml.run_queue`, mỗi lần chạy một tiến trình riêng; hàng đợi bỏ qua thực nghiệm đã hoàn thành nên có thể dừng và chạy tiếp. Tại thời điểm viết báo cáo, bảy thực nghiệm E01, E02, E03, E04, E05, E09, E11 đã hoàn thành và được đánh giá thống nhất trên tập kiểm định; mô hình tham chiếu X01 cũng đã được đánh giá. Hàng đợi được dừng chủ động sau E09 vì máy nóng khi huấn luyện liên tục; các trọng số đã được sao lưu kèm mã SHA-256.

NOTE: [CẦN BỔ SUNG TRƯỚC KHI NỘP] Bốn thực nghiệm E06 (YOLO26n), E07 (RT-DETR-L), E08 (Faster R-CNN MobileNetV3-L FPN) và E10 (YOLO11s 960 px) chưa chạy; đánh giá trên tập kiểm tra và đo tốc độ chưa thực hiện. Toàn bộ kết quả trong chương này là trên tập kiểm định (val). Sau khi chạy `python -m ml.run_queue` và `python -m ml.finalize`, cập nhật [[t:results]], [[t:ablation]], [[t:final]] và phần so sánh họ kiến trúc.

## 4.2 Quá trình huấn luyện

[[t:train]] tổng hợp thông tin huấn luyện của các thực nghiệm đã hoàn thành. Không lần chạy nào bị lỗi hết bộ nhớ GPU; mọi lần chạy đều nằm trong ngân sách khoảng 75 phút mỗi thực nghiệm, lâu nhất là E03 (YOLOv8s, batch 8) với 74,2 phút. Số tham số và GFLOPs được đếm trực tiếp trên tệp trọng số đã huấn luyện (đầu ra 52 lớp) bằng hàm của Ultralytics, với ảnh vuông đúng kích thước đầu vào của mô hình.

TABLE[t:train]: Thông tin huấn luyện của các thực nghiệm đã hoàn thành | run_meta.json của từng thực nghiệm; số tham số và GFLOPs đếm trên best.pt | 1.3,2.6,1.6,1.1,1.6,1.6,1.6
| Mã | Mô hình | Epoch chạy / tốt nhất | Batch | Thời gian (phút) | Tham số (triệu) | GFLOPs |
| E01 | YOLOv8n 640 | 50 / 35 | 16 | 36,89 | 3,02 | 8,2 |
| E02 | YOLOv8n 640, không lật | 58 / 43 | 16 | 41,91 | 3,02 | 8,2 |
| E03 | YOLOv8s 640 | 56 / 41 | 8 | 74,24 | 11,16 | 28,8 |
| E04 | YOLO11n 640 | 60 / 58 | 16 | 35,00 | 2,60 | 6,6 |
| E05 | YOLO11s 640 | 40 / 25 | 8 | 39,26 | 9,45 | 21,8 |
| E09 | YOLO11n 960 | 50 / 35 | 8 | 51,67 | 2,60 | 14,9 |
| E11 | YOLOv8n 640, chia ngẫu nhiên | 60 / 48 | 16 | 38,48 | 3,02 | 8,2 |

Đường cong mAP@0.5:0.95 trên val theo epoch ([[f:curves]]) cho thấy các mô hình hội tụ trong khoảng 25 đến 45 epoch và dừng sớm theo patience 15. Ngoại lệ là E04, đạt tốt nhất ở epoch 58/60, tức có thể chưa hội tụ hẳn trong ngân sách 60 epoch; nếu có thêm thời gian, E04 nên được chạy lại với nhiều epoch hơn. E05 dừng sớm nhất (epoch 40) nhưng vẫn cho kết quả cao nhất, phù hợp với nhận xét rằng mô hình lớn hơn hội tụ nhanh hơn tính theo epoch.

FIG[f:curves]: artifacts/reports/figures/cmp_training_curves.png | Đường cong mAP@0.5:0.95 trên tập kiểm định theo epoch | artifacts/reports/figures, sinh từ results.csv của từng thực nghiệm | 13.5

## 4.3 Kết quả so sánh trên tập kiểm định

### 4.3.1 Bảng kết quả tổng hợp

[[t:results]] trình bày kết quả của sáu mô hình huấn luyện theo cách chia theo cảnh, sắp theo mAP@0.5:0.95 giảm dần. Mọi số đo được tính bằng cùng bộ đánh giá trên 578 ảnh val, 1.431 hộp, 44 lớp có mẫu. Precision, recall, F1 tính tại ngưỡng vận hành của từng mô hình.

TABLE[t:results]: Kết quả trên tập kiểm định (chia theo cảnh) | artifacts/reports/summary.json, eval/*/metrics_val.json | 2.3,1.3,2.2,1.1,1.1,1.1,1.05,1.05,1.05,1.45
| Mô hình | mAP @0.5 | mAP @0.5:0.95 | AP nhỏ | AP vừa | AP lớn | P | R | F1 | Ngưỡng |
| **E05 YOLO11s 640** | **0,673** | **0,511** | **0,438** | **0,553** | 0,637 | **0,795** | **0,697** | **0,743** | 0,30 |
| E09 YOLO11n 960 | 0,650 | 0,504 | 0,434 | 0,511 | 0,641 | 0,763 | 0,678 | 0,718 | 0,25 |
| E03 YOLOv8s 640 | 0,631 | 0,484 | 0,411 | 0,498 | **0,644** | 0,779 | 0,692 | 0,733 | 0,20 |
| E04 YOLO11n 640 | 0,627 | 0,477 | 0,410 | 0,499 | 0,563 | 0,770 | 0,630 | 0,693 | 0,25 |
| E01 YOLOv8n 640 | 0,596 | 0,459 | 0,405 | 0,484 | 0,536 | 0,691 | 0,650 | 0,670 | 0,15 |
| E02 YOLOv8n 640, không lật | 0,598 | 0,453 | 0,394 | 0,478 | 0,564 | 0,719 | 0,630 | 0,672 | 0,15 |

FIG[f:mapval]: artifacts/reports/figures/cmp_map_val.png | So sánh mAP giữa các mô hình trên tập kiểm định | artifacts/reports/figures, sinh từ eval/*/metrics_val.json | 15.0

Theo quy tắc chọn ở mục 3.4.2, **E05 (YOLO11s, ảnh 640)** là mô hình khuyến nghị với mAP@0.5:0.95 = 0,511 và mAP@0.5 = 0,673, đồng thời dẫn đầu ở AP nhỏ, AP vừa, precision, recall và F1. Kết quả này vượt mục tiêu đặt ra trong yêu cầu phi chức năng (mAP@0.5 ≥ 0,60 và mAP@0.5:0.95 ≥ 0,40), tuy nhiên mục tiêu đó được định nghĩa trên tập kiểm tra nên chưa thể kết luận là đạt cho tới khi chạy tập test.

Một kết quả đáng chú ý là **E09 (YOLO11n, ảnh 960)** chỉ kém E05 0,008 mAP@0.5:0.95, nhỏ hơn ngưỡng nhiễu 0,01 đặt ra cho thực nghiệm một seed, trong khi chỉ có 2,60 triệu tham số (bằng 28% của E05) và 14,9 GFLOPs (bằng 68% của E05), tệp trọng số 5,25 MB so với 18,30 MB. Nếu số đo tốc độ xác nhận E09 nhanh hơn, E09 là ứng viên tốt cho triển khai trên phần cứng yếu. Ngược lại, E03 (YOLOv8s) tốn tính toán nhiều nhất (28,8 GFLOPs) nhưng xếp thứ ba, thấp hơn E05 0,028.

### 4.3.2 Độ chính xác theo kích thước biển

[[f:apsize]] so sánh AP theo ba nhóm kích thước. Với mọi mô hình, AP của biển nhỏ thấp hơn rõ so với biển vừa và lớn: ở mô hình tốt nhất E05, AP nhỏ là 0,438 so với AP vừa 0,553. Biển nhỏ chiếm 46,7% số hộp nên đây là yếu tố hạn chế chính của độ chính xác tổng thể. Hai cách cải thiện AP nhỏ hiệu quả nhất trong các thực nghiệm là tăng cỡ mô hình (E04 → E05: +0,029) và tăng độ phân giải (E04 → E09: +0,024).

FIG[f:apsize]: artifacts/reports/figures/cmp_ap_by_size.png | AP theo kích thước vật thể (chuẩn COCO) của các mô hình | artifacts/reports/figures, sinh từ eval/*/metrics_val.json | 13.0

### 4.3.3 Mô hình chia ngẫu nhiên và mô hình tham chiếu

Hai mô hình E11 và X01 được đặt trong bảng riêng ([[t:refs]]) vì **không so sánh công bằng** với [[t:results]]: E11 được chấm trên tập val của cách chia ngẫu nhiên; X01 được huấn luyện theo cách chia của tác giả gốc, trong đó phần lớn ảnh val và test của đề tài có thể đã nằm trong tập huấn luyện.

TABLE[t:refs]: Kết quả của mô hình chia ngẫu nhiên E11 và mô hình tham chiếu X01 (không so sánh công bằng) | artifacts/reports/summary.json | 3.0,1.3,2.2,1.1,1.1,1.1,1.05,3.2
| Mô hình | mAP @0.5 | mAP @0.5:0.95 | AP nhỏ | AP vừa | AP lớn | F1 | Tập chấm |
| E11 YOLOv8n, chia ngẫu nhiên | 0,947 | 0,722 | 0,643 | 0,782 | 0,889 | 0,933 | val của cách chia ngẫu nhiên (598 ảnh, 52 lớp) |
| X01 YOLO11m của duchung03 | 0,969 | 0,717 | 0,576 | 0,748 | 0,870 | 0,957 | val của đề tài (578 ảnh, 44 lớp) |

## 4.4 Kiểm chứng giả thuyết

[[t:ablation]] tổng hợp chênh lệch của từng thực nghiệm so với thực nghiệm cha, trên các giả thuyết đã có đủ dữ liệu. Do mỗi cấu hình chỉ chạy một seed, chênh lệch dưới 0,01 mAP@0.5:0.95 được coi là chưa đủ để kết luận.

TABLE[t:ablation]: Kết quả kiểm chứng giả thuyết trên tập kiểm định | artifacts/reports/summary.json (khối findings, direction_study, leakage_study) | 1,1.6,2.4,1.3,1.4,4.3
| Mã | So sánh | mAP@0.5:0.95 (cha → con) | Chênh lệch | Chênh AP nhỏ | Nhận định |
| H1 | E01 → E02 | 0,459 → 0,453 | −0,006 | −0,011 | Chưa kết luận: chênh lệch trong ngưỡng nhiễu |
| H2a | E02 → E03 | 0,453 → 0,484 | +0,030 | +0,017 | Ủng hộ về độ chính xác; chưa đo độ trễ |
| H2b | E02 → E04 | 0,453 → 0,477 | +0,023 | +0,016 | Ủng hộ |
| H2c | E04 → E05 | 0,477 → 0,511 | +0,034 | +0,029 | Ủng hộ một phần: mAP cao nhất, chưa đo độ trễ |
| H3 | E04 → E09 | 0,477 → 0,504 | +0,027 | +0,024 | Ủng hộ một phần: mAP tăng nhưng không tập trung ở biển nhỏ |
| H4 | E02 → E11 | 0,453 → 0,722 | +0,268 | +0,249 | Ủng hộ rõ |

### 4.4.1 H1: tắt lật ngang khi tăng cường dữ liệu

Đề tài chốt trước 18 lớp "có hướng" (rẽ trái/phải, ngoặt trái/phải, thu hẹp trái/phải…) và 5 cặp lớp là ảnh gương của nhau, ví dụ P.123a "Cấm rẽ trái" và P.123b "Cấm rẽ phải". Trong val có 13 lớp có hướng. Kết quả ([[f:flip]]): mAP@0.5:0.95 trung bình của nhóm lớp có hướng tăng từ 0,429 (E01) lên 0,446 (E02), tức +0,017; nhóm 31 lớp còn lại giảm từ 0,472 xuống 0,457; số lần nhầm giữa hai lớp của một cặp gương giảm từ 10 xuống 7. Tổng thể mAP@0.5:0.95 giảm 0,006.

Hướng thay đổi phù hợp với lập luận ban đầu (lật ngang tạo nhãn sai cho biển có hướng), nhưng các chênh lệch đều nhỏ, số lớp có hướng trong val ít, và chỉ có một seed. Vì vậy H1 **chưa được kết luận**. Do E03 đến E10 đã dùng cấu hình không lật trước khi có kết quả này, cần lưu ý rằng mọi so sánh ở các nhánh sau đều xuất phát từ E02, mô hình có mAP tổng thể thấp hơn E01 0,006.

FIG[f:flip]: artifacts/reports/figures/direction_flip_ablation.png | AP nhóm biển có hướng và số lần nhầm giữa hai biển đối xứng gương khi tắt lật ngang (một seed) | artifacts/reports/figures, sinh từ summary.json (direction_study) | 15.0

### 4.4.2 H2: kiến trúc và cỡ mô hình

Hai giả thuyết về cỡ mô hình và thế hệ kiến trúc đều được ủng hộ về độ chính xác. Tăng cỡ từ n lên s cải thiện +0,030 với YOLOv8 (H2a) và +0,034 với YOLO11 (E04 → E05). Ở cùng cỡ nano, YOLO11n vượt YOLOv8n +0,023 (H2b) dù ít tham số hơn (2,60 so với 3,02 triệu). Ở cỡ s, YOLO11s vượt YOLOv8s +0,028 với ít tham số hơn (9,45 so với 11,16 triệu). Như vậy trên dữ liệu biển báo Việt Nam, thế hệ YOLO11 hiệu quả hơn YOLOv8 ở cả hai cỡ, khớp với xu hướng nhà phát triển công bố trên COCO ([[t:coco]]).

Giả thuyết H2c (YOLO11s là điểm cân bằng tốt nhất) mới được ủng hộ một phần: E05 có độ chính xác cao nhất, nhưng phần "cân bằng với tốc độ" cần số đo độ trễ, và E09 là đối thủ rất sát như đã phân tích ở mục 4.3.1. Các giả thuyết H2d (YOLO26n), H2e (RT-DETR-L) và H2f (Faster R-CNN) chưa có dữ liệu.

### 4.4.3 H3: độ phân giải đầu vào

Tăng ảnh đầu vào từ 640 lên 960 với cùng kiến trúc YOLO11n tăng mAP@0.5:0.95 thêm 0,027, recall thêm 0,048 và AR@100 thêm 0,037, đổi lại thời gian huấn luyện tăng từ 35,0 lên 51,7 phút và GFLOPs tăng từ 6,6 lên 14,9. Tuy nhiên, phần tăng **không tập trung ở biển nhỏ** như giả thuyết dự đoán: AP nhỏ tăng 0,024, AP vừa tăng 0,013, còn AP lớn tăng 0,078. Một cách giải thích là ở độ phân giải cao, mô hình định vị chính xác hơn với mọi kích thước, thể hiện qua mAP@0.75 tăng từ 0,559 lên 0,571. Vì vậy H3 được ghi nhận là **ủng hộ một phần**: độ phân giải cao có ích, nhưng chưa chứng minh được là "cải thiện rõ cho biển nhỏ".

### 4.4.4 H4: ảnh hưởng của cách chia dữ liệu

Đây là kết quả rõ ràng nhất của đề tài. Cùng kiến trúc YOLOv8n, cùng siêu tham số, cùng tỉ lệ chia, chỉ đổi cách chia từ theo cảnh sang ngẫu nhiên theo ảnh, mAP@0.5:0.95 tăng từ 0,453 lên 0,722 (+0,268) và mAP@0.5 tăng từ 0,598 lên 0,947 (+0,349) ([[f:leak]]). Mô hình không tốt lên; chỉ có tập đánh giá trở nên dễ hơn vì chứa 317 cặp ảnh gần trùng với tập huấn luyện (so với 30 ở cách chia theo cảnh).

FIG[f:leak]: artifacts/reports/figures/leakage_split_comparison.png | Cùng một mô hình, chia ngẫu nhiên theo ảnh cho số đo cao hơn nhiều so với chia theo cảnh | artifacts/reports/figures, sinh từ summary.json (leakage_study) | 11.5

Kết quả này giải thích vì sao các notebook công khai trên VNTS báo cáo mAP@0.5 khoảng 0,98: mức đó tương ứng với cách chia ngẫu nhiên theo ảnh. Mô hình tham chiếu X01 (YOLO11m, lớn hơn mọi mô hình của đề tài) đạt mAP@0.5 = 0,969 trên val của đề tài, ngang E11; với 78,3% ảnh test của đề tài nằm trong tập huấn luyện của cách chia gốc, con số này không phản ánh khả năng tổng quát hoá. Bài học phương pháp là: với dữ liệu trích từ video, chỉ số đo trên cách chia theo cảnh mới dùng để chọn và so sánh mô hình.

## 4.5 Phân tích lỗi

### 4.5.1 Độ chính xác theo lớp và theo nhóm biển

[[f:perclass]] trình bày AP@0.5 từng lớp của mô hình khuyến nghị E05 trên val. Lấy trung bình AP@0.5:0.95 theo nhóm, biển báo cấm (21 lớp có mặt trong val) đạt 0,580, biển nguy hiểm và cảnh báo (13 lớp) đạt 0,495, biển hiệu lệnh (3 lớp) đạt 0,445, trong khi biển phụ (3 lớp) chỉ đạt 0,296 và biển chỉ dẫn (3 lớp) 0,253. Ba lớp có AP bằng 0: I.409 "Chỗ quay xe" (5 hộp trong val), P.124a "Cấm quay đầu" (18 hộp) và S.505a-XT-CT "Xe tải và xe công" (1 hộp). Các lớp đạt AP cao là những lớp nhiều mẫu và hình dạng đặc trưng, ví dụ P.131a "Cấm đỗ xe" đạt AP@0.5 = 0,988.

FIG[f:perclass]: artifacts/reports/figures/best_per_class_ap.png | AP@0.5 theo từng lớp của mô hình E05 trên tập kiểm định (n là số hộp thật) | artifacts/reports/figures, sinh từ eval/E05_yolo11s/metrics_val.json | 15.0 | h

Nhóm biển phụ và chỉ dẫn thấp do hai nguyên nhân: số mẫu ít và phân bố lệch giữa các tập do ràng buộc chia theo cảnh. Ví dụ S.505a-XM "Chỉ dành cho xe máy" chỉ có 2 hộp trong train nhưng 16 hộp trong val, nên AP của lớp này phản ánh việc thiếu dữ liệu huấn luyện hơn là năng lực kiến trúc.

### 4.5.2 Phân loại lỗi

Chương trình `ml.error_analysis` ghép dự đoán đã lưu với nhãn ở IoU ≥ 0,5 tại ngưỡng vận hành và phân loại từng lỗi. Phân tích được thực hiện trên E04 (YOLO11n), mô hình mặc định tại thời điểm chạy phân tích ([[t:errors]]); E04 có 902 dự đoán đúng trên 1.431 hộp thật (recall 0,630) và 1.172 dự đoán trên ngưỡng (precision 0,770).

TABLE[t:errors]: Phân loại lỗi của E04 trên tập kiểm định (ngưỡng 0,25) | artifacts/reports/error_analysis/E04_yolo11n_val.json | 4,1.4,4,1.4
| Dự đoán sai (FP) | Số lượng | Bỏ sót (FN) | Số lượng |
| Báo nhầm trên nền | 114 | Không phát hiện | 194 |
| Đúng vị trí, sai lớp | 140 | Phát hiện nhưng điểm dưới ngưỡng | 228 |
| Trùng lặp | 8 | Bị gán sai lớp | 106 |
| Lệch vị trí (và lệch kèm sai lớp) | 6 + 2 | Định vị kém | 1 |
| **Tổng FP** | **270** | **Tổng FN** | **529** |

Có ba nhận xét. Thứ nhất, 228/529 biển bị bỏ sót thực ra **đã được phát hiện nhưng điểm dưới ngưỡng**, nghĩa là có thể đổi recall lấy precision bằng ngưỡng; ứng dụng cho phép người dùng tự chỉnh ngưỡng vì lý do này. Thứ hai, recall giảm theo kích thước biển (nhỏ 0,580; vừa 0,661; lớn 0,677) và giảm mạnh theo độ hiếm của lớp (lớp dưới 30 hộp train 0,265; lớp 30–100 hộp 0,487; lớp trên 100 hộp 0,675), xác nhận hai khó khăn chính là biển nhỏ và mất cân bằng lớp. Thứ ba, các cặp nhầm lớp nhiều nhất đều là biển có hình dạng gần nhau trong cùng nhóm ([[t:confuse]]).

TABLE[t:confuse]: Các cặp nhầm lớp nhiều nhất của E04 trên tập kiểm định | artifacts/reports/error_analysis/E04_yolo11n_val.json | 5,5,1.3
| Lớp thật | Lớp dự đoán | Số lần |
| W.221b Gồ giảm tốc phía trước | W.245a Đi chậm | 11 |
| W.205a Giao nhau với đường đồng cấp | W.224 Đường người đi bộ cắt ngang | 8 |
| W.203c Đường bị thu hẹp về phía phải | W.203b Đường bị thu hẹp về phía trái | 8 |
| R.303 Nơi giao nhau chạy theo vòng xuyến | P.130 Cấm dừng và đỗ xe | 8 |
| P.123a Cấm rẽ trái | P.127-40 Giới hạn tốc độ 40 km/h | 7 |
| P.130 Cấm dừng và đỗ xe | P.131a Cấm đỗ xe | 6 |

Phần lớn các cặp là biển tam giác cảnh báo cùng khung viền đỏ nền vàng, khác nhau ở hình vẽ bên trong, hoặc biển tròn cấm có nét khác biệt nhỏ (P.130 và P.131a chỉ khác một vạch chéo). Ở biển nhỏ, chi tiết bên trong gần như mất sau khi thu ảnh, nên mô hình dựa vào hình dạng ngoài và dễ nhầm trong cùng nhóm.

### 4.5.3 Chất lượng nhãn của dữ liệu

Khi xem các "báo nhầm trên nền" có điểm cao, đề tài nhận thấy nhiều trường hợp là biển thật nhưng không có nhãn. Kiểm tra ngẫu nhiên (seed 0) 24 trong 69 dự đoán "nền" có điểm ≥ 0,5 của E04 cho kết quả: 16 mẫu là biển báo thật thuộc 52 lớp nhưng thiếu nhãn, 4 mẫu là báo nhầm thật (bảng chỉ dẫn lớn, biển quảng cáo), 4 mẫu không chắc chắn. Tỉ lệ thiếu nhãn ước lượng 16/24 = 67% (khoảng tin cậy Wilson 95%: 47%–82%); vì các mẫu tập trung theo cụm cảnh nên khoảng tin cậy thực tế rộng hơn. Ngoài ra, quy ước gán nhãn không nhất quán giữa các khung liên tiếp, ví dụ cùng một loại bảng làn xe có khung gán nhãn cả bảng, có khung gán nhãn riêng từng đĩa tốc độ.

Hệ quả là precision và mAP đo được của mọi mô hình trên VNTS là **cận dưới** của chất lượng thật. Ước lượng thô cho E04: nếu khoảng hai phần ba trong 69 báo nhầm điểm cao là biển thiếu nhãn, precision tại ngưỡng 0,25 sẽ tăng từ 0,770 lên khoảng 0,81. Vấn đề này ảnh hưởng tới mọi mô hình như nhau về mặt phương pháp, nên không làm thay đổi kết luận so sánh, nhưng cần được nêu khi đối chiếu với các công trình khác.

NOTE: [CẦN SINH VIÊN XÁC NHẬN] Phán định 24 mẫu ở trên được thực hiện bằng công cụ hỗ trợ khi xem lưới ảnh `artifacts/reports/error_analysis/errors_E04_yolo11n_val_bg_audit.jpg`. Sinh viên cần tự xem lại lưới ảnh này trước khi dùng con số 16/24 trong bản nộp.

## 4.6 Kết quả trên tập kiểm tra và tối ưu triển khai

Theo giao thức ở mục 3.4, tập kiểm tra chỉ được chạy một lần sau khi danh sách mô hình đã chốt, và tốc độ được đo khi GPU không bận huấn luyện. Chương trình `ml.finalize` thực hiện lần lượt: đánh giá test cho các mô hình trong danh sách cuối, xuất ONNX và OpenVINO, đo độ trễ trên GPU và CPU, rồi sinh lại bảng và hình. Khung kết quả cần điền được chuẩn bị ở [[t:final]].

TABLE[t:final]: Kết quả trên tập kiểm tra và tốc độ suy luận (chờ chạy ml.finalize) | artifacts/reports/eval/*/metrics_test.json, artifacts/reports/benchmark/*.json | 3,1.7,2.0,1.6,1.6,1.5,1.6
| Mô hình | Test mAP @0.5 | Test mAP @0.5:0.95 | GPU p50 (ms) | GPU p95 (ms) | GPU FPS | CPU p50 (ms) |
| E05 YOLO11s 640 | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} |
| E09 YOLO11n 960 | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} |
| E04 YOLO11n 640 | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} |
| E03 YOLOv8s 640 | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} | {{chờ}} |

Số đo tốc độ duy nhất hiện có là đo chức năng trong ứng dụng khi kiểm tra yêu cầu chạy trên CPU (máy đang huấn luyện song song, nên chỉ mang tính tham khảo): mô hình E04 trên CPU mất 478,8 ms và 489,2 ms cho một ảnh sau khi mô hình đã nạp, và 1.184,9 ms cho lượt đầu tiên có nạp mô hình.

## 4.7 Sản phẩm: ứng dụng web VN-TSR

### 4.7.1 Các chức năng chính

Ứng dụng được xây dựng đầy đủ 8 mô-đun đã thiết kế ở mục 3.5, giao diện tiếng Việt, chạy trên trình duyệt; khởi động bằng một lệnh `scripts\start.cmd`. Các hình dưới đây được chụp tự động bằng Playwright ngày 06/12/2026 trên bản build thật do FastAPI phục vụ, với mô hình và số liệu thật.

Màn hình **Nhận diện ảnh** ([[f:detect]]) cho phép tải ảnh, chọn mô hình và ngưỡng tin cậy (mặc định là ngưỡng vận hành của mô hình). Kết quả hiển thị hộp bao trên ảnh, danh sách biển kèm ảnh cắt từ ảnh gốc đặt cạnh ảnh mẫu của biển, tên tiếng Việt, nhóm, ý nghĩa, độ tin cậy, và nút phản hồi Đúng/Sai. Biển có điểm dưới 0,60 được gắn nhãn "Cần kiểm tra" và vẽ bằng khung đứt.

FIG[f:detect]: img/s_detect.png | Màn hình Nhận diện ảnh với mô hình mặc định E05 | Ảnh chụp ứng dụng VN-TSR, 06/12/2026 | 15.0

Màn hình **So sánh đa kiến trúc** ([[f:compare]]) chạy 2 đến 4 mô hình trên cùng một ảnh, mỗi mô hình một khung kết quả, kèm bảng so sánh số biển, độ trễ, độ tin cậy trung bình và bảng đối chiếu từng biển giữa các mô hình (biển nào mô hình này thấy mà mô hình kia bỏ sót).

FIG[f:compare]: img/s_compare.png | Màn hình So sánh đa kiến trúc với ba mô hình E03, E05 và E09 trên cùng một ảnh | Ảnh chụp ứng dụng VN-TSR, 06/12/2026 | 14.0

Màn hình **Kết quả nghiên cứu** ([[f:experiments]]) đọc trực tiếp tệp `summary.json` do pipeline sinh ra: bảng xếp hạng có thể sắp xếp, chuyển giữa val và test, nhãn "Khuyến nghị", "Baseline", "Tham chiếu – không so sánh công bằng"; các thẻ khác hiển thị bộ dữ liệu, đường cong huấn luyện, AP theo lớp và phần kiểm chứng giả thuyết. Khi chưa có số liệu, giao diện báo "chờ kết quả thực nghiệm" thay vì hiển thị số giả.

FIG[f:experiments]: img/s_experiments.png | Màn hình Kết quả nghiên cứu: bảng xếp hạng đọc từ tệp kết quả thực nghiệm | Ảnh chụp ứng dụng VN-TSR, 06/12/2026 | 14.0

Màn hình **Thời gian thực** ([[f:realtime]]) lấy khung hình từ webcam của trình duyệt, gửi qua WebSocket và vẽ hộp đè lên video, hiển thị FPS đo được; khung hình không được lưu trừ khi người dùng bấm lưu. Màn hình **Lịch sử** và **Thống kê** ([[f:hist]]) cho phép lọc, xem lại, xoá, xuất CSV các lượt nhận diện và xem biểu đồ theo ngày, theo mô hình, theo lớp; người dùng thường chỉ thấy dữ liệu của mình. Ngoài ra còn các màn hình Danh mục biển báo (xem được khi chưa đăng nhập), Quản trị mô hình (bật/tắt, đặt mặc định) và Quản trị người dùng (khoá/mở, đổi vai trò).

FIG[f:realtime]: img/s_realtime.png | Màn hình Nhận diện thời gian thực (camera giả lập của trình duyệt khi kiểm thử) | Ảnh chụp ứng dụng VN-TSR, 06/12/2026 | 12.0

FIG[f:hist]: img/s_history_stats.png | Màn hình Lịch sử nhận diện (trái) và Thống kê (phải) | Ảnh chụp ứng dụng VN-TSR, 06/12/2026 | 15.5

### 4.7.2 Khởi động và vận hành

Script `scripts\start.cmd` kiểm tra Python và thư viện, kiểm tra cổng (nếu ứng dụng đã chạy thì không chạy bản thứ hai), khởi động máy chủ, chờ điểm kiểm tra sức khoẻ `/api/v1/health` rồi mở trình duyệt. Ba lần đo ngày 06/12/2026 trên CPU (trong lúc máy đang huấn luyện) cho thời gian từ lúc khởi động máy chủ tới khi sẵn sàng là 10,15 s, 10,50 s và 10,06 s, tính từ lúc gõ lệnh là 14,94 s đến 15,84 s, đều dưới ngưỡng 60 s của yêu cầu. Khi chặn kết nối Internet, mọi yêu cầu nhận diện vẫn trả kết quả bình thường. Đề tài cũng chuẩn bị tài liệu và mẫu cấu hình triển khai lên máy chủ Ubuntu (systemd, Nginx, sao lưu định kỳ), nhưng chưa triển khai lên máy chủ thật.

## 4.8 Kiểm thử và đánh giá chất lượng phần mềm

Bộ kiểm thử tự động được tổ chức theo bốn tầng ([[t:tests]]). Kiểm thử API chạy trên SQLite thật với engine giả lập để không phụ thuộc GPU; đường suy luận thật được kiểm bằng kiểm thử đầu-cuối Playwright trên backend thật. Mỗi yêu cầu chức năng và phi chức năng được truy vết tới kiểm thử tương ứng; 48/48 yêu cầu có dòng trong ma trận truy vết.

TABLE[t:tests]: Kết quả kiểm thử tự động | docs/reports/quality-gate-2026-12-06.md và lần chạy pytest ngày 06/12/2026 | 3,4,1.6,3.4
| Tầng | Nội dung chính | Số test | Kết quả |
| Đơn vị | Quy tắc nghiệp vụ, hàng đợi thực nghiệm, bộ đệm mô hình, sinh báo cáo, thứ tự chia dữ liệu | 43 | Đạt |
| API, tích hợp | Đăng ký, đăng nhập, ma trận phân quyền 401/403, nhận diện, so sánh, lịch sử, thống kê, quản trị, tải tệp, cấu hình production | 138 | Đạt |
| Dữ liệu | Không cảnh nào ở hai tập, đủ 52 lớp ở train, hộp nằm trong ảnh | 5 | Đạt |
| Đầu-cuối (Playwright) | 14 luồng người dùng trên trình duyệt thật | 14 | Đạt |

Tổng cộng 186 kiểm thử đơn vị, API và dữ liệu đều đạt (`186 passed`), cộng 14 kiểm thử đầu-cuối đạt ở đợt kiểm tra chất lượng. Độ phủ mã của phần lõi (`backend/app` và `vntsr`) là 91,1%, vượt ngưỡng 70% đặt ra; công cụ kiểm tra mã ruff không báo lỗi. Đợt rà soát bảo mật theo danh mục OWASP API Security Top 10 đã phát hiện và sửa bốn lỗi có thể khai thác cùng một lỗi cấu hình mật khẩu khởi tạo; mỗi bản sửa có kiểm thử hồi quy, và đã xác nhận kiểm thử đỏ khi gỡ bản sửa. Còn một mục mức cao đang mở là lỗ hổng đã biết của phiên bản thư viện web đang ghim; bản nâng cấp đã chạy thử đạt toàn bộ kiểm thử và đang chờ duyệt áp dụng.

NOTE: [CẬP NHẬT KHI CÓ SỐ MỚI] Số test tầng API (138) tính theo lần chạy gần nhất ngày 06/12/2026 (186 passed, gồm 4 test được thêm sau đợt kiểm tra chất lượng); nếu bổ sung test, chạy lại `python -m pytest -o addopts="" -m "not e2e and not slow" -q` và cập nhật bảng.

## 4.9 Thảo luận

Kết quả thực nghiệm cho phép rút ra một số nhận định. Về **phương pháp**, cách chia dữ liệu quyết định ý nghĩa của mọi con số: chênh lệch +0,268 mAP@0.5:0.95 do rò rỉ lớn gấp gần tám lần chênh lệch lớn nhất giữa các kiến trúc (+0,034). Một phép so sánh kiến trúc trên dữ liệu chia ngẫu nhiên sẽ vừa thổi phồng số đo, vừa có thể đảo thứ hạng vì mô hình lớn ghi nhớ cảnh tốt hơn.

Về **kiến trúc**, trong họ một giai đoạn đã thử, thế hệ YOLO11 hiệu quả hơn YOLOv8 ở cả cỡ n và s, với ít tham số hơn. Mô hình tốt nhất E05 đạt mAP@0.5:0.95 = 0,511 trên val; E09 đạt gần bằng với chi phí tính toán thấp hơn. Về **đặc thù dữ liệu**, hai giới hạn chính của độ chính xác là biển nhỏ và lớp hiếm; tăng cỡ mô hình và độ phân giải đều giúp, nhưng không giải quyết được lớp có quá ít mẫu. Chất lượng nhãn của VNTS cũng làm số đo bị đánh giá thấp.

Về **phạm vi kết luận**, các nhận định trên mới dựa trên tập kiểm định, một seed và một họ kiến trúc. Câu hỏi "đa kiến trúc" theo nghĩa so sánh giữa CNN một giai đoạn, Transformer và hai giai đoạn sẽ chỉ được trả lời khi các thực nghiệm E06, E07, E08 hoàn thành; các kết quả đó cùng số đo trên tập kiểm tra và tốc độ là phần cần bổ sung để hoàn thiện khóa luận.

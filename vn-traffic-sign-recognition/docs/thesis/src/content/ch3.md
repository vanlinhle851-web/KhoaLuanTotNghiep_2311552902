# CHƯƠNG 3. MÔ HÌNH LÝ THUYẾT VÀ THIẾT KẾ GIẢI PHÁP

## 3.1 Tổng quan giải pháp

Giải pháp của đề tài, đặt tên là VN-TSR (Vietnam Traffic Sign Recognition), gồm hai phần gắn với nhau. **Phần nghiên cứu** biến dữ liệu thô thành dữ liệu đã chia, các mô hình đã huấn luyện, số liệu đánh giá và hình ảnh. **Phần ứng dụng** là một hệ thống web dùng các mô hình đó để nhận diện biển báo và hiển thị lại số liệu thực nghiệm. Hai phần dùng chung một gói lõi gồm danh mục 52 lớp biển và lớp suy luận (engine), và chỉ giao tiếp với nhau qua các tệp kết quả trên đĩa (artifact), không gọi lẫn nhau lúc chạy ([[f:arch]]).

FIG[f:arch]: diag/d_arch.png | Kiến trúc tổng thể của hệ thống VN-TSR | Tác giả thiết kế | 14.0

Thiết kế tuân theo bốn nguyên tắc:

- **Dùng kiến trúc có sẵn**: mọi mô hình được tinh chỉnh từ trọng số huấn luyện sẵn chính thức; không tự thiết kế mạng mới, không huấn luyện từ đầu.
- **Mỗi thực nghiệm thay đổi một yếu tố** so với thực nghiệm cha, để chênh lệch kết quả quy được về đúng yếu tố đó.
- **Chọn trên tập kiểm định, kiểm tra một lần**: tập kiểm định (val) dùng để dừng sớm, chọn checkpoint, chọn ngưỡng và chọn mô hình; tập kiểm tra (test) chỉ chạy một lần sau khi mọi lựa chọn đã chốt.
- **Truy vết được**: mỗi lần chạy ghi lại cấu hình, seed, mã băm dữ liệu, phiên bản thư viện, phần cứng và thời lượng; mọi bảng, hình đều sinh tự động từ tệp kết quả, không có con số gõ tay.

## 3.2 Dữ liệu

### 3.2.1 Nguồn dữ liệu và giấy phép

Đề tài dùng bộ dữ liệu Vietnam Traffic Signs (VNTS) công bố trên Kaggle [@vnts], dung lượng tải về khoảng 793 MB, gồm ảnh JPG đánh số tuần tự và nhãn định dạng YOLO cùng tên, kèm danh sách 52 lớp với tên tiếng Việt và tiếng Anh. Bộ dữ liệu phát hành theo giấy phép CC BY-SA 4.0 [@ccbysa]: được dùng và phân phối lại với điều kiện ghi công tác giả, dẫn liên kết giấy phép, nêu rõ thay đổi và phát hành phần phái sinh theo cùng giấy phép. Đề tài giữ nguyên bản gốc ở chế độ chỉ đọc; phần phái sinh gồm cách chia mới và nhãn chuyển sang định dạng COCO. Bản gốc được giữ lại để nộp kèm khóa luận.

Đề tài xây dựng tệp danh mục `signs.json` cho 52 lớp, mỗi lớp có mã biển, tên gốc trong bộ dữ liệu, tên tiếng Việt, tiếng Anh, nhóm và mô tả. Chương trình chuẩn bị dữ liệu dừng ngay nếu danh mục không khớp danh sách lớp gốc, tránh lệch nhãn giữa các bước. Danh sách đầy đủ ở Phụ lục A.

### 3.2.2 Kiểm tra chất lượng và thống kê

Chương trình `prepare_data` kiểm tra toàn bộ ảnh và nhãn trước khi chia. Kết quả ở [[t:qc]] cho thấy dữ liệu sạch về mặt định dạng: không có ảnh hỏng, nhãn lỗi hay ảnh trùng tuyệt đối. Kiểm tra này **chưa** đánh giá độ đúng ngữ nghĩa của nhãn (gán nhầm lớp, thiếu nhãn); vấn đề đó được phân tích ở mục 4.5.

TABLE[t:qc]: Kết quả kiểm tra chất lượng bộ dữ liệu VNTS | artifacts/reports/data/dataset_stats.json | 6,4
| Hạng mục kiểm tra | Kết quả |
| Ảnh hỏng không mở được | 0 |
| Ảnh thiếu tệp nhãn | 0 |
| Dòng nhãn lỗi (sai số cột, lớp ngoài phạm vi, toạ độ ngoài [0, 1]) | 0 |
| Ảnh trùng tuyệt đối (cùng SHA-1) | 0 |
| Ảnh không có biển nào (giữ lại làm mẫu âm) | 25 |
| Kích thước ảnh | 960×540: 2.364 ảnh; 1920×1080: 813 ảnh; 540×960: 39 ảnh |

Tổng cộng bộ dữ liệu có **3.216 ảnh, 8.334 hộp bao, 52 lớp**. Các lớp được gom thành sáu nhóm như [[t:groups]]. Phân bố lệch mạnh: nhóm biển cấm chiếm 61,8% số hộp; lớp nhiều nhất là P.130 "Cấm dừng và đỗ xe" với 1.071 hộp, lớp ít nhất là W.233 "Nguy hiểm khác" với 3 hộp, chênh khoảng 357 lần; 13 lớp có dưới 30 hộp ([[f:classdist]]).

TABLE[t:groups]: Phân bố số hộp theo nhóm biển và theo tập | artifacts/reports/data/dataset_stats.json | 4.2,1.2,1.4,1.5,1.3,1.2,1.2
| Nhóm biển | Số lớp | Số hộp | Tỉ lệ | train | val | test |
| Biển báo cấm | 23 | 5.147 | 61,8% | 3.195 | 826 | 1.126 |
| Biển nguy hiểm và cảnh báo | 18 | 1.727 | 20,7% | 1.092 | 282 | 353 |
| Biển hiệu lệnh | 4 | 798 | 9,6% | 484 | 196 | 118 |
| Biển chỉ dẫn | 3 | 434 | 5,2% | 292 | 87 | 55 |
| Biển phụ | 3 | 190 | 2,3% | 116 | 39 | 35 |
| Biển thông tin khác | 1 | 38 | 0,5% | 13 | 1 | 24 |
| **Tổng** | **52** | **8.334** | **100%** | **5.192** | **1.431** | **1.711** |

FIG[f:classdist]: artifacts/reports/figures/data_class_distribution.png | Phân bố số hộp theo lớp của bộ dữ liệu VNTS | artifacts/reports/figures, sinh từ dataset_stats.json | 12.5 | h

Đặc điểm quan trọng thứ hai là kích thước biển. Gọi "cạnh quy đổi" là căn bậc hai diện tích hộp tính bằng pixel ảnh gốc. Trung vị cạnh quy đổi chỉ 34 pixel; theo quy ước COCO, **46,7% số hộp là vật thể nhỏ** (dưới 32²), 45,2% vừa và chỉ 8,1% lớn ([[t:boxsize]], [[f:boxsize]]). Khi ảnh 960×540 được thu về cạnh 640 để đưa vào mạng, mọi hộp nhỏ đi thêm một phần ba. Đây là cơ sở của giả thuyết H3 về độ phân giải đầu vào.

TABLE[t:boxsize]: Thống kê cạnh quy đổi của hộp biển báo (pixel, ảnh gốc) | artifacts/reports/data/dataset_stats.json |
| Nhỏ nhất | p5 | p25 | Trung vị | p75 | p95 | Lớn nhất |
| 6,3 | 13,0 | 23,0 | 34,0 | 55,0 | 112,9 | 355,6 |

FIG[f:boxsize]: artifacts/reports/figures/data_box_size_hist.png | Phân bố kích thước hộp biển báo theo quy ước COCO | artifacts/reports/figures, sinh từ nhãn và manifest.json | 13.0

### 3.2.3 Chia dữ liệu theo cảnh chống rò rỉ

Như đã phân tích ở mục 2.8, ảnh VNTS là các khung hình liên tiếp nên không thể chia ngẫu nhiên theo ảnh. Đề tài thiết kế thuật toán chia theo cảnh có phân tầng lớp, cài đặt trong `ml/prepare_data.py`, tham số đặt trong tệp cấu hình:

1) Sắp ảnh theo số thứ tự tên tệp; tính ảnh xám thu nhỏ kích thước 32×18 cho mỗi ảnh.
2) Mở cảnh mới khi chênh lệch tuyệt đối trung bình giữa hai ảnh thu nhỏ liên tiếp lớn hơn 30, hoặc kích thước ảnh thay đổi, hoặc cảnh hiện tại đã đủ 40 khung. Kết quả thu được **237 cảnh**.
3) Xét các lớp từ hiếm đến phổ biến; với mỗi lớp, gán cả cảnh chứa lớp đó vào tập đang thiếu lớp này nhiều nhất so với tỉ lệ mục tiêu 70/15/15; seed cố định 42.
4) Sửa bổ sung cho lớp có từ 3 cảnh trở lên mà vắng mặt ở một tập.
5) Kiểm tra các cặp ảnh gần trùng giữa các tập bằng băm ảnh dHash 8×8, ngưỡng khoảng cách Hamming không quá 4.

Kết quả chia được trình bày ở [[t:split]]. Tỉ lệ thực tế lệch khỏi mục tiêu 70/15/15 vì đơn vị chia là cảnh và thuật toán ưu tiên phủ đủ lớp. Tập huấn luyện có đủ 52 lớp; tập kiểm định thiếu 8 lớp và tập kiểm tra thiếu 10 lớp, đều là các lớp rất hiếm chỉ xuất hiện trong một hai cảnh. Số liệu AP vì thế được tính trên các lớp có mẫu (44 lớp ở val, 42 lớp ở test).

TABLE[t:split]: Kết quả chia dữ liệu theo cảnh (seed 42) | artifacts/reports/data/dataset_stats.json |
| Tập | Số ảnh | Tỉ lệ ảnh | Số hộp | Số cảnh | Số lớp có mặt |
| Huấn luyện (train) | 2.016 | 62,7% | 5.192 | 135 | 52/52 |
| Kiểm định (val) | 578 | 18,0% | 1.431 | 56 | 44/52 |
| Kiểm tra (test) | 622 | 19,3% | 1.711 | 46 | 42/52 |

Để định lượng hiệu quả chống rò rỉ, đề tài tạo thêm một biến thể **chia ngẫu nhiên theo ảnh** với cùng tỉ lệ (train 2.001, val 598, test 617 ảnh), chỉ dùng cho thực nghiệm nghiên cứu rò rỉ E11. Số cặp ảnh gần trùng giữa các tập của hai cách chia được so sánh trong [[t:neardup]]: chia theo cảnh giảm số cặp gần trùng giữa train và test từ 300 xuống 12. Mười hai cặp còn lại có thể là các cảnh khác nhau nhưng bố cục giống nhau.

TABLE[t:neardup]: Số cặp ảnh gần trùng (dHash, Hamming ≤ 4) giữa các tập theo hai cách chia | artifacts/reports/data/dataset_stats.json, artifacts/reports/data_random/dataset_stats.json |
| Cách chia | train ~ val | train ~ test | val ~ test |
| Theo cảnh (đề tài sử dụng) | 30 | 12 | 10 |
| Ngẫu nhiên theo ảnh (chỉ dùng cho E11) | 317 | 300 | 108 |

### 3.2.4 Phiên bản hoá dữ liệu

Mỗi lần chuẩn bị dữ liệu sinh tệp `manifest.json` ghi danh sách tệp kèm mã SHA-1 của ảnh và nhãn, cảnh và tập của từng ảnh. Mã băm dữ liệu `data_hash` là SHA-1 của chuỗi ghép các thông tin đó; với cách chia của đề tài, `data_hash` bắt đầu bằng 83fba409. Mã này được ghi vào tệp siêu dữ liệu của mọi lần huấn luyện và mọi tệp kết quả, nên có thể kiểm tra hai số liệu có cùng dữ liệu hay không. Chạy lại chương trình với cùng dữ liệu gốc, cùng cấu hình và cùng seed cho cùng `data_hash`.

## 3.3 Thiết kế thực nghiệm

### 3.3.1 Ma trận thực nghiệm

Ma trận gồm 10 thực nghiệm chính E01 đến E10 và một thực nghiệm nghiên cứu rò rỉ E11, tổ chức dạng cây ([[f:exptree]], [[t:matrix]]). Mô hình cơ sở E01 là YOLOv8n với cấu hình mặc định của Ultralytics, được chọn vì nhỏ và nhanh nhất. Mỗi nút con chỉ đổi một yếu tố so với nút cha: tắt lật ngang (E02), tăng cỡ mô hình (E03, E05), đổi thế hệ kiến trúc (E04, E06), đổi họ kiến trúc (E07, E08), tăng độ phân giải (E09, E10), đổi cách chia dữ liệu (E11).

FIG[f:exptree]: diag/d_exptree.png | Cây thực nghiệm; nút viền liền đã có kết quả, nút nền xám viền đứt chưa chạy | Tác giả thiết kế; trạng thái theo artifacts/experiments/*/run_meta.json | 15.5

TABLE[t:matrix]: Ma trận thực nghiệm | ml/configs/experiments.yaml | 1.1,3.5,1.3,1.35,1.75,1.1,3.9
| Mã | Kiến trúc (trọng số khởi tạo COCO) | imgsz | batch | epoch / patience | Cha | Thay đổi so với cha |
| E01 | YOLOv8n (`yolov8n.pt`) | 640 | 16 | 60 / 15 | — | Mô hình cơ sở, có lật ngang |
| E02 | YOLOv8n | 640 | 16 | 60 / 15 | E01 | Tắt lật ngang (fliplr = 0) |
| E03 | YOLOv8s | 640 | 8 | 60 / 15 | E02 | Cỡ mô hình n → s |
| E04 | YOLO11n | 640 | 16 | 60 / 15 | E02 | Thế hệ YOLOv8 → YOLO11 |
| E05 | YOLO11s | 640 | 8 | 60 / 15 | E04 | Cỡ mô hình n → s |
| E06 | YOLO26n | 640 | 16 | 60 / 15 | E02 | Đầu ra đầu-cuối, không NMS |
| E07 | RT-DETR-L | 640 | 4 | 20 / 8 | E02 | Họ Transformer |
| E08 | Faster R-CNN MobileNetV3-L FPN | 540–960 | 4 | 30 / 8 | E02 | Họ hai giai đoạn |
| E09 | YOLO11n | 960 | 8 | 60 / 15 | E04 | Độ phân giải 640 → 960 |
| E10 | YOLO11s | 960 | 4 | 40 / 15 | E05 | Độ phân giải 640 → 960 |
| E11 | YOLOv8n | 640 | 16 | 60 / 15 | E02 | Chia ngẫu nhiên theo ảnh (chỉ nghiên cứu rò rỉ) |

Đề tài không chọn các cỡ lớn hơn (m, l, x), RT-DETR-X hay Faster R-CNN ResNet-50 vì vượt khả năng 4 GB VRAM ở batch hợp lý. Ngân sách epoch của E07, E08 và E10 thấp hơn mặc định do giới hạn thời gian huấn luyện; đây là khác biệt được công bố khi so sánh.

### 3.3.2 Giả thuyết nghiên cứu

Mỗi nhánh của cây gắn với một giả thuyết kiểm chứng được và một tiêu chí bác bỏ đặt trước khi có kết quả ([[t:hypo]]).

TABLE[t:hypo]: Các giả thuyết nghiên cứu và tiêu chí bác bỏ | docs/05_ai_model_design.md | 1,5.2,1.7,4.2
| Mã | Giả thuyết | So sánh | Tiêu chí bác bỏ |
| H1 | Tắt lật ngang cải thiện các lớp phụ thuộc hướng (rẽ trái/phải, ngoặt trái/phải) | E02 với E01 | AP trung bình nhóm lớp có hướng không tăng trên val |
| H2a | Tăng cỡ n → s cải thiện mAP, đổi lại độ trễ | E03 với E02 | mAP@0.5:0.95 không tăng |
| H2b | YOLO11n cho mAP cao hơn YOLOv8n | E04 với E02 | Chênh lệch ≤ 0 |
| H2c | YOLO11s là điểm cân bằng tốt nhất trên GPU 4 GB | E05 với E04 và các mô hình khác | Có mô hình khác trội hơn cả mAP lẫn độ trễ |
| H2d | YOLO26n giữ mAP và giảm độ trễ hậu xử lý | E06 với E02, E04 | mAP thấp hơn rõ hoặc độ trễ không giảm |
| H2e | RT-DETR-L xử lý biển nhỏ tốt hơn | E07 với E02 | AP small không cao hơn |
| H2f | Faster R-CNN là mốc hai giai đoạn, chậm hơn | E08 với E02, E09 | Mốc so sánh |
| H3 | Tăng ảnh 640 → 960 cải thiện rõ AP cho biển nhỏ | E09 với E04 | AP small không tăng |
| H3b | Cỡ s và ảnh 960 cho mAP cao nhất | E10 với E05, E09 | Không cao nhất |
| H4 | Chia ngẫu nhiên theo ảnh thổi phồng mAP so với chia theo cảnh | E11 với E02 | mAP của E11 không cao hơn E02 |

Cơ sở của H1 là lập luận về miền dữ liệu: phép lật ngang khi tăng cường dữ liệu biến biển "Cấm rẽ trái" (P.123a) thành hình ảnh của "Cấm rẽ phải" (P.123b) nhưng nhãn vẫn giữ là rẽ trái, tức tạo ra nhãn sai. Lưu ý phương pháp: các thực nghiệm E03 đến E10 đã dùng fliplr = 0 dựa trên lập luận này **trước khi** có kết quả H1; nếu H1 không được ủng hộ thì điều đó được nêu rõ khi diễn giải.

### 3.3.3 Biến kiểm soát và siêu tham số

Các yếu tố giữ cố định cho mọi thực nghiệm gồm: dữ liệu và cách chia (cùng `data_hash`), seed 42 với chế độ tất định, trọng số khởi tạo từ COCO, huấn luyện độ chính xác hỗn hợp (AMP), phần cứng, phiên bản thư viện, bộ đánh giá và tệp nhãn COCO. [[t:hparams]] liệt kê các siêu tham số chính của họ Ultralytics, đọc từ tệp `args.yaml` mà thư viện ghi lại cho mỗi lần chạy.

TABLE[t:hparams]: Siêu tham số huấn luyện chính của họ Ultralytics | artifacts/experiments/E01_yolov8n_base/args.yaml | 3,9
| Nhóm | Giá trị |
| Huấn luyện | epochs 60, patience 15, imgsz 640, AMP bật, seed 42, deterministic, nbs 64, weight_decay 0,0005, warmup_epochs 3, close_mosaic 10 |
| Trình tối ưu | optimizer = auto → thư viện chọn AdamW, lr = 0,000179, momentum 0,9 |
| Tăng cường dữ liệu | hsv_h 0,015; hsv_s 0,7; hsv_v 0,4; translate 0,1; scale 0,5; mosaic 1,0; erasing 0,4; RandAugment; không lật dọc, không xoay |
| Lật ngang | fliplr 0,5 ở E01; fliplr 0 từ E02 trở đi |
| Hàm mất mát | box 7,5; cls 0,5; dfl 1,5 |

Với chế độ tự động, Ultralytics chọn AdamW và đặt tốc độ học ban đầu lr = 0,002 × 5 / (4 + *nc*), với *nc* = 52 lớp cho đúng 0,000179. Thư viện tích luỹ gradient về batch danh nghĩa 64 (tham số nbs), nên các batch 16, 8 hay 4 dùng do giới hạn VRAM có batch hiệu dụng tương đương. Toàn bộ mạng được tinh chỉnh, không đóng băng backbone. Riêng E08 dùng vòng huấn luyện tự viết cho torchvision: SGD với lr 0,01, momentum 0,9, khởi động tuyến tính rồi giảm theo hàm cosine, tăng cường dữ liệu chỉ gồm biến đổi màu và đa tỉ lệ, chọn checkpoint theo mAP@0.5:0.95 trên val sau mỗi epoch. Đây là cấu hình khuyến nghị riêng của từng thư viện và được công bố như một khác biệt, không coi là yếu tố thí nghiệm.

## 3.4 Giao thức đánh giá và chọn mô hình

### 3.4.1 Bộ đánh giá thống nhất

Mọi mô hình, thuộc bất kỳ họ nào, đều được chấm bằng cùng chương trình `ml/evaluate.py`: mô hình được nạp qua cùng lớp engine của ứng dụng, chạy trên tập ảnh của split cần đánh giá với ngưỡng tin cậy 0,001, IoU của NMS 0,7, tối đa 300 phát hiện mỗi ảnh; toạ độ quy về ảnh gốc rồi chấm bằng pycocotools trên tệp nhãn COCO dùng chung. Kết quả gồm mAP@0.5:0.95, mAP@0.5, mAP@0.75, AP theo kích thước, AP từng lớp, đường precision–recall và ngưỡng vận hành. Số đo do thư viện huấn luyện tự ghi trong quá trình huấn luyện chỉ dùng để dừng sớm, không dùng để so sánh giữa các họ.

Ngưỡng vận hành của mỗi mô hình được chọn bằng cách quét ngưỡng tin cậy từ 0,05 đến 0,95 bước 0,05 trên **val**, ghép dự đoán với nhãn cùng lớp ở IoU 0,5, tính precision, recall, F1 gộp trên mọi hộp, và lấy ngưỡng cho F1 cao nhất.

### 3.4.2 Quy tắc chọn mô hình và dùng tập kiểm tra

Mô hình khuyến nghị (mặc định của ứng dụng) được chọn tự động theo quy tắc: chỉ xét các mô hình do đề tài huấn luyện với cách chia theo cảnh; lấy mô hình có mAP@0.5:0.95 trên val cao nhất; khi đã có số đo tốc độ thì chỉ xét mô hình đạt từ 30 FPS trên GPU với batch 1; nếu hai mô hình chênh nhau dưới 0,01 thì không kết luận mô hình nào hơn và ưu tiên mô hình nhỏ hơn. Sau khi chốt lựa chọn mới chạy tập test, mỗi mô hình một lần, và **không** đổi lựa chọn theo kết quả test. Chương trình đánh giá từ chối chạy lại test nếu tệp kết quả đã tồn tại, trừ khi có cờ bắt buộc.

### 3.4.3 Mô hình tham chiếu bên ngoài

Để tận dụng mô hình công khai đã huấn luyện sẵn trên chính VNTS, đề tài tích hợp mô hình YOLO11m từ notebook Kaggle của tác giả duchung03 [@kaggle_duchung] dưới mã X01. Theo tệp `args.yaml` của tác giả, mô hình được tinh chỉnh từ yolo11m.pt trong 70 epoch, ảnh 640. Mô hình này được huấn luyện theo cách chia của tác giả gốc; đối chiếu với danh sách chia đi kèm bộ dữ liệu, **487/622 ảnh test của đề tài (78,3%) nằm trong tập huấn luyện** của cách chia đó. Vì vậy X01 được gắn nhãn "tham chiếu – không so sánh công bằng", vẫn đi qua cùng bộ đánh giá, nhưng không tham gia xếp hạng và không được chọn làm mô hình khuyến nghị.

### 3.4.4 Giao thức đo tốc độ

Chương trình `ml/benchmark.py` đo thời gian đầu-cuối của một lần gọi engine (tiền xử lý, mạng, hậu xử lý) trên 200 ảnh đầu tiên của val đã nạp sẵn vào bộ nhớ, batch 1, đúng kích thước ảnh của mô hình, sau 10 lần chạy khởi động; báo cáo trung bình, p50, p95, FPS, kích thước tệp, trên GPU và CPU, cho bản PyTorch và các bản xuất ONNX, OpenVINO, TensorRT. Định dạng không chạy được trên máy phải được ghi rõ lý do thay vì bỏ trống.

## 3.5 Thiết kế hệ thống phần mềm

### 3.5.1 Yêu cầu chức năng

Ứng dụng có hai vai trò: **người dùng** (đăng ký tự do) và **quản trị viên**. Các yêu cầu được chia vào 8 mô-đun nghiệp vụ ([[t:modules]]); mỗi yêu cầu có mã định danh và tiêu chí nghiệm thu, dùng để truy vết sang bộ kiểm thử.

TABLE[t:modules]: Các mô-đun nghiệp vụ của ứng dụng VN-TSR | docs/01_requirements.md | 2.6,6.4,2.2
| Mô-đun | Chức năng chính | Quyền |
| MOD-01 Tài khoản | Đăng ký, đăng nhập JWT; quản trị khoá/mở tài khoản, đổi vai trò; nhật ký thao tác nhạy cảm | Khách, quản trị |
| MOD-02 Danh mục biển | Tra cứu, lọc 52 lớp theo nhóm; chi tiết biển kèm số mẫu trong dữ liệu | Mọi người |
| MOD-03 Nhận diện ảnh | Tải ảnh, chọn mô hình và ngưỡng; hộp, nhãn, độ tin cậy; cờ "cần kiểm tra" và phản hồi đúng/sai | Đã đăng nhập |
| MOD-04 So sánh kiến trúc | Chạy 2–4 mô hình trên cùng một ảnh, đối chiếu từng biển | Đã đăng nhập |
| MOD-05 Thời gian thực | Nhận diện khung hình webcam qua WebSocket, hiển thị FPS | Đã đăng nhập |
| MOD-06 Lịch sử, thống kê | Lọc, xem lại, xoá, xuất CSV lịch sử; thống kê theo ngày, mô hình, lớp | Chủ sở hữu, quản trị |
| MOD-07 Kết quả nghiên cứu | Bảng xếp hạng, biểu đồ, kết quả theo lớp, kiểm chứng giả thuyết, đọc trực tiếp từ tệp kết quả | Đã đăng nhập |
| MOD-08 Quản trị mô hình | Bật/tắt mô hình, đặt mô hình mặc định | Quản trị |

### 3.5.2 Kiến trúc phần mềm

Hệ thống được thiết kế dạng **khối đơn chạy trên một máy** (single-machine monolith): một tiến trình FastAPI phục vụ API REST, WebSocket và bản build tĩnh của giao diện React [@fastapi]; dữ liệu nghiệp vụ lưu trong SQLite qua SQLAlchemy 2.0 [@sqlalchemy]; suy luận chạy trong cùng tiến trình. Lựa chọn này phù hợp mục tiêu trình diễn trên một máy tính xách tay, không cần máy chủ cơ sở dữ liệu riêng và chạy được khi không có Internet. Các quyết định kiến trúc được ghi lại dưới dạng bản ghi quyết định (ADR) kèm phương án đã loại.

Backend tổ chức theo lớp: router nhận yêu cầu và kiểm tra quyền, schema kiểm tra dữ liệu vào, service chứa quy tắc nghiệp vụ và transaction, repository truy cập dữ liệu. Ba điểm thiết kế đáng chú ý:

- **Bộ đệm engine**: giữ tối đa 4 mô hình trong bộ nhớ (bằng số mô hình tối đa khi so sánh), loại mô hình ít dùng nhất và giải phóng bộ nhớ GPU; một khoá bảo đảm mỗi thời điểm chỉ một suy luận chạy trên GPU.
- **Suy luận không chặn**: thao tác suy luận chạy trong thread pool để không chặn vòng lặp sự kiện của máy chủ.
- **Đồng bộ danh mục mô hình**: tệp `registry.json` do chương trình báo cáo sinh ra là nguồn sự thật về các mô hình; khi tệp thay đổi, backend tự đồng bộ bảng trạng thái mô hình và đặt mô hình khuyến nghị làm mặc định nếu chưa có.

### 3.5.3 Luồng xử lý nhận diện và quy tắc nghiệp vụ

[[f:seq]] mô tả luồng xử lý của yêu cầu nhận diện ảnh. Sau khi có kết quả, dịch vụ gắn mã biển, tên tiếng Việt và nhóm từ danh mục, rồi áp dụng quy tắc tin cậy: biển có điểm dưới 0,60 được gắn cờ `trusted = false`, và lượt nhận diện có ít nhất một biển như vậy chuyển sang trạng thái "cần kiểm tra". Người dùng phản hồi đúng/sai cho từng biển; khi mọi biển chưa tin cậy đã có phản hồi, lượt chuyển sang "đã kiểm tra". Cơ chế này biến điểm tin cậy của mô hình thành một quy tắc nghiệp vụ có người duyệt, đồng thời thu thập phản hồi phục vụ cải thiện mô hình về sau.

FIG[f:seq]: diag/d_seq.png | Biểu đồ tuần tự của yêu cầu nhận diện ảnh | Tác giả thiết kế | 15.0

Với chức năng so sánh, dịch vụ chạy lần lượt từng mô hình trên cùng một ảnh đã giải mã và lưu mỗi mô hình một lượt có chung mã nhóm; một mô hình lỗi được báo riêng trong danh sách lỗi mà không làm hỏng kết quả của các mô hình còn lại. Với chức năng thời gian thực, trình duyệt gửi khung hình JPEG qua WebSocket và nhận lại kết quả từng khung; khung hình không được lưu, trừ khi người dùng bấm lưu.

### 3.5.4 Cơ sở dữ liệu

Cơ sở dữ liệu gồm năm bảng ([[f:erd]]): `users` lưu tài khoản và vai trò, mật khẩu băm bằng bcrypt; `detection_runs` lưu mỗi lượt nhận diện với mô hình, phiên bản mô hình (mã thực nghiệm kèm 8 ký tự đầu của `data_hash`), tham số, độ trễ và trạng thái duyệt; `detection_items` lưu từng biển phát hiện với toạ độ, điểm, cờ tin cậy và phản hồi; `model_settings` lưu trạng thái bật/tắt và mặc định của mô hình; `audit_logs` lưu nhật ký thao tác nhạy cảm. Ràng buộc nghiệp vụ được đặt ở cả cơ sở dữ liệu (khoá ngoại, ràng buộc CHECK cho các giá trị liệt kê) và tầng service (luôn có đúng một mô hình mặc định đang bật).

FIG[f:erd]: diag/d_erd.png | Lược đồ quan hệ thực thể của cơ sở dữ liệu | Tác giả thiết kế, đối chiếu mã backend/app/models | 17.0 | h

### 3.5.5 Bảo mật và phân quyền

Quyền được kiểm tra ở máy chủ cho mọi API, giao diện chỉ ẩn hiện cho tiện. Người dùng chỉ đọc và xoá được lịch sử của mình; quản trị viên xem được toàn bộ. Tệp tải lên bị giới hạn 10 MB, loại ảnh được xác định bằng nội dung thật chứ không theo phần mở rộng, tên tệp do máy chủ sinh. Token JWT có thời hạn; tài khoản bị khoá mất hiệu lực token ngay. Khi chạy ở chế độ production, ứng dụng từ chối khởi động nếu khoá bí mật hoặc mật khẩu khởi tạo còn là giá trị mặc định hay quá ngắn. Nhật ký truy cập ghi mã yêu cầu, thời gian xử lý và mô hình, không ghi mật khẩu, token hay nội dung ảnh.

### 3.5.6 Công nghệ sử dụng

[[t:tech]] liệt kê các công nghệ chính và phiên bản được ghim trong tệp phụ thuộc của dự án.

TABLE[t:tech]: Công nghệ và phiên bản sử dụng | requirements.txt, frontend/package.json | 3,6,3
| Thành phần | Công nghệ | Phiên bản |
| Học sâu | PyTorch, torchvision (CUDA 12.4) [@pytorch_prev] | 2.6.0, 0.21.0 |
| Huấn luyện, xuất mô hình | Ultralytics [@ul_license] | 8.4.115 |
| Đánh giá | pycocotools | 2.0.11 |
| Suy luận tối ưu | ONNX Runtime GPU, OpenVINO | 1.27.0, 2026.1.0 |
| Backend | FastAPI, Uvicorn, SQLAlchemy, Pydantic, PyJWT, bcrypt | 0.115.6, 0.34.0, 2.0.36, 2.10.4, 2.9.0, 5.0.0 |
| Cơ sở dữ liệu | SQLite | đi kèm Python 3.11.9 |
| Frontend | React, React Router, TanStack Query, Recharts, Tailwind CSS, TypeScript | 18.3, 6.28, 5.62, 2.15, 3.4, 5.7 |
| Công cụ build | Vite [@vite] | 5.4 |
| Kiểm thử | pytest, Playwright, ruff | 9.0.3, 1.62.0, 0.16.4 |

Về giấy phép, Ultralytics phát hành theo AGPL-3.0 hoặc giấy phép doanh nghiệp; AGPL-3.0 bao trùm cả mô hình huấn luyện ra, phù hợp mục đích học thuật nhưng nếu thương mại hoá mà không công bố mã nguồn thì cần giấy phép doanh nghiệp [@ul_license]. Ứng dụng và tài liệu đều ghi nguồn bộ dữ liệu VNTS và giấy phép tương ứng.

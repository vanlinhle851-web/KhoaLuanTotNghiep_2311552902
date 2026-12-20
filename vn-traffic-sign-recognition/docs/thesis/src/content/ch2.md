# CHƯƠNG 2. CƠ SỞ LÝ LUẬN VÀ NGHIÊN CỨU LIÊN QUAN

## 2.1 Bài toán phát hiện đối tượng

### 2.1.1 Phát biểu bài toán

Phát hiện đối tượng (object detection) là bài toán nhận vào một ảnh và trả về một tập các phát hiện, mỗi phát hiện gồm một hộp bao (bounding box) chỉ vị trí đối tượng, một nhãn lớp và một điểm tin cậy. Khác với phân loại ảnh (cả ảnh một nhãn), số đối tượng trong ảnh không biết trước và có thể bằng không. Với biển báo giao thông, đầu vào là ảnh từ camera hành trình, đầu ra là danh sách các biển kèm mã biển (ví dụ P.130) và độ tin cậy.

Có hai cách tổ chức hệ thống nhận diện biển báo. Cách thứ nhất tách làm hai bước: một bộ phát hiện "có biển hay không" rồi một mạng phân loại xác định loại biển. Cách thứ hai dùng một bộ phát hiện đa lớp làm cả hai việc trong một lần suy luận. Đề tài chọn cách thứ hai vì chỉ cần một mô hình, không cộng dồn lỗi giữa hai bước, và tất cả các kiến trúc hiện đại đều hỗ trợ sẵn.

### 2.1.2 Hộp bao và độ đo IoU

Hộp bao thường được biểu diễn bằng toạ độ góc trên trái và góc dưới phải (x1, y1, x2, y2), hoặc bằng tâm và kích thước (xc, yc, w, h) chuẩn hoá về đoạn [0, 1] như định dạng nhãn YOLO. Mức trùng khớp giữa hộp dự đoán *A* và hộp thật *B* được đo bằng tỉ lệ giao trên hợp (Intersection over Union, IoU):

EQ: *IoU*(*A*, *B*) = *S*(*A* ∩ *B*) / *S*(*A* ∪ *B*) | (2.1)

trong đó *S*(·) là diện tích. IoU nằm trong đoạn [0, 1]. Một dự đoán được coi là đúng (true positive, TP) khi cùng lớp với một hộp thật chưa được ghép và có IoU với hộp đó không nhỏ hơn một ngưỡng, thường là 0,5. Dự đoán không ghép được là dương tính giả (false positive, FP); hộp thật không được ghép là âm tính giả (false negative, FN).

### 2.1.3 Loại bỏ hộp trùng NMS

Phần lớn bộ phát hiện sinh ra nhiều hộp chồng lên cùng một đối tượng. Thuật toán loại bỏ không cực đại (Non-Maximum Suppression, NMS) sắp các hộp theo điểm tin cậy giảm dần, giữ hộp điểm cao nhất rồi loại mọi hộp cùng lớp có IoU với nó vượt ngưỡng (đề tài dùng 0,7 khi đánh giá), lặp lại với các hộp còn lại. NMS là bước hậu xử lý tuần tự, tốn thời gian khi số hộp lớn; vì vậy một số kiến trúc mới như DETR [@detr] và YOLO26 [@yolo26] thiết kế đầu ra "một đối tượng một dự đoán" để bỏ hẳn bước này.

## 2.2 Mạng tích chập, kim tự tháp đặc trưng và học chuyển giao

Mạng nơ-ron tích chập (Convolutional Neural Network, CNN) trích đặc trưng ảnh qua nhiều tầng tích chập; càng vào sâu, bản đồ đặc trưng càng nhỏ (bước 8, 16, 32 so với ảnh gốc) nhưng mang thông tin ngữ nghĩa càng cao. Phần trích đặc trưng này gọi là **backbone**. Vấn đề với vật thể nhỏ như biển báo ở xa là sau vài lần giảm kích thước, một biển cạnh 16 pixel chỉ còn chưa tới một ô trên bản đồ bước 32.

Mạng kim tự tháp đặc trưng (Feature Pyramid Network, FPN) [@fpn] giải quyết vấn đề này bằng một nhánh từ trên xuống, cộng đặc trưng ngữ nghĩa của tầng sâu vào bản đồ độ phân giải cao của tầng nông, để dự đoán ở nhiều tỉ lệ. Các biến thể như PAN thêm nhánh từ dưới lên. Phần kết hợp đặc trưng này gọi là **neck**, phần sinh ra hộp và lớp gọi là **head**.

Học chuyển giao (transfer learning) khởi tạo mạng bằng trọng số đã huấn luyện trên một bộ dữ liệu lớn, ở đây là COCO gồm 80 lớp đối tượng thông dụng [@coco], rồi tinh chỉnh toàn bộ mạng trên dữ liệu đích. Đầu phân loại được khởi tạo lại cho số lớp mới (52 lớp biển báo). Với tập huấn luyện chỉ khoảng 2.000 ảnh, học chuyển giao là điều kiện cần để mạng hội tụ trong ngân sách thời gian hợp lý.

## 2.3 Các họ kiến trúc phát hiện đối tượng

[[f:families]] minh hoạ ba họ kiến trúc mà đề tài khảo sát. Phần này trình bày ý tưởng chính của từng họ ở mức cần thiết cho việc thiết kế thực nghiệm.

FIG[f:families]: diag/d_families.png | Ba họ kiến trúc phát hiện đối tượng được khảo sát | Tác giả tổng hợp từ [@yolov8, @frcnn, @rtdetr] | 15.0

### 2.3.1 Họ một giai đoạn: YOLOv8, YOLO11, YOLO26

YOLO (You Only Look Once) [@yolo] coi phát hiện đối tượng là một bài toán hồi quy duy nhất: mạng nhìn ảnh một lần và dự đoán trực tiếp hộp cùng lớp trên lưới đặc trưng. Cách tiếp cận này cho tốc độ cao và đã phát triển qua nhiều thế hệ.

**YOLOv8** [@yolov8] (Ultralytics, 2023) dùng backbone gồm các khối C2f và khối gộp đặc trưng đa tỉ lệ SPPF, neck dạng FPN/PAN, và đầu dự đoán tách rời (decoupled), không dùng hộp neo (anchor-free), dự đoán ở ba tỉ lệ bước 8, 16 và 32. Mỗi kiến trúc có nhiều cỡ (n, s, m, l, x) khác nhau về độ sâu và độ rộng.

**YOLO11** [@yolo11] (2024) giữ khung tổng thể của YOLOv8 nhưng thay khối C2f bằng C3k2 và thêm khối C2PSA có cơ chế chú ý (attention) sau SPPF. Theo số liệu nhà phát triển công bố trên COCO, YOLO11n đạt mAP cao hơn YOLOv8n với ít tham số hơn ([[t:coco]]).

**YOLO26** [@yolo26] (2026) hướng tới suy luận đầu-cuối: cấu hình mô hình bật chế độ `end2end` và bỏ thành phần phân phối biên DFL (`reg_max: 1`), nhờ đó đầu ra một-một không cần NMS; tài liệu của nhà phát triển nêu thêm các kỹ thuật ProgLoss và STAL nhằm cải thiện đối tượng nhỏ [@ul_docs].

### 2.3.2 Họ hai giai đoạn: Faster R-CNN

Faster R-CNN [@frcnn] tách quá trình thành hai giai đoạn. Giai đoạn một, mạng đề xuất vùng (Region Proposal Network, RPN) quét bản đồ đặc trưng và đề xuất các vùng có khả năng chứa đối tượng. Giai đoạn hai cắt đặc trưng của từng vùng (RoI Align) và đưa qua đầu phân loại, hồi quy để tinh chỉnh hộp. Kiến trúc này là mốc so sánh kinh điển, thường chính xác về định vị nhưng chậm hơn họ một giai đoạn. Đề tài dùng bản cài đặt trong torchvision với backbone nhẹ MobileNetV3-Large [@mobilenetv3] kết hợp FPN, có trọng số huấn luyện sẵn trên COCO [@tv_frcnn].

### 2.3.3 Họ Transformer: DETR và RT-DETR

DETR [@detr] coi phát hiện đối tượng là bài toán dự đoán tập hợp: một bộ giải mã Transformer nhận một số cố định "truy vấn đối tượng" và mỗi truy vấn trả về tối đa một đối tượng; khi huấn luyện, dự đoán được ghép một-một với nhãn thật bằng thuật toán Hungary. Nhờ đó không cần NMS, nhưng DETR gốc hội tụ chậm và nặng. RT-DETR [@rtdetr] cải tiến để đạt thời gian thực: backbone CNN, bộ mã hoá lai chỉ áp dụng chú ý trong một tỉ lệ (AIFI) rồi kết hợp đa tỉ lệ bằng tích chập, và cơ chế chọn truy vấn ban đầu theo chất lượng dự đoán. Ultralytics cung cấp bản RT-DETR-L và RT-DETR-X dùng chung giao diện huấn luyện với YOLO [@ul_rtdetr].

### 2.3.4 So sánh các họ kiến trúc

[[t:families]] tóm tắt đặc điểm của ba họ đối với bài toán biển báo, [[t:coco]] liệt kê số liệu do nhà phát triển công bố trên COCO cho các mô hình ứng viên. Các con số trong [[t:coco]] chỉ dùng để ước lượng tương quan quy mô và chi phí, không phải kết quả của đề tài.

TABLE[t:families]: So sánh ba họ kiến trúc phát hiện đối tượng | Tác giả tổng hợp từ [@yolo, @frcnn, @fpn, @detr, @rtdetr] | 2.2,3.4,2.6,3.2
| Họ | Ý tưởng chính | Ưu điểm | Hạn chế với bài toán biển báo |
| Một giai đoạn (YOLO) | Dự đoán hộp và lớp trực tiếp trên lưới đặc trưng đa tỉ lệ | Nhanh, nhẹ; công cụ huấn luyện và xuất mô hình hoàn chỉnh | Biển rất nhỏ dễ mất ở tầng đặc trưng bước lớn |
| Hai giai đoạn (Faster R-CNN) | Đề xuất vùng rồi phân loại, hồi quy trên từng vùng | Ổn định, là mốc so sánh kinh điển | Chậm hơn; backbone nhẹ làm giảm độ chính xác |
| Transformer (RT-DETR) | Truy vấn đối tượng và cơ chế chú ý, ghép một-một | Ngữ cảnh toàn cục, không cần NMS | Tốn bộ nhớ và tính toán; hội tụ chậm hơn khi dữ liệu ít |

TABLE[t:coco]: Số liệu trên COCO do nhà phát triển công bố cho các mô hình ứng viên | [@yolov8, @yolo11, @yolo26, @ul_docs, @ul_rtdetr, @tv_frcnn] | 4,2,2.2,4
| Mô hình | mAP@0.5:0.95 trên COCO | Số tham số (triệu) | Ghi chú |
| YOLOv8n | 37,3 | 3,2 | Mô hình cơ sở của đề tài |
| YOLOv8s | 44,9 | 11,2 | |
| YOLO11n | 39,5 | 2,6 | |
| YOLO11s | 47,0 | 9,4 | |
| YOLO26n | 40,9 | 2,4 | Đầu ra đầu-cuối: 40,1 |
| RT-DETR-L | 53,0 | — | Chưa ghi nhận số tham số |
| Faster R-CNN MobileNetV3-L FPN | 32,8 | 19,4 | Bản torchvision |

## 2.4 Hàm mất mát và huấn luyện

Mỗi họ kiến trúc tối ưu một tổ hợp hàm mất mát riêng. Với YOLOv8 và YOLO11, mất mát hộp gồm CIoU và DFL, mất mát lớp là entropy chéo nhị phân (BCE), các dự đoán được gán cho nhãn thật theo chiến lược "task-aligned" kết hợp điểm lớp và IoU. Thành phần CIoU bổ sung cho IoU khoảng cách tâm và độ lệch tỉ lệ cạnh:

EQ: *L*_{CIoU} = 1 − *IoU* + *ρ*²(*b*, *b*^{gt}) / *c*² + *α*·*v* | (2.2)

trong đó *ρ* là khoảng cách Euclid giữa tâm hộp dự đoán *b* và hộp thật *b*^{gt}, *c* là đường chéo của hộp nhỏ nhất bao cả hai hộp, *v* đo độ lệch tỉ lệ cạnh và *α* là hệ số cân bằng. Trọng số mặc định của các thành phần trong Ultralytics là hộp 7,5, lớp 0,5, DFL 1,5 [@ul_docs].

RT-DETR dùng ghép cặp Hungary, mất mát lớp dạng varifocal và mất mát hộp L1 cộng GIoU. Faster R-CNN dùng BCE và smooth L1 cho RPN, entropy chéo và smooth L1 cho đầu RoI. Vì các họ dùng mất mát, trình tối ưu và lịch học khác nhau theo khuyến nghị của từng thư viện, đề tài không so sánh giá trị mất mát giữa các họ, mà chỉ so sánh trên cùng một bộ đo đầu ra (mục 2.5).

## 2.5 Các độ đo đánh giá

### 2.5.1 Precision, Recall và F1

Tại một ngưỡng tin cậy cho trước, độ chính xác (precision), độ phủ (recall) và F1 được tính từ số TP, FP, FN:

EQ: *P* = *TP* / (*TP* + *FP*),   *R* = *TP* / (*TP* + *FN*),   *F*1 = 2*PR* / (*P* + *R*) | (2.3)

Precision cho biết trong các biển mô hình báo có bao nhiêu biển đúng; recall cho biết trong các biển có thật, mô hình tìm ra được bao nhiêu. Hạ ngưỡng tin cậy thường làm recall tăng và precision giảm. Đề tài chọn **ngưỡng vận hành** của mỗi mô hình là ngưỡng cho F1 cao nhất trên tập kiểm định; đây là ngưỡng mặc định khi chạy trong ứng dụng.

### 2.5.2 AP và mAP theo chuẩn COCO

Độ chính xác trung bình (Average Precision, AP) của một lớp là diện tích dưới đường cong precision–recall khi quét ngưỡng tin cậy. Chuẩn COCO tính AP bằng nội suy tại 101 điểm recall cách đều. mAP là trung bình AP trên các lớp có mẫu:

EQ: *AP* = (1/101) Σ_{*r* ∈ {0; 0,01; …; 1}} *P*_{interp}(*r*),   *mAP* = (1/*K*) Σ_{*k*} *AP*_{k} | (2.4)

trong đó *P*_{interp}(*r*) là precision lớn nhất tại các mức recall không nhỏ hơn *r*, *K* là số lớp. **mAP@0.5** tính ở ngưỡng IoU 0,5; **mAP@0.5:0.95** lấy trung bình trên mười ngưỡng IoU từ 0,50 đến 0,95, bước 0,05, nên đòi hỏi hộp phải khớp chặt hơn. Đề tài dùng mAP@0.5:0.95 làm độ đo chính để xếp hạng mô hình, mAP@0.5 để đối chiếu với các công trình khác.

COCO còn tách AP theo kích thước đối tượng: **nhỏ** khi diện tích hộp dưới 32² pixel, **vừa** từ 32² đến 96², **lớn** trên 96² [@coco]. Đây là độ đo quan trọng với biển báo vì gần một nửa số biển trong dữ liệu là vật thể nhỏ (mục 3.2). Đề tài dùng thư viện pycocotools [@pycocotools] cho mọi mô hình để tránh khác biệt do mỗi thư viện tự cài đặt cách tính AP.

### 2.5.3 Độ đo hiệu năng triển khai

Ngoài độ chính xác, mô hình được đánh giá theo độ trễ một lần suy luận (bao gồm tiền xử lý, mạng và hậu xử lý), báo cáo ở trung vị p50 và phân vị p95; thông lượng FPS bằng 1000 chia cho độ trễ trung bình tính bằng mili giây; số tham số, khối lượng tính toán GFLOPs và kích thước tệp trọng số.

## 2.6 Tối ưu triển khai mô hình

Sau huấn luyện, mô hình PyTorch có thể được xuất sang các định dạng suy luận tối ưu. ONNX là định dạng trao đổi mở, chạy bằng ONNX Runtime với nhiều "execution provider" (CPU, CUDA, TensorRT, OpenVINO) [@onnxrt]. OpenVINO của Intel tối ưu suy luận trên CPU [@openvino]. TensorRT của NVIDIA biên dịch mô hình cho GPU cụ thể, hỗ trợ độ chính xác FP16 và INT8 [@tensorrt]. Giảm độ chính xác số học thường tăng tốc nhưng có thể làm giảm mAP, nên cần đo **mức giữ mAP** của bản xuất so với bản gốc. Ultralytics hỗ trợ xuất trực tiếp các định dạng này [@ul_docs].

## 2.7 Các nghiên cứu liên quan

### 2.7.1 Nhận diện biển báo trên thế giới

Tổng quan của Lim và cộng sự [@lim2023] cho thấy xu hướng chuyển từ phương pháp đặc trưng thủ công sang học sâu, và các bộ phát hiện một giai đoạn họ YOLO chiếm ưu thế nhờ tốc độ. Các công trình gần đây tập trung vào biển báo nhỏ: CSW-YOLO [@cswyolo] cải tiến YOLOv8 bằng các mô-đun chú ý và hàm mất mát cho mục tiêu nhỏ; YOLO-TS [@yolots] tối ưu trường tiếp nhận và kết hợp đặc trưng không neo để tăng độ chính xác mà vẫn giữ thời gian thực. Điểm chung là các cải tiến đều xây trên nền YOLO và nhấn mạnh khó khăn của biển kích thước nhỏ.

### 2.7.2 Nhận diện biển báo Việt Nam

[[t:related]] tóm tắt các công trình và nguồn công khai liên quan trực tiếp tới biển báo Việt Nam mà đề tài đã kiểm tra được.

TABLE[t:related]: Một số công trình và nguồn công khai về biển báo Việt Nam | [@cu2024, @tung2024, @kaggle_duchung, @kaggle_epoch] | 2.6,3,2.4,4
| Nguồn | Dữ liệu, mô hình | Kết quả công bố | Khác biệt so với đề tài |
| Cu và cs., 2024 [@cu2024] | 11.138 ảnh tự thu thập, 10 lớp biển nguy hiểm và cảnh báo; YOLOv5 | mAP@0.5 = 0,995; mAP@0.5:0.95 = 0,836 trên dữ liệu của tác giả | Một kiến trúc, 10 lớp, dữ liệu riêng |
| Tung và cs., 2024 [@tung2024] | Dữ liệu tự thu thập; YOLOv5 cải biên chạy trên Jetson | Khả thi thời gian thực trên thiết bị nhúng | Tập trung thiết bị nhúng, một kiến trúc |
| Notebook duchung03 [@kaggle_duchung] | VNTS; tác giả tinh chỉnh YOLO11m 70 epoch | mAP@0.5 = 0,988 trên tập kiểm định của tác giả | Chia theo ảnh; một kiến trúc |
| Notebook epochandchill [@kaggle_epoch] | VNTS; YOLO11s | Tiêu đề ghi mAP@50 = 0,98 | Chia theo ảnh; không có tệp trọng số |

Các công trình này cho thấy học sâu, đặc biệt là họ YOLO, đã được áp dụng thành công cho biển báo Việt Nam. Tuy nhiên, mỗi công trình dùng một bộ dữ liệu, một tập lớp và một cách chia riêng, thường chỉ một kiến trúc, nên không thể kết luận kiến trúc nào phù hợp hơn khi đặt trong cùng điều kiện.

## 2.8 Rò rỉ dữ liệu khi chia dữ liệu trích từ video

Rò rỉ dữ liệu (data leakage) xảy ra khi thông tin của tập kiểm tra lọt vào quá trình huấn luyện, làm số đo cao hơn khả năng thực sự của mô hình trên dữ liệu mới. Với dữ liệu trích từ video, các khung hình liên tiếp gần như giống hệt nhau. Nếu chia ngẫu nhiên theo từng ảnh, khung hình thứ *t* có thể nằm trong tập huấn luyện còn khung *t* + 1 nằm trong tập kiểm tra. Khi đó mô hình chỉ cần "nhớ" cảnh là đạt điểm cao.

Cách khắc phục là chia theo **nhóm**: gom các khung hình thuộc cùng một đoạn đường (một "cảnh") và đưa cả cảnh vào đúng một tập. Bộ VNTS không cung cấp thông tin cảnh, nên đề tài phải tự suy ra cảnh từ độ tương đồng giữa các khung liên tiếp (mục 3.2.3). Đề tài kiểm tra cách chia có sẵn đi kèm bộ dữ liệu và thấy 163/237 cảnh có khung hình nằm ở cả tập huấn luyện và tập kiểm tra của cách chia đó, tức đó là cách chia theo ảnh.

## 2.9 Khoảng trống nghiên cứu và định hướng giải pháp

Từ các phân tích trên, đề tài xác định năm khoảng trống:

1) Chưa có phép so sánh nhiều thế hệ YOLO (v8, 11, 26), một bộ phát hiện Transformer và một bộ phát hiện hai giai đoạn trên **cùng** một bộ dữ liệu công khai biển báo Việt Nam.
2) Chưa có cách chia dữ liệu chống rò rỉ cho VNTS và chưa có số đo định lượng về mức thổi phồng do chia theo ảnh.
3) Các con số công bố dùng bộ đo khác nhau (bộ đo tích hợp của từng thư viện), không đối chiếu trực tiếp được.
4) Thiếu số đo về đánh đổi độ chính xác, tốc độ, kích thước trên phần cứng phổ thông.
5) Thiếu một sản phẩm cho phép kiểm tra lại số liệu và so sánh các kiến trúc trên cùng một ảnh.

Định hướng giải pháp của đề tài là: (a) xây dựng pipeline dữ liệu chia theo cảnh có phân tầng lớp; (b) thiết kế ma trận thực nghiệm dạng cây, mỗi thực nghiệm đổi một yếu tố, kèm giả thuyết kiểm chứng được; (c) dùng một bộ đánh giá thống nhất pycocotools cho mọi họ kiến trúc; (d) xuất mô hình và đo độ trễ trên GPU 4 GB; (e) đưa toàn bộ mô hình và số liệu vào một ứng dụng web. Đề tài không đề xuất kiến trúc mạng mới; đóng góp nằm ở phương pháp so sánh có kiểm soát và ở hệ thống hoàn chỉnh. Chương 3 trình bày chi tiết thiết kế này.

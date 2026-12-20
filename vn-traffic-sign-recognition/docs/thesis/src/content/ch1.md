# CHƯƠNG 1. GIỚI THIỆU CHUNG VỀ ĐỀ TÀI

## 1.1 Bối cảnh và lý do chọn đề tài

### 1.1.1 Bối cảnh

Biển báo giao thông là kênh thông tin bắt buộc giữa cơ quan quản lý đường bộ và người tham gia giao thông. Ở Việt Nam, hình dạng, màu sắc, mã hiệu và ý nghĩa của từng biển được quy định trong Quy chuẩn kỹ thuật quốc gia về báo hiệu đường bộ, phiên bản hiện hành là QCVN 41:2024/BGTVT, có hiệu lực từ ngày 01/01/2025 [@qcvn41]. Hệ thống biển này có mã và kiểu dáng riêng, ví dụ biển "Cấm dừng và đỗ xe" (P.130) hay biển "Giới hạn tốc độ" (P.127) với nhiều mức tốc độ khác nhau, nên một mô hình huấn luyện trên dữ liệu biển báo của nước khác không thể dùng trực tiếp cho Việt Nam.

Trong khoảng mười năm gần đây, học sâu (Deep Learning) đã thay thế gần như hoàn toàn các phương pháp dựa trên đặc trưng thủ công (màu, hình dạng, HOG) trong bài toán nhận diện biển báo [@lim2023]. Các mô hình phát hiện đối tượng (object detection) hiện đại vừa xác định vị trí, vừa phân loại biển trong cùng một lần suy luận, và nhiều kiến trúc đã được đóng gói kèm trọng số huấn luyện sẵn trên bộ dữ liệu COCO, chỉ cần tinh chỉnh (fine-tune) trên dữ liệu của bài toán mới. Ở Việt Nam đã có các công trình áp dụng học sâu cho biển báo, chẳng hạn phát hiện nhóm biển nguy hiểm và cảnh báo [@cu2024] hay xây dựng mô-đun nhận diện biển báo [@tung2024]. Tuy vậy, các công trình này dùng bộ dữ liệu riêng, số lớp khác nhau, nên con số của chúng không so sánh trực tiếp với nhau được.

Bên cạnh các công bố khoa học, nhiều bài hướng dẫn công khai trên Kaggle đã huấn luyện mô hình YOLO trên bộ dữ liệu biển báo Việt Nam VNTS [@vnts] và báo cáo mAP@0.5 xấp xỉ 0,98 [@kaggle_epoch, @kaggle_duchung]. Khi kiểm tra kỹ dữ liệu, đề tài nhận thấy ảnh trong VNTS là các khung hình liên tiếp được trích từ video hành trình: hai khung kề nhau gần như giống hệt nhau. Nếu chia tập huấn luyện và tập kiểm tra ngẫu nhiên theo từng ảnh, các khung gần trùng sẽ nằm ở cả hai phía, mô hình được "kiểm tra" trên chính những gì nó đã thấy. Con số rất cao ở trên vì thế chưa phản ánh đúng khả năng nhận diện biển ở một đoạn đường mới.

### 1.1.2 Lý do chọn đề tài

Từ bối cảnh trên, đề tài được chọn vì ba lý do.

Thứ nhất, cần một **phép so sánh công bằng và trung thực** giữa nhiều kiến trúc học sâu cho biển báo Việt Nam: cùng dữ liệu, cùng cách chia chống rò rỉ, cùng bộ đo, cùng phần cứng. Không có điều kiện đó thì không thể trả lời câu hỏi thực tế "nên dùng kiến trúc nào".

Thứ hai, việc **tối ưu** không chỉ là đạt mAP cao nhất, mà là chọn được điểm cân bằng giữa độ chính xác, tốc độ và kích thước mô hình trên phần cứng phổ thông. Sinh viên thực hiện đề tài chỉ có một máy tính xách tay với GPU 4 GB VRAM, đây cũng là ràng buộc thường gặp khi triển khai thực tế.

Thứ ba, kết quả nghiên cứu cần được **đưa vào một sản phẩm dùng được**: một ứng dụng web cho phép tải ảnh, bật webcam, so sánh các kiến trúc trên cùng một ảnh, tra cứu biển báo và xem lại số liệu thực nghiệm. Sản phẩm vừa là minh chứng của khóa luận, vừa là công cụ học luật giao thông.

## 1.2 Mục tiêu nghiên cứu

Mục tiêu tổng quát của đề tài là xây dựng hệ thống nhận diện biển báo giao thông Việt Nam dựa trên các kiến trúc học sâu có sẵn, kèm bằng chứng thực nghiệm đáng tin cậy về việc kiến trúc và cấu hình nào phù hợp nhất với phần cứng phổ thông. Các mục tiêu cụ thể và cách đo được trình bày trong [[t:goals]].

TABLE[t:goals]: Mục tiêu cụ thể của đề tài và tiêu chí đo | Tác giả xây dựng | 1,6,6
| Mã | Mục tiêu | Đo bằng |
| G1 | So sánh công bằng nhiều kiến trúc phát hiện đối tượng trên cùng dữ liệu, cùng cách chia, cùng bộ đo | Bảng tổng hợp các thực nghiệm sinh tự động từ tệp kết quả |
| G2 | Kiểm chứng các giả thuyết về augmentation lật ngang (H1), kiến trúc và cỡ mô hình (H2), độ phân giải đầu vào (H3), cách chia dữ liệu (H4) | Chênh lệch của từng thực nghiệm so với thực nghiệm cha |
| G3 | Tối ưu triển khai và định lượng đánh đổi giữa độ chính xác, tốc độ, kích thước | Độ trễ p50/p95, FPS, kích thước tệp, mức giữ mAP sau khi xuất mô hình |
| G4 | Xây dựng ứng dụng web 8 mô-đun chạy bằng một lệnh, dùng mô hình và số liệu thật | Tiêu chí nghiệm thu của từng yêu cầu chức năng; bộ kiểm thử tự động |
| G5 | Mọi số liệu, hình ảnh trong khóa luận truy vết được tới tệp kết quả và cấu hình sinh ra nó | Mỗi bảng, hình ghi rõ tệp nguồn và mã băm dữ liệu |

## 1.3 Đối tượng nghiên cứu

Đối tượng nghiên cứu của đề tài gồm:

- **Các kiến trúc phát hiện đối tượng có sẵn** thuộc ba họ: mạng nơ-ron tích chập một giai đoạn (YOLOv8 [@yolov8], YOLO11 [@yolo11], YOLO26), mạng hai giai đoạn (Faster R-CNN với backbone MobileNetV3-Large và FPN) và mạng dựa trên Transformer (RT-DETR).
- **Bộ dữ liệu VNTS** (Vietnam Traffic Signs) [@vnts] gồm 3.216 ảnh, 8.334 hộp bao, 52 lớp biển báo, giấy phép CC BY-SA 4.0.
- **Phương pháp thực nghiệm và đánh giá**: cách chia dữ liệu chống rò rỉ cho dữ liệu trích từ video, bộ đánh giá thống nhất theo chuẩn COCO, quy tắc chọn mô hình trên tập kiểm định.
- **Ứng dụng web** sử dụng các mô hình đã huấn luyện: kiến trúc hệ thống, nghiệp vụ, phân quyền, lưu trữ lịch sử.

## 1.4 Phạm vi nghiên cứu

**Trong phạm vi** của đề tài:

- Phát hiện và phân loại 52 lớp biển báo có trong bộ VNTS trên ảnh tĩnh và luồng webcam.
- Tinh chỉnh các kiến trúc có sẵn từ trọng số huấn luyện sẵn chính thức (pretrained), không tự thiết kế mạng mới và không huấn luyện từ đầu. Đây là lựa chọn có chủ đích: tập huấn luyện chỉ có khoảng 2.000 ảnh, và đóng góp của đề tài nằm ở phép so sánh có kiểm soát, không ở kiến trúc mới.
- Huấn luyện và đo đạc trên một máy tính xách tay Windows 11 với GPU NVIDIA RTX 3050 Laptop 4 GB.
- Ứng dụng web 8 mô-đun với hai vai trò quản trị viên và người dùng, chạy trên một máy.

**Ngoài phạm vi** của đề tài:

- Thu thập, gán nhãn dữ liệu mới; nhận diện biển ngoài 52 lớp; đọc chữ trên biển.
- Dùng kết quả cho mục đích an toàn giao thông thực tế (hỗ trợ lái xe). Hệ thống chỉ phục vụ học thuật và minh hoạ.
- Theo dõi biển qua nhiều khung hình, ước lượng khoảng cách, triển khai trên thiết bị nhúng hoặc ứng dụng di động.

## 1.5 Phương pháp nghiên cứu

Đề tài kết hợp bốn phương pháp:

1) **Nghiên cứu tài liệu**: tổng hợp các công trình về phát hiện đối tượng và nhận diện biển báo, tài liệu chính thức của các thư viện, quy chuẩn biển báo; mọi nguồn đều được ghi lại và kiểm tra trước khi trích dẫn.
2) **Thực nghiệm có kiểm soát**: bắt đầu từ một mô hình cơ sở (baseline), mỗi thực nghiệm sau chỉ thay đổi một yếu tố so với thực nghiệm cha; seed cố định, mọi tham số nằm trong tệp cấu hình, mỗi lần chạy ghi lại môi trường, mã băm dữ liệu và thời lượng.
3) **Đánh giá định lượng thống nhất**: mọi mô hình, kể cả mô hình của bên thứ ba, đi qua cùng một lớp suy luận và cùng một bộ đánh giá pycocotools; chọn mô hình trên tập kiểm định, tập kiểm tra chỉ dùng một lần ở bước cuối.
4) **Phát triển phần mềm theo mô-đun**: phân tích yêu cầu có mã định danh, thiết kế kiến trúc và cơ sở dữ liệu, cài đặt theo từng mô-đun nghiệp vụ, kiểm thử tự động (đơn vị, API, đầu-cuối) và rà soát bảo mật.

## 1.6 Ý nghĩa khoa học và thực tiễn

Về mặt khoa học, đề tài cung cấp một bảng so sánh có kiểm soát giữa các kiến trúc phát hiện đối tượng trên dữ liệu biển báo Việt Nam, kèm phân tích theo lớp và theo kích thước biển. Đề tài cũng định lượng được mức "thổi phồng" kết quả khi chia dữ liệu video ngẫu nhiên theo ảnh, một sai sót phương pháp dễ gặp nhưng ít được đo trực tiếp. Quy trình chia dữ liệu theo cảnh có thể tái sử dụng cho các bộ dữ liệu trích từ video khác.

Về mặt thực tiễn, ứng dụng web cho phép người học luật giao thông tra cứu và nhận diện biển báo trên ảnh hoặc webcam, đồng thời cho phép giảng viên và hội đồng kiểm tra trực tiếp số liệu thực nghiệm, nguồn gốc từng mô hình. Toàn bộ hệ thống khởi động bằng một lệnh và chạy được khi không có Internet, phù hợp để trình diễn.

## 1.7 Bố cục khóa luận

Ngoài phần mở đầu, tài liệu tham khảo và phụ lục, khóa luận gồm 5 chương:

- **Chương 1. Giới thiệu chung về đề tài**: bối cảnh, lý do chọn đề tài, mục tiêu, đối tượng, phạm vi, phương pháp và ý nghĩa.
- **Chương 2. Cơ sở lý luận và nghiên cứu liên quan**: bài toán phát hiện đối tượng, các họ kiến trúc, độ đo đánh giá, các nghiên cứu về biển báo, vấn đề rò rỉ dữ liệu và định hướng giải pháp.
- **Chương 3. Mô hình lý thuyết và thiết kế giải pháp**: dữ liệu và cách chia chống rò rỉ, thiết kế ma trận thực nghiệm và giả thuyết, giao thức đánh giá, kiến trúc hệ thống và ứng dụng web.
- **Chương 4. Mô hình thực nghiệm, triển khai và đánh giá**: môi trường, kết quả các thực nghiệm, kiểm chứng giả thuyết, phân tích lỗi, sản phẩm và kiểm thử.
- **Chương 5. Kết luận và kiến nghị**: kết quả đạt được, đóng góp, hạn chế và hướng phát triển.

# CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1 Kết luận

Khóa luận đã xây dựng một quy trình so sánh mô hình phát hiện biển báo giao thông Việt Nam có kiểm soát: dữ liệu VNTS được kiểm tra chất lượng, chia theo cảnh để chống rò rỉ, phiên bản hoá bằng mã băm; các thực nghiệm được khai báo trong một tệp cấu hình, chạy bằng hàng đợi và chấm bằng cùng một bộ đánh giá chuẩn COCO. Trên tập kiểm định, mô hình YOLO11s với ảnh 640 px (E05) đạt kết quả tốt nhất với mAP@0.5:0.95 = 0,511 và mAP@0.5 = 0,673; mô hình YOLO11n với ảnh 960 px (E09) đạt 0,504 với chưa đến một phần ba số tham số. Thế hệ YOLO11 vượt YOLOv8 ở cả cỡ n và s, với ít tham số hơn.

Kết quả rõ nhất của đề tài là về phương pháp: cùng một mô hình, chia ngẫu nhiên theo ảnh cho mAP@0.5:0.95 cao hơn 0,268 so với chia theo cảnh, lớn gấp gần tám lần chênh lệch lớn nhất giữa các kiến trúc đã thử. Điều này cho thấy các con số khoảng 0,98 mAP@0.5 thường gặp trên bộ dữ liệu này phản ánh cách chia dữ liệu hơn là khả năng tổng quát hoá. Phân tích lỗi chỉ ra ba giới hạn chính của độ chính xác: biển nhỏ, lớp hiếm, và nhãn thiếu trong dữ liệu gốc.

Về sản phẩm, đề tài đã xây dựng ứng dụng web VN-TSR gồm 8 mô-đun, giao diện tiếng Việt, khởi động bằng một lệnh trong khoảng 10 giây, chạy được không cần Internet, cho phép nhận diện ảnh, nhận diện thời gian thực, so sánh nhiều mô hình trên cùng một ảnh và xem lại kết quả nghiên cứu đọc trực tiếp từ tệp kết quả thực nghiệm.

## 5.2 Mức độ hoàn thành mục tiêu

[[t:done]] đối chiếu kết quả với các mục tiêu đặt ra ở [[t:goals]].

TABLE[t:done]: Mức độ hoàn thành các mục tiêu của đề tài | Tác giả tổng hợp từ Chương 4 | 1,3.4,7.6
| Mã | Mức độ | Bằng chứng và phần còn thiếu |
| G1 | Hoàn thành một phần | 6 mô hình thuộc họ YOLO đã so sánh công bằng trên val. Chưa có RT-DETR-L (Transformer), Faster R-CNN (hai giai đoạn), YOLO26n; chưa chấm tập test |
| G2 | Hoàn thành một phần | H4 ủng hộ rõ; H2a, H2b ủng hộ; H2c, H3 ủng hộ một phần; H1 chưa kết luận do một seed. H2d, H2e, H2f chưa có dữ liệu |
| G3 | Chưa thực hiện | Mới có số đo chức năng trên CPU (khoảng 480–490 ms/ảnh với E04). Chưa xuất ONNX/OpenVINO, chưa đo p50/p95/FPS theo giao thức |
| G4 | Hoàn thành | 8 mô-đun chạy với mô hình thật; 186 kiểm thử tự động và 14 kiểm thử đầu-cuối đạt; độ phủ lõi 91,1%; khởi động một lệnh khoảng 10 s. Chưa triển khai lên máy chủ thật |
| G5 | Hoàn thành | Mọi bảng, hình ghi tệp nguồn; số liệu sinh tự động từ `summary.json`; dữ liệu có mã băm `83fba409…` |

## 5.3 Đóng góp của đề tài

Thứ nhất, đề tài cung cấp một **cách chia dữ liệu theo cảnh có kiểm chứng** cho bộ VNTS, kèm số đo định lượng về mức rò rỉ (số cặp ảnh gần trùng giữa các tập giảm từ 317 xuống 30 ở cặp train–val) và về mức thổi phồng chỉ số khi chia ngẫu nhiên. Thứ hai, đề tài đưa ra **bảng so sánh công bằng** giữa YOLOv8 và YOLO11 ở hai cỡ và hai độ phân giải trên biển báo Việt Nam, với chi phí tính toán đếm trên mô hình thật. Thứ ba, phân tích lỗi và kiểm tra mẫu cho thấy **chất lượng nhãn** của bộ dữ liệu là một yếu tố cần tính đến khi đọc mọi kết quả trên VNTS. Thứ tư, ứng dụng VN-TSR biến kết quả nghiên cứu thành công cụ có thể dùng và kiểm chứng trực quan, đặc biệt là chức năng so sánh nhiều kiến trúc trên cùng một ảnh.

## 5.4 Hạn chế

- Mới hoàn thành 7/11 thực nghiệm. Ba họ kiến trúc khác YOLO trong kế hoạch chưa chạy, nên phần so sánh "đa kiến trúc" hiện giới hạn trong họ một giai đoạn.
- Mọi kết luận dựa trên tập kiểm định; tập kiểm tra chưa được dùng. Mỗi cấu hình chỉ chạy một seed, nên các chênh lệch dưới 0,01 chưa thể kết luận.
- Chưa đo tốc độ suy luận theo giao thức và chưa thử tối ưu triển khai (ONNX, OpenVINO).
- Nhãn của bộ dữ liệu có thiếu sót và không nhất quán; một số lớp có rất ít mẫu hoặc phân bố lệch giữa các tập do ràng buộc chia theo cảnh.
- Phần phán định mẫu khi kiểm tra chất lượng nhãn được thực hiện với công cụ hỗ trợ và cần được kiểm tra lại thủ công.
- Phần cứng huấn luyện là máy tính xách tay GPU 4 GB, giới hạn cỡ batch, độ phân giải và số epoch.

## 5.5 Hướng phát triển

- Chạy nốt các thực nghiệm E06 (YOLO26n), E07 (RT-DETR-L), E08 (Faster R-CNN) và E10 (YOLO11s, ảnh 960) để hoàn thiện so sánh giữa các họ kiến trúc; sau đó chạy `ml.finalize` để chấm tập kiểm tra một lần, xuất ONNX/OpenVINO và đo độ trễ.
- Chạy lại các cấu hình chính với nhiều seed để có khoảng tin cậy cho các chênh lệch nhỏ, nhất là H1 và cặp E05–E09.
- Làm sạch nhãn: bổ sung biển thiếu nhãn được phát hiện qua phân tích lỗi, thống nhất quy ước gán nhãn, rồi đánh giá lại.
- Xử lý mất cân bằng lớp bằng lấy mẫu lại hoặc thu thập thêm ảnh cho các lớp hiếm, và thử các kỹ thuật dành cho vật thể nhỏ như cắt ảnh thành ô khi suy luận.
- Mở rộng ứng dụng: nhận diện trên video tải lên, theo dõi biển qua nhiều khung hình, và triển khai lên máy chủ theo tài liệu đã chuẩn bị.

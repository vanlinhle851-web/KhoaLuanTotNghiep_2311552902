# LỜI CẢM ƠN

Em xin gửi lời cảm ơn chân thành đến Ban Giám hiệu Trường Đại học Nguyễn Tất Thành và quý Thầy, Cô Khoa Công nghệ Thông tin đã truyền đạt kiến thức và tạo điều kiện để em được học tập, rèn luyện trong suốt những năm tháng ở trường.

Em xin bày tỏ lòng biết ơn sâu sắc đến {{[HỌC HÀM, HỌC VỊ, HỌ TÊN GVHD]}}, người đã trực tiếp hướng dẫn, định hướng phương pháp nghiên cứu và góp ý cho em trong suốt quá trình thực hiện khóa luận tốt nghiệp này.

Em cũng xin cảm ơn tác giả bộ dữ liệu Vietnam Traffic Signs trên Kaggle đã chia sẻ dữ liệu theo giấy phép CC BY-SA 4.0, và cộng đồng phát triển các thư viện mã nguồn mở Ultralytics, PyTorch, pycocotools, FastAPI, React mà đề tài đã sử dụng.

Cuối cùng, em xin cảm ơn gia đình và bạn bè đã luôn động viên, hỗ trợ em trong quá trình học tập và thực hiện đề tài.

Mặc dù đã cố gắng, khóa luận khó tránh khỏi thiếu sót. Em rất mong nhận được ý kiến đóng góp của quý Thầy, Cô để đề tài được hoàn thiện hơn.

Em xin chân thành cảm ơn!

TP. Hồ Chí Minh, ngày {{…}} tháng {{12}} năm {{2026}}
=====
# LỜI MỞ ĐẦU

Nhận diện biển báo giao thông là một bài toán quen thuộc của thị giác máy tính, đồng thời là thành phần của các hệ thống hỗ trợ người lái và ứng dụng học luật giao thông. Với biển báo Việt Nam, bài toán có những khó khăn riêng: hệ thống biển theo quy chuẩn quốc gia khác với các bộ dữ liệu nước ngoài, ảnh chụp từ camera hành trình có nhiều biển rất nhỏ, và số mẫu giữa các loại biển chênh lệch lớn.

Các công bố và bài hướng dẫn công khai về chủ đề này thường chỉ báo cáo một con số mAP cho một kiến trúc, với cách chia dữ liệu và bộ đo khác nhau, nên khó so sánh và khó kiểm chứng. Khi ảnh được trích từ video, cách chia ngẫu nhiên theo ảnh còn đưa những khung hình gần như giống hệt nhau vào cả tập huấn luyện và tập kiểm tra, làm kết quả cao hơn thực tế.

Xuất phát từ thực tế đó, khóa luận "Nghiên cứu tối ưu đa kiến trúc Deep Learning trong hệ thống nhận diện biển báo giao thông Việt Nam" đặt mục tiêu xây dựng một quy trình thực nghiệm thống nhất, chống rò rỉ dữ liệu và tái lập được, để so sánh công bằng các kiến trúc phát hiện đối tượng có sẵn trên cùng bộ dữ liệu biển báo Việt Nam, với phần cứng phổ thông (GPU laptop 4 GB). Các mô hình thu được được đưa vào một ứng dụng web hoàn chỉnh, trong đó mọi con số hiển thị đều truy vết được tới tệp kết quả của lần chạy sinh ra nó.

Khóa luận gồm 5 chương. Chương 1 giới thiệu đề tài. Chương 2 trình bày cơ sở lý thuyết và các nghiên cứu liên quan. Chương 3 trình bày mô hình lý thuyết và thiết kế giải pháp. Chương 4 trình bày thực nghiệm, kết quả, phân tích và sản phẩm. Chương 5 tổng kết, nêu hạn chế và hướng phát triển.

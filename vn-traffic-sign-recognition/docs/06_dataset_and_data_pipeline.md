# 06 · Bộ dữ liệu và pipeline dữ liệu

> Step 01 · Cập nhật: 2026-12-06 · Skill: `technical-research-verification` · Liên quan: [docs/05](05_ai_model_design.md), [docs/07](07_experiment_and_evaluation.md), [docs/14](14_security_privacy_and_responsible_ai.md)
>
> Mọi số liệu trong tài liệu này lấy từ `artifacts/reports/data/dataset_stats.json` (sinh bởi `python -m ml.prepare_data`, `data_hash = 83fba4093c346c2303ba40404e1740706cfd1405`) `[ĐÃ XÁC MINH]`, trừ chỗ ghi rõ nguồn khác.

## 1. Nguồn dữ liệu và quyền sử dụng

| Hạng mục | Giá trị |
| --- | --- |
| Tên | VNTS – Vietnam Traffic Signs |
| Nguồn | Kaggle `maitam/vietnamese-traffic-signs` ([R-25](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) |
| License | CC BY-SA 4.0 (ghi trong `ml/configs/dataset.yaml`; cần chụp lại mục License trên trang Kaggle làm minh chứng) |
| Dung lượng tải về | 793 MB (theo PIPELINE_STATE) |
| Vị trí bản gốc | `data/raw/vnts/` — **giữ nguyên, chỉ đọc**, để nộp kèm khóa luận; cấu hình trỏ tới `data/raw/vnts/archive` |
| Phiên bản xử lý | `vnts` `v1`, seed 42 |

Nghĩa vụ CC BY-SA 4.0 ([R-23](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)): ghi công tác giả, dẫn link license, nêu các thay đổi (dự án **chia lại** tập và sinh thêm annotation COCO), và phát hành phần phái sinh theo cùng license.

## 2. Định dạng và cấu trúc thư mục

```text
data/raw/vnts/archive/            # bản gốc, không sửa
├── images/                       # 3.216 ảnh JPG, tên là số thứ tự (0001.jpg ...)
├── labels/                       # nhãn YOLO cùng tên
├── classes.txt                   # 52 mã gốc (ví dụ "P.127*50")
├── classes_vie.txt, classes_en.txt
└── split_dataset/                # cách chia của tác giả: train_files.txt, test_files.txt

data/processed/vnts/              # sinh lại được bằng một lệnh
├── images/{train,val,test}/      # hardlink tới ảnh gốc (dự phòng: copy)
├── labels/{train,val,test}/
├── data.yaml                     # cấu hình dataset cho Ultralytics (đường dẫn tuyệt đối)
├── annotations_{train,val,test}.json   # COCO, dùng cho bộ đánh giá thống nhất
└── manifest.json                 # danh sách file + sha1 + cảnh + split + data_hash
```

## 3. Schema và quy ước

- **Nhãn YOLO**: mỗi dòng `class_id x_center y_center width height`, toạ độ chuẩn hoá [0, 1]. Ảnh không có biển có file nhãn rỗng.
- **COCO**: `image_id` = số trong tên file; `category_id` = `class_id` (0–51); `bbox` = `[x, y, w, h]` pixel; `area` = `w × h`.
- **Danh mục lớp**: `vntsr/data/signs.json` gồm `id`, `code`, `raw` (tên gốc trong `classes.txt`), `name_vi`, `name_en`, `group`, `group_name`, `description`. `prepare_data` **dừng** nếu `raw` không khớp `classes.txt`.
- **Mã biển** theo quy ước của bộ dữ liệu (ví dụ `P.127-50`, `S.505a-XM`, `B.8a`, `Camera`). Một số mã và tên có thể lệch với quy chuẩn hiện hành; đối chiếu với QCVN 41:2024/BGTVT ([R-24](03_research_and_references.md#5-danh-mục-tài-liệu-tham-khảo)) là việc **cần xác minh** trước khi viết Chương 2 `[CHƯA GIẢI QUYẾT]`. Mô tả trong catalog là diễn giải tóm lược, không thay thế văn bản quy chuẩn.

## 4. Thu thập và gán nhãn

Dữ liệu do tác giả bộ VNTS thu thập và gán nhãn; dự án **không** thu thập hay gán nhãn thêm. Quan sát từ dữ liệu: tên file tuần tự và các khung liền kề rất giống nhau, cho thấy ảnh được trích từ video hành trình `[GIẢ ĐỊNH]` (chưa tìm thấy mô tả chính thức của tác giả).

## 5. Kiểm tra chất lượng (đã chạy)

| Kiểm tra | Kết quả |
| --- | --- |
| Ảnh hỏng không mở được | 0 |
| Ảnh thiếu file nhãn | 0 |
| Lỗi nhãn (sai số cột, không parse được, `class_id` ngoài phạm vi, toạ độ ngoài [0, 1], kích thước ≤ 0) | 0 |
| Ảnh trùng tuyệt đối (cùng SHA-1) | 0 |
| Ảnh không có hộp nào | 25 (giữ lại làm mẫu âm) |
| Kích thước ảnh | 960×540: 2.364 · 1920×1080: 813 · 540×960: 39 |

Chưa kiểm tra: độ chính xác ngữ nghĩa của nhãn (gán nhầm lớp, hộp lệch). Đề xuất rà mẫu ngẫu nhiên 100 hộp và các lớp hiếm ở phần phân tích lỗi ([docs/07](07_experiment_and_evaluation.md#9-phân-tích-lỗi)) `[ĐỀ XUẤT]`.

## 6. Phân bố lớp và mất cân bằng

Tổng: **3.216 ảnh, 8.334 hộp, 52 lớp, 237 cảnh**.

| Nhóm (`group`) | Số lớp | Hộp | Tỉ lệ hộp | train | val | test |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Biển báo cấm (`cam`) | 23 | 5.147 | 61,8% | 3.195 | 826 | 1.126 |
| Biển nguy hiểm và cảnh báo (`nguy_hiem`) | 18 | 1.727 | 20,7% | 1.092 | 282 | 353 |
| Biển hiệu lệnh (`hieu_lenh`) | 4 | 798 | 9,6% | 484 | 196 | 118 |
| Biển chỉ dẫn (`chi_dan`) | 3 | 434 | 5,2% | 292 | 87 | 55 |
| Biển phụ (`phu`) | 3 | 190 | 2,3% | 116 | 39 | 35 |
| Biển thông tin khác (`khac`) | 1 | 38 | 0,5% | 13 | 1 | 24 |
| **Tổng** | 52 | 8.334 | 100% | 5.192 | 1.431 | 1.711 |

- Lớp nhiều nhất: P.130 (1.071 hộp); ít nhất: W.233 (3 hộp). Tỉ lệ chênh khoảng 357 lần.
- 13 lớp có dưới 30 hộp: W.233, W.246c, W.203b, P.124b1, W.202b, R.301e, W.205c, S.505a-XM, I.409, S.505a-XT-CT, W.239b, W.203c, P.124d.
- Phân bố lệch giữa các tập ở một số lớp do ràng buộc chia theo cảnh, ví dụ S.505a-XM (train 2 / val 16 / test 7), P.124d (6 / 10 / 13), W.221b (42 / 11 / 78).

Bảng đầy đủ 52 lớp (sinh tự động từ `dataset_stats.json`):

| id | Mã | Tên | Nhóm | Hộp | train | val | test |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: |
| 0 | W.224 | Đường người đi bộ cắt ngang | `nguy_hiem` | 312 | 188 | 63 | 61 |
| 1 | W.205c | Đường giao nhau (ngã ba bên phải) | `nguy_hiem` | 22 | 16 | 3 | 3 |
| 2 | P.102 | Cấm đi ngược chiều | `cam` | 470 | 269 | 84 | 117 |
| 3 | R.302a | Phải đi vòng sang bên phải | `hieu_lenh` | 454 | 264 | 87 | 103 |
| 4 | W.205a | Giao nhau với đường đồng cấp | `nguy_hiem` | 33 | 12 | 9 | 12 |
| 5 | W.207 | Giao nhau với đường không ưu tiên | `nguy_hiem` | 256 | 144 | 51 | 61 |
| 6 | W.201a | Chỗ ngoặt nguy hiểm vòng bên trái | `nguy_hiem` | 182 | 128 | 28 | 26 |
| 7 | P.123a | Cấm rẽ trái | `cam` | 247 | 162 | 56 | 29 |
| 8 | I.434a | Bến xe buýt | `chi_dan` | 213 | 137 | 54 | 22 |
| 9 | R.303 | Nơi giao nhau chạy theo vòng xuyến | `hieu_lenh` | 43 | 28 | 13 | 2 |
| 10 | P.130 | Cấm dừng và đỗ xe | `cam` | 1.071 | 670 | 148 | 253 |
| 11 | I.409 | Chỗ quay xe | `chi_dan` | 26 | 21 | 5 | 0 |
| 12 | R.415a | Biển gộp làn đường theo phương tiện | `hieu_lenh` | 280 | 171 | 96 | 13 |
| 13 | W.245a | Đi chậm | `nguy_hiem` | 372 | 226 | 69 | 77 |
| 14 | P.106a | Cấm xe tải | `cam` | 85 | 66 | 10 | 9 |
| 15 | W.203c | Đường bị thu hẹp về phía phải | `nguy_hiem` | 29 | 19 | 10 | 0 |
| 16 | P.117 | Giới hạn chiều cao | `cam` | 73 | 58 | 12 | 3 |
| 17 | P.124a | Cấm quay đầu | `cam` | 105 | 50 | 18 | 37 |
| 18 | P.107 | Cấm ô tô khách và ô tô tải | `cam` | 214 | 133 | 16 | 65 |
| 19 | P.124d | Cấm rẽ phải và quay đầu | `cam` | 29 | 6 | 10 | 13 |
| 20 | P.103a | Cấm ô tô | `cam` | 52 | 34 | 8 | 10 |
| 21 | W.203b | Đường bị thu hẹp về phía trái | `nguy_hiem` | 11 | 11 | 0 | 0 |
| 22 | W.221b | Gồ giảm tốc phía trước | `nguy_hiem` | 131 | 42 | 11 | 78 |
| 23 | P.111 | Cấm xe hai và ba bánh | `cam` | 465 | 271 | 52 | 142 |
| 24 | P.129 | Kiểm tra | `cam` | 56 | 19 | 0 | 37 |
| 25 | S.505a-XM | Chỉ dành cho xe máy | `phu` | 25 | 2 | 16 | 7 |
| 26 | W.246a | Chướng ngoại vật phía trước | `nguy_hiem` | 80 | 59 | 14 | 7 |
| 27 | W.225 | Trẻ em | `nguy_hiem` | 36 | 31 | 0 | 5 |
| 28 | S.505a-XT-CT | Xe tải và xe công | `phu` | 27 | 26 | 1 | 0 |
| 29 | P.104 | Cấm mô tô và xe máy | `cam` | 45 | 22 | 13 | 10 |
| 30 | S.505a-XT | Chỉ dành cho xe tải | `phu` | 138 | 88 | 22 | 28 |
| 31 | Camera | Đường có camera giám sát | `khac` | 38 | 13 | 1 | 24 |
| 32 | P.123b | Cấm rẽ phải | `cam` | 186 | 130 | 28 | 28 |
| 33 | W.202b | Nhiều chỗ ngoặt nguy hiểm liên tiếp, chỗ đầu tiên sang phải | `nguy_hiem` | 19 | 19 | 0 | 0 |
| 34 | B.8a | Cấm xe sơ-mi rơ-moóc | `cam` | 82 | 58 | 12 | 12 |
| 35 | P.137 | Cấm rẽ trái và phải | `cam` | 87 | 40 | 20 | 27 |
| 36 | P.139 | Cấm đi thẳng và rẽ phải | `cam` | 75 | 56 | 9 | 10 |
| 37 | W.205b | Đường giao nhau (ngã ba bên trái) | `nguy_hiem` | 47 | 32 | 9 | 6 |
| 38 | P.127-50 | Giới hạn tốc độ (50km/h) | `cam` | 189 | 169 | 8 | 12 |
| 39 | P.127-60 | Giới hạn tốc độ (60km/h) | `cam` | 459 | 237 | 138 | 84 |
| 40 | P.127-80 | Giới hạn tốc độ (80km/h) | `cam` | 210 | 143 | 37 | 30 |
| 41 | P.127-40 | Giới hạn tốc độ (40km/h) | `cam` | 275 | 126 | 51 | 98 |
| 42 | R.301e | Các xe chỉ được rẽ trái | `hieu_lenh` | 21 | 21 | 0 | 0 |
| 43 | W.239b | Chiều cao tĩnh không thực tế | `nguy_hiem` | 27 | 20 | 2 | 5 |
| 44 | W.233 | Nguy hiểm khác | `nguy_hiem` | 3 | 3 | 0 | 0 |
| 45 | I.407a | Đường một chiều | `chi_dan` | 195 | 134 | 28 | 33 |
| 46 | P.131a | Cấm đỗ xe | `cam` | 435 | 304 | 66 | 65 |
| 47 | P.124b1 | Cấm ô tô quay đầu xe (được rẽ trái) | `cam` | 16 | 16 | 0 | 0 |
| 48 | W.210 | Giao nhau với đường sắt có rào chắn | `nguy_hiem` | 41 | 40 | 1 | 0 |
| 49 | P.124c | Cấm rẽ trái và quay đầu xe | `cam` | 221 | 156 | 30 | 35 |
| 50 | W.201b | Chỗ ngoặt nguy hiểm vòng bên phải | `nguy_hiem` | 121 | 97 | 12 | 12 |
| 51 | W.246c | Chú ý chướng ngại vật – vòng tránh sang bên phải | `nguy_hiem` | 5 | 5 | 0 | 0 |

## 7. Phân bố kích thước hộp

"Cạnh quy đổi" = căn bậc hai của diện tích hộp, tính bằng pixel.

| Thống kê (độ phân giải gốc) | min | p5 | p25 | trung vị | p75 | p95 | max |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Cạnh quy đổi (px) | 6,3 | 13,0 | 23,0 | 34,0 | 55,0 | 112,9 | 355,6 |

| Nhóm kích thước (theo kích thước thật của từng ảnh) | Tỉ lệ hộp (`dataset_stats.json`, `box_size_share`) |
| --- | :---: |
| Nhỏ (< 32 px) | 46,7% |
| Trung bình (32–96 px) | 45,2% |
| Lớn (≥ 96 px) | 8,1% |

Ý nghĩa cho thiết kế: gần một nửa số biển là vật thể nhỏ ngay ở độ phân giải gốc. Khi ảnh bị co về imgsz 640 (ảnh 960×540 thành 640×360), mọi hộp nhỏ đi theo cùng tỉ lệ nên phần hộp dưới 32 px còn lớn hơn; tỉ lệ chính xác sau khi co **chưa có trong `dataset_stats.json`**, nên được bổ sung vào `ml/prepare_data.py` nếu cần trích dẫn `[ĐỀ XUẤT]`. Đây là cơ sở của giả thuyết H3 ([docs/05](05_ai_model_design.md#16-giả-thuyết-cần-thực-nghiệm)).

## 8. Chia train / validation / test và chống rò rỉ

> Ngoài cách chia chính dưới đây, dự án có một **biến thể chia ngẫu nhiên theo ảnh** (`ml/configs/dataset_random.yaml` → `data/processed/vnts_random`, `data_hash ec725bff…`, train 2.001 / val 598 / test 617 ảnh) được tạo **có chủ ý** để nghiên cứu rò rỉ ở thực nghiệm E11. Trên biến thể đó số cặp ảnh gần trùng giữa các tập là train~val 317, train~test 300, val~test 108 (`artifacts/reports/data_random/dataset_stats.json`). **Không** dùng biến thể này để huấn luyện hay kết luận về bất kỳ model nào khác; mọi số liệu trong tài liệu này, trừ khi ghi rõ, thuộc cách chia theo cảnh.

**Vấn đề:** khung hình liên tiếp gần như giống nhau; chia ngẫu nhiên theo ảnh sẽ đưa các khung gần trùng vào cả train và test.

**Cách làm** (trong `ml/prepare_data.py`, tham số ở `ml/configs/dataset.yaml`):

1. Sắp ảnh theo số thứ tự file; tính thumbnail xám 32×18.
2. **Cắt cảnh** khi chênh lệch tuyệt đối trung bình giữa hai thumbnail liên tiếp > 30, hoặc kích thước ảnh đổi, hoặc cảnh đã đủ 40 khung → 237 cảnh.
3. **Chia theo cảnh có phân tầng lớp** (xử lý lớp hiếm trước, gán cả cảnh vào tập đang thiếu lớp đó nhất), tỉ lệ mục tiêu 70 / 15 / 15, seed 42; có bước sửa cho lớp có từ 3 cảnh trở lên mà vắng mặt ở một tập.
4. Kiểm tra cặp ảnh gần trùng giữa các tập bằng dHash 8×8, ngưỡng Hamming ≤ 4.

**Kết quả:**

| Tập | Ảnh | Tỉ lệ ảnh | Hộp | Cảnh | Số lớp có mặt |
| --- | ---: | ---: | ---: | ---: | :---: |
| train | 2.016 | 62,7% | 5.192 | 135 | 52 / 52 |
| val | 578 | 18,0% | 1.431 | 56 | 44 / 52 |
| test | 622 | 19,3% | 1.711 | 46 | 42 / 52 |

- Tỉ lệ thực tế lệch mục tiêu 70 / 15 / 15 vì đơn vị chia là cảnh và ưu tiên phủ lớp.
- Lớp vắng ở **val** (8): W.203b, P.129, W.225, W.202b, R.301e, W.233, P.124b1, W.246c.
- Lớp vắng ở **test** (10): I.409, W.203c, W.203b, S.505a-XT-CT, W.202b, R.301e, W.233, P.124b1, W.210, W.246c.
- **Cặp gần trùng còn lại giữa các tập**: train~val 30, train~test 12, val~test 10. Đây là số cặp theo dHash, có thể gồm các cảnh khác nhau nhưng bố cục giống nhau; **cần rà bằng mắt** 12 cặp train~test trước khi chốt số liệu test `[CHƯA GIẢI QUYẾT]`.

**So với cách chia của tác giả bộ dữ liệu** `[ĐÃ XÁC MINH]` (kiểm tra ngày 2026-12-05): `split_dataset/` chứa 2.552 ảnh train và 639 ảnh test (tổng 3.191, ít hơn tổng số ảnh đúng 25). Trong 237 cảnh của dự án, 163 cảnh có khung hình nằm ở cả train và test của tác giả, tức cách chia đó là theo ảnh, không theo cảnh. Hệ quả cho mô hình tham chiếu: xem [docs/05](05_ai_model_design.md#6-mô-hình-tham-chiếu-bên-ngoài).

**Quy tắc sử dụng tập:** train để học; val để dừng sớm, chọn checkpoint, chọn siêu tham số và chọn model; test chỉ dùng **một lần** ở đánh giá cuối ([docs/07](07_experiment_and_evaluation.md#5-chia-tập-và-quy-tắc-dùng-tập-test)).

## 9. Tiền xử lý và augmentation

- Không có bước làm sạch nào sửa dữ liệu gốc (không cần: 0 lỗi).
- Tiền xử lý lúc huấn luyện do từng framework thực hiện (letterbox hoặc co giãn), xem [docs/05](05_ai_model_design.md#2-biểu-diễn-dữ-liệu).
- Augmentation: mặc định của Ultralytics (mosaic, HSV, tịnh tiến, co giãn, xoá ngẫu nhiên, RandAugment); **tắt lật ngang** từ E02; không lật dọc, không xoay. Với E08 (`ml/train_frcnn.py`): chỉ biến đổi màu (`ColorJitter`) và huấn luyện đa tỉ lệ, không lật ngang, không mosaic.
- Augmentation chỉ áp dụng cho train; val và test không augmentation.

## 10. Versioning, data lineage, validation

| Cơ chế | Hiện thực |
| --- | --- |
| Phiên bản dữ liệu | `manifest.json`: tên, phiên bản, nguồn, seed, cấu hình chia, danh sách file kèm `sha1`, `label_sha1`, `scene`, `split` |
| `data_hash` | SHA-1 trên chuỗi ghép (tên, split, sha1 ảnh, sha1 nhãn) của mọi file; ghi vào `run_meta.json` của từng run |
| Lineage | Kaggle → `data/raw/vnts/archive` → `prepare_data` + `dataset.yaml` → `data/processed/vnts` → run (`run_meta.json`) → báo cáo |
| Tái lập | Cùng dữ liệu gốc + cùng config + cùng seed phải cho cùng `data_hash` (TC-001) |
| Data test tự động `[ĐỀ XUẤT]` | Không cảnh nào thuộc hai tập; tổng ảnh = 3.216; train đủ 52 lớp; mọi `category_id` trong 0–51; hộp nằm trong ảnh (xem [docs/11](11_testing_strategy.md)) |

Lưu ý: `data.yaml` chứa **đường dẫn tuyệt đối** của máy hiện tại; chuyển máy phải chạy lại `prepare_data` (không sửa tay).

## 11. Xử lý dữ liệu thiếu, lỗi, không hợp lệ

| Trường hợp | Hành vi của `prepare_data` |
| --- | --- |
| Ảnh không mở được | Bỏ qua, ghi vào `validation.corrupt_images` |
| Thiếu file nhãn | Bỏ qua ảnh, ghi vào `validation.missing_label_files` |
| Dòng nhãn lỗi | Bỏ dòng đó, ghi vào `validation.label_errors` (lưu tối đa 50 mục, đếm đủ) |
| Catalog không khớp `classes.txt` | Dừng với lỗi khẳng định |
| Hardlink thất bại (khác ổ đĩa) | Tự chuyển sang copy |

## 12. Tiêu chí chấp nhận dataset

| Tiêu chí | Ngưỡng | Trạng thái |
| --- | --- | --- |
| Ảnh hỏng, nhãn lỗi | 0 | Đạt |
| Ảnh trùng tuyệt đối | 0 | Đạt |
| Train có đủ 52 lớp | 52 / 52 | Đạt |
| Không cảnh nào nằm ở hai tập | 0 vi phạm | Đạt theo thiết kế; cần test tự động TC-002 |
| Cặp gần trùng train~test đã được rà soát | Đã xem và ghi kết luận | Chưa làm |
| License cho phép dùng học thuật và phân phối lại có ghi công | CC BY-SA 4.0 | Đạt theo cấu hình; cần chụp minh chứng |

## 13. Giới hạn của dữ liệu

- 10 lớp không có trong test và 8 lớp không có trong val nên không có AP cho các lớp đó; mAP trên test là trung bình trên 42 lớp có mẫu.
- Nhiều lớp trong test có dưới 10 hộp (ví dụ R.303 có 2, W.205c có 3, P.117 có 3), AP của chúng dao động mạnh.
- Dữ liệu đến từ ít hành trình; có thể thiên lệch theo địa điểm, thời tiết, thiết bị quay.
- Ảnh đường phố có thể chứa người và biển số xe: xem [docs/14](14_security_privacy_and_responsible_ai.md#1-dữ-liệu-nhạy-cảm).

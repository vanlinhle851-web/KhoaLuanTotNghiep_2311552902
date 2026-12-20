# Phân tích lỗi (ERROR_ANALYSIS) — VN-TSR

> **Tệp sinh tự động** bởi `python -m ml.error_analysis` lúc 2026-12-06T14:30:01 từ dự đoán đã lưu (`artifacts/reports/eval/<id>/predictions_<split>.json`); ghép IoU ≥ 0,5 tại ngưỡng vận hành của từng model (chọn trên validation). Số liệu chi tiết: `artifacts/reports/error_analysis/<id>_<split>.json`.
> Đây là phân tích trên **validation** để định hướng cải thiện; không dùng để chọn ngưỡng hay model.

## E04_yolo11n · val (ngưỡng 0.25, nguồn: self)

578 ảnh · 1431 hộp thật · 1172 dự đoán trên ngưỡng · TP 902 (recall 0.630, precision 0.770).

### Phân loại lỗi

| Dự đoán sai (FP) | Số | Bỏ sót (FN) | Số |
|---|---:|---|---:|
| Trùng lặp | 8 | Bị gán sai lớp | 106 |
| Sai lớp | 140 | Điểm dưới ngưỡng | 228 |
| Lệch vị trí | 6 | Định vị kém | 1 |
| Lệch + sai lớp | 2 | Không phát hiện | 194 |
| Báo nhầm nền | 114 |  |  |

### Recall theo cỡ biển (diện tích hộp thật, pixel ảnh gốc)

| Cỡ | Hộp thật | Recall | Không phát hiện | Dưới ngưỡng |
|---|---:|---:|---:|---:|
| Nhỏ (< 32²) | 571 | 0.580 | 115 | 111 |
| Vừa (32²–96²) | 699 | 0.661 | 62 | 99 |
| Lớn (≥ 96²) | 161 | 0.677 | 17 | 18 |

### Recall theo độ phổ biến của lớp trong tập train (hiếm < 30 ≤ vừa < 100 ≤ nhiều hộp)

| Nhóm | Hộp thật | Recall |
|---|---:|---:|
| Lớp hiếm | 83 | 0.265 |
| Lớp vừa | 158 | 0.487 |
| Lớp nhiều | 1190 | 0.675 |

### Recall theo nhóm biển và theo tính có hướng

| Nhóm | Hộp thật | Recall |
|---|---:|---:|
| Biển báo cấm | 826 | 0.678 |
| Biển chỉ dẫn | 87 | 0.287 |
| Biển hiệu lệnh | 196 | 0.781 |
| Biển nguy hiểm và cảnh báo | 282 | 0.514 |
| Biển phụ | 39 | 0.462 |
| Biển thông tin khác | 1 | 1.000 |
| Biển có hướng (trái/phải) | 305 | 0.603 |
| Biển không có hướng | 1126 | 0.638 |

### Cặp nhầm lớp nhiều nhất

| Thật | Dự đoán | Số lần | Cặp gương | Cùng nhóm |
|---|---|---:|:-:|:-:|
| W.221b Gồ giảm tốc phía trước | W.245a Đi chậm | 11 |  | có |
| W.205a Giao nhau với đường đồng cấp | W.224 Đường người đi bộ cắt ngang | 8 |  | có |
| W.203c Đường bị thu hẹp về phía phải | W.203b Đường bị thu hẹp về phía trái | 8 | có | có |
| R.303 Nơi giao nhau chạy theo vòng xuyến | P.130 Cấm dừng và đỗ xe | 8 |  |  |
| P.123a Cấm rẽ trái | P.127-40 Giới hạn tốc độ (40km/h) | 7 |  | có |
| P.130 Cấm dừng và đỗ xe | P.131a Cấm đỗ xe | 6 |  | có |
| W.246a Chướng ngoại vật phía trước | W.245a Đi chậm | 6 |  | có |
| W.224 Đường người đi bộ cắt ngang | W.201b Chỗ ngoặt nguy hiểm vòng bên phải | 6 |  | có |
| P.127-40 Giới hạn tốc độ (40km/h) | P.127-80 Giới hạn tốc độ (80km/h) | 5 |  | có |
| W.207 Giao nhau với đường không ưu tiên | W.224 Đường người đi bộ cắt ngang | 4 |  | có |
| W.207 Giao nhau với đường không ưu tiên | W.225 Trẻ em | 4 |  | có |
| W.224 Đường người đi bộ cắt ngang | W.207 Giao nhau với đường không ưu tiên | 4 |  | có |

### 10 lớp có AP thấp nhất

| Lớp | Hộp thật (val) | Hộp train | AP50-95 | Recall |
|---|---:|---:|---:|---:|
| W.205a Giao nhau với đường đồng cấp | 9 | 12 | 0.000 | 0.000 |
| R.303 Nơi giao nhau chạy theo vòng xuyến | 13 | 28 | 0.000 | 0.000 |
| I.409 Chỗ quay xe | 5 | 21 | 0.000 | 0.000 |
| W.221b Gồ giảm tốc phía trước | 11 | 42 | 0.000 | 0.000 |
| S.505a-XT-CT Xe tải và xe công | 1 | 26 | 0.000 | 0.000 |
| P.124a Cấm quay đầu | 18 | 50 | 0.086 | 0.000 |
| S.505a-XM Chỉ dành cho xe máy | 16 | 2 | 0.110 | 0.062 |
| P.124d Cấm rẽ phải và quay đầu | 10 | 6 | 0.152 | 0.000 |
| W.203c Đường bị thu hẹp về phía phải | 10 | 19 | 0.220 | 0.300 |
| I.434a Bến xe buýt | 54 | 137 | 0.243 | 0.259 |

Ảnh minh hoạ: `artifacts/reports/error_analysis/errors_E04_yolo11n_val_fp.jpg`, `artifacts/reports/error_analysis/errors_E04_yolo11n_val_fn.jpg`.

### Kiểm tra thủ công các 'báo nhầm nền' điểm cao (nghi thiếu nhãn)

Mẫu ngẫu nhiên seed 0: 24 / 69 dự đoán 'nền' có điểm ≥ 0.5 (`errors_E04_yolo11n_val_bg_audit.jpg`, danh sách `E04_yolo11n_val_bg_audit_sample.json`).

Người kiểm tra: Claude (AI) — xem ảnh, 2026-12-06; cần sinh viên xem lại. Cách làm: Xem ảnh cắt có ngữ cảnh của từng mẫu (errors_E04_yolo11n_val_bg_audit.jpg) và đối chiếu toàn bộ hộp nhãn gốc của ảnh đó trong data/processed/vnts/annotations_val.json. 'bien_that_thieu_nhan': biển thuộc 52 lớp hiện rõ, không có hộp nhãn nào chồng lên, trong khi cùng loại biển được gán nhãn ở khung hoặc cảnh khác. 'khong_chac': biển bị cắt ở mép khung (chưa rõ quy ước gán nhãn biển bị cắt). 'bao_nham_that': vật không phải biển thuộc 52 lớp (bảng chỉ dẫn lớn, biển quảng cáo).

| Phán định | Số mẫu |
|---|---:|
| Biển báo thật nhưng **không có nhãn** trong bộ dữ liệu | 16 |
| Báo nhầm thật (không phải biển báo / không thuộc 52 lớp) | 4 |
| Không chắc | 4 |

Tỉ lệ thiếu nhãn ước lượng: **16/24 = 67%** (khoảng tin cậy Wilson 95%: 47%–82%). Hệ quả: precision và mAP của mọi model trên tập này là **cận dưới** của chất lượng thật. Ảnh hưởng không hẳn đều nhau: model phát hiện được nhiều biển thật (kể cả biển thiếu nhãn) bị tính thêm nhiều 'báo nhầm' hơn, nên chênh lệch nhỏ giữa các model cần được diễn giải thận trọng.
> Phán định do AI xem ảnh cắt; sinh viên nên tự xem lại lưới ảnh trước khi dùng con số này trong khóa luận.

Ghi chú của người kiểm tra:

- #1–3 (ảnh 0274–0277): nhãn có P.124c ở bên trái ảnh; biển dự đoán là một biển khác bị cắt ở mép phải.
- #4–13 (ảnh 1209–1245, cùng một cảnh): biển P.130 (đĩa xanh viền đỏ) và P.111 hiện rõ nhưng không có nhãn ở hầu hết các khung; riêng ảnh 1242 và 1236 có gán nhãn P.130 / P.111 — nhãn không nhất quán giữa các khung liên tiếp.
- #15 (ảnh 1515): ảnh KHÔNG có hộp nhãn nào dù có ít nhất 3 biển rõ (2 biển giới hạn tốc độ, 1 biển cấm) — một số ảnh 'âm tính' của bộ dữ liệu có thể là ảnh quên gán nhãn.
- #18–22 (ảnh 2694–2696): bảng làn xe được gán nhãn R.415a cả bảng, các đĩa 60 không có nhãn riêng; ở ảnh 2664/2672 cùng loại bảng thì các đĩa 60 lại được gán P.127-60 riêng — quy ước không nhất quán.
- #14, #16, #17: bảng chỉ dẫn hướng lớn (không thuộc 52 lớp) bị nhận nhầm; #23: biển quảng cáo cửa hàng bị nhận nhầm là bến xe buýt.
- Mẫu có tính CỤM: 10/24 mẫu thuộc một cảnh (1209–1245), 5/24 thuộc một cảnh khác (2694–2696). Khoảng tin cậy Wilson giả định các mẫu độc lập nên hẹp hơn thực tế — con số chỉ là chỉ báo định tính về chất lượng nhãn, không phải ước lượng chính xác.
- Ước lượng thô (chỉ minh hoạ): nếu khoảng 2/3 trong 69 'báo nhầm nền' điểm ≥ 0,5 là biển thật thiếu nhãn (~46), precision của E04 tại ngưỡng 0,25 sẽ tăng từ 0,770 lên khoảng 0,81; recall không đổi vì biển thiếu nhãn không nằm trong mẫu số.

## E01_yolov8n_base · val (ngưỡng 0.15, nguồn: self)

578 ảnh · 1431 hộp thật · 1346 dự đoán trên ngưỡng · TP 930 (recall 0.650, precision 0.691).

### Phân loại lỗi

| Dự đoán sai (FP) | Số | Bỏ sót (FN) | Số |
|---|---:|---|---:|
| Trùng lặp | 12 | Bị gán sai lớp | 139 |
| Sai lớp | 233 | Điểm dưới ngưỡng | 176 |
| Lệch vị trí | 10 | Định vị kém | 1 |
| Lệch + sai lớp | 1 | Không phát hiện | 185 |
| Báo nhầm nền | 160 |  |  |

### Recall theo cỡ biển (diện tích hộp thật, pixel ảnh gốc)

| Cỡ | Hộp thật | Recall | Không phát hiện | Dưới ngưỡng |
|---|---:|---:|---:|---:|
| Nhỏ (< 32²) | 571 | 0.592 | 115 | 104 |
| Vừa (32²–96²) | 699 | 0.679 | 64 | 68 |
| Lớn (≥ 96²) | 161 | 0.727 | 6 | 4 |

### Recall theo độ phổ biến của lớp trong tập train (hiếm < 30 ≤ vừa < 100 ≤ nhiều hộp)

| Nhóm | Hộp thật | Recall |
|---|---:|---:|
| Lớp hiếm | 83 | 0.205 |
| Lớp vừa | 158 | 0.513 |
| Lớp nhiều | 1190 | 0.699 |

### Recall theo nhóm biển và theo tính có hướng

| Nhóm | Hộp thật | Recall |
|---|---:|---:|
| Biển báo cấm | 826 | 0.686 |
| Biển chỉ dẫn | 87 | 0.402 |
| Biển hiệu lệnh | 196 | 0.791 |
| Biển nguy hiểm và cảnh báo | 282 | 0.550 |
| Biển phụ | 39 | 0.436 |
| Biển thông tin khác | 1 | 1.000 |
| Biển có hướng (trái/phải) | 305 | 0.613 |
| Biển không có hướng | 1126 | 0.660 |

### Cặp nhầm lớp nhiều nhất

| Thật | Dự đoán | Số lần | Cặp gương | Cùng nhóm |
|---|---|---:|:-:|:-:|
| W.207 Giao nhau với đường không ưu tiên | W.203b Đường bị thu hẹp về phía trái | 14 |  | có |
| P.124a Cấm quay đầu | P.123a Cấm rẽ trái | 13 |  | có |
| W.203c Đường bị thu hẹp về phía phải | W.203b Đường bị thu hẹp về phía trái | 10 | có | có |
| W.205a Giao nhau với đường đồng cấp | W.224 Đường người đi bộ cắt ngang | 9 |  | có |
| W.224 Đường người đi bộ cắt ngang | W.207 Giao nhau với đường không ưu tiên | 9 |  | có |
| P.127-40 Giới hạn tốc độ (40km/h) | P.124a Cấm quay đầu | 8 |  | có |
| W.201a Chỗ ngoặt nguy hiểm vòng bên trái | W.224 Đường người đi bộ cắt ngang | 7 |  | có |
| P.123a Cấm rẽ trái | B.8a Cấm xe sơ-mi rơ-moóc | 7 |  | có |
| W.246a Chướng ngoại vật phía trước | W.221b Gồ giảm tốc phía trước | 7 |  | có |
| P.127-40 Giới hạn tốc độ (40km/h) | P.123b Cấm rẽ phải | 7 |  | có |
| R.303 Nơi giao nhau chạy theo vòng xuyến | P.130 Cấm dừng và đỗ xe | 7 |  |  |
| W.203c Đường bị thu hẹp về phía phải | W.245a Đi chậm | 6 |  | có |

### 10 lớp có AP thấp nhất

| Lớp | Hộp thật (val) | Hộp train | AP50-95 | Recall |
|---|---:|---:|---:|---:|
| R.303 Nơi giao nhau chạy theo vòng xuyến | 13 | 28 | 0.000 | 0.000 |
| I.409 Chỗ quay xe | 5 | 21 | 0.000 | 0.000 |
| W.246a Chướng ngoại vật phía trước | 14 | 59 | 0.000 | 0.000 |
| S.505a-XT-CT Xe tải và xe công | 1 | 26 | 0.000 | 0.000 |
| W.205a Giao nhau với đường đồng cấp | 9 | 12 | 0.004 | 0.000 |
| P.124a Cấm quay đầu | 18 | 50 | 0.012 | 0.000 |
| P.124d Cấm rẽ phải và quay đầu | 10 | 6 | 0.086 | 0.000 |
| S.505a-XM Chỉ dành cho xe máy | 16 | 2 | 0.087 | 0.000 |
| I.407a Đường một chiều | 28 | 134 | 0.108 | 0.214 |
| W.221b Gồ giảm tốc phía trước | 11 | 42 | 0.117 | 0.364 |

Ảnh minh hoạ: `artifacts/reports/error_analysis/errors_E01_yolov8n_base_val_fp.jpg`, `artifacts/reports/error_analysis/errors_E01_yolov8n_base_val_fn.jpg`.

### Kiểm tra thủ công các 'báo nhầm nền' điểm cao (nghi thiếu nhãn)

Mẫu ngẫu nhiên seed 0: 24 / 61 dự đoán 'nền' có điểm ≥ 0.5 (`errors_E01_yolov8n_base_val_bg_audit.jpg`, danh sách `E01_yolov8n_base_val_bg_audit_sample.json`).

Chưa có phán định (`E01_yolov8n_base_val_bg_audit_review.json`).

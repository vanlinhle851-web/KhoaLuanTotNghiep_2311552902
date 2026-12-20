# Data Card — VNTS (Vietnamese Traffic Signs) trong dự án VN-TSR

> Mọi con số lấy từ `artifacts/reports/data/dataset_stats.json` và `data/processed/vnts/manifest.json` (sinh bởi `python -m ml.prepare_data`, `data_hash = 83fba4093c346c2303ba40404e1740706cfd1405`). Biến thể chia ngẫu nhiên: `artifacts/reports/data_random/dataset_stats.json`.

## 1. Nguồn và giấy phép

| Mục | Giá trị |
|---|---|
| Tên | Vietnamese Traffic Signs (VNTS) |
| Nguồn | Kaggle `maitam/vietnamese-traffic-signs` — https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs |
| Giấy phép | CC BY-SA 4.0 (theo metadata Kaggle API lúc tải) — được dùng, sửa đổi, phân phối lại nếu **ghi công** và **giữ cùng giấy phép** cho sản phẩm phái sinh |
| Ngày tải | 2026-12-05, 793 MB, lưu nguyên vẹn tại `data/raw/vnts/` (giữ để nộp kèm khóa luận theo yêu cầu người dùng; không commit vào git) |
| Dạng | Ảnh JPG + nhãn YOLO (mỗi dòng `class cx cy w h`, toạ độ chuẩn hoá) |
| Thu thập | Khung hình trích từ video camera hành trình trên đường Việt Nam (suy ra từ tính liên tiếp của ảnh và tên file đánh số); tác giả bộ dữ liệu không công bố quy trình gán nhãn `[CHƯA XÁC MINH]` |

## 2. Thành phần

| Thống kê | Giá trị |
|---|---|
| Số ảnh | 3.216 (960×540: 2.364 · 1920×1080: 813 · 540×960: 39) |
| Số hộp | 8.334 · 52 lớp · 25 ảnh không có hộp nhãn nào (ảnh "âm tính" — ít nhất một ảnh trong số này thực ra có biển, xem mục 6) |
| Cạnh hộp (px, theo kích thước thật của từng ảnh) | min 6,3 · p5 13,0 · p25 23,0 · **trung vị 34,0** · p75 55,0 · p95 112,9 · max 355,6 |
| Cỡ theo chuẩn COCO | **nhỏ (< 32 px) 46,7%** · trung bình (32–96) 45,2% · lớn (≥ 96) 8,1% |
| Mất cân bằng lớp | nhiều nhất P.130 (1.071 hộp), P.102 (470), P.111 (465), P.127-60 (459), R.302a (454); ít nhất W.233 (3), W.246c (5), W.203b (11), P.124b1 (16), W.202b (19); trung vị 83,5 hộp/lớp; 20/52 lớp có < 50 hộp |
| Theo nhóm biển | cấm 5.147 hộp · nguy hiểm 1.727 · hiệu lệnh 798 · chỉ dẫn 434 · phụ 190 · khác 38 |
| Biển có hướng (trái/phải) | 18 lớp, trong đó 5 cặp là ảnh gương của nhau (W.205b/c, W.201a/b, P.123a/b, W.203b/c, P.124c/d) — trường `directional`, `mirror_of` trong `vntsr/data/signs.json` |

## 3. Kiểm tra chất lượng (`ml/prepare_data.py`)

| Kiểm tra | Kết quả |
|---|---|
| Ảnh hỏng / không đọc được | 0 |
| Thiếu file nhãn | 0 |
| Lỗi nhãn (lớp ngoài 0–51, toạ độ ngoài [0, 1], dòng sai định dạng) | 0 |
| Ảnh trùng tuyệt đối (SHA-1) | 0 |
| Ảnh gần trùng (dHash, Hamming ≤ 4) giữa các tập sau khi chia theo cảnh | train~val 30 cặp · train~test 12 · val~test 10 |

## 4. Cách chia (chống rò rỉ)

Ảnh là các khung hình liên tiếp của video → chia ngẫu nhiên theo ảnh sẽ đặt các khung gần như giống hệt nhau vào cả train và test.

1. **Gom cảnh:** cắt cảnh mới khi chênh lệch trung bình thumbnail xám 32×18 giữa hai ảnh liên tiếp > 30, khi đổi kích thước ảnh, hoặc khi cảnh đã đủ 40 khung → **237 cảnh**.
2. **Chia nhóm theo cảnh, phân tầng theo lớp** (seed 42, tỉ lệ mục tiêu 70/15/15), rồi bước **sửa**: lớp thiếu ở val/test mà có ≥ 3 cảnh thì chuyển cảnh nhỏ nhất của lớp đó sang.
3. Kết quả: **train 2.016 ảnh / 5.192 hộp / 135 cảnh · val 578 / 1.431 / 56 · test 622 / 1.711 / 46** (62,7 / 18,0 / 19,3% số ảnh — lệch tỉ lệ mục tiêu vì phải giữ nguyên cảnh).
4. Train có đủ 52 lớp. Val thiếu 8 lớp (W.203b, P.129, W.225, W.202b, R.301e, W.233, P.124b1, W.246c); test thiếu 10 lớp (I.409, W.203c, W.203b, S.505a-XT-CT, W.202b, R.301e, W.233, P.124b1, W.210, W.246c) — đều là lớp hiếm chỉ xuất hiện trong < 3 cảnh. Số đo trên val/test vì vậy là trung bình trên 44 / 42 lớp có mặt.
5. Biến thể đối chứng `vnts_random` (chỉ dùng cho E11, nghiên cứu rò rỉ): mỗi ảnh là một nhóm → 2.001 / 598 / 617 ảnh; ảnh gần trùng giữa các tập tăng lên **317 / 300 / 108 cặp** (gấp ~10–25 lần chia theo cảnh).

## 5. Tái lập

```bash
python -m ml.prepare_data --config ml/configs/dataset.yaml         # data/raw/vnts → data/processed/vnts: hardlink ảnh, data.yaml,
                                 # annotations_{train,val,test}.json (COCO), manifest.json (SHA-1 từng ảnh và nhãn), dataset_stats.json
python -m ml.prepare_data --config ml/configs/dataset_random.yaml  # biến thể đối chứng → data/processed/vnts_random (chỉ cho E11)
pytest tests/data                # kiểm tra split: không ảnh nào ở hai tập, cảnh không bị cắt, data_hash khớp manifest
```

Mỗi lượt huấn luyện ghi `data_hash` vào `run_meta.json`; `model_version` trong ứng dụng = id model + 8 ký tự đầu `data_hash`.

**Đã kiểm chứng tái lập (2026-12-06, THS-01)** `[ĐÃ XÁC MINH]`: giải nén `vnts_goc.zip` của gói nộp vào một thư mục mới, chạy hai lệnh trên với `raw_dir` trỏ vào đó → `data_hash` trùng cả hai (`83fba409…`, `ec725bff…`), cùng tập và cùng cảnh cho cả 3.216 ảnh. Khi kiểm, một file cấu hình được ghi lại với khoá `ratios` bị sắp theo ABC đã làm 6 ảnh đổi tập val ↔ test (val và test cùng tỉ lệ nên hoà nhau, và thứ tự duyệt quyết định cách phá hoà). Đã sửa: `ml/prepare_data.py` duyệt các tập theo thứ tự cố định train → val → test (`ordered_splits`), không theo thứ tự khoá YAML. Cách chia hiện có không đổi; test hồi quy ở `tests/unit/test_prepare_split_order.py`.

## 6. Giới hạn và rủi ro

- **Biển nhỏ chiếm gần một nửa** → AP small là điểm yếu chính của mọi kiến trúc ở 640 px; giả thuyết H3 (960 px) nhắm vào điểm này.
- **Đuôi dài:** 5 lớp có < 20 hộp, vài lớp vắng mặt ở val/test → không đánh giá được các lớp này; AP theo lớp hiếm có phương sai lớn.
- **Phạm vi:** chỉ 52 trong số hơn 400 loại biển theo QCVN 41:2024; chủ yếu ban ngày, đường đô thị/quốc lộ `[GIẢ ĐỊNH — suy ra từ quan sát mẫu, chưa thống kê]`. Model không được kỳ vọng nhận ra biển ngoài 52 lớp.
- **Nhiễm chéo với model bên thứ ba:** X01 được huấn luyện trên chính VNTS theo cách chia của notebook gốc (không công bố danh sách ảnh). Đối chiếu với cách chia do tác giả bộ dữ liệu cung cấp (`data/raw/vnts/archive/split_dataset/train_files.txt`, 2.552 ảnh): **487/622 ảnh test của dự án (78,3%) nằm trong danh sách train đó** (kiểm lại 2026-12-06). Dù X01 dùng cách chia nào, các khung hình gần trùng của cùng cảnh gần như chắc chắn có trong tập train của nó → số đo của X01 trên val/test của dự án không công bằng (ADR-006).
- **Nhãn chưa đầy đủ và không nhất quán** `[ĐÃ XÁC MINH trên mẫu]` (phân tích lỗi ML-05, `docs/ai/ERROR_ANALYSIS.md`): kiểm tra thủ công mẫu ngẫu nhiên 24/69 "báo nhầm nền" điểm ≥ 0,5 của E04 trên val → 16 là biển thật thuộc 52 lớp nhưng **không có nhãn**, 4 báo nhầm thật, 4 không chắc (biển bị cắt ở mép). Cùng một loại biển được gán nhãn ở khung này nhưng bỏ ở khung liền kề; bảng làn xe lúc gán nhãn từng biển con, lúc chỉ gán cả bảng (`R.415a`); ảnh `1515` không có nhãn nào dù có ít nhất 3 biển. Mẫu có tính cụm nên tỉ lệ chỉ là chỉ báo. Hệ quả: precision/mAP tuyệt đối của mọi model là **cận dưới**; khóa luận nên nêu đây là giới hạn của bộ dữ liệu, không phải của phương pháp.
- **Dữ liệu cá nhân:** ảnh đường phố có thể chứa biển số xe, người đi đường; dự án không công bố lại ảnh ngoài phạm vi nộp khóa luận và giữ giấy phép CC BY-SA 4.0 khi phân phối.

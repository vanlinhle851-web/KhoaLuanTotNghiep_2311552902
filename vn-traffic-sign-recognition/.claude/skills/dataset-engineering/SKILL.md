---
name: dataset-engineering
description: Xây dựng phần dữ liệu cho dự án AI một cách đáng tin — kiểm kê dữ liệu thật, định nghĩa và xác thực schema, kiểm tra chất lượng nhãn, phát hiện trùng lặp, chia train/val/test chống leakage (theo nhóm hoặc theo thời gian), tiền xử lý tất định, version dữ liệu bằng manifest, viết data test và data card. Dùng khi audit dữ liệu, viết data pipeline, chia split, nghi ngờ leakage, hoặc cập nhật docs/06_dataset_and_data_pipeline.md và docs/ai/DATA_CARD.md. Thuộc step 05 · AI Model Development.
---

# Dataset Engineering

> **Step 05 · AI Model Development** · Dùng trong: `prompts/01-ai-model-development.md` (Giai đoạn A, B) · Skill liên quan: `engineering-guardrails`, `ml-experiment-workflow`, `model-evaluation-reporting`

Model chỉ tốt bằng dữ liệu và split của nó. Một split rò rỉ làm **mọi** con số phía sau trở nên vô nghĩa.

## Khi nào dùng

- Lần đầu chạm vào dữ liệu của dự án (audit).
- Viết hoặc sửa code ingest, validate, split, preprocess.
- Kết quả validation "đẹp bất thường" → nghi leakage.
- Nhận thêm dữ liệu mới → cần version mới.

## Đầu vào cần có

`docs/06` (nguồn, định dạng, chiến lược split, tiền xử lý), `docs/14` (dữ liệu nhạy cảm, license), `docs/09` (thư mục `data/`), vị trí dữ liệu thật và quyền truy cập.

## Quy trình

1. **Kiểm kê bằng lệnh, không đoán.** Đếm số file/bản ghi, dung lượng, định dạng, phân bố nhãn. Ghi lệnh đã chạy vào báo cáo.
2. **Định nghĩa schema** (hợp đồng dữ liệu): cột + kiểu + miền giá trị (dữ liệu bảng); kích thước, số kênh, định dạng annotation (ảnh); trường bắt buộc, độ dài, ngôn ngữ (văn bản); tần suất, múi giờ, giá trị thiếu (chuỗi thời gian).
3. **Xác thực**: viết hàm validate dùng chung cho pipeline và test. Chỉ thêm thư viện validate (pandera, Great Expectations…) nếu `docs/08` đã chọn; assert đơn giản là đủ cho MVP.
4. **Kiểm tra chất lượng**:
   - File hỏng / không đọc được; giá trị thiếu; ngoại lai.
   - Trùng lặp chính xác (hash nội dung) và gần trùng (ảnh: perceptual hash; văn bản: chuẩn hoá rồi so).
   - Nhãn: lấy mẫu ngẫu nhiên N mẫu mỗi lớp để rà tay, ghi tỷ lệ nhãn sai ước tính.
   - Mất cân bằng lớp, độ lệch giữa các nguồn dữ liệu.
5. **Chọn chiến lược split** (bảng bên dưới), seed cố định, **lưu split thành manifest** — không chia lại ngẫu nhiên mỗi lần chạy.
6. **Rà leakage** theo checklist bên dưới trước khi giao cho huấn luyện.
7. **Tiền xử lý tất định**: `data/raw/` chỉ đọc → `data/interim/` → `data/processed/`. Cùng một hàm transform cho train và inference. Thống kê chuẩn hoá (mean/std, vocab, scaler) chỉ **fit trên train**. Augmentation chỉ áp cho train.
8. **Version**: manifest gồm danh sách file + hash + số mẫu mỗi split; tên phiên bản (ví dụ `data-v1`). DVC hoặc storage ngoài chỉ dùng khi `docs/12` quy định. Mỗi run thí nghiệm ghi phiên bản dữ liệu.
9. **Data test** (pytest) chạy trong CI: schema, split không giao nhau, mỗi split đủ lớp, số mẫu khớp manifest.
10. **Data card** và cập nhật "Trạng thái thực tế" trong `docs/06`.

## Chọn chiến lược split

| Tình huống | Chiến lược | Vì sao |
|---|---|---|
| Mẫu độc lập, phân bố đều | Ngẫu nhiên, stratified theo nhãn | Giữ tỷ lệ lớp ở mọi split |
| Nhiều mẫu từ cùng một chủ thể (bệnh nhân, người dùng, camera, video, tài liệu) | **Group split** theo chủ thể | Tránh model "nhớ" chủ thể thay vì học bài toán |
| Dữ liệu theo thời gian, dự báo | **Time split**: train quá khứ → val → test tương lai, không xáo trộn | Mô phỏng đúng lúc triển khai |
| Dữ liệu ít | K-fold (theo nhóm nếu cần) cho chọn model + test riêng giữ nguyên | Ước lượng ổn định hơn |
| Có tập test chính thức của dataset công khai | Giữ nguyên test chính thức | So sánh được với nguồn tham khảo |

## Checklist leakage

- [ ] Không có mẫu trùng / gần trùng giữa các split.
- [ ] Các frame cùng video, ảnh cùng chủ thể nằm cùng một split.
- [ ] Không có feature được tính **sau** thời điểm cần dự đoán (target leakage).
- [ ] Scaler, vocab, thống kê chuẩn hoá chỉ fit trên train.
- [ ] Không dùng test để chọn feature, ngưỡng hay hyperparameter.
- [ ] Time split: không có bản ghi tương lai trong train.

## Mẫu

**Data test tối thiểu**

```python
# tests/data/test_splits.py
from pathlib import Path

def _ids(name: str) -> set[str]:
    return set(Path(f"data/splits/{name}.txt").read_text(encoding="utf-8").split())

def test_splits_are_disjoint():
    train, val, test = _ids("train"), _ids("val"), _ids("test")
    assert not (train & val) and not (train & test) and not (val & test)
```

**`docs/ai/DATA_CARD.md`**

```markdown
# Data Card — <tên dataset> · phiên bản data-v1
- Nguồn & cách thu thập: ... · License / điều khoản: ...
- Số mẫu: train ... / val ... / test ... (đếm ngày YYYY-MM-DD bằng lệnh ...)
- Schema: ... · Định dạng nhãn: ...
- Phân bố lớp: (bảng) · Chiến lược split: ... (seed ...)
- Kiểm tra chất lượng: trùng lặp ..., file hỏng ..., tỷ lệ nhãn sai ước tính ... (N mẫu rà tay)
- Dữ liệu nhạy cảm & biện pháp: ... (theo docs/14)
- Giới hạn đã biết / domain gap: ...
- Manifest: data/splits/*.txt · hash: ...
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `train_test_split` ngẫu nhiên cho frame video | Group split theo video/camera |
| Chuẩn hoá trên toàn bộ dữ liệu rồi mới chia | Chia trước, fit scaler trên train |
| Chia lại split mỗi lần train | Lưu manifest, dùng lại |
| Ghi "khoảng 10.000 ảnh" | Đếm thật, ghi lệnh đếm |
| Sửa trực tiếp dữ liệu thô | `data/raw/` bất biến, mọi biến đổi ra thư mục khác bằng code |
| Commit dữ liệu vào Git | `.gitignore` + manifest + storage theo `docs/12` |

## Đầu ra & tiêu chí đạt

- [ ] Báo cáo kiểm kê với số liệu đếm thật và lệnh đã chạy.
- [ ] Schema được định nghĩa và xác thực bằng code.
- [ ] Split lưu thành manifest, seed cố định, qua checklist leakage.
- [ ] Pipeline tiền xử lý tất định, dùng chung cho train và inference.
- [ ] Data test pass.
- [ ] `docs/ai/DATA_CARD.md` và "Trạng thái thực tế" trong `docs/06` đã cập nhật.

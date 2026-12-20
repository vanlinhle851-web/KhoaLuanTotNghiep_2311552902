---
name: ml-experiment-workflow
description: Quy trình thực nghiệm machine learning có kỷ luật — baseline trước, sanity check, mọi tham số trong config, seed và môi trường được ghi lại, mỗi run có thư mục riêng, nhật ký thí nghiệm theo giả thuyết, ablation thay đổi một yếu tố, nhiều seed khi chênh lệch nhỏ, ngân sách và tiêu chí dừng rõ ràng, chọn model trên validation. Dùng khi xây baseline, huấn luyện, tune hyperparameter, so sánh model, ghi docs/ai/EXPERIMENT_LOG.md, hoặc khi kết quả không tái lập được. Thuộc step 05 · AI Model Development.
---

# ML Experiment Workflow

> **Step 05 · AI Model Development** · Dùng trong: `prompts/01-ai-model-development.md` (Giai đoạn C, D) · Skill liên quan: `engineering-guardrails`, `dataset-engineering`, `model-evaluation-reporting`

Một thực nghiệm chỉ có giá trị khi **người khác chạy lại được** và **biết nó đang so với cái gì**.

## Khi nào dùng

- Bắt đầu phần model: dựng baseline.
- Mỗi lần thay đổi model, dữ liệu, hyperparameter, loss, augmentation.
- Khi không giải thích được vì sao kết quả thay đổi giữa hai lần chạy.

## Đầu vào cần có

`docs/05` (baseline, model ứng viên), `docs/07` (giả thuyết, metric, quy tắc chọn model, tiêu chí dừng), phiên bản dữ liệu và manifest split từ `dataset-engineering`, ngân sách tính toán.

## Quy trình

1. **Bậc thang baseline** — leo từ dưới lên, dừng khi đủ mốc so sánh:
   1. Baseline tầm thường: lớp đa số, giá trị trung bình, persistence (dự báo = giá trị trước), keyword match.
   2. Model đơn giản/cổ điển (logistic regression, gradient boosting, model nhỏ).
   3. Model pretrained cỡ nhỏ theo `docs/05`.
   4. Model mục tiêu.
2. **Sanity check** trước khi tốn GPU:
   - Overfit một batch nhỏ → loss gần 0. Không được → lỗi code/nhãn.
   - Xem trực quan vài mẫu sau data loader (ảnh + box, văn bản + nhãn).
   - Loss bước đầu xấp xỉ giá trị lý thuyết (ví dụ cross-entropy ≈ ln(số lớp)).
3. **Config-driven**: mỗi thực nghiệm một file `configs/experiments/E03.yaml`; chạy bằng một lệnh, ví dụ `python -m src.train --config configs/experiments/E03.yaml`. Tên module theo `docs/09`.
4. **Thư mục run** (theo `docs/09`; nếu chưa quy định):
   ```text
   artifacts/experiments/20261130-1405_E03/
   ├── config.yaml        # bản chụp config đã resolve
   ├── env.txt            # python, thư viện, GPU, driver, git commit, data version
   ├── train.log
   ├── metrics.json       # metric validation theo epoch + best
   └── checkpoints/       # best + last — KHÔNG commit vào Git
   ```
5. **Seed và tính tái lập**:
   ```python
   import os, random
   import numpy as np

   def set_seed(seed: int) -> None:
       random.seed(seed); np.random.seed(seed); os.environ["PYTHONHASHSEED"] = str(seed)
       try:
           import torch
           torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
       except ImportError:
           pass
   ```
   Chế độ deterministic của GPU có thể chậm hơn và không phủ mọi phép toán — ghi rõ mức tái lập đạt được.
6. **Tracking**: dùng đúng công cụ `docs/07` đã chọn. Chưa chọn → thư mục run + `docs/ai/EXPERIMENT_LOG.md`. Không tự thêm MLflow/W&B khi tài liệu chưa duyệt — đề xuất bằng ADR.
7. **Một yếu tố mỗi lần**: run con chỉ khác run cha ở một thay đổi có giả thuyết. Nhiều thay đổi cùng lúc → không biết cái nào có tác dụng.
8. **Nhiều seed khi chênh lệch nhỏ**: khác biệt nằm trong độ dao động giữa seed → báo cáo trung bình ± độ lệch chuẩn (≥ 3 seed), không tuyên bố "tốt hơn".
9. **Ngân sách và tiêu chí dừng**: smoke run (tập con, 1–2 epoch) trước mọi full run; early stopping theo validation; dừng chuỗi thực nghiệm khi hết ngân sách hoặc theo tiêu chí dừng ở `docs/02`/`docs/07`, rồi báo cáo.
10. **Chọn model** theo quy tắc `docs/07` **chỉ trên validation**. Test set để dành cho `model-evaluation-reporting`.

## Mẫu nhật ký — `docs/ai/EXPERIMENT_LOG.md`

| ID | Cha | Giả thuyết | Thay đổi | Data | Seed | Val metric chính | Chi phí | Kết quả | Quyết định |
|---|---|---|---|---|---|---|---|---|---|
| E01 | — | Baseline tầm thường đặt mốc | Lớp đa số | data-v1 | 42 | F1-macro … | ~1 phút CPU | Mốc | Giữ làm sàn |
| E02 | E01 | Model nhỏ pretrained vượt mốc | Model theo docs/05 | data-v1 | 42 | … | … GPU-giờ | … | Làm baseline chính |
| E03 | E02 | Augmentation X giảm overfit | +aug X | data-v1 | 42,43,44 | … ± … | … | … | … |

Cột số liệu chỉ điền từ `metrics.json` thật. Thực nghiệm thất bại vẫn được ghi — đó là kết quả hợp lệ.

## Thiết kế ablation

| Biến thể | Bỏ/đổi thành phần | Metric | Δ so với đầy đủ |
|---|---|---|---|
| Đầy đủ | — | … | 0 |
| − thành phần A | bỏ A | … | … |
| − thành phần B | bỏ B | … | … |

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Train model lớn ngay từ đầu | Baseline trước, model lớn khi có lý do |
| Sửa hyperparameter trực tiếp trong code | Sửa config, lưu bản chụp vào thư mục run |
| Chọn epoch/ngưỡng theo test set | Chọn trên validation, test chạy một lần cuối |
| "E05 tốt hơn E04 0.3%" với một seed | Nhiều seed, báo cáo dao động |
| Xoá run thất bại cho gọn | Giữ log, ghi kết luận |
| Commit checkpoint 2 GB | `.gitignore`, lưu theo `docs/12` |

## Đầu ra & tiêu chí đạt

- [ ] Baseline tái lập được bằng một lệnh, có kết quả validation thật.
- [ ] Mọi run có thư mục với config, env, log, metrics.
- [ ] Nhật ký thí nghiệm đầy đủ, mỗi dòng có giả thuyết và quyết định.
- [ ] Không run nào dùng test set để ra quyết định.
- [ ] Model được chọn theo quy tắc `docs/07`, có lý do và ADR.
- [ ] Ngân sách và tiêu chí dừng được tôn trọng, ghi lại.

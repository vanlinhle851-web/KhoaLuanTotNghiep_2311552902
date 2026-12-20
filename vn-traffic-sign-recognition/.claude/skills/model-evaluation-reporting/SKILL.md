---
name: model-evaluation-reporting
description: Đánh giá model AI một cách trung thực và có thể kiểm chứng — chọn metric đúng loại bài toán (classification, detection, segmentation, forecasting, retrieval/RAG, LLM), chạy test set một lần, tính metric theo lớp và slice, phân tích lỗi, đo latency/throughput/memory thật trên phần cứng mục tiêu, so với ngưỡng trong docs, định nghĩa golden set và ngưỡng regression, viết evaluation report và model card. Dùng khi đánh giá model cuối, so sánh với NFR, viết docs/ai/EVALUATION_REPORT.md, MODEL_CARD.md, REGRESSION_THRESHOLDS.md, hoặc khi step 07 cần kiểm tra regression của model. Thuộc step 05 · AI Model Development.
---

# Model Evaluation & Reporting

> **Step 05 · AI Model Development** · Dùng trong: `prompts/01-ai-model-development.md` (Giai đoạn E, F, G) · Dùng lại ở step 07 (quality gate, kiểm tra regression) · Skill liên quan: `engineering-guardrails`, `ml-experiment-workflow`

Một con số metric đứng một mình không nói gì. Báo cáo phải trả lời: **đo trên dữ liệu nào, so với cái gì, sai ở đâu, nhanh và tốn bao nhiêu, có đạt yêu cầu không.**

## Khi nào dùng

- Model đã chốt trên validation, cần đánh giá cuối trên test.
- Cần đo hiệu năng suy luận để so với `NFR`.
- Viết model card, báo cáo cho stakeholder.
- Step 07 cần ngưỡng và golden set để kiểm tra regression.

## Đầu vào cần có

Model + config đã đóng băng, manifest test split, `docs/01` (NFR), `docs/07` (metric, ngưỡng, quy tắc), phần cứng mục tiêu theo `docs/08`/`docs/12`.

## Chọn metric theo loại bài toán

| Bài toán | Metric chính | Lưu ý |
|---|---|---|
| Classification | Precision / Recall / F1 (macro khi mất cân bằng), ROC-AUC, PR-AUC | Accuracy chỉ dùng khi lớp cân bằng; kiểm tra calibration nếu dùng xác suất để ra quyết định |
| Object detection | mAP@0.5, mAP@0.5:0.95, AP theo lớp, recall ở ngưỡng confidence vận hành | Báo cáo ngưỡng confidence và IoU đã dùng |
| Segmentation | IoU / Dice theo lớp, mIoU | Lớp nhỏ thường bị che bởi trung bình |
| Regression / forecasting | MAE, RMSE, sMAPE; so với baseline persistence/seasonal | MAPE sai lệch khi giá trị gần 0 |
| Retrieval / RAG | Recall@k, MRR, nDCG; độ bám nguồn (groundedness) | Đánh giá bằng người hoặc LLM-judge phải có rubric và mẫu kiểm tra chéo |
| LLM / sinh văn bản | Tỷ lệ output đúng schema, exact match / rubric theo tác vụ, tỷ lệ từ chối sai | Ghi phiên bản model, prompt, tham số sinh |
| Recommendation / ranking | NDCG@k, HitRate@k, coverage | Đánh giá offline ≠ online |

Chỉ dùng metric phù hợp và đã được `docs/07` chốt; metric bổ sung ghi `[ĐỀ XUẤT]`.

## Quy trình

1. **Đóng băng**: ghi ID run, checkpoint hash, config, phiên bản dữ liệu. Sau bước này không đổi gì nữa.
2. **Chạy test set một lần**. Muốn chạy lại sau khi sửa model → đó là thực nghiệm mới, ghi rõ test đã bị "nhìn" và nêu trong báo cáo.
3. **Metric tổng + khoảng tin cậy** (bootstrap trên test khi phù hợp).
4. **Metric theo lớp và theo slice**: nhóm dữ liệu quan trọng với nghiệp vụ (camera, điều kiện ánh sáng, độ dài văn bản, nhóm người dùng…). Slice kém → ghi vào giới hạn.
5. **Phân tích lỗi**: lấy mẫu lỗi (false positive / false negative / sai nặng nhất), phân loại nguyên nhân, đếm theo loại.
6. **Đo hiệu năng thật** trên phần cứng mục tiêu: latency p50/p95 (có warm-up), throughput, bộ nhớ đỉnh, kích thước model. Ghi batch size, độ phân giải, precision (FP32/FP16).
7. **Kết luận** với từng ngưỡng trong `docs/01`/`docs/07`: `PASS` / `FAIL` / `NEEDS-DECISION` (khi chưa có ngưỡng được duyệt).
8. **Golden set + ngưỡng regression** cho step 07: tập nhỏ cố định, output kỳ vọng, sàn metric và dung sai.
9. **Viết báo cáo + model card**, cập nhật "Kết quả thực tế" trong `docs/07`.

## Đo latency (ví dụ PyTorch)

```python
import time, statistics, torch

@torch.inference_mode()
def measure_latency(model, sample, warmup: int = 10, runs: int = 100) -> dict:
    use_cuda = next(model.parameters()).is_cuda
    for _ in range(warmup):
        model(sample)
    times = []
    for _ in range(runs):
        if use_cuda: torch.cuda.synchronize()
        t0 = time.perf_counter()
        model(sample)
        if use_cuda: torch.cuda.synchronize()
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    return {"p50_ms": statistics.median(times), "p95_ms": times[int(0.95 * len(times)) - 1]}
```

## Mẫu

**Taxonomy lỗi (trong `docs/ai/EVALUATION_REPORT.md`)**

| Loại lỗi | Số mẫu (trên N lỗi đã xem) | Ví dụ | Nguyên nhân giả định | Hướng xử lý |
|---|---|---|---|---|
| Vật thể nhỏ / xa | … | `test/cam3_0142.jpg` | Độ phân giải đầu vào thấp | Thử tăng input size (thực nghiệm mới) |

**`docs/ai/REGRESSION_THRESHOLDS.md`**

```markdown
| Kiểm tra | Dữ liệu | Sàn | Dung sai | Nguồn ngưỡng |
|---|---|---|---|---|
| F1-macro | golden set `data/golden/` (N mẫu) | ≥ <giá trị đo thật − dung sai> | 0.01 | EVALUATION_REPORT run E07 |
| Output schema | golden set | 100% hợp lệ | 0 | docs/13 |
| Latency p95 | 1 ảnh 640×640, GPU mục tiêu | ≤ <NFR-001> | — | docs/01 |
```

**`docs/ai/MODEL_CARD.md`**

```markdown
# Model Card — <tên> · <model_version>
- Chi tiết: kiến trúc, nguồn weights pretrained (license), ngày, run ID, commit.
- Mục đích sử dụng / ngoài phạm vi: ...
- Dữ liệu huấn luyện & đánh giá: data-v1 (xem DATA_CARD.md), split ...
- Kết quả: bảng metric test + khoảng tin cậy; theo lớp; theo slice.
- Hiệu năng suy luận: p50/p95, bộ nhớ, phần cứng, batch, precision.
- Giới hạn & rủi ro: slice kém, domain gap, lỗi điển hình.
- Cân nhắc đạo đức / quyền riêng tư: theo docs/14.
- Cách dùng: đường dẫn module inference, config, ví dụ input/output theo docs/13.
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Chỉ báo accuracy trên dữ liệu mất cân bằng | F1 macro, theo lớp, PR-AUC |
| Đo latency lần chạy đầu, không warm-up, không synchronize | Warm-up, đồng bộ GPU, báo p50/p95 |
| So model với số liệu paper trên dataset khác | So với baseline của chính dự án trên cùng test |
| Ngưỡng chưa duyệt → tự đặt rồi báo PASS | `NEEDS-DECISION` + đề xuất ngưỡng |
| Model card toàn điểm mạnh | Ghi đủ giới hạn, slice kém, lỗi điển hình |

## Đầu ra & tiêu chí đạt

- [ ] Test set chạy một lần cho model đã đóng băng; mọi lần chạy thêm được ghi rõ.
- [ ] Metric tổng, theo lớp, theo slice, có khoảng tin cậy khi phù hợp.
- [ ] Phân tích lỗi có taxonomy và ví dụ.
- [ ] Latency/memory đo thật, ghi đủ điều kiện đo.
- [ ] Kết luận `PASS` / `FAIL` / `NEEDS-DECISION` cho từng ngưỡng.
- [ ] `EVALUATION_REPORT.md`, `REGRESSION_THRESHOLDS.md`, `MODEL_CARD.md` và "Kết quả thực tế" trong `docs/07` đã cập nhật.

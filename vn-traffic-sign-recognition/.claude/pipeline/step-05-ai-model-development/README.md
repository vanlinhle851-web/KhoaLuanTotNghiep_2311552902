# Step 05 · Phát triển mô hình AI (AI Model Development)

> Đi từ dữ liệu thật đến một model đã được đánh giá trung thực và đóng gói thành interface suy luận mà ứng dụng gọi được — baseline trước, mọi con số đều tái lập được.

| | |
|---|---|
| **Khi nào chạy** | Sau step 04, khi các issue `area:data` / `area:model` / `type:research` của milestone M2 → M4 đã Ready. **Dự án không có thành phần AI thì bỏ qua step này.** |
| **Đầu vào bắt buộc** | `docs/05`, `docs/06`, `docs/07`, `docs/10`, `docs/13`; codebase từ step 03; dữ liệu thật (hoặc quyền truy cập); issue từ step 04 |
| **Đầu ra** | Pipeline dữ liệu + data test, manifest split, baseline, nhật ký thực nghiệm, module inference theo `docs/13`, `docs/ai/` (`DATA_CARD.md`, `EXPERIMENT_LOG.md`, `EVALUATION_REPORT.md`, `REGRESSION_THRESHOLDS.md`, `MODEL_CARD.md`), cập nhật `docs/06`, `docs/07`, `docs/16`, `docs/17` |
| **Step trước · sau** | ← [`step-04-issue-planning`](../step-04-issue-planning/) · [`step-06-business-implementation`](../step-06-business-implementation/) → |

## 🗺️ Quy trình bên trong step

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    A([🔎 A · Audit<br/>tài liệu · dữ liệu · phần cứng]) --> B[🗃️ B · Data pipeline<br/>dataset-engineering]
    B --> C[📏 C · Baseline<br/>ml-experiment-workflow]
    C --> K{Baseline chạy được<br/>và tái lập?}
    K -- Chưa --> C
    K -- Rồi --> D[🧪 D · Thực nghiệm<br/>một yếu tố mỗi lần]
    D --> E[📊 E · Đánh giá test một lần<br/>model-evaluation-reporting]
    E --> F[📦 F · Đóng gói inference<br/>theo docs/13]
    F --> G([✅ G · Bàn giao<br/>model card · ADR · docs/17])

    classDef start fill:#3BB8C3,stroke:#0E4A63,stroke-width:2px,color:#0E4A63
    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    classDef ask fill:#FFE2B3,stroke:#F28C1B,color:#0E4A63
    class A start
    class G done
    class K ask
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-ai-model-development.md`](prompts/01-ai-model-development.md) | Audit → data pipeline → baseline → thực nghiệm → đánh giá → đóng gói inference → bàn giao | `engineering-guardrails`, `issue-driven-development`, `dataset-engineering`, `ml-experiment-workflow`, `model-evaluation-reporting` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`dataset-engineering`](skills/dataset-engineering/SKILL.md) | Kiểm kê dữ liệu, schema, chất lượng nhãn, split chống leakage, versioning, data test, data card | Giai đoạn A, B |
| [`ml-experiment-workflow`](skills/ml-experiment-workflow/SKILL.md) | Baseline trước, sanity check, config-driven, seed, thư mục run, nhật ký thí nghiệm, ablation, tiêu chí dừng | Giai đoạn C, D |
| [`model-evaluation-reporting`](skills/model-evaluation-reporting/SKILL.md) | Metric theo loại bài toán, slice, phân tích lỗi, đo latency/memory thật, golden set, ngưỡng regression, model card | Giai đoạn E, F, G; dùng lại ở step 07 |
| [`issue-driven-development`](../step-00-foundation/skills/issue-driven-development/SKILL.md) *(từ step 00)* | Vòng làm một issue: đọc → kế hoạch → branch → code → test → bằng chứng → PR | Mỗi issue |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 05`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 05
   ```
   `step-00-foundation` (gồm `engineering-guardrails`, `issue-driven-development`) luôn được cài kèm.
2. Mở dự án đích bằng Claude Code, copy toàn bộ [`01-ai-model-development.md`](prompts/01-ai-model-development.md), điền mục **2. THÔNG TIN ĐẦU VÀO** (issue/milestone, vị trí dữ liệu, quyền tải dữ liệu lớn, ngân sách GPU) rồi dán vào.
3. Đọc và duyệt **báo cáo audit** (Giai đoạn A) trước khi cho phép viết code huấn luyện hoặc tải dữ liệu/model lớn.
4. Duyệt từng full run vượt ngân sách; xem `docs/ai/EXPERIMENT_LOG.md` sau mỗi chuỗi thực nghiệm.
5. Cuối step: đọc `docs/ai/EVALUATION_REPORT.md` và kết luận `PASS` / `FAIL` / `NEEDS-DECISION` cho từng ngưỡng.

> [!TIP]
> Step 05 và step 06 **chạy song song được**. Hợp đồng chung là schema suy luận trong `docs/13`: step 06 làm trước các phần không phụ thuộc model (giao diện, nghiệp vụ, database) và tích hợp model thật khi Giai đoạn F của step này xong.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Pipeline dữ liệu chạy lại được bằng một lệnh; data test pass; split qua checklist leakage.
- [ ] Baseline và model được chọn đều có kết quả validation thật, tái lập được.
- [ ] Test set chỉ chạy một lần cho model đã đóng băng; báo cáo có metric theo lớp, slice, phân tích lỗi.
- [ ] Latency/memory đo thật trên phần cứng mục tiêu và so với `NFR`.
- [ ] Module inference đúng `docs/13`, golden test pass.
- [ ] `docs/ai/*`, mục "Kết quả thực tế" trong `docs/07`, ADR trong `docs/16`, trạng thái trong `docs/17` đã cập nhật.

## ⚠️ Lưu ý

- Prompt **cấm** tải dataset/model lớn khi chưa được phép, train model chính khi chưa có baseline, dùng test set để tune, và ghi metric không đến từ log thật.
- Không có dữ liệu thật → trạng thái `BLOCKED`; dữ liệu tổng hợp chỉ dùng để kiểm tra pipeline.
- Dữ liệu, checkpoint, artifact lớn không commit vào Git.
- Kết quả `FAIL` so với ngưỡng vẫn là kết quả hợp lệ nếu thực nghiệm đúng quy trình — báo cáo trung thực và đề xuất hướng xử lý (xem tiêu chí dừng trong `docs/02`).

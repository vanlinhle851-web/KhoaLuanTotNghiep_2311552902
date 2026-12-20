# Step 01 · Khảo sát & Tài liệu kỹ thuật (Discovery & Documentation)

> Biến ý tưởng thành bộ 18 tài liệu kỹ thuật làm nguồn sự thật cho toàn dự án, **trước khi viết một dòng code**.

| | |
|---|---|
| **Khi nào chạy** | Ngay khi có ý tưởng dự án mới, hoặc khi dự án đang làm nhưng chưa có tài liệu chuẩn |
| **Đầu vào bắt buộc** | Tên dự án, ý tưởng, người dùng mục tiêu, phần cứng, môi trường, thời gian (thiếu thì AI hỏi tối đa 5 câu) |
| **Đầu ra** | `docs/00_project_overview.md` → `docs/17_project_readiness_checklist.md` + `README.md` của dự án |
| **Step trước · sau** | ← [`step-00-foundation`](../step-00-foundation/) · [`step-02-architecture-design`](../step-02-architecture-design/) → |

## 🗺️ Quy trình bên trong step (9 bước)

<div align="center">
<img src="../assets/readme/workflow.svg" alt="Quy trình 9 bước Documentation First" width="100%"/>
</div>

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    A([💡 Ý tưởng]) --> B{Đủ thông tin?}
    B -- Chưa --> Q[❓ Hỏi ≤ 5 câu<br/>requirements-engineering]
    Q --> B
    B -- Có / giả định rõ --> C[📋 Chốt yêu cầu<br/>FR · NFR · nghiệm thu]
    C --> D[🔬 Nghiên cứu<br/>technical-research-verification]
    D --> E[🏗️ Kiến trúc & pipeline AI]
    E --> F[🧪 Thực nghiệm · test · deploy]
    F --> G[📝 Sinh 18 file docs/]
    G --> H{🔁 Kiểm tra chéo<br/>docs-consistency-review}
    H -- Lỗi --> E
    H -- Đạt --> I([✅ Chốt trước khi code])

    classDef start fill:#3BB8C3,stroke:#0E4A63,stroke-width:2px,color:#0E4A63
    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    classDef ask fill:#FFE2B3,stroke:#F28C1B,color:#0E4A63
    class A start
    class I done
    class Q ask
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-documentation-blueprint.md`](prompts/01-documentation-blueprint.md) | Phân tích ý tưởng → nghiên cứu → thiết kế → sinh 18 tài liệu + README → kiểm tra chéo | `engineering-guardrails`, `requirements-engineering`, `technical-research-verification`, `docs-consistency-review` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`requirements-engineering`](skills/requirements-engineering/SKILL.md) | Chốt bài toán, Input/Output, `FR`/`NFR` có ID, nghiệm thu đo được, tiêu chí dừng | Tài liệu 00, 01, 02 |
| [`technical-research-verification`](skills/technical-research-verification/SKILL.md) | Nghiên cứu và xác minh paper, repo, dataset, phiên bản, license | Tài liệu 03, 05, 06, 08 |
| [`docs-consistency-review`](skills/docs-consistency-review/SKILL.md) | Kiểm tra chéo 18 tài liệu, 15 câu hỏi chất lượng, bảng lỗi | Cuối step; dùng lại ở step 02, 07 |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |

## 📄 Bản đồ 18 tài liệu đầu ra

| # | File | Trả lời câu hỏi |
|:-:|---|---|
| 00 | `00_project_overview.md` | Dự án là gì, vì sao làm, phạm vi tới đâu? |
| 01 | `01_requirements.md` | Input/Output, use case, yêu cầu chức năng & phi chức năng |
| 02 | `02_feasibility_study.md` | Có làm được không? Rủi ro, chi phí, tiêu chí dừng |
| 03 | `03_research_and_references.md` | Thế giới đã giải bài này thế nào? Nguồn chính thống |
| 04 | `04_system_architecture.md` | Các thành phần nói chuyện với nhau ra sao? |
| 05 | `05_ai_model_design.md` | Baseline, model ứng viên, loss, optimizer, inference |
| 06 | `06_dataset_and_data_pipeline.md` | Dữ liệu từ đâu, gán nhãn, split, chống leakage |
| 07 | `07_experiment_and_evaluation.md` | Giả thuyết, metric, ablation, quy tắc chọn model |
| 08 | `08_environment_and_setup.md` | Phiên bản tương thích, lệnh setup từng OS |
| 09 | `09_codebase_structure.md` | Cây thư mục, trách nhiệm module, quy tắc import |
| 10 | `10_implementation_roadmap.md` | Milestone M0 → M8, Definition of Done |
| 11 | `11_testing_strategy.md` | Unit, integration, data, model regression, CI |
| 12 | `12_deployment_and_mlops.md` | Đóng gói, versioning, monitoring, rollback |
| 13 | `13_api_and_interface_contracts.md` | Schema, error code, request/response mẫu |
| 14 | `14_security_privacy_and_responsible_ai.md` | Secrets, prompt injection, bias, license |
| 15 | `15_troubleshooting_and_operations.md` | Triệu chứng → nguyên nhân → khắc phục → xác minh |
| 16 | `16_architecture_decision_records.md` | Vì sao chọn A mà không chọn B? (ADR — các step sau ghi tiếp vào đây) |
| 17 | `17_project_readiness_checklist.md` | Đã sẵn sàng code chưa? Trạng thái từng hạng mục |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 01`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 01
   ```
   `step-00-foundation` luôn được cài kèm.
2. Mở dự án đích bằng Claude Code, copy toàn bộ [`01-documentation-blueprint.md`](prompts/01-documentation-blueprint.md), điền mục **2. THÔNG TIN DỰ ÁN** rồi dán vào.
3. Trả lời các câu hỏi bổ sung (tối đa 5 câu mỗi lượt) hoặc chấp nhận giả định AI đề xuất.
4. Đọc báo cáo cuối: danh sách file, kiến trúc, rủi ro, câu hỏi cần xác nhận.

> [!TIP]
> Trường nào chưa biết thì cứ để trống. Prompt đã dặn AI nêu giả định hợp lý và đánh dấu `[GIẢ ĐỊNH]` thay vì bịa thông tin.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Đủ 18 file trong `docs/`, không file nào rỗng, không còn placeholder `[PROJECT_...]`.
- [ ] Mọi yêu cầu có ID `FR-xxx` / `NFR-xxx` và tiêu chí nghiệm thu đo được.
- [ ] Bảng lỗi không nhất quán không còn lỗi `Critical` ở trạng thái OPEN.
- [ ] Mọi nguồn tham khảo có trạng thái xác minh, không có nguồn bịa.
- [ ] Người dùng đã duyệt danh sách quyết định và giả định quan trọng.

## ⚠️ Lưu ý

- Prompt **cấm** đánh dấu `DONE` khi chưa có bằng chứng, và cấm ghi benchmark giả.
- Dự án không có thành phần AI: tài liệu 05, 06, 07 vẫn tạo nhưng ghi `NOT APPLICABLE` kèm lý do, và step 05 được bỏ qua.

# Step 07 · Kiểm thử & Chất lượng (Testing & Quality)

> Cổng chất lượng trước phát hành: đo bằng bằng chứng xem dự án đã đủ chất lượng chưa, lấp lỗ hổng kiểm thử, audit bảo mật, rồi kết luận GO / GO CÓ ĐIỀU KIỆN / NO-GO.

| | |
|---|---|
| **Khi nào chạy** | Sau khi các tính năng của milestone/phiên bản đã xong ở step 05–06; trước khi public repo (step 08) và deploy (step 09). Chạy lại ở mỗi lần phát hành |
| **Đầu vào bắt buộc** | Codebase đã có tính năng, `docs/01`, `docs/07`, `docs/11`, `docs/14`, `docs/17`; tập test cố định của model (nếu có AI) |
| **Đầu ra** | Test bổ sung, báo cáo `docs/reports/quality-gate-YYYY-MM-DD.md` có kết luận, `docs/17` cập nhật theo bằng chứng, danh sách issue cho phát hiện còn mở |
| **Step trước · sau** | ← [`step-06-business-implementation`](../step-06-business-implementation/) · [`step-08-readme-publishing`](../step-08-readme-publishing/) → |

## 🔄 Luồng bên trong step

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%
flowchart LR
    A[🧪 A · Chạy toàn bộ test] --> B[🔗 B · Truy vết FR/NFR]
    B --> C[🧱 C · Lấp lỗ hổng test]
    C --> D[🔒 D · Audit bảo mật]
    D --> E[⏱️ E · Đo NFR]
    E --> F[🤖 F · Hồi quy model]
    F --> G[📚 G · Đồng bộ docs]
    G --> H{📋 H · Kết luận}
    H -- GO --> OK([🚀 Sang step 08])
    H -- NO-GO --> BACK([↩️ Quay lại step 05/06])

    classDef done fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
    classDef back fill:#FFE2B3,stroke:#F28C1B,color:#0E4A63
    class OK done
    class BACK back
```

## 🧠 Prompts (chạy theo thứ tự)

| # | Prompt | Việc làm | Skills dùng |
|:-:|---|---|---|
| 1 | [`01-quality-gate-audit.md`](prompts/01-quality-gate-audit.md) | Chạy test từ môi trường sạch → truy vết yêu cầu → lấp lỗ hổng → audit bảo mật → đo NFR → hồi quy model → đồng bộ tài liệu → báo cáo GO/NO-GO | `engineering-guardrails`, `test-suite-hardening`, `security-privacy-audit`, `model-evaluation-reporting`, `docs-consistency-review` |

## 🧩 Skills của step

| Skill | Vai trò | Dùng ở |
|---|---|---|
| [`test-suite-hardening`](skills/test-suite-hardening/SKILL.md) | Chạy test sạch, coverage, kim tự tháp test, test flaky, fixture, CI tối thiểu | Giai đoạn A, B, C |
| [`security-privacy-audit`](skills/security-privacy-audit/SKILL.md) | Secrets (cả lịch sử git), dependency, OWASP API Top 10, LLM/prompt injection, PII, license | Giai đoạn D; nên chạy lại trước step 08, 09 |
| [`engineering-guardrails`](../step-00-foundation/skills/engineering-guardrails/SKILL.md) *(từ step 00)* | Luật chung toàn quy trình | Suốt phiên |
| [`model-evaluation-reporting`](../step-05-ai-model-development/skills/model-evaluation-reporting/SKILL.md) *(mượn step 05)* | Hồi quy model trên tập test cố định, so ngưỡng và baseline | Giai đoạn F (chỉ khi có AI) |
| [`docs-consistency-review`](../step-01-discovery-documentation/skills/docs-consistency-review/SKILL.md) *(mượn step 01)* | Đồng bộ tài liệu với thực tế, cập nhật `docs/17` | Giai đoạn G |

## 🚀 Cách chạy

> [!TIP]
> Đã cài toàn bộ bằng `.\scripts\install.ps1 -Target <dự án>` thì trong Claude Code chỉ cần gõ **`/run-step 07`**, hoặc để **`/autopilot`** tự chạy cả quy trình. Các bước dưới đây dành cho cách chạy thủ công.

1. Cài skills vào dự án đích (PowerShell, chạy từ thư mục gốc repo này):
   ```powershell
   .\scripts\install.ps1 -Target "D:\du-an-cua-ban" -Steps 01,05,07
   ```
   `step-00-foundation` luôn được cài kèm; `01` và `05` để có skill mượn. Dự án không có AI vẫn nên cài `05` để prompt không báo thiếu skill (giai đoạn F sẽ ghi `NOT APPLICABLE`).
2. Mở dự án đích bằng Claude Code, dán [`01-quality-gate-audit.md`](prompts/01-quality-gate-audit.md), điền mục **2. THÔNG TIN ĐẦU VÀO** (phiên bản, môi trường, phạm vi, ngưỡng coverage, có AI hay không).
3. Đọc bảng hiện trạng test ở giai đoạn A trước khi cho AI viết test mới.
4. Nhận báo cáo `docs/reports/quality-gate-YYYY-MM-DD.md`. NO-GO → tạo issue từ danh sách phát hiện và quay lại step 05/06.

> [!WARNING]
> Audit bảo mật chỉ chạy trên dự án của bạn ở môi trường local/staging. Không cho AI quét hay thử tấn công server production hoặc hệ thống bên ngoài khi chưa cho phép rõ ràng.

## ✅ Tiêu chí qua step (exit gate)

- [ ] Toàn bộ test đã chạy từ môi trường sạch, output được lưu trong báo cáo.
- [ ] Ma trận truy vết phủ 100% `FR`/`NFR`; không có `FR` Must ở trạng thái `FAIL` hoặc `NOT TESTED`.
- [ ] Không có secrets trong repo (cả lịch sử git); không còn phát hiện bảo mật Critical/High ở trạng thái OPEN.
- [ ] `NFR` có số đã đo thật trên môi trường được nêu, hoặc ghi rõ `NOT TESTED` kèm kế hoạch.
- [ ] Model (nếu có) đạt ngưỡng trong `docs/07` trên tập test cố định.
- [ ] Báo cáo quality gate có kết luận **GO** hoặc **GO CÓ ĐIỀU KIỆN** (mọi điều kiện có issue và hạn xử lý).

## ⚠️ Lưu ý

- Không chấp nhận "CI xanh" có được nhờ skip, xoá test hoặc nới assert khi chưa có lý do được duyệt.
- Secret thật tìm thấy trong lịch sử git phải được **thu hồi/xoay khoá**; xoá khỏi code là chưa đủ.
- Fixture dev của frontend không được tính là bằng chứng tích hợp.

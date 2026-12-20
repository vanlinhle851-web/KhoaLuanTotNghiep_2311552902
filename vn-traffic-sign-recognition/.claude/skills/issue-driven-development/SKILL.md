---
name: issue-driven-development
description: Vòng làm việc chuẩn cho MỘT GitHub issue — nhận issue Ready, đọc nguồn sự thật, tạo nhánh, lập kế hoạch nhỏ, viết test, code tối thiểu, chạy kiểm tra, cập nhật tài liệu, commit có tham chiếu issue, mở pull request kèm bằng chứng và cập nhật nhãn trạng thái. Dùng mỗi khi bắt đầu code một issue ở step 05 (AI), step 06 (ứng dụng) hoặc khi sửa lỗi do step 07 phát hiện; cũng dùng khi người dùng nói "làm issue #N", "fix #N", "code task này". Thuộc step 00 · Foundation.
---

# Issue-Driven Development

> **Step 00 · Foundation** · Dùng trong: `step-00-foundation/prompts/02-issue-implementation-loop.md`, prompt của step 05, 06 và việc sửa lỗi sau step 07 · Skill liên quan: `engineering-guardrails`, `github-issue-authoring` (step 04)

Một issue → một nhánh → một pull request → bằng chứng truy vết ngược về `FR`/`NFR`. Không gộp việc, không làm "tiện tay".

## Khi nào dùng

- Bắt đầu code bất kỳ issue nào do step 04 tạo.
- Sửa lỗi phát hiện ở step 07 (quality gate) hoặc khi vận hành (step 09).
- Không dùng cho việc khám phá thuần tuý (spike) chưa có issue → tạo issue `type:spike` trước.

## Đầu vào cần có

- Số issue `#N` ở trạng thái `status:ready` (đạt Definition of Ready của step 04).
- Repo đã clone, môi trường chạy được (step 03 đã qua).
- Quyền: được tạo nhánh, commit; push/mở PR thì cần người dùng đồng ý phạm vi.

## Quy trình

1. **Nhận issue**
   ```bash
   gh issue view N --comments
   gh issue edit N --add-label "status:in-progress" --remove-label "status:ready"
   ```
   Kiểm tra issue có đủ: Objective, Source of Truth, Scope, Acceptance Criteria, Definition of Done. Thiếu → hỏi hoặc đánh `needs-decision`, **không đoán**.
2. **Đọc nguồn sự thật** được liệt kê trong issue: mục tương ứng ở `docs/01`, `docs/13`, `docs/09`, ADR liên quan trong `docs/16`, code hiện có quanh vùng sẽ sửa.
3. **Tạo nhánh** từ nhánh chính mới nhất:
   ```bash
   git switch main && git pull --ff-only
   git switch -c feat/N-ten-ngan-gon      # fix/N-..., docs/N-..., test/N-..., exp/N-... (thí nghiệm AI)
   ```
4. **Kế hoạch nhỏ** (3–8 gạch đầu dòng): file sẽ tạo/sửa, test sẽ viết, rủi ro. Nếu kế hoạch vượt phạm vi issue → tách issue mới, không mở rộng ngầm.
5. **Test trước khi có thể**: viết test cho tiêu chí nghiệm thu và business rule; chạy để thấy nó **fail đúng lý do**.
6. **Code tối thiểu** để test pass, theo cấu trúc `docs/09` và quy ước sẵn có. Không placeholder im lặng; chỗ chưa làm ghi `TODO(#N)` hoặc `TODO(#M)` trỏ tới issue khác.
7. **Kiểm tra** — chạy đủ và giữ output làm bằng chứng:
   - Test liên quan + toàn bộ test nhanh của repo.
   - Lint / format / type check theo cấu hình dự án.
   - Smoke test hoặc chạy thử tính năng thật (ảnh chụp/log nếu là UI hoặc API).
8. **Cập nhật tài liệu** nếu hành vi thay đổi: `docs/13` (API), `docs/16` (quyết định mới), `docs/17` (trạng thái), README (lệnh chạy).
9. **Commit** nhỏ, rõ, có tham chiếu issue (Conventional Commits):
   ```bash
   git add <file cụ thể>          # tránh add bừa; rà git diff --cached trước
   git commit -m "feat(api): thêm endpoint xuất báo cáo (#N)"
   ```
10. **Pull request** (chỉ push khi người dùng đồng ý):
    ```bash
    git push -u origin feat/N-ten-ngan-gon
    gh pr create --title "feat: <tóm tắt> (#N)" --body-file .pr-body.md
    gh issue edit N --add-label "status:needs-review" --remove-label "status:in-progress"
    ```
11. **Ghi Completion Evidence** vào issue (mục 14 của body issue) hoặc PR: lệnh đã chạy, kết quả, link PR.
12. **Bị chặn** ở bất kỳ bước nào → `gh issue edit N --add-label "status:blocked"` + comment lý do, phụ thuộc, đề xuất gỡ.

## Mẫu PR body (`.pr-body.md`, không commit file này)

```markdown
## Tóm tắt
<1–3 câu: thay đổi gì, vì sao>

Closes #N · Truy vết: FR-00x / NFR-00x

## Thay đổi chính
- ...

## Bằng chứng kiểm tra
| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Unit test | `pytest tests/unit -q` | 18 passed |
| Lint | `ruff check .` | 0 lỗi |
| Chạy thử | `curl -s localhost:8000/health` | `{"status":"ok"}` |

## Tiêu chí nghiệm thu (copy từ issue)
- [x] ...

## Tài liệu đã cập nhật
- docs/13_api_and_interface_contracts.md (mục ...)

## Rủi ro / việc còn lại
- ...
```

## Nhãn trạng thái (khớp taxonomy của step 04)

`status:ready` → `status:in-progress` → `status:needs-review` → (merge, issue đóng qua `Closes #N`). Nhánh phụ: `status:blocked`, `needs-decision`.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Một PR sửa 3 issue + refactor | Mỗi issue một PR; refactor là issue riêng |
| "Đã test" nhưng không có output | Bảng bằng chứng với lệnh và kết quả thật |
| Sửa luôn yêu cầu vì thấy hợp lý hơn | Comment đề xuất, gắn `needs-decision`, chờ duyệt |
| `git add -A` kéo theo `.env`, dữ liệu, model | Add file cụ thể, rà `git diff --cached` |
| Đóng issue thủ công khi chưa merge | Để `Closes #N` đóng khi PR được merge |

## Đầu ra & tiêu chí đạt

- [ ] Nhánh riêng cho issue, commit có `(#N)`.
- [ ] Mọi tiêu chí nghiệm thu của issue có test hoặc bằng chứng chạy thật.
- [ ] Test, lint, type check pass (hoặc ghi rõ cái nào chưa chạy được và vì sao).
- [ ] Tài liệu liên quan đã cập nhật.
- [ ] PR có `Closes #N`, bảng bằng chứng, nhãn trạng thái đúng.
- [ ] Không có secrets, dữ liệu thô, file model lớn trong diff.

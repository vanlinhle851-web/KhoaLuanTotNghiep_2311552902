---
name: github-issue-authoring
description: Soạn và tạo GitHub Issues chất lượng cao một cách an toàn — kiểm tra điều kiện tiên quyết (gh auth, repo tồn tại), chụp hiện trạng label/milestone/issue, viết bản nháp theo đúng cấu trúc 14 mục của prompt issue engineering, dry-run ra file kế hoạch, chờ duyệt, rồi tạo bằng lệnh gh idempotent và đối chiếu kết quả. Dùng khi cần tạo label, milestone, issue, issue template, hoặc chạy lại việc tạo issue mà không sinh bản trùng. Thuộc step 04 · Issue Planning.
---

# GitHub Issue Authoring

> **Step 04 · Issue Planning** · Dùng trong: `prompts/01-github-issue-engineering.md` (Section 3, 6–9, 12–15, 18–19) · Skill liên quan: `engineering-guardrails`, `work-breakdown-structure`

Nguyên tắc: **bản nháp trước, tạo thật sau; chạy lại bao nhiêu lần cũng không sinh bản trùng.**

## Khi nào dùng

- Đã có kế hoạch WBS (từ `work-breakdown-structure`) và cần viết body issue.
- Cần tạo/cập nhật label, milestone, issue template, `PULL_REQUEST_TEMPLATE.md`.
- Cần chạy lại sau lỗi giữa chừng (rate limit, mất mạng) mà không tạo trùng.

## Điều kiện tiên quyết (chạy ở thư mục gốc dự án)

```bash
gh --version                                   # gh đã cài
gh auth status                                 # đã đăng nhập, có scope repo (thêm project nếu dùng GitHub Projects)
gh repo view --json nameWithOwner,visibility,hasIssuesEnabled,url
```

- Repo chưa tồn tại hoặc chưa có remote → **dừng**, báo người dùng. Không tự tạo repo trong step này (tạo repo thuộc `github-publishing` ở step 08 hoặc người dùng tự tạo).
- `hasIssuesEnabled: false` → báo, không tự bật.
- Chọn chế độ theo Section 3 của prompt: **A** (chỉ lập kế hoạch) · **B** (ghi file nháp trong repo) · **C** (tạo trên GitHub). Thiếu quyền → hạ chế độ, nói rõ.

## Quy trình

1. **Chụp hiện trạng** vào `issue-drafts/snapshot/`:
   ```bash
   gh label list --limit 300 --json name,color,description > issue-drafts/snapshot/labels.json
   gh api "repos/{owner}/{repo}/milestones?state=all&per_page=100" --paginate > issue-drafts/snapshot/milestones.json
   gh issue list --state all --limit 1000 --json number,title,state,labels,milestone > issue-drafts/snapshot/issues.json
   ```
   (`{owner}/{repo}` được `gh api` tự điền khi chạy trong thư mục repo.)
2. **Viết bản nháp** mỗi issue một file `issue-drafts/issues/D-007-baseline-model.md`:
   - Đầu file: khối metadata (title, labels, milestone, depends_on, source) — xem mẫu.
   - Thân: **đúng 14 mục của Section 7 (PHASE 4 — REQUIRED ISSUE BODY STRUCTURE)** trong prompt, cộng mục đặc thù của Section 8 theo loại issue (research, data, ML, LLM, backend, frontend, MLOps). Mục không áp dụng → ghi "Không áp dụng: <lý do>", không xoá im lặng.
   - Không chép nguyên tài liệu vào issue — **link** tới `docs/...#section`.
3. **Lập kế hoạch dry-run** `issue-drafts/plan.md`: bảng label (tạo mới / cập nhật / dùng lại), milestone (tạo / dùng lại), issue (tạo / bỏ qua vì trùng `#N`), thứ tự tạo theo dependency.
4. **Kiểm tra tự động trước khi duyệt** (checklist lint bên dưới). Lỗi → sửa nháp, chưa tạo gì.
5. **Xin duyệt**: trình `plan.md` + số lượng; tạo hàng loạt chỉ khi người dùng đồng ý rõ ràng (Section 3, Mode C, bước 6).
6. **Tạo theo thứ tự**: label → milestone → issue (thứ tự topo, issue không phụ thuộc trước) → cập nhật body thay `D-xxx` bằng `#N` thật → liên kết epic/sub-issue nếu repo hỗ trợ.
7. **Đối chiếu**: liệt kê lại từ GitHub, so với `plan.md`, ghi `issue-drafts/execution-report.md` (bảng `D-xxx → #N → URL`, phần thất bại, phần còn lại).

## Lệnh idempotent

```bash
# Label: --force cập nhật màu/mô tả nếu label đã có, không tạo trùng
gh label create "type:feature" --color 1E8FA8 --description "Năng lực mới của hệ thống" --force

# Milestone: chỉ tạo khi tiêu đề chưa có
T="M2 — Chuẩn bị dữ liệu"
gh api "repos/{owner}/{repo}/milestones?state=all&per_page=100" --paginate --jq '.[].title' | grep -Fxq "$T" \
  || gh api "repos/{owner}/{repo}/milestones" -f title="$T" -f description="Xem docs/10_implementation_roadmap.md"

# Issue: kiểm tra tiêu đề trùng trước khi tạo; body luôn đọc từ file
TITLE="[MODEL] Establish and evaluate the documented baseline model"
EXIST=$(gh issue list --state all --limit 100 --search "in:title \"$TITLE\"" --json number,title --jq ".[] | select(.title==\"$TITLE\") | .number")
[ -n "$EXIST" ] && echo "Bỏ qua — đã có #$EXIST" || \
gh issue create --title "$TITLE" --body-file issue-drafts/out/D-007.body.md \
  --label "type:feature,area:model,priority:high" --milestone "M3 — Baseline"

# Cập nhật body sau khi có số issue thật
gh issue edit 42 --body-file issue-drafts/out/D-010.body.md
```

- `issue-drafts/out/*.body.md` = thân nháp đã bỏ khối metadata.
- PowerShell: luôn dùng `--body-file`, không truyền body dài inline (backtick và `$` bị PowerShell diễn giải). Lưu file UTF-8 **không BOM** để tiếng Việt hiển thị đúng.
- Tạo số lượng lớn: tạo tuần tự, nghỉ ngắn giữa các lệnh; gặp lỗi rate limit → dừng, ghi tiến độ vào `execution-report.md`, chạy lại sau (bước kiểm tra trùng sẽ bỏ qua phần đã tạo).
- Quan hệ native (sub-issue, dependency): chỉ dùng khi `gh`/GitHub API hiện hành hỗ trợ — xác minh trong tài liệu GitHub trước; nếu không, ghi `Depends on: #N` / `Blocks: #M` trong mục 10 của body.

## Mẫu

**Khối metadata đầu bản nháp**

```markdown
<!-- draft
id: D-007
title: "[MODEL] Establish and evaluate the documented baseline model"
labels: [type:feature, area:model, priority:high]
milestone: "M3 — Baseline"
depends_on: [D-005]
source: [docs/05_ai_model_design.md#baseline, FR-001]
step: step-05-ai-model-development
-->
```

**Bảng màu label gợi ý** (đồng bộ thương hiệu, không dùng màu làm tín hiệu duy nhất — luôn có chữ):

| Nhóm | Màu | Ví dụ |
|---|---|---|
| `type:*` | `1E8FA8` | `type:feature`, `type:research` |
| `area:*` | `0E4A63` | `area:data`, `area:api` |
| `priority:*` | `B60205` → `FFB547` (critical → low) | `priority:high` |
| `status:*` | `BFBFBF` | `status:blocked` |
| `needs-decision` | `F28C1B` | — |

## Checklist lint trước khi tạo (Definition of Ready — Section 14)

- [ ] Tiêu đề đúng tiền tố Section 6 và mô tả **kết quả**, không phải hoạt động.
- [ ] Đủ 14 mục Section 7 (hoặc ghi rõ "Không áp dụng").
- [ ] Mục 3 có nguồn: file + section + requirement ID.
- [ ] Tiêu chí nghiệm thu đo được, không có "works correctly", "high accuracy".
- [ ] Ngưỡng metric ML lấy từ `docs/07`; chưa có → nêu quy trình đánh giá + gắn `needs-decision`.
- [ ] Mọi label và milestone dùng trong nháp có trong `plan.md`.
- [ ] `depends_on` trỏ tới Draft ID có thật, không vòng.
- [ ] Không có secrets, dữ liệu cá nhân, đường dẫn máy cá nhân.
- [ ] Không trùng issue đã có trong snapshot.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Tạo issue ngay khi vừa đọc xong tài liệu | Nháp → plan → lint → duyệt → tạo |
| Báo "đã tạo 40 issue" khi mới ghi file nháp | Chỉ báo số đã xác nhận trên GitHub, kèm link |
| Bịa số issue `#12` trong dependency | Dùng `D-xxx`, thay bằng `#N` sau khi tạo |
| Đóng/xoá issue cũ cho "sạch" | Không bao giờ đóng/xoá/sửa issue không liên quan khi chưa được phép |
| Ghi đè issue template đang dùng | Đọc template cũ, giữ phần hữu ích, chỉ bổ sung |
| Dùng `Closes #N` trong mọi PR | Chỉ dùng khi thực sự muốn đóng issue và tiêu chí đã đạt (Section 16) |

## Đầu ra & tiêu chí đạt

- [ ] `issue-drafts/snapshot/`, `issue-drafts/issues/`, `issue-drafts/plan.md` tồn tại và khớp nhau.
- [ ] Mọi bản nháp qua checklist lint.
- [ ] Người dùng đã duyệt trước khi tạo hàng loạt (Mode C).
- [ ] `execution-report.md` có bảng `D-xxx → #N → URL` đã đối chiếu với GitHub.
- [ ] Chạy lại toàn bộ quy trình không tạo thêm bản trùng.
- [ ] File governance (Section 13) chỉ tạo khi hữu ích, không ghi đè nội dung cũ.

---
name: pipeline-autopilot
description: Cách điều phối toàn bộ quy trình step 01 → 09 một cách tự động — tìm thư mục pipeline, tạo và cập nhật file trạng thái docs/pipeline/PIPELINE_STATE.md, điền placeholder cho prompt của từng step, áp dụng chốt dừng (khởi động, ra bên ngoài, tài nguyên lớn, deploy, bế tắc), kiểm cổng chuyển step, commit cục bộ và tiếp tục phiên bị ngắt. Dùng khi chạy lệnh /autopilot hoặc /run-step, khi người dùng nói "chạy tiếp", "tiếp tục dự án", hoặc khi trong dự án có file docs/pipeline/PIPELINE_STATE.md. Thuộc step 00 · Foundation.
---

# Pipeline Autopilot

> **Step 00 · Foundation** · Dùng trong: `step-00-foundation/prompts/00-autopilot.md`, lệnh `/autopilot`, `/run-step` · Skill liên quan: `engineering-guardrails`, `project-step-navigator`, `issue-driven-development`

Mục tiêu: người dùng chỉ đưa **tên + ý tưởng**, AI tự đi hết quy trình mà vẫn **kiểm chứng được** và **dừng đúng chỗ cần con người**.

## Khi nào dùng

- Lệnh `/autopilot` (khởi động hoặc tiếp tục) và `/run-step NN` (chạy một step).
- Phiên mới trong dự án đã có `docs/pipeline/PIPELINE_STATE.md`.

## Quy trình

1. **Tìm thư mục pipeline**: `.claude/pipeline/` của dự án → `~/.claude/pipeline/`. Mỗi step là `step-NN-<tên>/` gồm `README.md` và `prompts/`. Ghi đường dẫn tìm được vào file trạng thái.
2. **Tìm skills**: `.claude/skills/` → `~/.claude/skills/`. So với bảng mục 0 của prompt sắp chạy; thiếu → báo lệnh cài.
3. **Đọc hoặc tạo file trạng thái** `docs/pipeline/PIPELINE_STATE.md` theo mẫu bên dưới. Đây là nguồn sự thật về tiến độ; mọi phiên bắt đầu bằng việc đọc nó.
4. **Chạy một prompt** của step:
   - Đọc toàn văn; liệt kê placeholder `[IN_HOA]`; điền theo bảng "Điền placeholder".
   - Thực hiện đủ các giai đoạn, dùng đúng skill trong mục 0 của prompt.
   - Lưu báo cáo bàn giao vào `docs/pipeline/reports/step-NN-<tên-prompt>.md`.
   - Cập nhật file trạng thái (Tiến độ, Đang làm, Nhật ký).
5. **Kiểm cổng step**: chép từng mục "Tiêu chí qua step" trong `README.md` của step vào bảng, ghi bằng chứng. Mục chưa đạt → sửa (tối đa 2 vòng) → vẫn chưa đạt → chốt C6.
6. **Commit cục bộ** (nếu là git repo): `git add` file cụ thể, rà `git diff --cached`, commit `chore(pipeline): hoàn tất step NN — <tóm tắt>`. Push chỉ khi quyền GitHub là `CHO PHÉP`.
7. **Chuyển step**: chế độ `AUTO` → đi tiếp; `REVIEW` → dừng ở chốt C2.

## Mẫu `docs/pipeline/PIPELINE_STATE.md`

```markdown
# PIPELINE STATE — <Tên dự án>

> File điều phối của /autopilot. AI đọc file này đầu tiên mỗi phiên. Người dùng được sửa mục "Cấu hình" và "Quyền đã cấp".

## Thông tin
- Tên dự án: <...>
- Ý tưởng: <nguyên văn người dùng>
- Có thành phần AI: CÓ | KHÔNG — <lý do>
- Thư mục pipeline: .claude/pipeline/
- Bắt đầu: YYYY-MM-DD · Cập nhật lần cuối: YYYY-MM-DD HH:mm

## Cấu hình
- Chế độ: AUTO | REVIEW

## Quyền đã cấp
| Hành động | Trạng thái | Ghi chú |
|---|---|---|
| Tạo repo GitHub PRIVATE, push | CHO PHÉP / TỪ CHỐI / CHƯA HỎI | |
| Tạo labels, milestones, issues | ... | |
| Tải dữ liệu/model lớn, huấn luyện dài, dịch vụ trả phí | HỎI KHI CẦN / CHO PHÉP / TỪ CHỐI | |
| Thay đổi server (deploy) | HỎI KHI ĐẾN STEP 09 / KHÔNG DEPLOY | Không lưu mật khẩu, key ở đây |

## Tiến độ
| Step | Trạng thái | Prompt đã chạy | Bằng chứng cổng step | Báo cáo |
|:-:|---|---|---|---|
| 01 | NOT STARTED | | | |
| ... | | | | |
| 09 | NOT STARTED | | | |

## Tiến độ module (step 06)
| Module | Phụ thuộc | Backend (03) | AI (04) | Frontend (05) | Cổng module | Bằng chứng |
|---|---|---|---|---|---|---|
| MOD-01 Định danh & phân quyền | — | DONE | N/A | DONE | ĐẠT | docs/business/modules/MOD-01-iam.md |
| MOD-02 ... | MOD-01 | IN PROGRESS | | | | |

## Đang làm
- Step: <NN> · Prompt: <tên> · Module: <MOD-xx nếu đang ở vòng module> · Giai đoạn: <...> · Issue: <#N nếu có>
- Việc kế tiếp cụ thể: <...>

## Chốt đang chờ người dùng
- (trống)

## Giả định quan trọng
- [GIẢ ĐỊNH] <...> — ảnh hưởng: <...>

## Nhật ký (mới nhất ở trên)
- YYYY-MM-DD HH:mm — <sự kiện, bằng chứng>
```

## Vòng module của step 06 (phần dài nhất)

1. Sau prompt `01-business-analysis` và `02-module-slicing-plan`, chép danh sách module từ `docs/business/MODULE_PLAN.md` vào bảng "Tiến độ module".
2. Chọn module kế tiếp = module có cột "Cách làm" = `VÒNG`, chưa `DONE`, đầu tiên có mọi phụ thuộc đã đạt cổng. Module có "Cách làm" = `PROMPT 06` (thường là báo cáo/dashboard) không vào vòng — làm ở prompt `06-cross-cutting-features`.
3. Chạy prompt 03 → 04 (chỉ khi spec module có dùng AI; không thì ghi `N/A`) → 05 với `[MODULE_ID]` = module đó. Cập nhật cột tương ứng sau mỗi prompt.
4. Kiểm **cổng module** (mục "Cổng module" trong `README.md` của step 06). Chưa đạt → sửa trong module đó (tối đa 2 vòng) → vẫn chưa đạt → chốt C6.
5. Đạt → commit cục bộ `feat(MOD-xx): hoàn tất module <tên>`, ghi bằng chứng, sang module kế tiếp.
6. Hết module → prompt 06 → 07 → 08. UAT `KHÔNG ĐẠT` → tạo việc sửa cho module liên quan, đánh module đó `IN PROGRESS`, quay lại bước 3.

## Điền placeholder

| Placeholder trong prompt step | Lấy từ |
|---|---|
| `[PROJECT_NAME]`, `[PROJECT_IDEA]` | Mục "Thông tin" của file trạng thái |
| Mục tiêu sản phẩm, người dùng, framework, dữ liệu, thời gian, ngân sách, ràng buộc | Câu trả lời C1 → suy luận từ ý tưởng → `[GIẢ ĐỊNH]` |
| Phần cứng, môi trường | Kiểm tra thật trên máy (OS, Python, `nvidia-smi` nếu có) |
| `[REPO_NAME]` | Tên dự án dạng kebab-case ASCII không dấu |
| `[PRIVATE / PUBLIC]` | Luôn `PRIVATE` trừ khi người dùng nói khác |
| `[ISSUE_NUMBER]` | Issue Ready ưu tiên cao nhất chưa bị chặn |
| `[MODULE_ID]` | Module kế tiếp theo bảng "Tiến độ module" |
| Được phép push / mở PR | Theo mục "Quyền đã cấp" |
| Thông tin VPS | Chốt C5; không có → step 09 `BLOCKED` |

## Chốt dừng

| Chốt | Điều kiện | Hành vi mặc định khi không có quyền |
|---|---|---|
| C1 Khởi động | Lần đầu chạy | Một lượt hỏi ≤ 5 câu + khối cấu hình; "OK" = mặc định |
| C2 Duyệt | Chế độ REVIEW, cuối mỗi step | AUTO: không dừng |
| C3 Ra bên ngoài | Cần GitHub mà quyền ≠ CHO PHÉP | Làm cục bộ, ghi lệnh để người dùng tự chạy |
| C4 Tài nguyên lớn | > ~1 GB tải về, > 1 giờ huấn luyện, có phí | Chạy bản nhỏ để có baseline thật |
| C5 Deploy | Đầu step 09 | Chỉ tạo tài liệu + script triển khai |
| C6 Bế tắc | Cổng step fail sau 2 vòng, NO-GO lặp lại, xung đột yêu cầu | Dừng, báo nguyên nhân, đề xuất 2–3 hướng |

## Quản lý phiên dài

- Ghi file trạng thái **trước** mọi việc dài (cài đặt, huấn luyện, chạy test lớn) và **sau** mỗi prompt.
- Giữ báo cáo chi tiết trong `docs/pipeline/reports/`, không dồn vào hội thoại.
- Khi được gọi lại: đọc file trạng thái → kiểm chứng nhanh bằng `project-step-navigator` → chạy tiếp đúng chỗ dở.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Làm step theo trí nhớ, không đọc file prompt | Đọc toàn văn prompt mỗi lần chạy |
| Hỏi người dùng ở mỗi step | Chỉ hỏi ở chốt; còn lại ghi giả định và đi tiếp |
| Đánh `DONE` khi cổng step chưa có bằng chứng | `BLOCKED` + lý do + việc cần làm |
| Push hoặc tạo issue khi quyền là `CHƯA HỎI` | Chốt C3 |
| Để trạng thái chỉ trong hội thoại | Luôn ghi vào `PIPELINE_STATE.md` |

## Đầu ra & tiêu chí đạt

- [ ] `docs/pipeline/PIPELINE_STATE.md` tồn tại, cập nhật, khớp thực tế.
- [ ] Mỗi prompt đã chạy có báo cáo trong `docs/pipeline/reports/`.
- [ ] Mỗi step có trạng thái cuối và bằng chứng cổng.
- [ ] Không có hành động vượt quyền.

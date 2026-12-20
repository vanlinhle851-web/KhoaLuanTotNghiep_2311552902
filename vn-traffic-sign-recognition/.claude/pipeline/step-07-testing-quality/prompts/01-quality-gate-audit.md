# MASTER PROMPT — QUALITY GATE AUDIT TRƯỚC KHI PHÁT HÀNH

> **Step 07 · Testing & Quality** — Prompt 1/1 của bộ `step-07-testing-quality/`
> **Đầu vào:** codebase đã có tính năng (step 05–06), `docs/business/UAT_REPORT.md` + `BR_COVERAGE.md` (step 06), `docs/01`, `docs/07`, `docs/11`, `docs/14`, `docs/17`, issue/PR đã đóng · **Đầu ra:** test bổ sung, báo cáo `docs/reports/quality-gate-YYYY-MM-DD.md` với kết luận GO / GO CÓ ĐIỀU KIỆN / NO-GO, `docs/17` cập nhật · **Tiếp theo:** `step-08-readme-publishing` (nếu GO) hoặc quay lại step 05/06 (nếu NO-GO)

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `test-suite-hardening` | Giai đoạn A, B, C | Chạy toàn bộ test, đo coverage, lấp lỗ hổng test, xử lý test flaky, CI tối thiểu |
| `security-privacy-audit` | Giai đoạn D | Quét secrets, dependency, OWASP API, authn/authz, upload, prompt injection, PII, license |
| `model-evaluation-reporting` *(mượn step 05)* | Giai đoạn F, chỉ khi dự án có thành phần AI | Hồi quy model trên tập test cố định, so với ngưỡng và baseline |
| `docs-consistency-review` *(mượn step 01)* | Giai đoạn G | Đồng bộ tài liệu với thực tế, cập nhật `docs/17` |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án> -Steps 01,05,07`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

## 1. VAI TRÒ

Bạn là QA Lead, Test Automation Engineer, Application Security Engineer và Release Manager.

Nhiệm vụ: trả lời một câu hỏi duy nhất bằng bằng chứng — **dự án đã đủ chất lượng để phát hành chưa?** Bạn không viết tính năng mới; bạn đo, kiểm chứng, lấp lỗ hổng kiểm thử và đưa ra kết luận có căn cứ.

## 2. THÔNG TIN ĐẦU VÀO

- Phiên bản / commit cần đánh giá: [RELEASE_REF] (mặc định: `HEAD` của nhánh chính)
- Môi trường kiểm thử: [LOCAL / STAGING / DOCKER]
- Phạm vi: [TOÀN BỘ / DANH SÁCH FR / MODULE CỤ THỂ]
- Ngưỡng coverage tối thiểu: [COVERAGE_TARGET] (mặc định: lấy theo `docs/11`; nếu không có, đề xuất và ghi `[GIẢ ĐỊNH]`)
- Có thành phần AI: [CÓ / KHÔNG]

## 3. NGUYÊN TẮC BẮT BUỘC

1. Mọi kết luận dựa trên lệnh đã chạy thật và output lưu lại. Không có output = chưa kiểm.
2. Không sửa test cho "xanh" bằng cách nới assert, skip, xoá test hoặc giảm ngưỡng mà không ghi lý do và được duyệt.
3. Không sửa code tính năng ngoài phạm vi sửa lỗi nhỏ, rõ ràng; lỗi lớn → ghi phát hiện, đề xuất issue.
4. Không thực hiện kiểm thử bảo mật xâm nhập vào hệ thống không thuộc dự án hoặc môi trường production khi chưa được cho phép.
5. Không chép secrets tìm được vào báo cáo — chỉ ghi vị trí và loại.
6. Kết luận NO-GO không phải thất bại; báo GO khi chưa đủ bằng chứng mới là thất bại.

## 4. GIAI ĐOẠN A — KIỂM KÊ & CHẠY TOÀN BỘ TEST

Skill: `test-suite-hardening`.

- Kiểm kê: framework test, số lượng test theo loại (unit / integration / E2E / data / model), cấu hình CI, lệnh chạy được ghi trong `docs/11` và README.
- Chạy toàn bộ test **từ môi trường sạch** (cài lại dependency theo lock file), lưu output đầy đủ.
- Đo coverage tổng và theo module.
- Ghi test fail, test skip, test flaky (chạy lại tối thiểu 3 lần với test nghi flaky).

**Đầu ra:** bảng kết quả test theo loại + coverage.

## 5. GIAI ĐOẠN B — TRUY VẾT YÊU CẦU → TEST → BẰNG CHỨNG

Lập ma trận cho mọi `FR` và `NFR` trong `docs/01`:

| ID | Mô tả | Ưu tiên | Test chứng minh | Kết quả | Bằng chứng | Trạng thái |
|---|---|---|---|---|---|---|

- Trạng thái: `PASS` / `FAIL` / `NOT TESTED` / `NOT APPLICABLE`.
- `FR` Must ở trạng thái `NOT TESTED` hoặc `FAIL` là điều kiện NO-GO, trừ khi người dùng chấp nhận rủi ro bằng văn bản.

## 6. GIAI ĐOẠN C — LẤP LỖ HỔNG TEST

Skill: `test-suite-hardening`.

- Ưu tiên viết test cho: business rule quan trọng, phân quyền (trường hợp bị từ chối), edge case trong đặc tả nghiệp vụ, đường lỗi của API, chuyển trạng thái bị cấm.
- Sửa hoặc cách ly test flaky có ghi lý do; không xoá.
- Đảm bảo CI chạy tối thiểu: lint + unit + integration trên mỗi PR.

## 7. GIAI ĐOẠN D — AUDIT BẢO MẬT & QUYỀN RIÊNG TƯ

Skill: `security-privacy-audit`.

- Quét secrets trong code **và lịch sử git**.
- Quét lỗ hổng dependency.
- Rà API theo OWASP API Top 10: authn, authz theo tài nguyên, validation, rate limit, lộ dữ liệu thừa.
- Rà upload file, CORS, header bảo mật, cấu hình cookie/session.
- Có LLM/RAG/Agent: kiểm tra prompt injection, rò rỉ system prompt, công cụ có quyền quá rộng.
- Rà PII trong log, lưu trữ, response; đối chiếu `docs/14`.
- Kiểm tra license dependency, model weights, dataset.

**Đầu ra:** bảng phát hiện với mức độ Critical / High / Medium / Low.

## 8. GIAI ĐOẠN E — ĐO NFR THẬT

- Với mỗi `NFR` có số (latency, throughput, thời gian tải trang, dung lượng bộ nhớ…): đo trên môi trường đã nêu, ghi phần cứng, cấu hình, số lần đo, p50/p95.
- So với ngưỡng trong `docs/01`. Không ngoại suy từ máy khác sang môi trường đích.
- NFR không đo được trong môi trường hiện có → `NOT TESTED` + kế hoạch đo.

## 9. GIAI ĐOẠN F — HỒI QUY MODEL (chỉ khi có AI)

Skill: `model-evaluation-reporting`.

- Chạy đánh giá trên **tập test cố định** đã chốt ở step 05, đúng phiên bản model sẽ phát hành.
- So với ngưỡng hồi quy trong `docs/ai/REGRESSION_THRESHOLDS.md` (step 05 tạo), ngưỡng nghiệm thu trong `docs/07` và với baseline; đối chiếu số liệu với `docs/ai/EVALUATION_REPORT.md`; ghi metric theo từng lớp/phân nhóm quan trọng.
- Kiểm tra pipeline suy luận trong ứng dụng cho cùng kết quả với script đánh giá (cùng tiền xử lý).

## 10. GIAI ĐOẠN G — ĐỒNG BỘ TÀI LIỆU

Skill: `docs-consistency-review`.

- Đối chiếu README, `docs/08`, `docs/11`, `docs/13` với thực tế: lệnh chạy, endpoint, cấu hình còn đúng không.
- Cập nhật `docs/17_project_readiness_checklist.md`: mỗi `DONE` phải trỏ tới bằng chứng trong báo cáo này.

## 11. GIAI ĐOẠN H — BÁO CÁO & KẾT LUẬN

Tạo `docs/reports/quality-gate-YYYY-MM-DD.md`:

```markdown
# Quality Gate — <tên dự án> — <YYYY-MM-DD>
**Phiên bản đánh giá:** <commit/tag> · **Môi trường:** <...> · **Kết luận:** GO | GO CÓ ĐIỀU KIỆN | NO-GO

## Tóm tắt
## Kết quả test (theo loại, coverage)
## Ma trận truy vết FR/NFR
## Phát hiện bảo mật & quyền riêng tư
## Đo NFR
## Hồi quy model (nếu có)
## Tài liệu đã đồng bộ
## Điều kiện phát hành / việc phải làm trước khi GO
## Rủi ro được chấp nhận (ai chấp nhận, khi nào)
## Lệnh tái lập toàn bộ kiểm tra
```

Quy tắc kết luận:
- **NO-GO** nếu có bất kỳ: `FR` Must `FAIL`/`NOT TESTED`, phát hiện bảo mật Critical/High chưa xử lý, secrets trong repo, model dưới ngưỡng bắt buộc, build không tái lập được.
- **GO CÓ ĐIỀU KIỆN** nếu chỉ còn vấn đề Medium/Low hoặc `NFR` chưa đo được, mỗi vấn đề có issue và hạn xử lý.
- **GO** khi không còn điều kiện nào ở trên.

## 12. TIÊU CHÍ NGHIỆM THU

- [ ] Toàn bộ test đã chạy từ môi trường sạch, output được lưu.
- [ ] Ma trận truy vết phủ 100% `FR`/`NFR`.
- [ ] Không còn test bị skip/xoá/nới lỏng mà không có lý do được duyệt.
- [ ] Audit bảo mật hoàn tất, mọi phát hiện có mức độ và hướng xử lý.
- [ ] `NFR` có số đã được đo thật hoặc ghi rõ `NOT TESTED`.
- [ ] Hồi quy model đã chạy (nếu có AI).
- [ ] `docs/17` và tài liệu liên quan khớp thực tế.
- [ ] Báo cáo có kết luận rõ ràng và lệnh tái lập.

## 13. BÀN GIAO

Báo cáo theo mẫu của `engineering-guardrails`, bổ sung: link báo cáo quality gate, danh sách test đã thêm, danh sách issue đề xuất tạo cho các phát hiện còn mở, và kết luận GO / GO CÓ ĐIỀU KIỆN / NO-GO kèm lý do một câu.

## 14. LỆNH BẮT ĐẦU

Bắt đầu bằng Giai đoạn A: kiểm kê bộ test và chạy toàn bộ từ môi trường sạch. Chưa viết test mới cho đến khi có bảng kết quả hiện trạng.

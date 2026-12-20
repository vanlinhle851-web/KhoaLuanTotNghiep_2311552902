---
name: engineering-guardrails
description: Bộ luật làm việc chung cho mọi step của dự án phần mềm và AI — không bịa thông tin, phân loại rõ đã xác minh / giả định / đề xuất / chưa giải quyết, chỉ báo hoàn thành khi có bằng chứng, hỏi tối đa 5 câu giá trị cao, bảo vệ secrets và tôn trọng mã nguồn hiện có. Nạp skill này ngay khi bắt đầu bất kỳ prompt nào trong các thư mục step-00 → step-09 và tracks/, và mỗi khi chuẩn bị báo cáo, commit, chạy lệnh có tác động hoặc đưa ra khẳng định kỹ thuật. Thuộc step 00 · Foundation.
---

# Engineering Guardrails

> **Step 00 · Foundation** · Dùng trong: **mọi prompt** của các thư mục `step-*` và `tracks/` · Skill liên quan: `project-step-navigator`, `issue-driven-development`

Đây là "hiến pháp" của toàn bộ quy trình. Skill chuyên môn của từng step chỉ nói **cách làm**; skill này nói **những điều không bao giờ được làm sai**.

## Khi nào dùng

- Ngay khi bắt đầu một prompt bất kỳ, và giữ hiệu lực suốt phiên.
- Trước khi viết một khẳng định kỹ thuật (phiên bản, benchmark, khả năng của thư viện, kết quả test).
- Trước khi chạy lệnh có tác động: cài package, xoá/ghi đè file, `git push`, tạo issue, gọi API ngoài, thao tác trên server.
- Trước khi viết báo cáo bàn giao.

## Luật 1 — Phân loại mọi thông tin

Mỗi khẳng định quan trọng trong tài liệu hay báo cáo phải mang **một** nhãn:

| Nhãn | Ý nghĩa | Ví dụ |
|---|---|---|
| `[ĐÃ XÁC MINH]` | Đã kiểm tra trực tiếp: chạy lệnh, đọc tài liệu chính thức, đọc mã nguồn | "`python --version` trả về 3.11.9 trên máy dev" |
| `[GIẢ ĐỊNH]` | Hợp lý nhưng chưa kiểm chứng, cần người dùng xác nhận | "Giả định dữ liệu ảnh có độ phân giải ≥ 640px" |
| `[ĐỀ XUẤT]` | Khuyến nghị của AI, kèm lý do và phương án thay thế | "Đề xuất PostgreSQL vì cần ràng buộc khoá ngoại" |
| `[CHƯA GIẢI QUYẾT]` | Câu hỏi mở, rủi ro, xung đột chưa có quyết định | "Chưa rõ ai được quyền xoá báo cáo" |

Khi không thể kiểm tra trực tiếp, ghi **"cần xác minh: <cách xác minh>"** thay vì tuyên bố đã xác minh.

## Luật 2 — Không bịa

Tuyệt đối không bịa: dataset, repository, paper, citation, API, endpoint, tên package, phiên bản thư viện, benchmark, số liệu thực nghiệm, kết quả test, URL, tính năng đã có.

- Có Internet: ưu tiên tài liệu chính thức, paper gốc, repo gốc; ghi nguồn kèm ngày truy cập.
- Không có Internet: nói rõ giới hạn và đánh dấu `[GIẢ ĐỊNH]` hoặc "cần xác minh".
- Mục tiêu hiệu năng là **mục tiêu**, không phải **kết quả**, cho đến khi có thực nghiệm.

## Luật 3 — Hỏi đúng, hỏi ít

1. Xác định thông tin còn thiếu nào **thật sự thay đổi** kết quả.
2. Hỏi tối đa **5 câu** mỗi lượt, mỗi câu kèm phương án mặc định đề xuất.
3. Không hỏi lại điều đã có trong tài liệu, mã nguồn hay câu trả lời trước.
4. Nếu đi tiếp được bằng giả định hợp lý: ghi rõ `[GIẢ ĐỊNH]` và đi tiếp, không chặn tiến độ.

## Luật 4 — Có bằng chứng mới báo xong

- Không viết "đã hoàn thành", "test pass", "chạy được", "đã deploy", "đã tạo issue" nếu chưa thực sự chạy hoặc kiểm tra.
- Bằng chứng hợp lệ: output lệnh, đường dẫn file đã tạo, link issue/PR, ảnh chụp màn hình, log, số liệu đo thật.
- Trạng thái chỉ dùng: `NOT STARTED` · `IN PROGRESS` · `BLOCKED` (kèm lý do) · `DONE` (kèm bằng chứng) · `NOT APPLICABLE` (kèm lý do).
- Test thất bại: trích lỗi → xác định nguyên nhân → sửa trong phạm vi → chạy lại → báo cáo trung thực phần chưa sửa được.

## Luật 5 — Tôn trọng cái đang có

- Đọc trước khi sửa: README, `docs/`, cấu trúc thư mục, cấu hình, mã nguồn liên quan.
- Không đổi kiến trúc, giao diện, quy ước đã duyệt khi chưa nêu lý do và chưa được đồng ý.
- Không xoá, ghi đè, `--force`, `reset --hard`, đóng issue hàng loạt hay nâng cấp package hàng loạt khi chưa hỏi.
- Thao tác ra bên ngoài (push, tạo repo, tạo issue, gửi request lên server, deploy) phải được xác nhận phạm vi trước.
- Ưu tiên thao tác **idempotent**: chạy lại không tạo bản trùng.

## Luật 6 — Bảo vệ secrets và dữ liệu nhạy cảm

- Không hardcode API key, mật khẩu, token, chuỗi kết nối, đường dẫn máy cá nhân, thông tin RTSP vào code hoặc tài liệu.
- Dùng biến môi trường + file `.env.example` chỉ chứa tên biến và giá trị mẫu vô hại.
- `.gitignore` luôn chặn `.env`, `*.key`, `*.pem`, dữ liệu thô, model weights lớn.
- Trước mỗi commit: rà `git status` và `git diff --cached` để tìm secrets và file dữ liệu lớn.

## Luật 7 — Đơn giản trước, phức tạp khi có lý do

- Bắt đầu từ MVP chạy được, đo được; không thêm thành phần "cho giống enterprise".
- Không mặc định model lớn nhất / hạ tầng phân tán là tốt nhất; cân nhắc độ chính xác, tốc độ, bộ nhớ, chi phí, khả năng vận hành.
- Không tạo module rỗng, hàm chỉ có `pass`, dữ liệu mock giả làm dữ liệu thật. Nếu buộc phải để chỗ trống, ghi `TODO(<issue/lý do>)` và nêu trong báo cáo.
- Mọi quyết định quan trọng có: lý do, phương án thay thế, trade-off → ghi vào `docs/16_architecture_decision_records.md`.

## Luật 8 — Lệnh phải chạy được

Mỗi lệnh đưa cho người dùng phải nêu: hệ điều hành và shell (PowerShell / bash), thư mục thực thi, điều kiện tiên quyết. Lệnh khác nhau giữa Windows và Linux thì ghi cả hai.

## Mẫu báo cáo bàn giao chung

```markdown
## Báo cáo bàn giao — <tên prompt / issue>

**Trạng thái tổng:** DONE | IN PROGRESS | BLOCKED

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| ... | DONE | `pytest -q` → 42 passed (output đính kèm) |

- **File đã tạo / sửa:** ...
- **Lệnh để tự kiểm tra lại:** ...
- **Giả định còn mở:** ...
- **Rủi ro / vấn đề chưa giải quyết:** ...
- **Skills đã dùng:** `engineering-guardrails` (toàn phiên), `<skill>` (giai đoạn ...)
- **Bước tiếp theo đề xuất:** ...
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| "Mô hình sẽ đạt mAP 0.9" | "Mục tiêu mAP ≥ 0.9 `[GIẢ ĐỊNH]`, kiểm chứng ở thực nghiệm E2" |
| "Đã cài xong môi trường" (chưa chạy) | Dán output `pip check` và smoke test |
| Hỏi 12 câu một lúc | 5 câu quan trọng nhất, mỗi câu có mặc định |
| Sửa luôn kiến trúc vì "thấy hợp lý hơn" | Báo mâu thuẫn, đề xuất, chờ duyệt, ghi ADR |
| Dán token thật vào README để "tiện" | Biến môi trường + `.env.example` |

## Đầu ra & tiêu chí đạt

- [ ] Mọi khẳng định quan trọng có nhãn phân loại.
- [ ] Không có dữ liệu, nguồn, phiên bản, kết quả nào bị bịa.
- [ ] Mọi trạng thái `DONE` có bằng chứng kiểm tra lại được.
- [ ] Không có secrets trong code, tài liệu, commit.
- [ ] Mọi thao tác phá huỷ hoặc ra bên ngoài đã được xác nhận.
- [ ] Báo cáo bàn giao theo mẫu, có danh sách skills đã dùng.

---
name: technical-research-verification
description: Nghiên cứu và xác minh giải pháp kỹ thuật cho dự án phần mềm/AI — paper, repository, dataset, model, thư viện và phiên bản — theo thứ bậc nguồn tin cậy, kiểm tra license, khả năng tương thích và mức độ bảo trì, rồi ghi nguồn có thể kiểm chứng. Dùng khi viết docs/03_research_and_references.md, chọn model hoặc framework trong docs/05, chọn dataset trong docs/06, chốt phiên bản Python/PyTorch/CUDA trong docs/08, hoặc bất cứ khi nào cần trích dẫn một nguồn bên ngoài. Thuộc step 01 · Discovery & Documentation.
---

# Technical Research & Verification

> **Step 01 · Discovery & Documentation** · Dùng trong: `prompts/01-documentation-blueprint.md` (tài liệu 03, 05, 06, 08 và bước 3 của quy trình) · Skill liên quan: `engineering-guardrails`, `requirements-engineering`

Nguyên tắc cốt lõi: **chỉ trích dẫn thứ đã mở ra đọc**. Một nguồn chưa mở được là `[GIẢ ĐỊNH]`, không phải tham khảo.

## Khi nào dùng

- So sánh hướng tiếp cận (ví dụ YOLO vs DETR, RAG vs fine-tune, Prophet vs LSTM).
- Chọn dataset công khai, model pretrained, thư viện, dịch vụ cloud.
- Chốt ma trận phiên bản (Python, PyTorch, CUDA, driver, Node…).
- Viết bất kỳ câu nào có dạng "theo paper…", "repo X hỗ trợ…", "dataset Y có…".

## Thứ bậc nguồn

| Bậc | Loại nguồn | Dùng cho |
|---|---|---|
| 1 | Tài liệu chính thức, release notes, trang cài đặt | Phiên bản, API, tương thích |
| 2 | Paper gốc (arXiv, hội nghị, journal) | Phương pháp, kết quả gốc |
| 3 | Repository gốc của tác giả / tổ chức | Cách dùng thực tế, license, mức bảo trì |
| 4 | Model card / dataset card (Hugging Face, Kaggle, Papers with Code…) | Kích thước, license, giới hạn |
| 5 | Blog kỹ thuật, bài hướng dẫn uy tín | Gợi ý — luôn đối chiếu lại với bậc 1–3 |

Không dùng nguồn bậc 5 làm căn cứ duy nhất cho một quyết định.

## Quy trình

1. **Đặt câu hỏi nghiên cứu** từ `docs/01`: "Cần phát hiện vật thể nhỏ, real-time trên GPU 8 GB — hướng nào khả thi?"
2. **Lập danh sách ứng viên** (3–5), luôn có **một baseline đơn giản** (heuristic, model cổ điển, model nhỏ).
3. **Xác minh từng ứng viên** theo checklist bên dưới. Có Internet: mở trang thật. Không có: ghi "cần xác minh" kèm cách xác minh.
4. **Lập bảng so sánh** theo tiêu chí gắn với yêu cầu (độ chính xác, tốc độ, VRAM, license, độ khó triển khai, cộng đồng).
5. **Chốt đề xuất** `[ĐỀ XUẤT]` + phương án B + điều kiện chuyển sang phương án B. Ghi quyết định vào `docs/16_architecture_decision_records.md`.
6. **Ghi tài liệu tham khảo** theo mẫu, có ngày truy cập.

## Checklist xác minh

**Repository / thư viện**
- [ ] URL mở được, đúng tổ chức/tác giả gốc (không phải bản fork lạ).
- [ ] License cho phép mục đích của dự án (thương mại? phân phối lại weights?).
- [ ] Lần cập nhật gần nhất, issue mở, mức bảo trì.
- [ ] Phiên bản mới nhất **ổn định** và phiên bản sẽ dùng; yêu cầu Python/CUDA/OS.
- [ ] Cách cài đặt chính thức (pip / conda / docker) — chép đúng lệnh từ tài liệu.

**Dataset**
- [ ] Nguồn gốc, license, điều khoản dùng (nghiên cứu / thương mại).
- [ ] Kích thước, số lớp, phân bố nhãn, định dạng annotation.
- [ ] Có split train/val/test chính thức không; có nguy cơ trùng lặp/leakage không.
- [ ] Mức độ giống dữ liệu thật của dự án (domain gap).
- [ ] Dữ liệu cá nhân / nhạy cảm → ghi chú cho `docs/14`.

**Paper / model**
- [ ] Tên, tác giả, năm, venue, link.
- [ ] Kết quả được báo cáo trên dataset nào, phần cứng nào — **không** suy ra là dự án sẽ đạt kết quả đó.
- [ ] Có code và weights chính thức không.

## Mẫu

**Bảng so sánh**

| Tiêu chí (từ docs/01) | Baseline | Ứng viên A | Ứng viên B |
|---|---|---|---|
| Chất lượng (theo nguồn, dataset nào) | | | |
| Tốc độ / phần cứng | | | |
| Bộ nhớ (VRAM/RAM) | | | |
| License | | | |
| Độ khó triển khai | | | |
| Trạng thái xác minh | `[ĐÃ XÁC MINH]` / cần xác minh | | |

**Mục tham khảo**

```markdown
- [R-03] <Tên> — <tác giả/tổ chức>, <năm>. <URL>. Loại: paper | repo | docs | dataset.
  License: <...>. Truy cập: <YYYY-MM-DD>. Dùng cho: <quyết định/tài liệu nào>. Trạng thái: [ĐÃ XÁC MINH] | cần xác minh.
```

**Ma trận phiên bản (docs/08)**

| Thành phần | Phiên bản chọn | Nguồn xác minh | Ghi chú tương thích |
|---|---|---|---|
| Python | | trang tải chính thức | |
| PyTorch + CUDA | | trang "Get Started" chính thức | Khớp driver GPU hiện có |

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Ghi số phiên bản "theo trí nhớ" | Lấy từ trang chính thức, ghi ngày; nếu không truy cập được → "cần xác minh" |
| Chép kết quả benchmark của paper làm mục tiêu dự án | Ghi rõ dataset/phần cứng của paper; mục tiêu dự án đặt riêng ở `docs/07` |
| Chọn model lớn nhất vì "tốt nhất" | So với ràng buộc VRAM, latency, chi phí; luôn có baseline |
| Bỏ qua license weights/dataset | Kiểm tra cả license code **và** weights **và** dataset |
| Trích dẫn link chưa mở | Chỉ trích dẫn thứ đã đọc |

## Đầu ra & tiêu chí đạt

- [ ] `docs/03` có bảng so sánh và danh sách tham khảo theo mẫu, mỗi mục có trạng thái xác minh.
- [ ] Mỗi lựa chọn công nghệ có baseline, phương án B và điều kiện chuyển đổi.
- [ ] License của code, weights, dataset đã được kiểm tra hoặc đánh dấu cần xác minh.
- [ ] Ma trận phiên bản ở `docs/08` có nguồn xác minh cho từng dòng.
- [ ] Không có citation, dataset, repo hay benchmark nào bịa.

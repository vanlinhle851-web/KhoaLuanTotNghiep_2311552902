---
name: docs-consistency-review
description: Kiểm tra chéo bộ tài liệu kỹ thuật docs/00 → docs/17 (và README) để phát hiện mâu thuẫn, thiếu sót, link hỏng, sơ đồ Mermaid lỗi và trạng thái checklist không có bằng chứng; trả về bảng lỗi có mức độ nghiêm trọng và cách xử lý. Dùng sau khi sinh hoặc sửa tài liệu, trước khi chốt giai đoạn Documentation, trước khi chuyển sang step thiết kế/implementation, hoặc khi người dùng hỏi "tài liệu đã nhất quán chưa". Thuộc step 01 · Discovery & Documentation.
---

# Docs Consistency Review

> **Step 01 · Discovery & Documentation** · Dùng trong: `prompts/01-documentation-blueprint.md` (mục 7 Tiêu chuẩn chất lượng, bước 8–9) · Cũng dùng lại ở step 02 và 07 khi tài liệu thay đổi · Skill liên quan: `engineering-guardrails`, `requirements-engineering`

Bộ 18 tài liệu chỉ có giá trị khi **chúng nói cùng một câu chuyện**. Skill này tìm những chỗ chúng nói khác nhau.

## Khi nào dùng

- Ngay sau khi sinh xong `docs/00` → `docs/17`.
- Khi một tài liệu thay đổi (ví dụ đổi model ở `docs/05`) — rà các tài liệu bị ảnh hưởng.
- Trước khi chuyển sang step 02 (kiến trúc) hoặc step 03 (bootstrap).

## Quy trình

1. **Kiểm kê**: liệt kê file thực có trong `docs/`, so với 18 file chuẩn; ghi file thiếu, file thừa, file rỗng.
2. **Trích "sự thật cốt lõi"** vào một bảng tạm: tên dự án, bài toán, input/output, danh sách `FR`/`NFR`, model chính + baseline, dataset, metric chính + ngưỡng, phần cứng, phiên bản Python/framework, cấu trúc thư mục gốc, milestone, endpoint API, nơi deploy.
3. **Đối chiếu theo cặp** bằng ma trận bên dưới. Mỗi điểm lệch → một dòng trong bảng lỗi.
4. **Kiểm tra kỹ thuật** Markdown:
   - Link tương đối trỏ tới file có thật.
   - Khối Mermaid có loại sơ đồ hợp lệ ở dòng đầu, không dùng ký tự gây lỗi parser trong nhãn chưa đặt trong dấu nháy.
   - Heading phân cấp đúng, không nhảy cấp.
5. **Trả lời 15 câu hỏi chất lượng** (bên dưới) — mỗi câu: Có / Không / Một phần + dẫn chứng (file + mục).
6. **Sửa** lỗi `Critical` và `Major` ngay nếu nằm trong phạm vi; lỗi cần người dùng quyết định → đưa vào danh sách xác nhận trước khi code.
7. **Cập nhật `docs/17`**: mọi hạng mục `DONE` phải có bằng chứng; nếu không → hạ về `IN PROGRESS`.

## Ma trận đối chiếu

| Cặp tài liệu | Phải khớp ở điểm |
|---|---|
| 01 ↔ 07 | Mỗi `NFR` / mục tiêu AI có metric và cách đo trong kế hoạch thực nghiệm |
| 01 ↔ 13 | Mỗi `FR` có giao diện hoặc endpoint tương ứng; schema khớp Input/Output |
| 01 ↔ 11 | Mỗi `FR` Must có ít nhất một loại test |
| 05 ↔ 06 | Định dạng, kích thước, tiền xử lý dữ liệu khớp input của model |
| 05 ↔ 08 | Framework, phiên bản, phần cứng đủ cho model đã chọn |
| 04 ↔ 09 | Mỗi thành phần kiến trúc có thư mục/module tương ứng |
| 09 ↔ 10 | Mỗi milestone tạo ra module có trong cây thư mục |
| 04 ↔ 12 | Thành phần triển khai khớp kiến trúc; có rollback |
| 06 ↔ 14 | Dữ liệu cá nhân/nhạy cảm có biện pháp bảo vệ và license |
| 02 ↔ 10 | Rủi ro và tiêu chí dừng gắn với milestone cụ thể |
| 03 ↔ 05/06 | Mọi model/dataset được chọn có trong tài liệu tham khảo |
| 16 ↔ tất cả | Mọi quyết định lớn (model, DB, framework, deploy) có ADR |
| README ↔ docs | Mô tả, lệnh setup, cấu trúc thư mục không mâu thuẫn |

## 15 câu hỏi chất lượng

1. Các tài liệu có nhất quán với nhau? 2. Input và output đã rõ ràng? 3. Mô hình phù hợp dữ liệu và tài nguyên? 4. Có baseline để so sánh? 5. Có cách đo lường thành công? 6. Có kế hoạch chống data leakage? 7. Lệnh setup có khả năng chạy thật? 8. Cấu trúc thư mục khớp roadmap? 9. Module có trách nhiệm rõ ràng? 10. Có kiểm thử ở mỗi giai đoạn? 11. Có kế hoạch triển khai và rollback? 12. Còn giả định chưa xác minh nào? 13. Nguồn tham khảo có thật? 14. Có rủi ro bảo mật/pháp lý đáng kể? 15. Có phần nào quá phức tạp so với MVP?

## Mẫu bảng lỗi

| ID | Tài liệu | Mô tả mâu thuẫn | Mức độ | Cách xử lý | Trạng thái |
|---|---|---|---|---|---|
| C-01 | 05 ↔ 08 | 05 chọn model cần ~12 GB VRAM, 08 ghi GPU 8 GB | Critical | Đổi sang biến thể nhỏ hơn hoặc giảm batch; cập nhật ADR | OPEN |
| C-02 | 01 ↔ 13 | FR-004 (xuất báo cáo) chưa có endpoint | Major | Thêm `GET /reports/{id}` vào 13 | FIXED |

Mức độ: **Critical** (chặn implementation / sai về kỹ thuật) · **Major** (gây làm lại một phần) · **Minor** (trình bày, chính tả, link).

## Lệnh kiểm tra nhanh (bash, chạy ở thư mục gốc dự án)

```bash
# File chuẩn còn thiếu
for n in 00 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17; do ls docs/${n}_*.md >/dev/null 2>&1 || echo "THIẾU docs/${n}_*.md"; done
# File rỗng hoặc quá ngắn (< 20 dòng)
for f in docs/*.md; do [ "$(wc -l < "$f")" -lt 20 ] && echo "QUÁ NGẮN: $f"; done
# Placeholder chưa thay
grep -nE '\[(PROJECT_|TODO|TBD)[A-Z_]*\]' docs/*.md README.md
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Chỉ đọc lướt từng file riêng lẻ | Trích sự thật cốt lõi rồi đối chiếu theo cặp |
| Tự đánh dấu `DONE` cho checklist | `DONE` chỉ khi có bằng chứng |
| Sửa âm thầm một quyết định lớn | Ghi lỗi, đề xuất, cập nhật ADR |
| Bỏ qua README | README là cửa vào — phải khớp docs |

## Đầu ra & tiêu chí đạt

- [ ] Bảng kiểm kê 18 file (có / thiếu / rỗng).
- [ ] Bảng lỗi không nhất quán theo mẫu; không còn lỗi `Critical` ở trạng thái OPEN khi chốt step.
- [ ] 15 câu hỏi có câu trả lời kèm dẫn chứng.
- [ ] Link nội bộ và Mermaid đã được kiểm tra.
- [ ] `docs/17` phản ánh đúng trạng thái thực tế.
- [ ] Danh sách quyết định cần người dùng xác nhận trước khi code.

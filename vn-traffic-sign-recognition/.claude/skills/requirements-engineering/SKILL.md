---
name: requirements-engineering
description: Biến một ý tưởng dự án phần mềm/AI mơ hồ thành bài toán chốt được — input/output rõ ràng, use case, yêu cầu chức năng và phi chức năng có mã định danh, tiêu chí nghiệm thu đo được, phạm vi trong/ngoài và tiêu chí dừng. Dùng khi phân tích ý tưởng, viết docs/00_project_overview.md, docs/01_requirements.md, docs/02_feasibility_study.md, hoặc khi cần hỏi người dùng các câu hỏi làm rõ yêu cầu. Thuộc step 01 · Discovery & Documentation.
---

# Requirements Engineering

> **Step 01 · Discovery & Documentation** · Dùng trong: `prompts/01-documentation-blueprint.md` (mục 2, tài liệu 00 → 02, bước 1–2 của quy trình) · Skill liên quan: `engineering-guardrails`, `technical-research-verification`

Mục tiêu: sau skill này, **bất kỳ kỹ sư nào** đọc `docs/01_requirements.md` cũng trả lời được: hệ thống nhận gì, trả gì, cho ai, đúng đến mức nào thì được coi là xong.

## Khi nào dùng

- Nhận ý tưởng dự án mới (thường điền ở mục **2. THÔNG TIN DỰ ÁN** của prompt).
- Viết hoặc sửa `docs/00`, `docs/01`, `docs/02`.
- Phát hiện yêu cầu mơ hồ ở step sau (02, 04, 06) và cần quay lại chốt.

## Đầu vào cần có

Tên dự án, ý tưởng, người dùng mục tiêu, mục tiêu sản phẩm (research / prototype / web app / API / production), phần cứng, thời gian, ngân sách, ràng buộc. Thiếu thì xử lý theo Luật 3 của `engineering-guardrails`.

## Quy trình

1. **Viết lại bài toán trong 3 câu**: *Ai* gặp *vấn đề gì*, hiện đang giải quyết *thế nào*, và dự án thay đổi điều gì. Nếu không viết được 3 câu này → chưa đủ thông tin.
2. **Xác định loại bài toán AI** (nếu có): classification / detection / segmentation / generation / retrieval / forecasting / recommendation / agent… Một ý tưởng có thể gồm nhiều bài toán con — tách riêng.
3. **Đặc tả Input/Output** bằng bảng (mẫu bên dưới): kiểu dữ liệu, định dạng, kích thước, nguồn, tần suất, ví dụ cụ thể.
4. **Liệt kê actor và use case** chính (tối đa 5–8 use case cho MVP). Mỗi use case: actor → hành động → kết quả mong đợi.
5. **Viết yêu cầu có mã định danh**:
   - Chức năng: `FR-001`, `FR-002`… — một yêu cầu = một hành vi kiểm thử được.
   - Phi chức năng: `NFR-001`… — luôn có con số và điều kiện đo (ví dụ "p95 latency ≤ 300 ms với ảnh 640×640 trên GPU RTX 3060").
   - Mã định danh này là xương sống cho truy vết ở step 04 (issue) và step 07 (quality gate). **Không đổi số** khi đã công bố; yêu cầu bị huỷ thì đánh dấu `DEPRECATED`.
6. **Ưu tiên bằng MoSCoW**: Must / Should / Could / Won't (lần này). MVP = toàn bộ Must.
7. **Tiêu chí nghiệm thu** dạng Given / When / Then cho mỗi `FR` Must; metric định lượng cho phần AI (ghi `[GIẢ ĐỊNH]` cho ngưỡng chưa có thực nghiệm).
8. **Phạm vi**: In scope / Out of scope / Để sau. Ghi rõ những gì người dùng *có thể tưởng* là có nhưng không có.
9. **Khả thi và tiêu chí dừng** (`docs/02`): rủi ro dữ liệu, rủi ro kỹ thuật, phần cứng, chi phí, pháp lý; điều kiện nào thì **dừng hoặc đổi hướng** (ví dụ "sau M3 baseline mà F1 < 0.5 thì xem lại bài toán").
10. **Vòng hỏi**: gom các điểm mù thành ≤ 5 câu, mỗi câu có mặc định đề xuất.

## Mẫu

**Bảng Input/Output**

| Hạng mục | Input | Output |
|---|---|---|
| Kiểu dữ liệu | Ảnh RGB | Danh sách bounding box + nhãn + confidence |
| Định dạng | JPEG/PNG, ≤ 10 MB | JSON theo `docs/13_api_and_interface_contracts.md` |
| Nguồn / đích | Camera IP qua RTSP | Dashboard + bảng `detections` |
| Tần suất | 5 FPS / camera | Real-time, độ trễ ≤ 1 s `[GIẢ ĐỊNH]` |
| Ví dụ | `sample_01.jpg` | `{"label": "helmet", "conf": 0.91, "box": [..]}` |

**Bảng yêu cầu**

| ID | Loại | Mô tả | Ưu tiên | Tiêu chí nghiệm thu | Nguồn |
|---|---|---|---|---|---|
| FR-001 | Chức năng | Người dùng tải ảnh và nhận kết quả phát hiện | Must | Given ảnh hợp lệ, When gửi, Then trả JSON trong ≤ 2 s | Phỏng vấn chủ dự án |
| NFR-001 | Hiệu năng | Độ trễ suy luận | Must | p95 ≤ 300 ms trên phần cứng mục tiêu | `[GIẢ ĐỊNH]` |

**Câu hỏi làm rõ (≤ 5)**

```markdown
1. <Câu hỏi> — Mặc định nếu không trả lời: <phương án>, vì <lý do>.
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| "Hệ thống nhận diện chính xác" | "Recall ≥ 0.85 trên tập test nội bộ, đo theo docs/07" |
| Gộp nhiều hành vi vào một FR | Tách: một FR = một hành vi kiểm thử được |
| Chỉ mô tả happy path | Thêm input lỗi, rỗng, quá lớn, sai định dạng |
| Không có Out of scope | Ghi rõ những gì không làm để tránh phình phạm vi |
| Coi mục tiêu hiệu năng là cam kết | Gắn `[GIẢ ĐỊNH]` và thực nghiệm kiểm chứng |

## Đầu ra & tiêu chí đạt

- [ ] Bài toán viết được trong 3 câu, người ngoài đọc hiểu.
- [ ] Bảng Input/Output đầy đủ, có ví dụ cụ thể.
- [ ] Mọi yêu cầu có ID `FR-xxx` / `NFR-xxx`, ưu tiên MoSCoW, tiêu chí nghiệm thu đo được.
- [ ] Có In scope / Out of scope và tiêu chí dừng trong `docs/02`.
- [ ] Mọi ngưỡng chưa có thực nghiệm được gắn `[GIẢ ĐỊNH]`.
- [ ] Câu hỏi còn mở được liệt kê, không quá 5 câu mỗi lượt.

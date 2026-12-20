---
name: author-brand-kit
description: Bộ nhận diện thương hiệu tác giả Trương Tấn Nghĩa (AI Học Lập Trình) để gắn vào README và tài liệu công khai — thông tin tác giả, bảng màu chuẩn, quy tắc dùng logo, công thức badge shields.io, theme Mermaid theo palette, khối Tác giả, callout bản quyền và LICENSE All Rights Reserved song ngữ. Dùng khi viết hoặc làm mới README.md, tạo badge, tô màu sơ đồ Mermaid, thêm phần Tác giả/chữ ký, hoặc tạo file LICENSE cho một dự án. Thuộc step 08 · README & Publishing.
---

# Author Brand Kit

> **Step 08 · README & Publishing** · Dùng trong: `prompts/01-readme-generator.md` (mục 2, bước 4 viết README, bước 5 LICENSE) · Skill liên quan: `engineering-guardrails`, `animated-svg-assets`, `github-publishing`

Nguồn sự thật duy nhất cho thương hiệu tác giả. Mọi README, SVG, badge, sơ đồ đều lấy giá trị **từ đây**, không tự chế màu hay đổi thông tin.

## Khi nào dùng

- Viết `README.md` mới hoặc làm mới README cũ.
- Tạo badge, tô màu sơ đồ Mermaid, dựng khối Tác giả.
- Tạo `LICENSE` cho dự án (mặc định All Rights Reserved).

## Thông tin tác giả (giữ nguyên cho mọi dự án)

| Trường | Giá trị |
|---|---|
| Họ tên | Trương Tấn Nghĩa |
| Thương hiệu | AI Học Lập Trình |
| Slogan | 🔥 Never give up 🔥 |
| GitHub | https://github.com/TruongTanNghia |
| Portfolio | https://nghia-dev-profile.vercel.app |
| TikTok | https://www.tiktok.com/@aihoclaptrinh |
| Watermark | `© Trương Tấn Nghĩa · AI Học Lập Trình` |

Không thêm email, số điện thoại hay liên kết khác nếu tác giả chưa cung cấp.

## Bảng màu

| Vai trò | Tên | Hex | Dùng cho |
|---|---|---|---|
| Chính | Navy | `#0E4A63` | Chữ chính, viền, badge nền tối |
| Phụ | Teal | `#3BB8C3` | Điểm nhấn phụ, node bắt đầu |
| Phụ đậm | Teal đậm | `#1E8FA8` | Đường nối, line chart |
| Nhấn | Cam | `#F28C1B` | Điểm nhấn chính, node kết thúc, highlight |
| Nhấn nhạt | Cam nhạt | `#FFB547` | Badge phụ, nền ghi chú |
| Nền | Kem | `#FCF6EC` | Nền banner, nền node |
| Nền đậm | Kem đậm | `#F3E3CC` | Gradient nền, viền nhạt |

Quy tắc tương phản: chữ trắng chỉ đặt trên Navy hoặc Cam `#F28C1B`; chữ trên nền Teal, Cam nhạt, Kem dùng Navy.

## Logo

1. Dùng file logo **có sẵn trong dự án** (thường là `assets/brand/logo.jpeg`, có dự án để ở `img/Logo.jpeg`). Không có → hỏi người dùng đường dẫn, **không** tự vẽ logo thay thế.
2. Không sửa màu, cắt, kéo méo logo.
3. Kích thước: đầu README `width="150"`, khối Tác giả `width="90"`.
4. GitHub lọc bỏ thuộc tính `style` khi hiển thị README, nên `style="border-radius:…"` không có tác dụng trên GitHub. Muốn bo góc thật thì dùng file logo đã bo sẵn; nếu không có, chấp nhận góc vuông.

## Badge shields.io

Công thức: `https://img.shields.io/badge/<NHÃN>-<GIÁ_TRỊ>-<HEX không có #>?style=<kiểu>&logo=<slug>&logoColor=white`

- Escape trong nhãn: dấu cách → `_`, gạch ngang thật → `--`, gạch dưới thật → `__`.
- Hàng chính `style=for-the-badge`; hàng phụ nhỏ `style=flat-square`.
- Badge nói về **trạng thái thật** (công nghệ đang dùng, giấy phép, ngôn ngữ). Không tạo badge "build passing", "coverage 95%" nếu không có CI/đo thật.

```markdown
![Private](https://img.shields.io/badge/Access-Private-0E4A63?style=for-the-badge&logo=github&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3BB8C3?style=for-the-badge&logo=python&logoColor=white)
![Language](https://img.shields.io/badge/Ngôn_ngữ-Tiếng_Việt-FFB547?style=for-the-badge)
![Status](https://img.shields.io/badge/-Hoàn_thành-3BB8C3?style=flat-square)
![WIP](https://img.shields.io/badge/-Đang_phát_triển-F28C1B?style=flat-square)
```

Phiên bản ghi trong badge (ví dụ `Python-3.11`) phải lấy từ cấu hình thật của dự án (`pyproject.toml`, `package.json`, `docs/08`).

## Theme Mermaid theo palette

Mỗi sơ đồ bắt đầu bằng một dòng `%%{init: …}%%`. Chọn theo loại sơ đồ:

```text
flowchart / stateDiagram / classDiagram / erDiagram:
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FCF6EC','primaryTextColor':'#0E4A63','primaryBorderColor':'#0E4A63','lineColor':'#1E8FA8','fontFamily':'Segoe UI, Arial'}}}%%

sequenceDiagram:
%%{init: {'theme':'base','themeVariables':{'actorBkg':'#3BB8C3','actorBorder':'#0E4A63','actorTextColor':'#0E4A63','signalColor':'#0E4A63','signalTextColor':'#0E4A63','noteBkgColor':'#FFE2B3','noteBorderColor':'#F28C1B','fontFamily':'Segoe UI, Arial'}}}%%

pie:
%%{init: {'theme':'base','themeVariables':{'pie1':'#3BB8C3','pie2':'#0E4A63','pie3':'#F28C1B','pie4':'#FFB547','pieTitleTextColor':'#0E4A63','pieSectionTextColor':'#FFFFFF','pieLegendTextColor':'#0E4A63','fontFamily':'Segoe UI, Arial'}}}%%

timeline / mindmap:
%%{init: {'theme':'base','themeVariables':{'cScale0':'#3BB8C3','cScale1':'#1E8FA8','cScale2':'#FFB547','cScale3':'#F28C1B','primaryColor':'#F28C1B','primaryTextColor':'#0E4A63','fontFamily':'Segoe UI, Arial'}}}%%
```

Lớp màu cho node trong flowchart:

```text
classDef start fill:#3BB8C3,stroke:#0E4A63,stroke-width:2px,color:#0E4A63
classDef done  fill:#F28C1B,stroke:#0E4A63,stroke-width:2px,color:#FFFFFF
classDef ask   fill:#FFE2B3,stroke:#F28C1B,color:#0E4A63
```

## Callout bản quyền (khi giấy phép là All Rights Reserved)

```markdown
> [!IMPORTANT]
> **Tài liệu riêng tư — All Rights Reserved.** Đây là tài sản của **Trương Tấn Nghĩa (AI Học Lập Trình)**.
> Không sao chép, phân phối lại hoặc sử dụng thương mại khi chưa có sự đồng ý bằng văn bản. Xem [LICENSE](LICENSE).
```

Với MIT / Apache-2.0: bỏ callout này, dùng văn bản giấy phép chuẩn và ghi đúng tên tác giả, năm.

## Khối Tác giả (cuối README)

```html
<div align="center">

<img src="assets/brand/logo.jpeg" alt="AI Học Lập Trình" width="90"/>

### Trương Tấn Nghĩa
**AI Học Lập Trình** · _🔥 Never give up 🔥_

[![GitHub](https://img.shields.io/badge/GitHub-TruongTanNghia-0E4A63?style=for-the-badge&logo=github&logoColor=white)](https://github.com/TruongTanNghia)
[![Portfolio](https://img.shields.io/badge/Portfolio-nghia--dev--profile-3BB8C3?style=for-the-badge&logo=vercel&logoColor=white)](https://nghia-dev-profile.vercel.app)
[![TikTok](https://img.shields.io/badge/TikTok-@aihoclaptrinh-F28C1B?style=for-the-badge&logo=tiktok&logoColor=white)](https://www.tiktok.com/@aihoclaptrinh)

<br/>

<img src="assets/signature.svg" alt="Chữ ký Trương Tấn Nghĩa" width="460"/>

<sub>© [NĂM_HIỆN_TẠI] Trương Tấn Nghĩa — AI Học Lập Trình. All Rights Reserved.</sub>

</div>
```

Thay đường dẫn logo và chữ ký đúng với vị trí file thật trong dự án; `[NĂM_HIỆN_TẠI]` lấy từ ngày hệ thống, không đoán.

## LICENSE

- All Rights Reserved: dùng mẫu [`templates/LICENSE-all-rights-reserved.md`](templates/LICENSE-all-rights-reserved.md), thay `[YEAR]`, `[PROJECT_NAME]`, lưu thành file `LICENSE` (không đuôi) ở gốc dự án.
- Giấy phép mở (MIT, Apache-2.0…): dùng nguyên văn bản chuẩn của giấy phép đó, chỉ điền năm và tên tác giả.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Tự pha màu "gần giống" thương hiệu | Chỉ dùng 7 mã hex ở bảng màu |
| Badge "build passing" khi chưa có CI | Chỉ badge phản ánh sự thật kiểm tra được |
| Logo tự vẽ lại bằng SVG | Dùng file logo gốc; thiếu thì hỏi |
| Ghi năm bản quyền theo trí nhớ | Lấy năm từ ngày hệ thống |
| Đổi slogan, thêm link mạng xã hội khác | Giữ nguyên bảng thông tin tác giả |

## Đầu ra & tiêu chí đạt

- [ ] Mọi màu trong README, SVG, Mermaid thuộc bảng màu chuẩn.
- [ ] Thông tin tác giả, 3 liên kết, slogan đúng nguyên văn.
- [ ] Logo là file gốc của dự án, đường dẫn tương đối trỏ đúng file tồn tại.
- [ ] Badge chỉ phản ánh thông tin thật; phiên bản lấy từ cấu hình dự án.
- [ ] Mỗi sơ đồ Mermaid có dòng `%%{init}%%` đúng loại sơ đồ.
- [ ] `LICENSE` khớp giấy phép đã chọn; callout bản quyền chỉ xuất hiện khi All Rights Reserved.

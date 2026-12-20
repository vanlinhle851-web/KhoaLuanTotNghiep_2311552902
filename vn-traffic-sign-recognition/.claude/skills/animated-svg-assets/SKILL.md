---
name: animated-svg-assets
description: Thiết kế và kiểm tra hình SVG động cho README hiển thị được trên GitHub — banner, sơ đồ quy trình, chữ ký tác giả — chỉ dùng SMIL, không JavaScript, không tài nguyên ngoài, font hệ thống, có role="img" và aria-label, ước lượng độ rộng chữ để không đè hình, rồi render ra PNG bằng Chrome/Edge headless để soi lỗi và dấu tiếng Việt. Dùng khi tạo hoặc sửa assets/banner.svg, assets/workflow.svg, assets/signature.svg hay bất kỳ SVG động nào nhúng vào Markdown. Thuộc step 08 · README & Publishing.
---

# Animated SVG Assets

> **Step 08 · README & Publishing** · Dùng trong: `prompts/01-readme-generator.md` (bước 2 tạo hình, bước 3 kiểm tra bằng mắt) · Skill liên quan: `engineering-guardrails`, `author-brand-kit`

GitHub hiển thị SVG qua thẻ `<img>`, nên script và tài nguyên ngoài **không chạy**, nhưng animation SMIL vẫn chạy. Skill này giữ cho hình vừa đẹp vừa chắc chắn hiển thị.

## Khi nào dùng

- Tạo banner, sơ đồ quy trình, chữ ký cho README.
- Sửa SVG bị chữ đè hình, tràn mép, mất dấu tiếng Việt.
- Trước khi commit bất kỳ file SVG nào vào `assets/`.

## Quy tắc kỹ thuật bắt buộc

1. **Chỉ SMIL**: `<animate>`, `<animateTransform>`, `<animateMotion>`, `<set>`. Không `<script>`, không thuộc tính `on*`.
2. **Không tài nguyên ngoài**: không `<image href="http…">`, không `@import`, không web font. Ảnh bitmap cần thiết thì nhúng base64 (giữ file nhỏ).
3. **Font hệ thống**:
   - Chữ thường: `'Segoe UI', 'Helvetica Neue', Arial, sans-serif`
   - Chữ ký: `'Segoe Script', 'Brush Script MT', 'Snell Roundhand', 'Apple Chancery', 'Lucida Handwriting', cursive`
4. **Escape XML**: `&` → `&amp;`, `<` → `&lt;`, `>` → `&gt;` trong text và `aria-label`.
5. **Accessibility**: thẻ gốc có `role="img"` và `aria-label="<mô tả ngắn>"`, kèm `<title>` đầu file.
6. **Kích thước**: luôn có `viewBox` và `width`/`height` khớp; README nhúng với `width="100%"`.
7. **Luôn có nền**: thêm `<rect>` nền (kem `#FCF6EC`), không để trong suốt — chữ Navy sẽ biến mất trên giao diện tối của GitHub.
8. **Màu** chỉ lấy từ bảng màu của `author-brand-kit`.
9. Lưu UTF-8, không BOM.

## Ước lượng độ rộng chữ

`độ rộng ≈ số ký tự × 0.6 × font-size` (chữ in hoa hoặc đậm: hệ số 0.65–0.7).

| Ví dụ | Tính | Kết quả |
|---|---|---|
| "AI PROJECT" in đậm, 64px | 10 × 0.7 × 64 | ≈ 448px |
| Tagline 46 ký tự, 20px | 46 × 0.6 × 20 | ≈ 552px |

- Vùng chữ bên trái banner 1200px: giữ toàn bộ chữ trong khoảng x = 60 → 640; hình minh hoạ từ x ≥ 680.
- Dấu tiếng Việt chồng (ấ, ể, ỗ, ự) cao hơn chữ hoa khoảng 0.25 × font-size: chừa khoảng cách dòng ≥ 1.3 × font-size và lề trên ≥ 0.4 × font-size.
- Không vừa → giảm font-size hoặc xuống dòng bằng `<tspan x="…" dy="…">`, **không** dùng `textLength` ép chữ.

## Bố cục chuẩn

| File | Kích thước | Nội dung |
|---|---|---|
| `assets/banner.svg` | 1200×380 | Nền gradient kem + chấm mờ; trái: nhãn nhỏ, tên dự án hai màu Navy/Cam, tagline, gạch chân tự chạy, 3–4 chip công nghệ; phải: hình minh hoạ động theo chủ đề; góc dưới: watermark |
| `assets/workflow.svg` | 1200×260 | Các bước/luồng chính, đường nối có chấm sáng chạy (`animateMotion`), nhãn giai đoạn |
| `assets/signature.svg` | 560×170 | "Trương Tấn Nghĩa" font viết tay, nét tự vẽ (`stroke-dasharray`) rồi đổ gradient Navy → Teal → Cam, gạch chân uốn lượn, dòng phụ "AI HỌC LẬP TRÌNH · NEVER GIVE UP" hiện dần |

Số bước, nhãn trong `workflow.svg` phải khớp quy trình thật của dự án (đọc README/docs), không bịa thêm bước.

## Mẫu SMIL hay dùng

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 380" width="1200" height="380"
     role="img" aria-label="Banner dự án [TÊN] — © Trương Tấn Nghĩa · AI Học Lập Trình">
  <title>Banner dự án [TÊN]</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FCF6EC"/><stop offset="1" stop-color="#F3E3CC"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="380" fill="url(#bg)"/>

  <!-- Gạch chân tự chạy dài ra -->
  <line x1="60" y1="200" x2="420" y2="200" stroke="#F28C1B" stroke-width="5" stroke-linecap="round"
        stroke-dasharray="360" stroke-dashoffset="360">
    <animate attributeName="stroke-dashoffset" from="360" to="0" dur="1.2s" fill="freeze"/>
  </line>

  <!-- Vòng xoay -->
  <circle cx="900" cy="190" r="80" fill="none" stroke="#3BB8C3" stroke-width="3" stroke-dasharray="12 10">
    <animateTransform attributeName="transform" type="rotate" from="0 900 190" to="360 900 190"
                      dur="12s" repeatCount="indefinite"/>
  </circle>

  <!-- Chấm sáng chạy dọc đường dữ liệu -->
  <path id="flow" d="M700 300 C 800 250, 1000 250, 1120 300" fill="none" stroke="#1E8FA8" stroke-width="2"/>
  <circle r="6" fill="#F28C1B">
    <animateMotion dur="3s" repeatCount="indefinite"><mpath href="#flow"/></animateMotion>
  </circle>

  <!-- Hiện dần -->
  <text x="60" y="340" font-family="'Segoe UI', Arial, sans-serif" font-size="14" fill="#0E4A63" opacity="0">
    © Trương Tấn Nghĩa · AI Học Lập Trình
    <animate attributeName="opacity" from="0" to="0.7" begin="1s" dur="1s" fill="freeze"/>
  </text>
</svg>
```

Chữ ký "tự vẽ": `<text>` có `fill="none"`, `stroke` gradient, `stroke-dasharray="1200"` + animate `stroke-dashoffset` 1200 → 0, sau đó `<animate attributeName="fill-opacity">` (hoặc một lớp `<text>` thứ hai có fill gradient) hiện dần với `begin` trễ hơn.

## Quy trình render kiểm tra (Windows PowerShell)

PNG kiểm tra lưu ở **thư mục tạm**, không lưu trong dự án.

```powershell
$browser = "C:\Program Files\Google\Chrome\Application\chrome.exe"
if (-not (Test-Path $browser)) { $browser = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" }
$out = Join-Path $env:TEMP "svg-check"; New-Item -ItemType Directory -Force $out | Out-Null
$svg = (Resolve-Path ".\assets\banner.svg").Path -replace '\\','/'

& $browser --headless=new --disable-gpu --virtual-time-budget=6000 --window-size=1200,380 `
  "--screenshot=$out\banner.png" "file:///$svg"

# Chữ ký: phóng to để soi dấu ư, ơ, ấ, ĩ
& $browser --headless=new --disable-gpu --virtual-time-budget=6000 --window-size=560,170 `
  --force-device-scale-factor=2.5 "--screenshot=$out\signature.png" "file:///$((Resolve-Path .\assets\signature.svg).Path -replace '\\','/')"
```

Linux/macOS: thay `$browser` bằng `google-chrome`, `chromium` hoặc đường dẫn Chrome trên máy.

- `--virtual-time-budget=6000` chụp trạng thái **sau khi animation chạy xong**. Muốn soi khung giữa chừng, chụp thêm với `500` và `2000`.
- `--window-size` phải đúng bằng kích thước `viewBox`, nếu không ảnh bị cắt hoặc có viền trắng.
- Mở từng PNG ra xem (công cụ đọc ảnh hoặc trình xem ảnh). Không có trình duyệt headless → nói rõ "chưa render kiểm tra được", không tuyên bố hình đã đạt.

## Checklist soi ảnh

- [ ] Không chữ nào đè lên hình minh hoạ hoặc chữ khác.
- [ ] Không phần tử nào tràn mép hay bị cắt.
- [ ] Dấu tiếng Việt đủ và đúng vị trí (ư, ơ, ấ, ể, ỗ, ự, ĩ).
- [ ] Màu đúng bảng màu, chữ đọc rõ trên nền.
- [ ] Animation kết thúc ở trạng thái đẹp (`fill="freeze"` cho hiệu ứng một lần).
- [ ] Watermark có mặt, không che nội dung.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Dùng CSS `@keyframes` hoặc JS cho animation | SMIL — chạy ổn định khi GitHub nhúng qua `<img>` |
| Tải Google Fonts trong SVG | Font hệ thống theo danh sách chuẩn |
| Viết `R&D` trong text | `R&amp;D` — nếu không, SVG lỗi và không hiển thị |
| Nền trong suốt | Luôn có `<rect>` nền kem |
| Lưu PNG kiểm tra vào `assets/` | Lưu vào thư mục tạm, không commit |
| Khẳng định "hình đẹp" khi chưa render | Render, mở ảnh, sửa, lặp lại |

## Đầu ra & tiêu chí đạt

- [ ] Có đủ `banner.svg`, `workflow.svg`, `signature.svg` (hoặc các hình README cần).
- [ ] Mọi SVG chỉ dùng SMIL, không script, không tài nguyên ngoài, có `role="img"` + `aria-label` + `<title>`.
- [ ] Đã render PNG từng file và soi theo checklist; có ghi lại số vòng sửa.
- [ ] Nội dung chữ khớp dự án thật, không bịa bước hay số liệu.

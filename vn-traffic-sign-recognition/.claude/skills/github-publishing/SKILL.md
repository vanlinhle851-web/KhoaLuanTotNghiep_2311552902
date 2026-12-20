---
name: github-publishing
description: Đưa dự án lên GitHub an toàn và kiểm chứng được — kiểm tra gh auth, git config, repo đã tồn tại hay chưa, rà secrets và file lớn trước commit, đặt core.quotepath false cho tên file tiếng Việt, commit đúng quy ước, tạo repo private/public hoặc push vào remote có sẵn, không bao giờ --force khi chưa hỏi, rồi xác minh visibility và topics. Dùng khi chuẩn bị commit/push, tạo repository mới bằng gh, đổi visibility, thêm topic, hoặc viết .gitignore cho dự án. Thuộc step 08 · README & Publishing.
---

# GitHub Publishing

> **Step 08 · README & Publishing** · Dùng trong: `prompts/01-readme-generator.md` (kiểm tra ở bước 1, bước 5 `.gitignore`, bước 6 đẩy lên GitHub) · Cũng dùng khi step 04 cần repo trên GitHub · Skill liên quan: `engineering-guardrails`, `author-brand-kit`

Đẩy code lên GitHub là **thao tác ra bên ngoài**: một khi secret đã lên remote, coi như đã lộ, kể cả khi xoá commit sau đó. Skill này đặt các chốt chặn trước mỗi bước.

## Khi nào dùng

- Lần đầu đưa dự án lên GitHub.
- Commit và push thay đổi lên remote có sẵn.
- Đổi visibility, thêm topics, mô tả repository.
- Viết hoặc rà `.gitignore`.

## Quy trình

### 1. Khảo sát (chỉ đọc)

```bash
gh auth status                       # đã đăng nhập tài khoản nào, có scope repo chưa
git config user.name; git config user.email
git rev-parse --is-inside-work-tree  # đã là git repo chưa
git remote -v                        # đã có remote chưa
git status --short
gh repo view <OWNER>/<REPO_NAME> --json name,visibility,url   # repo đã tồn tại trên GitHub chưa
```

- `gh` chưa đăng nhập → hướng dẫn người dùng tự chạy `gh auth login`; không xin token qua chat.
- `user.name`/`user.email` trống → hỏi người dùng, không tự điền.
- Tên repo đã tồn tại → hỏi: dùng repo đó (push vào) hay đổi tên. Không ghi đè.

### 2. Tên repository

ASCII, chữ thường, không dấu, nối bằng gạch ngang. Ví dụ: "Trick Lỏ Dự Án" → `trick-lo-du-an`. Đề xuất từ tên thư mục nếu người dùng để trống.

### 3. `.gitignore`

Luôn có:

```gitignore
.env
.env.*
!.env.example
*.key
*.pem
```

Thêm theo công nghệ thực tế của dự án: Python (`__pycache__/`, `.venv/`, `*.egg-info/`), Node (`node_modules/`, `dist/`), AI (`data/raw/`, `*.pt`, `*.onnx`, `runs/`, `mlruns/` — tuỳ quyết định lưu artifact ở `docs/12`), OS/editor (`.DS_Store`, `Thumbs.db`, `.vscode/`, `.idea/`).

### 4. Rà secrets và file lớn trước commit

```bash
git config core.quotepath false      # hiển thị đúng tên file tiếng Việt
git add -A
git status --short
git diff --cached --stat
# Dấu hiệu secrets trong phần sắp commit
git diff --cached | grep -nE 'AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{36}|xox[baprs]-|BEGIN [A-Z ]*PRIVATE KEY|(password|passwd|secret|token|api_key)[[:space:]]*[:=][[:space:]]*[^[:space:]]{6,}'
# File > 50 MB đang được stage
git diff --cached --name-only | while IFS= read -r f; do [ -f "$f" ] && [ "$(wc -c < "$f")" -gt 52428800 ] && echo "LỚN: $f"; done
```

- Thấy secret → **dừng**, `git restore --staged <file>`, chuyển giá trị sang biến môi trường, báo người dùng. Nếu secret đã từng được push, khuyên **thu hồi và tạo lại** secret, không chỉ xoá khỏi lịch sử.
- GitHub cảnh báo file trên 50 MB và từ chối file trên 100 MB: file lớn đưa vào `.gitignore`, Git LFS hoặc nơi lưu trữ riêng (theo `docs/12`).
- File rỗng, file nhạy cảm (`.env`, key, dump DB) → liệt kê cho người dùng trước khi commit.

### 5. Commit

Quy ước (gitmoji + tiếng Việt, đúng phong cách repo tác giả):

| Emoji | Khi dùng |
|---|---|
| ✨ | Khởi tạo / tính năng mới |
| 📝 | Tài liệu, README |
| 🎨 | Giao diện, hình ảnh, định dạng |
| ♻️ | Tái cấu trúc |
| 🐛 | Sửa lỗi |
| 🔧 | Cấu hình |

Ví dụ: `✨ Khởi tạo dự án [TÊN] với README`. Trên Windows PowerShell 5.1, nếu emoji/dấu tiếng Việt trong `-m` bị lỗi, ghi message ra file UTF-8 rồi dùng `git commit -F <file>`.

### 6. Đẩy lên GitHub — chọn đúng trường hợp

| Tình trạng | Lệnh |
|---|---|
| Chưa là git repo | `git init -b main` → bước 4–5 → `gh repo create <REPO_NAME> --private --source=. --remote=origin --push --description "<MÔ TẢ> · © Trương Tấn Nghĩa (AI Học Lập Trình)"` |
| Đã là git repo, chưa có remote | Bước 4–5 → `gh repo create … --source=. --remote=origin --push` (không `git init` lại) |
| Đã có remote | Bước 4–5 → `git push` (nhánh hiện tại). Không tạo repo mới |
| Push bị từ chối (non-fast-forward) | **Dừng, báo người dùng**. Đề xuất `git pull --rebase` sau khi xem khác biệt. Không `--force` |

- Mặc định `--private` nếu người dùng không nói rõ.
- Không bao giờ `git push --force` / `--force-with-lease`, `git reset --hard` trên nhánh đã push khi chưa được đồng ý rõ ràng.
- Đổi visibility (`gh repo edit <REPO> --visibility public --accept-visibility-change-consequences`) là thao tác ra bên ngoài → phải hỏi trước.

### 7. Hoàn thiện và xác minh

```bash
gh repo edit <OWNER>/<REPO_NAME> --add-topic <topic1>,<topic2>,<topic3>
gh repo view <OWNER>/<REPO_NAME> --json name,visibility,url,repositoryTopics
git log --oneline -3
git status --short                   # phải sạch
```

Topics: chữ thường, gạch ngang, phản ánh công nghệ thật (ví dụ `computer-vision`, `fastapi`, `pytorch`).

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| `git add -A && git commit` không xem lại | `git status --short` + `git diff --cached --stat` + quét secrets |
| `git init` lại trong repo đã có | Kiểm tra `git rev-parse` và `git remote -v` trước |
| Push bị từ chối → `--force` | Dừng, báo, đề xuất rebase sau khi xem khác biệt |
| Báo "đã public" theo lệnh vừa chạy | Xác minh bằng `gh repo view --json visibility` |
| Xoá secret khỏi commit rồi coi là an toàn | Thu hồi và tạo lại secret đã lộ |

## Đầu ra & tiêu chí đạt

- [ ] `gh auth status`, `git config` đã kiểm tra; trạng thái repo (mới / có sẵn) đã xác định.
- [ ] `.gitignore` chặn `.env`, `*.key`, `*.pem` và file theo công nghệ dự án.
- [ ] Không có secret, file > 50 MB hoặc file nhạy cảm trong commit; đã báo các file đáng ngờ.
- [ ] Không dùng `--force` hay thao tác phá huỷ khi chưa được đồng ý.
- [ ] Link repository, visibility, topics đã xác minh bằng `gh repo view`; working tree sạch.

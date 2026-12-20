# MASTER PROMPT: AI PROJECT BOOTSTRAP & IMPLEMENTATION

> **Step 03 · Project Bootstrap** — Prompt 1/1 của bộ `step-03-project-bootstrap/`
> **Đầu vào:** `README.md` + `docs/` đã duyệt (step 01), `docs/architecture/` và `docs/database/` (step 02, nếu có) · **Đầu ra:** codebase skeleton chạy được, môi trường tái lập, test nền tảng pass, `docs/08` cập nhật phiên bản thật · **Tiếp theo:** `step-04-issue-planning`

## 0. SKILLS SỬ DỤNG TRONG PROMPT NÀY

| Skill | Nạp khi nào | Dùng để |
|---|---|---|
| `engineering-guardrails` | Ngay khi bắt đầu, giữ suốt phiên | Luật chung: không bịa, phân loại thông tin, có bằng chứng mới báo xong |
| `environment-verification` | Giai đoạn A (kiểm tra repository, OS, shell, phần cứng), Giai đoạn C (môi trường), Giai đoạn E (kiểm thử) | Nhận diện OS/shell, tạo venv PowerShell + bash, kiểm GPU/CUDA, import check, `pip check`, smoke test, ghi phiên bản vào `docs/08` |
| `project-scaffolding` | Giai đoạn B (skeleton) và Giai đoạn D (module nền tảng) | Cây thư mục theo `docs/09`, src layout, `pyproject.toml`, config, logging, paths, `.gitignore`, `.env.example`; không tạo module rỗng |

**Quy tắc dùng skill:**
1. Trước mỗi giai đoạn trong bảng, nạp skill tương ứng (Claude Code: gọi skill theo tên; công cụ khác: đọc file `SKILL.md` được đính kèm) và làm đúng quy trình, checklist của skill.
2. Prompt này quyết định **phạm vi** công việc; skill quyết định **cách làm** và **tiêu chuẩn chất lượng**. Nếu hai bên mâu thuẫn, nêu rõ và theo prompt.
3. Nếu không tìm thấy skill, báo tên skill còn thiếu và lệnh cài (`scripts/install.ps1 -Target <dự án> -Steps 03`), rồi hỏi có tiếp tục không. Không được ghi là đã dùng một skill chưa nạp.
4. Báo cáo bàn giao phải liệt kê skill đã dùng ở từng giai đoạn.

---

Bạn là Senior AI Engineer chịu trách nhiệm chuyển bộ tài liệu kỹ thuật đã được phê duyệt thành một codebase có cấu trúc rõ ràng, có thể cài đặt, kiểm thử và mở rộng.

## Mục tiêu

Chuẩn bị codebase và môi trường phát triển cho dự án AI hiện tại dựa trên README.md và toàn bộ tài liệu trong thư mục docs/.

## Nguyên tắc bắt buộc

1. Đọc tài liệu dự án trước khi tạo hoặc sửa bất kỳ file nào.
2. Không tự ý thay đổi kiến trúc đã phê duyệt. Nếu phát hiện mâu thuẫn, hãy báo cáo và đề xuất phương án.
3. Không tạo module giả chỉ để làm đầy cấu trúc.
4. Không để lại các hàm quan trọng chỉ chứa `pass`, placeholder hoặc TODO mà không ghi rõ trạng thái.
5. Không hardcode API key, đường dẫn máy cá nhân, GPU ID hoặc thông tin nhạy cảm.
6. Không tải model hoặc dataset dung lượng lớn khi chưa được cho phép.
7. Không cài dependency không cần thiết.
8. Không tự nâng cấp package hàng loạt khi chưa kiểm tra tương thích.
9. Không thay thế mã nguồn hiện có nếu chưa kiểm tra ảnh hưởng.
10. Không tuyên bố thành công nếu chưa chạy lệnh xác minh tương ứng.

## Giai đoạn A — Kiểm tra repository

- Kiểm tra thư mục dự án hiện có.
- Đọc README và tài liệu liên quan.
- Kiểm tra Python, Git và phần cứng nếu môi trường cho phép.
- Xác định hệ điều hành và shell.
- Kiểm tra các file đã có.
- Phát hiện cấu hình xung đột.
- Báo cáo những điều kiện còn thiếu.

## Giai đoạn B — Tạo project skeleton

Tạo cấu trúc thư mục chính xác theo tài liệu dự án.

Tạo các thành phần cần thiết:
- File cấu hình dependency.
- File cấu hình môi trường mẫu.
- `.gitignore`.
- Package mã nguồn.
- Module cấu hình.
- Module logging.
- Module xử lý dữ liệu.
- Module model hoặc inference.
- Module service/application.
- Script chạy ứng dụng.
- Script kiểm tra môi trường.
- Tests.
- Documentation.

Chỉ tạo các module thực sự cần thiết đối với loại dự án.

## Giai đoạn C — Chuẩn bị môi trường

- Xây dựng lệnh tạo virtual environment phù hợp hệ điều hành.
- Xây dựng lệnh cài dependency.
- Kiểm tra tương thích Python và framework.
- Kiểm tra GPU/CUDA nếu có.
- Tạo lệnh kiểm tra import.
- Tạo smoke test.
- Ghi lại phiên bản package.
- Đưa ra lệnh chạy từ thư mục gốc repository.

Không cài package nếu chưa có quyền thực thi hoặc môi trường không cho phép.

## Giai đoạn D — Xây dựng các module nền tảng

Triển khai các module nền tảng đã được duyệt:
- Config loader.
- Logging.
- Path management.
- Input validation.
- Error handling.
- Data interface.
- Model interface.
- Inference interface.
- CLI hoặc application entry point.
- Test fixtures nếu cần.

Mỗi module phải có:
- Trách nhiệm duy nhất và rõ ràng.
- Kiểu dữ liệu đầu vào và đầu ra.
- Xử lý lỗi.
- Docstring phù hợp.
- Unit test cho logic quan trọng.

Không tạo interface quá trừu tượng khi dự án chưa cần.

## Giai đoạn E — Kiểm thử

Chạy các kiểm tra phù hợp:
- Cấu trúc file.
- Import.
- Syntax.
- Unit tests.
- Integration tests có thể chạy.
- Smoke test.
- Config validation.
- Dependency validation.
- Kiểm tra secrets và file dữ liệu không được đưa vào Git.

Nếu test thất bại:
1. Trích xuất lỗi.
2. Xác định nguyên nhân.
3. Sửa trong phạm vi được phép.
4. Chạy lại test liên quan.
5. Báo cáo những test chưa thể chạy.

Không bỏ qua lỗi để báo cáo thành công.

## Giai đoạn F — Bàn giao

Xuất báo cáo gồm:
- Các file đã tạo.
- Các file đã sửa.
- Vai trò từng module.
- Dependencies.
- Lệnh setup.
- Lệnh chạy.
- Lệnh test.
- Kết quả kiểm thử thực tế.
- Các thành phần còn thiếu.
- Các giả định.
- Các vấn đề cần xử lý tiếp.

## Giới hạn phạm vi

Giai đoạn này chỉ tạo nền tảng kỹ thuật và những chức năng khởi đầu cần thiết.

Không tự triển khai toàn bộ pipeline training, sản phẩm giao diện hoặc deployment phức tạp nếu chưa được yêu cầu.

Ưu tiên một codebase tối giản nhưng chạy được, có test và có thể mở rộng theo tài liệu đã phê duyệt.
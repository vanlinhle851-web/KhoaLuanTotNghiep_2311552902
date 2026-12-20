# Báo cáo khóa luận tốt nghiệp — VN-TSR

- `KLTN_VN-TSR.docx`: báo cáo theo biểu mẫu `docs/BM Khóa luận tốt nghiệp/Biểu mẫu Khóa luận tốt nghiệp.docx` (A4, Times New Roman 13, lề trái 3,5 / phải 2 / trên 2,5 / dưới 3 cm, giãn dòng 1,5).
- `KLTN_VN-TSR.pdf`: bản xuất từ Word để xem nhanh.
- `src/`: nội dung (Markdown) và chương trình dựng lại tệp `.docx`.

Bản dựng ngày 06/12/2026: 73 trang. Phần đầu đánh số i–xiii, từ Chương 1 đến hết Tài liệu tham khảo là trang 1–53, phụ lục PL1–PL5.

## Phải hoàn thiện trước khi nộp

Các chỗ tô vàng trong tệp:

1. Thông tin sinh viên chưa có: họ tên, MSSV, lớp, khoá, ngành, điện thoại, email, họ tên và học hàm của giảng viên hướng dẫn, ngày bắt đầu và kết thúc, ngày ký lời cảm ơn.
2. Kết quả chưa chạy:
   - các thực nghiệm E06 (YOLO26n), E07 (RT-DETR-L), E08 (Faster R-CNN) và E10 (YOLO11s 960);
   - đánh giá trên tập test;
   - đo tốc độ, xuất ONNX và OpenVINO.

   Khi đã chạy `python -m ml.run_queue` và `python -m ml.finalize`, cập nhật Bảng 4.3, 4.5, 4.8, 5.1 và các đoạn có ghi chú vàng.
3. Kiểm tra chất lượng nhãn (mục 4.5.3): phán định 24 mẫu được làm với công cụ hỗ trợ. Sinh viên cần tự xem lại `artifacts/reports/error_analysis/errors_E04_yolo11n_val_bg_audit.jpg`.

Mọi số liệu lấy từ `artifacts/reports/` (`summary.json`, `eval/`, `error_analysis/`, `data/`), `docs/reports/quality-gate-2026-12-06.md` và lần chạy `pytest` ngày 06/12/2026.

## Dựng lại

Chạy từ thư mục gốc repo, trong PowerShell. Cần `python-docx`; trên Windows cần Microsoft Word.

```powershell
python -X utf8 docs/thesis/src/build.py "docs/BM Khóa luận tốt nghiệp/Biểu mẫu Khóa luận tốt nghiệp.docx" "$env:TEMP\kltn.docx"
powershell -ExecutionPolicy Bypass -File docs/thesis/src/word_finalize.ps1 -In "$env:TEMP\kltn.docx" -OutDocx "$PWD\docs\thesis\KLTN_VN-TSR.docx" -OutPdf "$PWD\docs\thesis\KLTN_VN-TSR.pdf"
```

- `build.py` tự động:
  - điền bìa và trang nhiệm vụ;
  - đánh số chương, bảng, hình và tài liệu trích dẫn (IEEE, theo thứ tự xuất hiện);
  - tạo mục lục, danh mục bảng và danh mục hình;
  - chia section và đánh số trang.
- `word_finalize.ps1` mở tệp bằng Word để cập nhật mục lục và số trang, rồi xuất PDF.

Sơ đồ trong `src/diag/` được vẽ bằng Mermaid (`*.mmd`, cấu hình `cfg.json`). Ảnh màn hình trong `src/img/` được chụp từ ứng dụng ngày 06/12/2026.

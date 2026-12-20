# D06 — Sơ đồ luồng dữ liệu (Data Flow)

| Mục | Nội dung |
|---|---|
| Mã sơ đồ | D06a Luồng dữ liệu học máy (ngoại tuyến) · D06b Luồng dữ liệu ứng dụng (trực tuyến) |
| Mục tiêu | Chỉ ra dữ liệu đi từ nguồn → kiểm tra → biến đổi → lưu → truy xuất → tổng hợp → hiển thị/xuất, cùng các ranh giới tin cậy. |
| Phạm vi | Bộ dữ liệu VNTS và mọi sản phẩm phái sinh; ảnh người dùng tải lên và kết quả nhận diện. |
| Tác nhân / thành phần | Pipeline `ml/*`, backend, trình duyệt. |
| Giải thích luồng | **D06a:** ảnh + nhãn YOLO thô được kiểm tra, gom thành cảnh, chia theo cảnh, ánh xạ cứng (hardlink) sang bố cục YOLO và sinh chú thích COCO cho bộ đánh giá. Mọi file đầu ra mang `data_hash` để truy vết model ↔ phiên bản dữ liệu. **D06b:** ảnh người dùng đi qua ranh giới tin cậy (trình duyệt → server), được kiểm tra định dạng/kích thước trước khi giải mã; chỉ ảnh đã giải mã hợp lệ mới được lưu, dưới tên UUID (không dùng tên file gốc làm đường dẫn). |
| Giả định kỹ thuật | Dữ liệu cá nhân duy nhất là tên đăng nhập, họ tên, mật khẩu (băm bcrypt) và ảnh người dùng tải lên (có thể chứa biển số xe, khuôn mặt người đi đường). |
| Tài liệu liên quan | `docs/06_dataset_and_data_pipeline.md`, `docs/ai/DATA_CARD.md`, `docs/14_security_privacy_and_responsible_ai.md` |
| Trạng thái | **Existing**. |

## D06a — Dữ liệu học máy

```mermaid
flowchart LR
    SRC[("data/raw/vnts/<br/>3.216 ảnh JPG + nhãn YOLO<br/>52 lớp, 8.334 hộp")]
    VAL["Kiểm tra<br/>ảnh đọc được, toạ độ ∈ [0,1],<br/>lớp hợp lệ, 25 ảnh không có hộp"]
    SCN["Gom cảnh<br/>chênh lệch thumbnail > 30<br/>hoặc đổi kích thước, tối đa 40 khung"]
    SPL["Chia nhóm theo cảnh + phân tầng<br/>sửa lớp thiếu ở val/test"]
    LAY[("data/processed/vnts/<br/>images|labels/{train,val,test}<br/>data.yaml, annotations_{split}.json")]
    MAN[("manifest.json + data_hash<br/>dataset_stats.json")]
    RND[("data/processed/vnts_random/<br/>biến thể chia ngẫu nhiên — chỉ cho<br/>nghiên cứu rò rỉ E11")]
    TRN["Huấn luyện<br/>(chỉ đọc train + val)"]
    W[("artifacts/models/<id>/best.pt|pth<br/>run_meta.json ghi data_hash")]
    EVA["Đánh giá<br/>val nhiều lần, test một lần"]
    REP[("artifacts/reports/<br/>eval/*, summary.json, figures/*.png,<br/>tables/model_comparison.csv")]
    APP["Ứng dụng web<br/>MOD-07, registry model"]
    THS["Khóa luận<br/>(bảng, hình)"]

    SRC --> VAL --> SCN --> SPL --> LAY
    SPL --> MAN
    VAL --> RND
    LAY --> TRN --> W
    RND --> TRN
    W --> EVA
    LAY --> EVA
    EVA --> REP
    REP --> APP
    REP --> THS
```

## D06b — Dữ liệu ứng dụng và ranh giới tin cậy

```mermaid
flowchart LR
    subgraph UNTRUSTED["Vùng không tin cậy — thiết bị người dùng"]
        IMG["Ảnh / khung camera"]
        FORM["Tham số: model_id, conf, iou, bộ lọc"]
    end
    subgraph TRUSTED["Vùng tin cậy — server"]
        CHK["Kiểm tra: JWT, quyền,<br/>MIME, dung lượng, kích thước,<br/>khoảng ngưỡng (Pydantic + service)"]
        INF["Suy luận"]
        STO[("uploads/YYYYMM/uuid.jpg")]
        DB[("SQLite: runs, items,<br/>users, audit_logs")]
        AGG["Tổng hợp: /stats/overview<br/>(theo ngày, model, lớp, trạng thái duyệt)"]
        EXP["Xuất: /history/export.csv"]
    end
    VIEW["Giao diện: hộp trên ảnh,<br/>biểu đồ, bảng"]

    IMG --> CHK
    FORM --> CHK
    CHK -->|"hợp lệ"| INF
    CHK -.->|"không hợp lệ: 4xx, không lưu gì"| VIEW
    INF --> STO
    INF --> DB
    DB --> AGG --> VIEW
    DB --> EXP
    STO -->|"GET /history/{id}/image<br/>(kiểm quyền chủ sở hữu)"| VIEW
```

**Luồng dữ liệu nhạy cảm:** ảnh tải lên chỉ người tải và admin xem được (`get_run` kiểm quyền trước khi trả file); khi xoá một lượt, file ảnh bị xoá khỏi đĩa sau khi COMMIT (nếu không còn lượt nào khác dùng chung ảnh trong cùng nhóm so sánh). Khung camera thời gian thực **không** được lưu (BR-RT-01).

**Truy vết:** `ml/prepare_data.py` (`build_scenes`, `stratified_group_split`, `near_dups`), `ml/train.py`, `ml/evaluate.py`, `ml/make_report.py`; `backend/app/services/detection_service.py` (`decode_image`, `save_image`), `backend/app/routers/history.py` (`history_image`, `delete_run`, `export_csv`, `stats`).

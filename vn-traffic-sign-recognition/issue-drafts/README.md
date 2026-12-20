# Kế hoạch issue (bản nháp cục bộ) — step 04

> Chế độ **A — Planning only**: PIPELINE_STATE ghi quyền tạo label/milestone/issue trên GitHub = **TỪ CHỐI** (chưa hỏi người dùng). Toàn bộ issue ở dạng file trong thư mục này. Kịch bản tạo idempotent: `create_issues.dryrun.ps1` (chỉ chạy khi người dùng cho phép và repo đã tồn tại).
> Dự án đã có phần lớn mã (step 03/05/06 chạy song song), nên danh sách dưới đây là **phần việc còn lại** tính đến 2026-12-06; phần đã làm được ghi nhận bằng commit `ce5a7bc`, `35bd340`, `64f638e` và các báo cáo trong `docs/pipeline/reports/`.

## 1. Danh sách issue

| Issue | Tiêu đề | Milestone | Nhãn | Yêu cầu | Trạng thái |
|---|---|---|---|---|---|
| [ML-01](ML-01.md) | [ML] Hoàn tất hàng đợi thực nghiệm E03–E11 và chấm validation từng model | M4 | `type:research,area:model,priority:high` | FR-002, FR-003, FR-004, FR-005, NFR-004, NFR-005, NFR-015 | IN PROGRESS |
| [ML-02](ML-02.md) | [ML] Finalize: chấm test một lần, benchmark GPU/CPU, export ONNX/OpenVINO/TensorRT | M5 | `type:feature,area:model,area:deployment,priority:high` | FR-005, FR-006, NFR-001, NFR-002, NFR-010 | READY (chờ ML-01) |
| [ML-03](ML-03.md) | [ML] Kết hợp đa kiến trúc bằng Weighted Boxes Fusion (WBF) và so với model đơn | M5 | `type:research,area:model,priority:medium` | FR-005, FR-007 | READY (chờ ML-01) |
| [ML-04](ML-04.md) | [ML] Tài liệu AI: EXPERIMENT_LOG, EVALUATION_REPORT, MODEL_CARD, REGRESSION_THRESHOLDS + golden test | M5 | `type:documentation,type:test,area:model,priority:high` | NFR-001, NFR-006, FR-007 | IN PROGRESS (DATA_CARD xong) |
| [ML-05](ML-05.md) | [ML] Phân tích lỗi: biển nhỏ, lớp hiếm, cặp biển gương, nhầm lẫn giữa lớp | M5 | `type:research,area:model,priority:medium` | FR-007, NFR-006 | READY (chờ ML-02) |
| [BE-01](BE-01.md) | [Security] Không cho chạy ở chế độ production với secret và mật khẩu seed mặc định | M6 | `type:security,area:backend,priority:high` | NFR-007 (GAP-05) | READY |
| [BE-02](BE-02.md) | [Backend] Log có request_id, thời gian xử lý, model; không ghi token | M6 | `type:feature,area:backend,priority:medium` | NFR-014 (GAP-06) | READY |
| [BE-03](BE-03.md) | [Security] Không đưa token vào query string cho WebSocket và ảnh lịch sử | M6 | `type:security,area:backend,area:frontend,priority:medium` | NFR-007 (GAP-10) | READY (cần quyết định) |
| [BE-04](BE-04.md) | [Backend] Health check trả trạng thái CSDL và thiết bị suy luận | M6 | `type:feature,area:backend,priority:low` | FR-090 (GAP-04) | READY |
| [FE-01](FE-01.md) | [Frontend] Hoàn thiện SPA: lịch sử, thống kê, danh mục, quản trị, kết quả thực nghiệm + E2E | M6 | `type:feature,area:frontend,priority:high` | FR-020, FR-021, FR-031, FR-034, FR-040, FR-050, FR-061…063, FR-070, FR-071, FR-080…082, NFR-012 | IN PROGRESS (agent frontend) |
| [FE-02](FE-02.md) | [Feature] Nhận diện tệp video ngắn (FR-051) phía trình duyệt qua WebSocket | M6 | `type:feature,area:frontend,priority:low,needs-decision` | FR-051 (GAP-02) | BACKLOG (Should) |
| [BIZ-01](BIZ-01.md) | [Docs] Tài liệu nghiệp vụ docs/business và độ phủ quy tắc BR_COVERAGE | M6 | `type:documentation,area:documentation,priority:high` | GAP-12 | IN PROGRESS (agent nghiệp vụ) |
| [QA-01](QA-01.md) | [QA] Quality gate step 07: test, độ phủ, ruff toàn repo, rà bảo mật | M7 | `type:test,area:testing,priority:high` | NFR-011, NFR-007, NFR-008 | READY (chờ FE-01, ML-02) |
| [DOC-01](DOC-01.md) | [Docs] README, LICENSE, ghi công dữ liệu và model bên thứ ba | M8 | `type:documentation,area:documentation,priority:medium` | NFR-013 | READY (chờ ML-02) |
| [OPS-01](OPS-01.md) | [Ops] Tài liệu triển khai Ubuntu + runbook vận hành (không triển khai thật) | M8 | `type:documentation,area:deployment,priority:low` | NFR-009 | READY |
| [THS-01](THS-01.md) | [Thesis] Gói nộp: dataset gốc + split + manifest + bảng/hình cho khóa luận | M8 | `type:documentation,area:data,priority:medium` | NFR-006, NFR-013 | READY (chờ ML-02) |

## 2. Thứ tự và phụ thuộc (WBS rút gọn)

```mermaid
flowchart LR
    ML01["ML-01 hàng đợi E03–E11"] --> ML02["ML-02 finalize"]
    ML02 --> ML03["ML-03 ensemble WBF"]
    ML02 --> ML04["ML-04 tài liệu AI + golden"]
    ML02 --> ML05["ML-05 phân tích lỗi"]
    FE01["FE-01 hoàn thiện SPA"] --> BE03["BE-03 token khỏi URL"]
    FE01 --> FE02["FE-02 video (Should)"]
    BE01["BE-01 chặn secret mặc định"] --> QA01["QA-01 quality gate"]
    BE02["BE-02 log request_id"] --> QA01
    BE04["BE-04 health"] --> QA01
    FE01 --> QA01
    BIZ01["BIZ-01 tài liệu nghiệp vụ"] --> QA01
    ML04 --> QA01
    QA01 --> DOC01["DOC-01 README"]
    QA01 --> OPS01["OPS-01 triển khai (tài liệu)"]
    ML02 --> THS01["THS-01 gói nộp"]
```

## 3. Truy vết yêu cầu → issue (phần chưa đóng)

| Yêu cầu | Issue |
|---|---|
| FR-002…FR-005, NFR-004, NFR-005, NFR-015 | ML-01 |
| FR-006, NFR-001, NFR-002, NFR-010 | ML-02 |
| FR-007, NFR-006 | ML-03, ML-04, ML-05, THS-01 |
| FR-020/021, FR-031, FR-034, FR-040 (UI), FR-050, FR-061…063, FR-070/071, FR-080…082, NFR-012 | FE-01 |
| FR-051 | FE-02 |
| FR-090 | BE-04 |
| NFR-007, NFR-008 | BE-01, BE-03, QA-01 |
| NFR-011 | QA-01 |
| NFR-013 | DOC-01, THS-01 |
| NFR-014 | BE-02 |
| NFR-009 | OPS-01 |
| FR-001, FR-008, FR-010…FR-014, FR-030, FR-032, FR-033, FR-040 (API), FR-060 | **Đã có mã + test** — xem `docs/01_requirements.md` mục truy vết, `tests/` |

## 4. Nhãn (chỉ tạo khi cần)

`area:backend`, `area:data`, `area:deployment`, `area:documentation`, `area:frontend`, `area:model`, `area:testing`, `needs-decision`, `priority:high`, `priority:low`, `priority:medium`, `type:documentation`, `type:feature`, `type:research`, `type:security`, `type:test`

Quy tắc: mỗi issue đúng một `type:*`, một `priority:*`, ≥ 1 `area:*`; `needs-decision` khi cần người dùng chọn trước khi làm. Ưu tiên `high` chỉ cho việc chặn khóa luận hoặc bảo mật.

## 5. Milestone

M4 thực nghiệm · M5 đánh giá + tối ưu triển khai · M6 ứng dụng · M7 quality gate · M8 README, triển khai, gói nộp — khớp `docs/10_implementation_roadmap.md`.

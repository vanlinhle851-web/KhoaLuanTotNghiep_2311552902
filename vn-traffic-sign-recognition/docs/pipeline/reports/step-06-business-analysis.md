# Báo cáo bàn giao — Step 06 · 01-business-analysis (VN-TSR)

**Trạng thái tổng:** IN PROGRESS — bộ tài liệu nghiệp vụ đã soạn xong và tự kiểm qua; còn 1 file (`REPORTS_AND_METRICS.md`) chưa ghi được xuống đĩa và 15 câu hỏi mở chờ người dùng.

- Ngày lập: 2026-12-06. Ảnh chụp code và test mà tài liệu phản ánh: **01:23**; các phát hiện về code kiểm lại lúc **01:25**.
- `[ĐÃ XÁC MINH]` Trong lúc soạn, code backend và test được sửa song song (`detect.py`, `detection_service.py`, `history.py`, ba file test, thêm `tests/e2e/`, `tests/unit/test_schema.py`, `docs/database/`). Tài liệu đã được đồng bộ tới 01:23; thay đổi sau mốc này chưa được phản ánh.
- Đặc thù: backend đã có trước khi phân tích, nên bộ tài liệu **ghi lại hành vi thật của code**, không thiết kế mới. Không sửa code, test, `PIPELINE_STATE.md`, `docs/0*.md`, `docs/1*.md`; không commit.

## 1. Bảng hạng mục

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| `docs/business/GLOSSARY.md` | DONE | File có trên đĩa; 4 điểm lệch tên gọi G-1 … G-4 |
| `docs/business/ACTORS_AND_ROLES.md` | DONE | 7 actor, 2 vai trò kỹ thuật, UC-01 … UC-09 đều có actor |
| `docs/business/BUSINESS_PROCESSES.md` | DONE | BP-001 … BP-012; tự kiểm: 33 / 33 FR của docs/01 có dòng trong ma trận truy vết |
| `docs/business/BUSINESS_RULES.md` | DONE | 35 BR (15 có trong code + 20 đề xuất); bảng quyết định BR-DET-05 (4 dòng), BR-DET-06 (8 dòng), BR-MDL-01 … 03 (27 dòng sinh từ API thật) |
| `docs/business/STATE_MACHINES.md` | DONE | SM-001, SM-002, SM-003, mỗi SM có bảng chuyển + Mermaid `stateDiagram-v2` |
| `docs/business/PERMISSION_MATRIX.md` | DONE | 21 action × 3 vai trò; mọi endpoint ghi dữ liệu trong OpenAPI có dòng |
| `docs/business/REPORTS_AND_METRICS.md` | BLOCKED | Công cụ ghi file từ chối tên file này ("Subagents should return findings as text, not write report files"); nội dung đầy đủ đã trả về cho người điều phối để ghi |
| `docs/business/OPEN_QUESTIONS.md` | DONE | Q-01 … Q-15, bảng đối chiếu X-01 … X-10 |
| `docs/business/BR_COVERAGE.md` | DONE | 35 dòng BR → code → test; 17 phát hiện F-01 … F-17 |
| Kiểm chứng hành vi chưa có test | DONE | Script chạy trên CSDL tạm + engine giả của `tests/conftest.py`; kết quả ở mục 3 |
| Chạy bộ test | DONE | `python -X utf8 -m pytest -o addopts="" -m "not e2e and not slow" -q` → `88 passed, 11 deselected in 7.00s` (01:23) |
| Test E2E (`tests/e2e/test_ui_smoke.py`, 11 test) | NOT APPLICABLE trong phiên này | Cần server và ghi dữ liệu vào CSDL thật — ngoài quyền của phiên soạn tài liệu |
| Người dùng trả lời câu hỏi mở | BLOCKED (chờ người dùng) | `OPEN_QUESTIONS.md` mục 3 |

## 2. Kết quả tự kiểm (01:28)

```text
1. BR dinh nghia: 35 | BR trong code: 15 | BR trong ten test: 15
   BR trong code chua dinh nghia: khong
   BR trong ten test chua dinh nghia: khong
   BR duoc tham chieu trong docs/business nhung chua dinh nghia: ['BR-DET-08']
   BR dinh nghia nhung thieu trong BR_COVERAGE: khong
2. FR trong docs/01: 33 (Must 23) | FR co dong trong ma tran truy vet: 33
   FR thieu trong ma tran: khong | FR la trong ma tran: khong
3. BP: tham chieu 12 | dinh nghia 12 | tham chieu chua dinh nghia: khong
3. SM: tham chieu 3 | dinh nghia 3 | tham chieu chua dinh nghia: khong
3. RM: tham chieu 18 | FILE REPORTS_AND_METRICS.md CHUA CO TREN DIA
6. Khoi Mermaid: 7 | link tuong doi hong: MOD-06, MOD-07 -> ../REPORTS_AND_METRICS.md
```

Giải thích: `BR-DET-08` chỉ xuất hiện trong ghi chú "nếu số 04 đã được dành thì đổi sang 08", không phải một quy tắc. Hai link hỏng và dòng RM sẽ hết khi `REPORTS_AND_METRICS.md` được ghi. Mã lỗi: mọi `code` dùng trong tài liệu đều có trong `backend/` trừ `INTERNAL_ERROR` (tên đề xuất ở F-14). 25 tên test trong tài liệu không tồn tại — đều là tên **đề xuất** ở `BR_COVERAGE.md` mục 4 hoặc tiền tố viết tắt `test_BR_…_…`.

## 3. Kết quả chạy thử hành vi (01:25, CSDL tạm, engine giả, không GPU)

```text
F-01 PATCH is_default tren model thieu dong: 400 MODEL_DISABLED
F-01 kem enabled=true: 200
F-03 o CSV bat dau bang '=': True
F-04 /reports/summary.json khong token: 200
F-08 anh voi header Authorization: 401 | voi ?token: 200
F-09 kind sai: 400 VALIDATION_ERROR
F-11 admin mine=true: scope mine users 2
F-13 than {} xoa phan hoi: 200 [None]
F-07 text [1] -> ROT KET NOI: AttributeError 'list' object has no attribute 'get'
F-07 text "x" -> ROT KET NOI: AttributeError 'str' object has no attribute 'get'
F-07 text 5 -> error
F-02 sau khi khoa tai khoan + tat model, khung ke tiep -> result
```

## 4. Bàn giao

- **File đã tạo:** 8 file trong `docs/business/` nêu ở mục 1 (trừ `REPORTS_AND_METRICS.md`), báo cáo này.
- **Lệnh để tự kiểm tra lại:** ba lệnh ở `docs/business/BR_COVERAGE.md` mục 6.
- **Giả định còn mở:** `[GIẢ ĐỊNH]` mọi câu Q-xx đang lấy hành vi hiện tại của code làm câu trả lời tạm; `[GIẢ ĐỊNH]` 20 mã BR đề xuất (⊕) được chấp nhận — nếu đổi số thì sửa `BUSINESS_RULES.md` và `BR_COVERAGE.md`.
- **Rủi ro / vấn đề chưa giải quyết:** `[CHƯA GIẢI QUYẾT]` F-01 (mức Cao) và 16 phát hiện khác chưa sửa; `[CHƯA GIẢI QUYẾT]` `docs/database/` xuất hiện lúc 01:19–01:22, chưa đối chiếu với bảng sở hữu dữ liệu; code tiếp tục đổi sau 01:23.
- **Skills đã dùng:** `engineering-guardrails` (toàn phiên: nhãn thông tin, mẫu báo cáo này, không sửa ngoài phạm vi). Các tài liệu BP / BR / SM / ma trận quyền được soạn theo quy ước của prompt `01-business-analysis.md` và các skill mà prompt đó chỉ định (`business-analysis-domain-modeling`, `business-rules-engineering`, `workflow-state-machine`, `authorization-rbac`) ở phần đầu phiên, trước khi phiên bị ngắt và tiếp tục — cần xác minh lại nếu phải chứng minh từng skill đã được nạp.
- **Bước tiếp theo đề xuất:** ghi `REPORTS_AND_METRICS.md`; sửa F-01 … F-07; trả lời Q-01, Q-02, Q-06, Q-12, Q-14; thêm chú thích mã BR và đổi tên test theo `BR_COVERAGE.md` mục 3.

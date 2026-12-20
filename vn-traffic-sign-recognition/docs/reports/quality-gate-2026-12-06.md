# Quality Gate — VN-TSR — 2026-12-06

**Phiên bản đánh giá:** `6d40ae8` (nhánh `master`, chỉ commit cục bộ) · **Môi trường:** Windows 11, Python 3.11.9, RTX 3050 Laptop 4 GB (đang bận huấn luyện hàng đợi E03 → E07 trong lúc kiểm), Node/Vite build cục bộ · **Kết luận:** **NO-GO (tạm thời)** — đủ điều kiện để tiếp tục step 08 phần tài liệu, chưa đủ để phát hành bản nộp.

> Skill: `test-suite-hardening`, `security-privacy-audit`, `engineering-guardrails`. Mọi con số dưới đây lấy từ lệnh đã chạy trong phiên kiểm (output lưu ở thư mục QA tạm của phiên; lệnh tái lập ở §10). Ma trận truy vết đầy đủ: [quality-gate-2026-12-06-traceability.md](quality-gate-2026-12-06-traceability.md).

## 1. Tóm tắt

- **Test:** 196 test (182 unit/API/data + 14 E2E Playwright). Môi trường sạch cài theo `requirements.txt`: **182 passed, 1 skipped** (module E2E bỏ qua vì venv sạch không cài Playwright). E2E trên backend tạm, CSDL mới, code HEAD: **14 passed**. Độ phủ lõi `backend/app` + `vntsr`: **91,1 %** (ngưỡng NFR-011: 70 %). `ruff check .` sạch.
- **Truy vết:** 48/48 FR/NFR có dòng trong ma trận. Must: **17 PASS**, 12 PARTIAL, 1 FAIL (NFR-013), 2 NOT TESTED (FR-004, FR-006).
- **Bảo mật:** kiểm phát hiện thêm và **đã sửa** 4 lỗi có thể khai thác (S-05 … S-08), trong đó S-07 khai thác được khi **chưa đăng nhập**. Còn mở 1 mục High (S-02: lỗ hổng đã biết của web stack đang ghim; bản nâng cấp đã chạy thử xanh 182/182, **chờ người dùng duyệt**).
- **Vì sao NO-GO:** FR-004, FR-006 (Must) chưa có bằng chứng; NFR-013 (Must) FAIL; S-02 High chưa áp dụng bản sửa; hồi quy model (giai đoạn F) chưa chạy được vì tập test chỉ được dùng sau `ml.finalize`. Mọi điều kiện còn lại có đường đi rõ ở §8.

## 2. Kết quả test (theo loại, coverage)

| Loại | Vị trí | Số test | Kết quả | Ghi chú |
| --- | --- | :-: | --- | --- |
| Unit | `tests/unit/` | 43 | pass | Thêm trong QA-01: `test_run_queue.py`, `test_model_cache.py`, `test_make_report_provenance.py`, `test_prepare_split_order.py`, `test_package_submission.py`, `test_purge_storage.py` |
| API / integration (SQLite thật, engine giả) | `tests/api/` | 134 | pass | Thêm trong QA-01: `test_auth_tokens.py` (9), `test_upload_content.py` (15), `test_body_limit.py` (3), `test_qa01_traceability_gaps.py` (10), các test header/CSP/production ở `test_ops.py`, FE-01/FE-02 ở `test_frontend_feedback.py` |
| Data | `tests/data/` | 5 | pass | Chạy trên `data/processed/vnts` thật |
| E2E | `tests/e2e/test_ui_smoke.py` | 14 | pass | Backend tạm, CSDL mới, `VNTSR_E2E_MUTATING=1`; 1 lần treo trong 6 lần chạy đủ bộ của phiên (mở trình duyệt, không có request tới server) → ghi nhận flaky, chưa tái hiện lại |
| Model regression | — | 0 | NOT TESTED | Chờ `ml.finalize` (§6) |

Tổng không-e2e: venv sạch **182 passed, 1 skipped** (21,7 s); venv dev **182 passed, 14 deselected**.

**Độ phủ (venv sạch, `--cov=backend --cov=vntsr --cov=ml --cov=scripts`):**

| Module | Dòng phủ / tổng | % |
| --- | --- | --: |
| `backend/app` | 1026 / 1064 | 96,4 |
| `vntsr` | 77 / 147 | 52,4 |
| **Lõi (`backend/app` + `vntsr`)** | | **91,1** |
| `ml` | 480 / 1957 | 24,5 |
| `scripts` | 89 / 350 | 25,4 |

`vntsr/engines/frcnn.py` (0 %) và `ultra.py` (55 %) cần trọng số thật nên test API dùng engine giả; đường suy luận thật được kiểm bằng E2E và lần đo NFR-009/010 (§5). `ml/` chủ yếu là script huấn luyện/đánh giá chạy bằng artifact thật, phủ thấp là chủ ý — bằng chứng của chúng là `run_meta.json` / `metrics_*.json`.

**Hiệu lực của test mới:** với mỗi bản sửa, đã chạy lại test khi gỡ bản sửa (`git stash`) để chắc test đỏ đúng chỗ: JWT 3/9 đỏ, upload 3 test API đỏ, giới hạn thân request 2/3 đỏ.

## 3. Ma trận truy vết FR/NFR

Đầy đủ ở [quality-gate-2026-12-06-traceability.md](quality-gate-2026-12-06-traceability.md) (mục 1: từng mã; mục 3: trạng thái sau giai đoạn C).

| Trạng thái | Must | Should | Could | Cộng |
| --- | :-: | :-: | :-: | :-: |
| PASS | 17 | 3 | 0 | 20 |
| PARTIAL | 12 | 7 | 2 | 21 |
| FAIL | 1 | 1 | 0 | 2 |
| NOT TESTED | 2 | 3 | 0 | 5 |
| **Cộng** | **32** | **14** | **2** | **48** |

- **Must NOT TESTED:** FR-004 (Faster R-CNN — E08 còn trong hàng đợi), FR-006 (export + benchmark — `ml.finalize`).
- **Must FAIL:** NFR-013 — ứng dụng và README chưa ghi nguồn VNTS (CC BY-SA 4.0), Ultralytics (AGPL-3.0); việc của DOC-01 (step 08).
- **Should FAIL:** FR-051 (chưa cài đặt, GAP-02, nằm ở BACKLOG).
- 12 Must PARTIAL phần lớn thiếu một vế giao diện (trạng thái rỗng / chờ, hộp vẽ khớp toạ độ) hoặc chờ số đo GPU (NFR-004 VRAM).

## 4. Phát hiện bảo mật & quyền riêng tư

Phạm vi: mã nguồn và backend tạm trên `127.0.0.1` của chính dự án; không quét hệ thống bên ngoài.

| ID | Hạng mục | Vị trí | Mô tả | Mức độ | Hướng xử lý | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| S-01 | Secrets | Toàn bộ 21 commit + working tree | Quét mẫu khoá (AWS, GitHub, OpenAI, Slack, Google, private key, `kaggle.json`) và phép gán chuỗi dài cho `secret/password/token/api_key`: chỉ thấy giá trị giả `dev-only-change-me` (production từ chối, BE-01) và khoá `bench-only-…` của script đo. Không file `.env`, `.pem`, `.key`, `.db` nào được theo dõi | — | Giữ `.gitignore`; dùng gitleaks khi có | KHÔNG PHÁT HIỆN |
| S-02 | Dependency (Python, web) | `requirements.txt` | Lỗ hổng đã biết (pip-audit): starlette 0.41.3 (14), python-multipart 0.0.20 (12), PyJWT 2.9.0 (22), urllib3 2.6.3 (7), anyio 4.12.1 (2), certifi 2026.2.25 (2). **Đã xác minh** FastAPI phân tích multipart trước khi kiểm tra đăng nhập (`fastapi/routing.py`: `request.form()` dòng 247 trước `solve_dependencies` dòng 291; thực nghiệm: 1001 file không token → 400 "Too many files" thay vì 401) ⇒ lỗ hổng parser với tới được khi chưa đăng nhập (thân < 11 MB sau S-07) | **High** | Nâng lên fastapi 0.165.2, starlette 1.10.0, python-multipart 0.0.34, PyJWT 2.15.0, anyio 4.16.0, urllib3 2.8.0, certifi 2026.11.20 — đã chạy thử trong venv riêng ở HEAD: **182 passed, 1 skipped** | OPEN — chờ duyệt nâng cấp |
| S-03 | Dependency (Python, ảnh) | pillow 12.3.0 | 42 lỗ hổng, bản sửa duy nhất 13.0.0 (major). Ảnh người dùng tải lên được giải mã bằng OpenCV, không qua Pillow; Pillow chỉ dùng trong script `ml/` trên dữ liệu tin cậy và bên trong Ultralytics | Low | Nâng 13.x sau khi thử tương thích Ultralytics | OPEN |
| S-04 | Dependency (npm) | `frontend/package.json` | `npm audit`: react-router ≤ 7.18.2 (High: open redirect bằng `\` — đã chặn ở `guards.tsx`; `deserializeErrors` chỉ dùng khi hydrate data router, ứng dụng dùng `BrowserRouter` nên không chạm tới), vite ≤ 6.4.3 + esbuild (dev server, không nằm trong bản build), zod < 4.6.6 (bộ nhớ, chỉ phía trình duyệt). Mọi bản sửa đều là major | Medium | Nâng major có kiểm E2E | OPEN — chờ duyệt |
| S-05 | Authentication | `backend/app/security.py` | Token đúng chữ ký nhưng thiếu `sub` hoặc `sub` không phải số → 500 (KeyError, làm rớt WebSocket); token không có `exp` được chấp nhận vô thời hạn | Medium | `decode_token` bắt buộc `exp` + `sub`, `sub` phải là chuỗi số | FIXED `286910d` |
| S-06 | Upload | `detection_service.decode_image` | (a) Định dạng chỉ kiểm theo `Content-Type` do client khai: TIFF mang `image/jpeg` hoặc gửi qua WebSocket vẫn được nhận. (b) Bom giải nén: PNG 7,7 KB kích thước 8000×8000 bị giải mã ra 183 MiB rồi mới bị từ chối | Medium | Kiểm chữ ký file + đọc kích thước từ header **trước** khi giải mã; header khớp kết quả giải mã trên 3.216/3.216 ảnh VNTS (34 µs/ảnh) | FIXED `fb8444f` |
| S-07 | Resource consumption | `backend/app/main.py` | Không giới hạn thân request trước khi phân tích multipart: POST `/detect` 200 MB **không token** được nhận + ghi file tạm hết (3,3 s) rồi mới 401 | High | Middleware `BodySizeLimit`: `Content-Length` > 11 MB → 413 ngay; chunked → đếm byte. Sau sửa: 200 MB không token → 413 sau 0,72 s | FIXED `6d40ae8` |
| S-08 | Misconfiguration | `backend/app/main.py`, `frontend/src/app/guards.tsx` | Thiếu header bảo mật / CSP; Swagger công khai ở production; open redirect dạng `/\evil` sau đăng nhập | Medium | Header + CSP chặt, ẩn `/docs` khi `VNTSR_ENV=production`, chặn `\` và `%5c` | FIXED `6e5c159` |
| S-09 | Authentication | `POST /auth/login` | Không rate limit / khoá tạm: 11 lần sai liên tiếp đều 401 | Medium | Giới hạn theo IP + tên đăng nhập (F-12) | OPEN — đề xuất issue |
| S-10 | Token handling | Frontend, `/history/{id}/image`, WebSocket | JWT ở `localStorage`; ảnh lịch sử và WebSocket nhận `?token=` | Low | Đã giảm thiểu: CSP `script-src 'self'`, log che token, `Referrer-Policy: no-referrer`; chuyển sang cookie HttpOnly / vé ngắn hạn (BE-03) | OPEN |
| S-11 | Object level authz | `/history/*` | Trả 403 (không phải 404) cho lượt của người khác → lộ sự tồn tại của mã lượt | Low | Chấp nhận cho demo hoặc đổi sang 404 | OPEN |
| S-12 | Authentication | `config.py` | Hạn token mặc định 720 phút (GAP-05) | Low | Đặt `VNTSR_TOKEN_MINUTES` ≤ 60 khi không phải demo | OPEN |
| S-13 | Môi trường | Python dev | Cài lẫn `opencv-contrib-python` 4.6, `opencv-python` 4.10, `opencv-python-headless` 5.0 → `cv2` thực tế 5.0, lệch bản ghim 4.10 | Low | Gỡ hai gói thừa (chờ duyệt, Luật 5); venv sạch đã dùng đúng 4.10 | OPEN |
| S-14 | License | Ultralytics, VNTS, X01 | Ultralytics AGPL-3.0 ràng buộc việc công bố mã khi phân phối; VNTS CC BY-SA 4.0 cần ghi công + chia sẻ tương tự; license notebook X01 `[CHƯA GIẢI QUYẾT]` | Medium | Chọn license dự án tương thích AGPL, ghi công trong UI + README (NFR-013), bỏ trọng số X01 khỏi gói nộp nếu chưa rõ | OPEN — step 08 |
| S-15 | Cấu hình | `backend/app/config.py` `insecure_defaults` | (Phát hiện ở step 09, sau báo cáo) `.env` để trống `VNTSR_ADMIN_PASSWORD=` không trùng mật khẩu mặc định nên qua chặn production (BE-01), rồi tạo admin mật khẩu rỗng; `LoginIn` không giới hạn độ dài nên đăng nhập được | High (khi triển khai thật) | Mật khẩu seed < 8 ký tự bị coi là không an toàn như giá trị mặc định; test `test_production_refuses_empty_or_short_seed_password_OPS_01` (đỏ 4/4 trước khi sửa) | FIXED |

**OWASP API Top 10 — kết quả từng mục**

| Mục | Kết quả | Bằng chứng |
| --- | --- | --- |
| Object level authz | Đạt (lưu ý S-11) | `test_BR_HIS_01_user_sees_only_own_runs_admin_sees_all` (GET/DELETE/PATCH/ảnh của người khác → 403) |
| Authentication | Đạt sau S-05; còn S-09 | `tests/api/test_auth_tokens.py`, `test_production_refuses_default_secrets_BE_01` |
| Property level authz | Đạt | Đăng ký kèm `role=admin`, `is_active` → vẫn `user` (`test_FR010_…`); `UserOut` không có `password_hash` |
| Resource consumption | Đạt sau S-06, S-07 | `page_size ≤ 100`, `days ≤ 90`, ảnh ≤ 10 MB, cạnh ≤ 4096 px kiểm từ header, thân request ≤ 11 MB, WebSocket ≤ 16 MB (mặc định uvicorn) |
| Function level authz | Đạt | Ma trận quyền `/admin/*` với user thường → 403 |
| Business flow abuse | Một phần | Đăng ký không giới hạn tốc độ (cùng gốc S-09) |
| SSRF | Không áp dụng | Backend không gọi HTTP ra ngoài |
| Misconfiguration | Đạt sau S-08 | `test_security_headers_and_csp_on_spa_and_api`, `test_production_hides_interactive_api_docs`, CORS từ chối origin lạ |
| Inventory | Đạt | 22 route khớp docs/13; không có route thử |
| Unsafe consumption | Không áp dụng | Không gọi API bên thứ ba lúc chạy |

LLM / RAG / Agent: không áp dụng (hệ thống không dùng LLM).

**Quyền riêng tư (đối chiếu docs/14):** dữ liệu cá nhân gồm tên đăng nhập, họ tên, hash mật khẩu (bcrypt, salt riêng — test NFR-007), ảnh tải lên (có thể chứa người, biển số xe) trong `<storage>/uploads/` với tên do server sinh (test NFR-008), lịch sử nhận diện và nhật ký thao tác. Log truy cập không chứa mật khẩu, token, nội dung ảnh (test NFR-014). Dọn dữ liệu trước khi giao máy: `scripts/purge_storage.py` (chạy thử mặc định, `--yes` để xoá; docs/14 mục 2).

## 5. Đo NFR

| NFR | Ngưỡng | Đo được | Điều kiện | Trạng thái |
| --- | --- | --- | --- | --- |
| NFR-001 | test mAP@0.5 ≥ 0,60, mAP@0.5:0.95 ≥ 0,40 | Chưa có số test. Tham khảo validation: E04 0,627 / 0,477 | Chờ `ml.finalize` | NOT TESTED |
| NFR-002 | p95 ≤ 150 ms (GPU) | — | Chờ `ml.benchmark` khi GPU rảnh | NOT TESTED |
| NFR-003 | ≥ 10 FPS realtime | — | Chờ GPU rảnh | NOT TESTED |
| NFR-004 | Không OOM trên 4 GB; giới hạn model nạp | 4/11 run xong không OOM (E01, E02, E04, E11), E03 đang chạy; LRU có test | VRAM khi so sánh 4 model chưa đo | PARTIAL |
| NFR-009 | Sẵn sàng ≤ 60 s, chạy không cần Internet | `/health` 200 sau **9,41 / 10,49 / 10,01 s** (3 lần, tính từ lúc chạy lệnh); lượt `/detect` thật đầu tiên (E04, nạp model) 7,0–8,0 s; mọi lượt trả 200 khi `HTTP(S)_PROXY` trỏ tới cổng đóng, log server không có dòng tải / kết nối ra ngoài | CPU (`VNTSR_DEVICE=cpu`) trong lúc GPU + CPU đang huấn luyện; CSDL mới mỗi lần | PARTIAL (thiếu script một lệnh; chặn mạng là xấp xỉ) |
| NFR-010 | Suy luận được trên CPU | E04 trên CPU: `latency_ms` 478,8 và 489,2 (model đã nạp), 1.184,9 (lượt đầu) | Như trên | Đạt về chức năng; chưa có cảnh báo tốc độ trên UI được kiểm |
| NFR-011 | pytest 100 %, lõi ≥ 70 %, ruff sạch | 182/182 (+1 skip), lõi 91,1 %, ruff sạch | venv sạch | PASS |
| NFR-015 | Mỗi run ≤ ~75 phút | E01 36,9 · E02 41,9 · E04 35,0 · E11 38,5 phút | RTX 3050 4 GB | PARTIAL (7 run chưa chạy) |

## 6. Hồi quy model

**NOT TESTED.** Theo quy trình step 05, tập test (622 ảnh) chỉ được chạy một lần sau khi chốt model bằng validation, bằng `python -m ml.finalize`; hàng đợi huấn luyện còn E03 (đang chạy), E05, E09, E08, E06, E10, E07. Chưa có `docs/ai/EVALUATION_REPORT.md`, `MODEL_CARD.md`, `REGRESSION_THRESHOLDS.md` (ML-04). Khi có, chạy lại phần này: đánh giá đúng phiên bản model phát hành trên tập test cố định, so ngưỡng hồi quy, và kiểm pipeline suy luận của ứng dụng cho cùng kết quả với `ml.evaluate`.

Số liệu validation hiện có (không thay cho hồi quy): E04 mAP@0.5:0.95 = 0,4769 (khuyến nghị), E01 0,4595, E02 0,4535; X01 0,7165 và E11 0,7218 **không so sánh công bằng** (X01: bên thứ ba, có thể đã thấy ảnh val; E11: chia ngẫu nhiên, rò rỉ cảnh — xác nhận H4, +0,2684 so với E01).

## 7. Tài liệu đã đồng bộ

| Tài liệu | Thay đổi | Commit |
| --- | --- | --- |
| `docs/13` | Bảng mã lỗi: `INVALID_IMAGE` gồm sai chữ ký file; `INVALID_IMAGE_SIZE` kiểm từ header; thêm 413 `PAYLOAD_TOO_LARGE` | `fb8444f`, `6d40ae8` |
| `docs/business/BUSINESS_RULES.md` | BR-DET-01: thứ tự kiểm mới, ví dụ vi phạm TIFF / bom giải nén, cột test | `fb8444f` |
| `docs/01`, `docs/04`, `docs/08`, `MOD-08` | `VNTSR_MAX_LOADED_MODELS` mặc định 4 (không phải 3); NFR-014 đã đạt | `abe6f16` |
| `docs/17` | Mục Testing, Bảo mật, Nghiệm thu và các dòng đã cũ trỏ tới báo cáo này | cùng commit báo cáo |
| `issue-drafts/QA-01.md`, `PIPELINE_STATE.md` | Bằng chứng giai đoạn A–E, việc còn chờ | cùng commit báo cáo |

Còn lệch đã biết: README gốc chưa có (step 08); `docs/14` mục 12 cần ghi S-05 … S-07 đã đóng khi viết lại ở step 08.

## 8. Điều kiện phát hành / việc phải làm trước khi GO

| # | Điều kiện | Ai | Khi nào |
| --- | --- | --- | --- |
| 1 | Duyệt và áp dụng nâng cấp web stack (S-02), chạy lại toàn bộ test + E2E | Người dùng duyệt → QA | Trước bản nộp |
| 2 | Hàng đợi xong → `python -m ml.finalize` (test split + benchmark) → FR-004, FR-006, NFR-001, NFR-002 có số | ML-02 | Sau khi E07 xong |
| 3 | ML-04: EVALUATION_REPORT, MODEL_CARD, REGRESSION_THRESHOLDS, golden test → chạy lại §6 | ML-04 | Sau #2 |
| 4 | NFR-013: ghi công VNTS / Ultralytics / X01 trong UI + README; chốt license dự án (AGPL) | DOC-01 (step 08) | Step 08 — **ghi công đã xong 2026-12-06** (c790ea1 chân trang UI + test E2E; `README.md`, `LICENSE`); còn người dùng chốt license khi công khai |
| 5 | Đo VRAM khi so sánh 4 model và FPS realtime trên GPU (NFR-003, NFR-004) | QA | Khi GPU rảnh |
| 6 | Script khởi động một lệnh (NFR-009) | DOC-01 / OPS-01 | Step 08 — **xong 2026-12-06** (`scripts\start.cmd`, sẵn sàng 10,06–10,50 s; OPS-01) |
| 7 | Đề xuất issue cho S-09 (rate limit đăng nhập), S-10 (BE-03), FR-030 (cắt hộp?) | Người dùng quyết | Trước bản nộp nếu được |

## 9. Rủi ro được chấp nhận (ai chấp nhận, khi nào)

Chưa có rủi ro nào được người dùng chấp nhận bằng văn bản. Đề xuất chấp nhận cho bản demo khóa luận (chờ người dùng xác nhận): S-10, S-11, S-12 (Low, chạy cục bộ), S-13 (môi trường dev), test E2E flaky 1/6 lần, FR-051 ở BACKLOG.

## 10. Lệnh tái lập toàn bộ kiểm tra

```powershell
# 1. Môi trường sạch theo bản ghim
python -m venv .venv-qa; .\.venv-qa\Scripts\python -m pip install -r requirements.txt pytest-cov
# 2. Test + coverage (không e2e)
.\.venv-qa\Scripts\python -m pytest -m "not e2e" --cov=backend --cov=vntsr --cov-report=term
python -m ruff check .
# 3. E2E trên backend tạm (CSDL riêng), rồi build frontend trước nếu đổi giao diện
cd frontend; npm run build; cd ..
$env:VNTSR_DATABASE_URL="sqlite:///C:/tmp/vntsr_e2e/vntsr.db"; $env:VNTSR_STORAGE_DIR="C:/tmp/vntsr_e2e/storage"; $env:VNTSR_DEVICE="cpu"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8766        # cửa sổ khác
$env:VNTSR_E2E_URL="http://127.0.0.1:8766"; $env:VNTSR_E2E_MUTATING="1"; python -m pytest tests/e2e -m e2e
# 4. Bảo mật
pip-audit -r requirements.txt; cd frontend; npm audit; cd ..
git log -p --all | Select-String -Pattern 'AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|BEGIN [A-Z ]*PRIVATE KEY'
# 5. Báo cáo số liệu (sinh lại summary/registry/CSV/hình kèm data_hash)
python -m ml.make_report --figures
```

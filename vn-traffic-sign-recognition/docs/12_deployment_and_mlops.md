# 12 · Triển khai và MLOps

> Step 01 · Cập nhật: 2026-12-06 · Liên quan: [docs/04](04_system_architecture.md), [docs/08](08_environment_and_setup.md), [docs/15](15_troubleshooting_and_operations.md)
>
> Phạm vi: **demo trên một máy Windows 11**. Theo PIPELINE_STATE, dự án không deploy lên server và không đẩy lên GitHub khi chưa được cấp quyền; step 09 chỉ tạo tài liệu và script. Mọi nội dung dưới đây là kế hoạch, chưa có gì được triển khai.

## 1. Môi trường triển khai

| Môi trường | Mô tả | Trạng thái |
| --- | --- | --- |
| Phát triển | Máy laptop hiện tại; backend chạy với tự nạp lại, frontend chạy máy chủ phát triển của Vite | Backend đã chạy được (`backend/storage/server.log`); frontend chưa có bằng chứng chạy |
| Demo (bảo vệ khóa luận) | Cùng máy; một tiến trình FastAPI phục vụ API và bản build frontend; truy cập qua `localhost` | DONE: `scripts\start.cmd`, sẵn sàng sau 10,06–10,50 s ([VPS_OPERATIONS](deployment/VPS_OPERATIONS.md) phần A) |
| Server công khai (VPS Ubuntu) | systemd + Nginx + timer sao lưu ([ADR-026](16_architecture_decision_records.md)) | `[ĐỀ XUẤT]` tài liệu và mẫu ở [VPS_OPERATIONS](deployment/VPS_OPERATIONS.md) phần B và `deploy/`; chưa triển khai (chưa có server, chưa chốt giấy phép AGPL-3.0) |

## 2. Quy trình đóng gói `[ĐỀ XUẤT]`

1. Build frontend: `npm run build` trong `frontend/` → `frontend/dist/`.
2. Chuẩn bị model: bảo đảm các model được chọn (bản `.pt` và bản export) nằm trong `artifacts/models/<ID>/`; chạy `python -m ml.make_report` để sinh lại `artifacts/models/registry.json`.
3. Tạo `.env` từ `.env.example` (đặt `VNTSR_SECRET_KEY` ngẫu nhiên, đổi mật khẩu `admin` và `demo`). Cơ sở dữ liệu và hai tài khoản được tạo tự động khi ứng dụng khởi động lần đầu (`init_db` trong `backend/app/main.py`).
4. Khởi động một lệnh: `scripts\start.cmd` (OPS-01). Script kiểm tra Python và cổng, chặn chạy trùng, chạy `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`, chờ health ≤ 60 s rồi mở trình duyệt.
5. Kiểm tra: `GET /api/v1/health`.

Ứng dụng chỉ lắng nghe `127.0.0.1` theo mặc định; mở ra mạng nội bộ là lựa chọn có chủ ý khi demo trên thiết bị khác.

**Gói nộp kèm khóa luận** (ngoài git): mã nguồn; dữ liệu gốc `data/raw/vnts/`; trọng số `artifacts/models/`; `artifacts/reports/`; hướng dẫn chạy. Kèm file ghi công và license của dữ liệu, mã, mô hình.

## 3. Quản lý và versioning

| Đối tượng | Định danh phiên bản | Nơi ghi |
| --- | --- | --- |
| Mã nguồn | Commit git cục bộ (commit đầu tiên `ce5a7bc` tạo lúc 2026-12-06 00:20; E01, E02 chạy trước đó nên `run_meta.json` của chúng ghi `git_commit: null`, từ E04 trở đi có giá trị) | `run_meta.json` |
| Dữ liệu | `dataset` + `version` + `data_hash` | `manifest.json`, `run_meta.json`, mọi file báo cáo |
| Model | `version` = `<model_id>-<8 ký tự đầu của data_hash>` (ví dụ `E05_yolo11s-83fba409`); phiên bản thư viện nằm trong `run_meta.json` | `registry.json`, `run_meta.json`, cột `model_version` của mỗi lượt nhận diện |
| Báo cáo | Thời điểm sinh + mã thực nghiệm + `data_hash` | Trong từng file ở `artifacts/reports/` |
| Ứng dụng | `vntsr.__version__` (hiện 0.1.0) | Health check |

Lưu ý truy vết: mã `ml/` thay đổi nhiều lần trong lúc hàng đợi chạy (cấu hình E07, E08, E10; thêm E11), nên tham số của từng run phải lấy từ `run_meta.json` của chính run đó. Bộ docs/00–17 chưa nằm trong commit nào tại ảnh chụp 01:01.

**Model registry:** không dùng công cụ registry riêng (MLflow và tương tự) vì quy mô 10 thực nghiệm trên một máy; registry là file `artifacts/models/registry.json` do `ml.make_report` sinh từ `artifacts/models/`, `run_meta.json` và kết quả đánh giá; trạng thái bật / tắt và mặc định nằm ở bảng `model_settings` trong SQLite. Mô hình tham chiếu bên ngoài (khai báo ở `ml/configs/external_models.yaml`) mang `source = external`, `comparable = false`, kèm nguồn và tác giả.

## 4. Phục vụ API

- Một tiến trình, một worker (bộ đệm model và khoá GPU nằm trong bộ nhớ tiến trình; nhiều worker sẽ nhân bản model trên 4 GB VRAM).
- Thiết bị suy luận: `VNTSR_DEVICE=auto` chọn GPU nếu có, ngược lại CPU.
- Giới hạn tài nguyên: tối đa `VNTSR_MAX_LOADED_MODELS` model trong bộ nhớ; một suy luận GPU tại một thời điểm.
- **Không chạy web app suy luận bằng GPU cùng lúc với huấn luyện** trên cùng máy.

## 5. Container hoá và CI/CD

| Hạng mục | Quyết định | Lý do |
| --- | --- | --- |
| Docker | Không dùng cho demo `[ĐỀ XUẤT]` | GPU trong container trên Windows cần thêm lớp cấu hình; không mang lại giá trị cho demo một máy. Có thể bổ sung Dockerfile bản CPU ở step 09 nếu cần |
| CI/CD | Không dùng dịch vụ ngoài | Chưa được cấp quyền GitHub; dùng lệnh kiểm tra cục bộ ([docs/11](11_testing_strategy.md#12-ci)) |

## 6. Logging và giám sát

- Log ứng dụng: console + file xoay vòng trong `backend/storage/logs/` `[ĐỀ XUẤT]`; trường: thời điểm, mức, `request_id`, người dùng, endpoint, mã trạng thái, thời gian xử lý, model, số phát hiện.
- Log huấn luyện: `artifacts/experiments/_queue/<ID>.log`, `status.json`.
- Giám sát khi demo: health check; `nvidia-smi` để xem VRAM; thống kê độ trễ từ cột `latency_ms` của bảng `detection_runs` hiển thị ở MOD-06.

## 7. Drift dữ liệu và drift mô hình

Không có luồng dữ liệu vận hành dài hạn nên **không** xây cơ chế phát hiện drift tự động. Thay thế phù hợp quy mô:

- MOD-06 thống kê phân bố lớp được phát hiện và độ tin cậy trung bình theo thời gian; lệch lớn so với phân bố huấn luyện là tín hiệu cần xem xét.
- Khi thay model mặc định: chạy lại golden set ([docs/11](11_testing_strategy.md#6-model-regression-test-marker-model)).
- Khi dữ liệu thay đổi (`data_hash` khác): mọi so sánh với run cũ không còn hợp lệ, phải huấn luyện và đánh giá lại.

## 8. Cập nhật model và rollback

| Thao tác | Cách làm |
| --- | --- |
| Thêm model mới | Huấn luyện → `ml.evaluate` → `ml.make_report` (sinh lại `registry.json`) → backend tự nạp lại registry khi file đổi; model mới mặc định ở trạng thái bật, dòng `model_settings` của nó được tạo ở lần khởi động kế tiếp → admin tắt / đặt mặc định nếu cần |
| Đổi model mặc định | MOD-08 (FR-082); thay đổi có hiệu lực cho yêu cầu kế tiếp |
| Rollback model | Đặt lại model mặc định trước đó trong MOD-08; file model cũ **không** bị xoá khi thêm model mới |
| Rollback ứng dụng | `git checkout` về commit trước, build lại frontend, khởi động lại. Đã diễn tập 2026-12-06 bằng `git worktree` (không đụng hàng đợi huấn luyện): [VPS_OPERATIONS](deployment/VPS_OPERATIONS.md) A4 |
| Rollback cơ sở dữ liệu | Dừng ứng dụng, `python scripts/backup_db.py restore backups/<thư mục>` (bản hiện tại được giữ ở `storage/_before_restore_*`); đã diễn tập 2026-12-06 |

## 9. Sao lưu và khôi phục

| Đối tượng | Mức quan trọng | Cách sao lưu |
| --- | --- | --- |
| `artifacts/models/` (kết quả nhiều giờ GPU) | Rất cao | Sao chép sang ổ ngoài hoặc lưu trữ cá nhân sau mỗi đợt huấn luyện |
| `artifacts/experiments/` (log, `run_meta.json`) | Cao (bằng chứng số liệu) | Như trên |
| `artifacts/reports/` | Cao | Có trong git |
| `data/raw/vnts/` | Trung bình (tải lại được, 793 MB) | Giữ một bản để nộp kèm khóa luận |
| SQLite, ảnh tải lên | Thấp (dữ liệu demo) | `python scripts/backup_db.py backup` (SQLite Online Backup API, chạy được khi đang phục vụ) → `verify`; trên VPS chạy theo `vntsr-backup.timer` |

Khôi phục: chép lại thư mục, chạy `python -m ml.prepare_data` nếu thiếu `data/processed/`, đối chiếu `data_hash`.

## 10. Quản lý tài nguyên

- GPU 4 GB dùng chung cho huấn luyện và demo: lập lịch tuần tự, không song song.
- Dung lượng đĩa: mỗi run lưu checkpoint `best` và `last`; dọn `last.pt` và thư mục smoke sau khi chốt kết quả nếu thiếu chỗ (không xoá `run_meta.json`, `results.csv`, `args.yaml`).
- Ảnh người dùng tải lên: giới hạn dung lượng thư mục lưu trữ và cho phép xoá theo lịch sử ([docs/14](14_security_privacy_and_responsible_ai.md)).

## 11. Bảo mật secrets

Secrets (`VNTSR_SECRET_KEY`, mật khẩu admin ban đầu) chỉ nằm trong file `.env` cục bộ, không commit; `.env.example` chỉ có giá trị mẫu. Thông tin đăng nhập Kaggle nằm ngoài repo. Chi tiết: [docs/14](14_security_privacy_and_responsible_ai.md#4-quản-lý-secrets).

## 12. Chi phí vận hành

0 đồng (máy cá nhân, không dịch vụ đám mây). Chi phí thực là thời gian GPU và điện năng, không định lượng.

## 13. Quy trình xử lý sự cố

Khi demo gặp lỗi: (1) xem health check; (2) xem log theo `request_id`; (3) tra bảng ở [docs/15](15_troubleshooting_and_operations.md); (4) nếu do model: tắt model lỗi ở MOD-08 hoặc đặt lại model mặc định; (5) nếu do GPU: đặt `VNTSR_DEVICE=cpu` và khởi động lại. Chuẩn bị sẵn bộ ảnh mẫu và ảnh chụp màn hình kết quả làm phương án dự phòng khi bảo vệ.

# OPS-01 · [Ops] Tài liệu triển khai Ubuntu + runbook vận hành (không triển khai thật)

- **Nhãn:** type:documentation,area:deployment,priority:low
- **Milestone:** M8 · **Trạng thái:** IN PROGRESS — phần làm được khi chưa có server đã xong (2026-12-06); triển khai thật chờ VPS + quyền + chốt giấy phép AGPL-3.0
- **Yêu cầu liên quan:** NFR-009

## 1. Context
Chưa có quyền dùng máy chủ; D08b là đề xuất.

## 2. Objective
Có thể triển khai khi được cho phép mà không phải thiết kế lại.

## 3. Source of Truth
Step 09 prompts, skill `vps-ubuntu-deployment`, `operations-runbook`

## 4. Scope
### In Scope
Hướng dẫn Nginx + systemd + TLS, script cài đặt, backup theo lịch, rollback, runbook sự cố.
### Out of Scope
Chạy lệnh trên máy chủ.

## 5. Technical Requirements
Không đưa secret vào tài liệu.

## 6. Implementation Plan
Theo prompt step 09.

## 7. Deliverables
`docs/deployment/`, `deploy/`

## 8. Acceptance Criteria
Tài liệu đủ bước từ máy trắng tới HTTPS; script có chế độ dry-run.

## 9. Verification and Testing
Rà thủ công.

## 10. Dependencies
—

## 11. Risks and Edge Cases
—

## 12. Documentation Requirements
`docs/deployment/`

## 13. Definition of Done
- [ ] Tiêu chí chấp nhận đạt, có bằng chứng ở mục 14
- [ ] Test liên quan đạt (`pytest`), không làm giảm số test đang đạt
- [ ] Tài liệu ở mục 12 cập nhật; số liệu truy vết được về `artifacts/`
- [ ] Commit cục bộ có tham chiếu `OPS-01`

## 14. Completion Evidence
**2026-12-06 (step 09, không có server — chưa đóng):**
- Demo một lệnh (NFR-009): `scripts/start.ps1` + `scripts/start.cmd`. Ba lần đo (CPU, máy đang huấn luyện): script tự đo 10,15 / 10,50 / 10,06 s; từ lúc gõ lệnh 15,82 / 15,84 / 14,94 s (≤ 60 s). Chạy lần hai khi đã có bản chạy → "đã chạy sẵn", thoát 0, chỉ 1 tiến trình lắng nghe.
- Diễn tập rollback (git worktree, không đụng hàng đợi): `fe97b09` health 10,52 s, POST 12 MB không token → 400; về HEAD health 10,09 s → 413. Worktree đã gỡ.
- Diễn tập khôi phục: `backup_db.py` backup (`integrity: ok`) → verify → xoá `demo` → restore → `users: 2`.
- RAM backend (CPU): 453 MB lúc rảnh, 848 MB sau khi nạp 4 model; `/compare` 4 model lần đầu 11,8 s.
- Lỗ hổng tìm thấy khi viết `.env` khung: S-15 mật khẩu seed rỗng qua được BE-01 → đã sửa (747cc0d), test đỏ 4/4 trước khi sửa; toàn bộ `186 passed, 14 deselected`.
- `deploy/`: `systemd/vntsr.service`, `vntsr-backup.service` + `.timer`, `nginx/vntsr.conf` (WebSocket, 12 MB, log không ghi query string), `install_ubuntu.sh` (dry-run mặc định; `bash -n` đạt; dry-run in đủ 11 bước; `--apply` không có root bị từ chối). `.gitattributes` giữ LF cho `deploy/**`, `*.sh`.
- Tài liệu: `docs/deployment/VPS_OPERATIONS.md` (phần A đã kiểm chứng, phần B đề xuất; sơ đồ Mermaid render đạt), ADR-026, docs/12, docs/15, docs/17, README.
- Chưa làm (cần server): khảo sát, `systemd-analyze verify`, `nginx -t`, HTTPS, health từ ngoài, rollback/restore trên VPS.

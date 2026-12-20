# BIZ-01 · [Docs] Tài liệu nghiệp vụ docs/business và độ phủ quy tắc BR_COVERAGE

- **Nhãn:** type:documentation,area:documentation,priority:high
- **Milestone:** M6 · **Trạng thái:** IN PROGRESS (agent nghiệp vụ)
- **Yêu cầu liên quan:** GAP-12

## 1. Context
Code và test dùng mã BR-* nhưng chưa có tài liệu định nghĩa.

## 2. Objective
Mọi BR-* có định nghĩa, nơi thực thi, test.

## 3. Source of Truth
Skill `business-rules-engineering`

## 4. Scope
### In Scope
GLOSSARY, ACTORS_AND_ROLES, BUSINESS_PROCESSES, BUSINESS_RULES, STATE_MACHINES, PERMISSION_MATRIX, REPORTS_AND_METRICS, MODULE_PLAN, MOD-01…08, BR_COVERAGE.
### Out of Scope
—

## 5. Technical Requirements
—

## 6. Implementation Plan
—

## 7. Deliverables
`docs/business/**`

## 8. Acceptance Criteria
BR_COVERAGE không có quy tắc nào thiếu test hoặc thiếu nơi thực thi (hoặc ghi lý do).

## 9. Verification and Testing
Đọc `docs/business/BR_COVERAGE.md`.

## 10. Dependencies
—

## 11. Risks and Edge Cases
—

## 12. Documentation Requirements
Chính issue này.

## 13. Definition of Done
- [ ] Tiêu chí chấp nhận đạt, có bằng chứng ở mục 14
- [ ] Test liên quan đạt (`pytest`), không làm giảm số test đang đạt
- [ ] Tài liệu ở mục 12 cập nhật; số liệu truy vết được về `artifacts/`
- [ ] Commit cục bộ có tham chiếu `BIZ-01`

## 14. Completion Evidence
_(điền khi đóng: lệnh đã chạy, đầu ra, commit, đường dẫn file)_

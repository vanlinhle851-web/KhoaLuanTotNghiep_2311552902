---
name: test-suite-hardening
description: Đánh giá và gia cố bộ test của dự án phần mềm/AI — chạy toàn bộ test từ môi trường sạch, đo coverage, cân đối kim tự tháp test, viết test cho business rule, phân quyền và edge case, xử lý test flaky, chuẩn hoá fixture và dựng CI tối thiểu với pytest, vitest/jest, playwright tuỳ stack. Dùng khi chạy quality gate trước phát hành, khi coverage thấp hoặc không rõ, khi test chập chờn, khi cần truy vết FR/NFR sang test, hoặc khi thiết lập CI. Thuộc step 07 · Testing & Quality.
---

# Test Suite Hardening

> **Step 07 · Testing & Quality** · Dùng trong: `prompts/01-quality-gate-audit.md` (giai đoạn A, B, C) · Cũng hữu ích khi viết test trong step 03, 05, 06 · Skill liên quan: `engineering-guardrails`, `security-privacy-audit`, `business-flow-implementation` (step 06)

Bộ test tốt không phải bộ test nhiều nhất, mà là bộ test **làm đỏ đúng lúc có lỗi thật** và **xanh ổn định** khi không có lỗi.

## Khi nào dùng

- Trước khi phát hành (quality gate).
- Khi không ai chắc test hiện có đang chứng minh điều gì.
- Khi CI đỏ/xanh ngẫu nhiên.
- Khi thêm business rule quan trọng mà chưa có test.

## Đầu vào cần có

`docs/01` (`FR`/`NFR`), `docs/11_testing_strategy.md`, đặc tả nghiệp vụ (`BF-xxx`) nếu có, codebase, lock file dependency, cấu hình CI hiện tại.

## Quy trình

1. **Kiểm kê**: framework, thư mục test, cách chạy, số test theo loại, test bị `skip`/`xfail`, thời gian chạy.
2. **Chạy từ môi trường sạch**: venv/node_modules mới theo lock file, DB test riêng. Lưu output đầy đủ.
3. **Đo coverage** tổng và theo module; tìm module quan trọng (service, business rule, auth) có coverage thấp.
4. **Truy vết**: mỗi `FR`/`NFR` → test nào chứng minh. Ghi `NOT TESTED` thay vì đoán.
5. **Lấp lỗ hổng** theo thứ tự ưu tiên (bảng bên dưới).
6. **Ổn định**: tìm và xử lý test flaky.
7. **CI tối thiểu**: lint + unit + integration mỗi PR; E2E ít nhất trên nhánh chính.
8. **Báo cáo** kết quả trước/sau.

## Kim tự tháp test (mục tiêu tham khảo)

| Tầng | Kiểm cái gì | Đặc điểm | Ví dụ |
|---|---|---|---|
| Unit | Business rule, validation, tính toán, transform dữ liệu | Nhanh, không I/O, nhiều nhất | `test_cannot_approve_own_request` |
| Integration | API + DB, transaction, authz, external adapter | DB test thật (container hoặc schema riêng) | `POST /orders` tạo bản ghi + audit log |
| E2E | Luồng người dùng chính | Ít, chậm, giá trị cao | Đăng nhập → tạo → tìm kiếm → xoá |
| Data / Model *(AI)* | Schema dữ liệu, leakage, hồi quy metric | Chạy trên tập cố định | Metric không giảm quá ngưỡng |

## Thứ tự ưu tiên viết test bổ sung

1. `FR` Must chưa có test.
2. Phân quyền: trường hợp **bị từ chối** (sai vai trò, sai chủ sở hữu, token hết hạn).
3. Business rule và chuyển trạng thái bị cấm.
4. Đường lỗi của API: input sai, thiếu, trùng, quá lớn → đúng error code `docs/13`.
5. Edge case trong đặc tả: rỗng, biên, đồng thời, múi giờ.
6. Regression cho mỗi bug đã sửa.

## Lệnh tham khảo (điều chỉnh theo dự án)

```bash
# Python
python -m pytest -q --maxfail=1                       # chạy nhanh
python -m pytest --cov=src --cov-report=term-missing  # coverage (cần pytest-cov)
python -m pytest -p no:randomly --count=5 tests/x.py  # nghi flaky (cần pytest-repeat)

# JavaScript / TypeScript
npx vitest run --coverage          # hoặc: npx jest --coverage
npx playwright test --reporter=list
npx playwright test --repeat-each=5 tests/e2e/x.spec.ts
```

Plugin nào chưa có trong dự án thì hỏi trước khi cài (Luật 5 của `engineering-guardrails`).

## Xử lý test flaky

| Nguyên nhân thường gặp | Cách sửa |
|---|---|
| Phụ thuộc thứ tự test / trạng thái dùng chung | Fixture tạo và dọn dữ liệu riêng cho từng test |
| Thời gian thật, múi giờ | Đóng băng thời gian, cố định timezone trong test |
| `sleep` cố định trong E2E | Chờ theo điều kiện (`await expect(...).toBeVisible()`) |
| Random không seed | Cố định seed |
| Gọi dịch vụ ngoài thật | Fake/adapter ở unit; contract test riêng cho tích hợp |

Không xoá test flaky. Nếu chưa sửa được: cách ly (marker `quarantine`), ghi lý do + issue + hạn sửa.

## Fixture & dữ liệu test

- Factory tạo dữ liệu tối thiểu hợp lệ; test chỉ ghi đè trường nó quan tâm.
- Không dùng dữ liệu production, không chứa PII thật.
- Fixture dev của frontend (cờ `useFixtures`) **không** được tính là bằng chứng tích hợp.

## CI tối thiểu (GitHub Actions, rút gọn)

```yaml
on: [pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      # setup ngôn ngữ + cài dependency theo lock file
      - run: <lệnh lint>
      - run: <lệnh unit + integration, có coverage>
```

Phiên bản action và runtime phải xác minh theo tài liệu chính thức trước khi chốt.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Nới assert / thêm `skip` để CI xanh | Sửa nguyên nhân hoặc cách ly có lý do + issue |
| Coverage 90% nhưng toàn test getter | Ưu tiên coverage ở service, rule, auth |
| Test chỉ happy path | Thêm đường lỗi và trường hợp bị từ chối |
| Integration test mock luôn DB | Dùng DB test thật cho integration |
| Báo "test pass" từ lần chạy cũ | Chạy lại từ môi trường sạch, lưu output mới |

## Đầu ra & tiêu chí đạt

- [ ] Output chạy toàn bộ test từ môi trường sạch, kèm coverage tổng và theo module.
- [ ] Ma trận `FR`/`NFR` → test → kết quả, không có ô bỏ trống.
- [ ] Test mới cho các lỗ hổng ưu tiên 1–4, đã chạy và pass.
- [ ] Không còn test flaky chưa xử lý hoặc chưa cách ly có lý do.
- [ ] CI chạy lint + unit + integration trên PR.

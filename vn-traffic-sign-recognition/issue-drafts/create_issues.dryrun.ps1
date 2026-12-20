# DRY-RUN — KHÔNG CHẠY khi chưa có quyền (PIPELINE_STATE: tạo issue = TỪ CHỐI). Idempotent: label dùng --force, issue kiểm tiêu đề trước khi tạo.
$ErrorActionPreference = 'Stop'
gh auth status
gh label create 'area:backend' --force --color ededed
gh label create 'area:data' --force --color ededed
gh label create 'area:deployment' --force --color ededed
gh label create 'area:documentation' --force --color ededed
gh label create 'area:frontend' --force --color ededed
gh label create 'area:model' --force --color ededed
gh label create 'area:testing' --force --color ededed
gh label create 'needs-decision' --force --color ededed
gh label create 'priority:high' --force --color 0e8a16
gh label create 'priority:low' --force --color ededed
gh label create 'priority:medium' --force --color ededed
gh label create 'type:documentation' --force --color ededed
gh label create 'type:feature' --force --color ededed
gh label create 'type:research' --force --color ededed
gh label create 'type:security' --force --color d73a4a
gh label create 'type:test' --force --color ededed
if (-not (gh api repos/{owner}/{repo}/milestones --jq '.[].title' | Select-String -SimpleMatch 'M4')) { gh api repos/{owner}/{repo}/milestones -f title='M4' }
if (-not (gh api repos/{owner}/{repo}/milestones --jq '.[].title' | Select-String -SimpleMatch 'M5')) { gh api repos/{owner}/{repo}/milestones -f title='M5' }
if (-not (gh api repos/{owner}/{repo}/milestones --jq '.[].title' | Select-String -SimpleMatch 'M6')) { gh api repos/{owner}/{repo}/milestones -f title='M6' }
if (-not (gh api repos/{owner}/{repo}/milestones --jq '.[].title' | Select-String -SimpleMatch 'M7')) { gh api repos/{owner}/{repo}/milestones -f title='M7' }
if (-not (gh api repos/{owner}/{repo}/milestones --jq '.[].title' | Select-String -SimpleMatch 'M8')) { gh api repos/{owner}/{repo}/milestones -f title='M8' }
if (-not (gh issue list --state all --search '"ML-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'ML-01 · [ML] Hoàn tất hàng đợi thực nghiệm E03–E11 và chấm validation từng model' --body-file 'issue-drafts/ML-01.md' --label 'type:research,area:model,priority:high' --milestone 'M4' }
if (-not (gh issue list --state all --search '"ML-02 " in:title' --json number --jq '.[].number')) { gh issue create --title 'ML-02 · [ML] Finalize: chấm test một lần, benchmark GPU/CPU, export ONNX/OpenVINO/TensorRT' --body-file 'issue-drafts/ML-02.md' --label 'type:feature,area:model,area:deployment,priority:high' --milestone 'M5' }
if (-not (gh issue list --state all --search '"ML-03 " in:title' --json number --jq '.[].number')) { gh issue create --title 'ML-03 · [ML] Kết hợp đa kiến trúc bằng Weighted Boxes Fusion (WBF) và so với model đơn' --body-file 'issue-drafts/ML-03.md' --label 'type:research,area:model,priority:medium' --milestone 'M5' }
if (-not (gh issue list --state all --search '"ML-04 " in:title' --json number --jq '.[].number')) { gh issue create --title 'ML-04 · [ML] Tài liệu AI: EXPERIMENT_LOG, EVALUATION_REPORT, MODEL_CARD, REGRESSION_THRESHOLDS + golden test' --body-file 'issue-drafts/ML-04.md' --label 'type:documentation,type:test,area:model,priority:high' --milestone 'M5' }
if (-not (gh issue list --state all --search '"ML-05 " in:title' --json number --jq '.[].number')) { gh issue create --title 'ML-05 · [ML] Phân tích lỗi: biển nhỏ, lớp hiếm, cặp biển gương, nhầm lẫn giữa lớp' --body-file 'issue-drafts/ML-05.md' --label 'type:research,area:model,priority:medium' --milestone 'M5' }
if (-not (gh issue list --state all --search '"BE-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'BE-01 · [Security] Không cho chạy ở chế độ production với secret và mật khẩu seed mặc định' --body-file 'issue-drafts/BE-01.md' --label 'type:security,area:backend,priority:high' --milestone 'M6' }
if (-not (gh issue list --state all --search '"BE-02 " in:title' --json number --jq '.[].number')) { gh issue create --title 'BE-02 · [Backend] Log có request_id, thời gian xử lý, model; không ghi token' --body-file 'issue-drafts/BE-02.md' --label 'type:feature,area:backend,priority:medium' --milestone 'M6' }
if (-not (gh issue list --state all --search '"BE-03 " in:title' --json number --jq '.[].number')) { gh issue create --title 'BE-03 · [Security] Không đưa token vào query string cho WebSocket và ảnh lịch sử' --body-file 'issue-drafts/BE-03.md' --label 'type:security,area:backend,area:frontend,priority:medium' --milestone 'M6' }
if (-not (gh issue list --state all --search '"BE-04 " in:title' --json number --jq '.[].number')) { gh issue create --title 'BE-04 · [Backend] Health check trả trạng thái CSDL và thiết bị suy luận' --body-file 'issue-drafts/BE-04.md' --label 'type:feature,area:backend,priority:low' --milestone 'M6' }
if (-not (gh issue list --state all --search '"FE-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'FE-01 · [Frontend] Hoàn thiện SPA: lịch sử, thống kê, danh mục, quản trị, kết quả thực nghiệm + E2E' --body-file 'issue-drafts/FE-01.md' --label 'type:feature,area:frontend,priority:high' --milestone 'M6' }
if (-not (gh issue list --state all --search '"FE-02 " in:title' --json number --jq '.[].number')) { gh issue create --title 'FE-02 · [Feature] Nhận diện tệp video ngắn (FR-051) phía trình duyệt qua WebSocket' --body-file 'issue-drafts/FE-02.md' --label 'type:feature,area:frontend,priority:low,needs-decision' --milestone 'M6' }
if (-not (gh issue list --state all --search '"BIZ-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'BIZ-01 · [Docs] Tài liệu nghiệp vụ docs/business và độ phủ quy tắc BR_COVERAGE' --body-file 'issue-drafts/BIZ-01.md' --label 'type:documentation,area:documentation,priority:high' --milestone 'M6' }
if (-not (gh issue list --state all --search '"QA-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'QA-01 · [QA] Quality gate step 07: test, độ phủ, ruff toàn repo, rà bảo mật' --body-file 'issue-drafts/QA-01.md' --label 'type:test,area:testing,priority:high' --milestone 'M7' }
if (-not (gh issue list --state all --search '"DOC-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'DOC-01 · [Docs] README, LICENSE, ghi công dữ liệu và model bên thứ ba' --body-file 'issue-drafts/DOC-01.md' --label 'type:documentation,area:documentation,priority:medium' --milestone 'M8' }
if (-not (gh issue list --state all --search '"OPS-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'OPS-01 · [Ops] Tài liệu triển khai Ubuntu + runbook vận hành (không triển khai thật)' --body-file 'issue-drafts/OPS-01.md' --label 'type:documentation,area:deployment,priority:low' --milestone 'M8' }
if (-not (gh issue list --state all --search '"THS-01 " in:title' --json number --jq '.[].number')) { gh issue create --title 'THS-01 · [Thesis] Gói nộp: dataset gốc + split + manifest + bảng/hình cho khóa luận' --body-file 'issue-drafts/THS-01.md' --label 'type:documentation,area:data,priority:medium' --milestone 'M8' }

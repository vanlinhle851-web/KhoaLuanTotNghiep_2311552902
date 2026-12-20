<#
.SYNOPSIS
    Khởi động VN-TSR bằng một lệnh trên Windows (NFR-009): kiểm tra môi trường, bật backend FastAPI
    (phục vụ luôn bản build React), chờ /api/v1/health sẵn sàng, in thời gian khởi động và mở trình duyệt.

.DESCRIPTION
    Không cần Internet: script không tải gì về. Dừng bằng Ctrl+C (hoặc đóng cửa sổ).
    Cấu hình đọc từ .env ở gốc dự án (xem .env.example); biến môi trường VNTSR_* đặt sẵn vẫn được ưu tiên.

.EXAMPLE
    scripts\start.cmd                      # mặc định: 127.0.0.1:8000, VNTSR_DEVICE theo .env (auto)
    scripts\start.cmd -Device cpu          # ép chạy CPU, ví dụ khi GPU đang huấn luyện
    scripts\start.cmd -Port 8080 -NoBrowser
    scripts\start.cmd -Rebuild             # build lại giao diện trước khi chạy (cần node_modules có sẵn)
#>
[CmdletBinding()]
param(
    [int]$Port = 8000,
    [string]$BindHost = "127.0.0.1",
    [string]$Device = "",            # auto | cpu | 0 (chỉ số GPU); để trống = theo .env
    [int]$TimeoutSec = 60,           # NFR-009: sẵn sàng <= 60 giây
    [switch]$NoBrowser,
    [switch]$Rebuild
)

$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Write-Step([string]$msg) { Write-Host "[VN-TSR] $msg" -ForegroundColor Cyan }
function Write-Warn([string]$msg) { Write-Host "[VN-TSR] CẢNH BÁO: $msg" -ForegroundColor Yellow }
function Stop-WithError([string]$msg) { Write-Host "[VN-TSR] LỖI: $msg" -ForegroundColor Red; exit 1 }

function Test-Health([string]$url) {
    try {
        $r = Invoke-RestMethod -Uri $url -TimeoutSec 2 -UseBasicParsing
        if ($r.status -eq "ok") { return $r }
    } catch { }
    return $null
}

$HealthUrl = "http://${BindHost}:$Port/api/v1/health"
$AppUrl = "http://${BindHost}:$Port/"

# 1) Python: ưu tiên .venv của dự án, sau đó python trên PATH
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($null -eq $cmd) { Stop-WithError "Không tìm thấy Python. Cài Python 3.11 và làm theo README mục Cài đặt." }
    $Python = $cmd.Source
}
$ErrorActionPreference = "Continue"     # PowerShell 5.1: stderr của lệnh ngoài không được biến thành lỗi dừng script
$pyCheck = & $Python -c "import sys; ok = sys.version_info >= (3, 11); import uvicorn, fastapi; print(sys.version.split()[0]); sys.exit(0 if ok else 3)" 2>$null
$pyCode = $LASTEXITCODE
$ErrorActionPreference = "Stop"
if ($pyCode -eq 3) { Stop-WithError "Cần Python >= 3.11 (đang có $pyCheck)." }
if ($pyCode -ne 0) { Stop-WithError "Python chưa có đủ gói (uvicorn/fastapi). Chạy: pip install -r requirements.txt" }
Write-Step "Python $pyCheck ($Python)"

# 2) Model: trọng số *.pt không có trên Git, phải chép riêng (VN-TSR_models.zip). Giải nén nhầm chỗ hoặc còn trong zip thì tự đặt lại đúng chỗ
$Registry = Join-Path $Root "artifacts\models\registry.json"
function Get-MissingModel {
    $reg = Get-Content -LiteralPath $Registry -Raw -Encoding UTF8 | ConvertFrom-Json
    @($reg.models | ForEach-Object { $_.path -replace '/', '\' } | Where-Object { -not (Test-Path -LiteralPath (Join-Path $Root $_)) })
}
if (-not (Test-Path $Registry)) {
    Write-Warn "Chưa có artifacts\models\registry.json — chưa có model nào để nhận diện (chạy python -m ml.make_report sau khi huấn luyện)."
} else {
    $total = @((Get-Content -LiteralPath $Registry -Raw -Encoding UTF8 | ConvertFrom-Json).models).Count
    $missing = @(Get-MissingModel)
    $before = $missing.Count
    if ($before -gt 0) {
        foreach ($base in @("submission", "VN-TSR_models", "submission\VN-TSR_models", "artifacts", "artifacts\models")) {
            foreach ($rel in $missing) {
                $src = Join-Path (Join-Path $Root $base) $rel
                $dst = Join-Path $Root $rel
                if ((Test-Path -LiteralPath $src) -and -not (Test-Path -LiteralPath $dst)) {
                    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
                    Copy-Item -LiteralPath $src -Destination $dst
                }
            }
        }
        if (@(Get-MissingModel).Count -eq $total) {
            $zip = @($Root, (Join-Path $Root "submission")) | ForEach-Object { Join-Path $_ "VN-TSR_models.zip" } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
            if ($zip) { Write-Step "Giải nén model từ $zip…"; Expand-Archive -LiteralPath $zip -DestinationPath $Root -Force }
        }
        $missing = @(Get-MissingModel)
        if ($missing.Count -lt $before) {
            Write-Step "Đã đặt $($before - $missing.Count) model vào artifacts\models."
            (Get-Item -LiteralPath $Registry).LastWriteTime = Get-Date     # server đang chạy sẽ đọc lại danh sách model
        }
    }
    if ($missing.Count -eq $total) {
        Write-Warn "CHƯA CÓ FILE MODEL — web vẫn mở nhưng không nhận diện được. Chép VN-TSR_models.zip vào $Root rồi chạy lại."
    }
}

# 3) Cổng: nếu VN-TSR đã chạy ở cổng này thì chỉ mở trình duyệt, không chạy bản thứ hai
$listening = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($listening) {
    if (Test-Health $HealthUrl) {
        Write-Step "VN-TSR đã chạy sẵn tại $AppUrl — không khởi động thêm."
        if (-not $NoBrowser) { Start-Process $AppUrl }
        exit 0
    }
    $owner = ($listening | Select-Object -First 1).OwningProcess
    Stop-WithError "Cổng $Port đang bị tiến trình PID $owner chiếm. Dừng tiến trình đó hoặc chạy với -Port <cổng khác>."
}

# 4) Cấu hình, giao diện
if (-not (Test-Path (Join-Path $Root ".env"))) {
    Write-Warn "Chưa có .env — chạy với cấu hình mặc định (tài khoản và khoá mẫu). Tạo bằng: Copy-Item .env.example .env"
}
$dist = Join-Path $Root "frontend\dist\index.html"
if ($Rebuild -or -not (Test-Path $dist)) {
    $npm = Get-Command npm -ErrorAction SilentlyContinue
    if ($null -eq $npm -or -not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
        if (-not (Test-Path $dist)) { Write-Warn "Chưa có frontend\dist và không build được (thiếu Node.js hoặc frontend\node_modules). Chỉ API chạy được." }
        else { Write-Warn "Không build lại được giao diện; dùng bản build hiện có." }
    } else {
        Write-Step "Build giao diện React (npm run build)…"
        Push-Location (Join-Path $Root "frontend")
        try { & npm run build | Out-Host; if ($LASTEXITCODE -ne 0) { Stop-WithError "npm run build thất bại." } }
        finally { Pop-Location }
    }
}

# 5) Khởi động backend (một tiến trình, một worker — docs/12 mục 4)
$env:PYTHONUTF8 = "1"
if ($Device -ne "") { $env:VNTSR_DEVICE = $Device }
$uvArgs = @("-X", "utf8", "-m", "uvicorn", "backend.app.main:app", "--host", $BindHost, "--port", "$Port")
Write-Step "Khởi động backend tại $AppUrl …"
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$proc = Start-Process -FilePath $Python -ArgumentList $uvArgs -WorkingDirectory $Root -NoNewWindow -PassThru

try {
    $health = $null
    while ($sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
        if ($proc.HasExited) { Stop-WithError "Backend dừng ngay khi khởi động (mã thoát $($proc.ExitCode)). Xem log phía trên." }
        $health = Test-Health $HealthUrl
        if ($health) { break }
        Start-Sleep -Milliseconds 250
    }
    if (-not $health) { Stop-WithError "Backend chưa sẵn sàng sau $TimeoutSec giây (NFR-009)." }

    $secs = [math]::Round($sw.Elapsed.TotalSeconds, 2)
    Write-Host ""
    Write-Host "  VN-TSR sẵn sàng sau $secs s  →  $AppUrl" -ForegroundColor Green
    Write-Host "  Thiết bị: $($health.device) · model trong registry: $($health.models) · phiên bản $($health.version)" -ForegroundColor Green
    Write-Host "  Dừng: nhấn Ctrl+C" -ForegroundColor Green
    Write-Host ""
    if (-not $NoBrowser) { Start-Process $AppUrl }
    Wait-Process -Id $proc.Id
} finally {
    if (-not $proc.HasExited) {
        Write-Step "Đang dừng backend (PID $($proc.Id))…"
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
}

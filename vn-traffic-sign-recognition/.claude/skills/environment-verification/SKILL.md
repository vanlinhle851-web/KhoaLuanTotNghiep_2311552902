---
name: environment-verification
description: Kiểm tra và dựng môi trường phát triển tái lập được — nhận diện hệ điều hành và shell, kiểm tra Python/Git/Node, tạo virtual environment với lệnh PowerShell và bash, cài dependency có kiểm soát, kiểm tra GPU/CUDA và khả năng framework thấy GPU, import check, pip check, smoke test, ghi lại phiên bản thật vào docs/08_environment_and_setup.md. Dùng khi setup dự án lần đầu, khi lệnh cài đặt/chạy thất bại, khi cần chứng minh "môi trường đã sẵn sàng", hoặc trước khi báo cáo kết quả kiểm thử. Thuộc step 03 · Project Bootstrap.
---

# Environment Verification

> **Step 03 · Project Bootstrap** · Dùng trong: `prompts/01-implementation-bootstrap.md` (Giai đoạn A — kiểm tra repository, Giai đoạn C — môi trường, Giai đoạn E — kiểm thử) · Dùng lại ở step 05–07 khi môi trường thay đổi · Skill liên quan: `engineering-guardrails`, `project-scaffolding`

Nguyên tắc cốt lõi: **"môi trường đã sẵn sàng" là một khẳng định cần bằng chứng** — output lệnh thật, không phải suy đoán.

## Khi nào dùng

- Lần đầu dựng môi trường cho dự án.
- Lỗi cài đặt, import, CUDA, xung đột phiên bản.
- Trước khi báo "setup xong" hoặc "test pass".
- Khi `docs/08` cần cập nhật phiên bản thực tế.

## Quy trình

1. **Nhận diện môi trường (chỉ đọc)**: OS, shell, Python, Git, phần cứng. Ghi kết quả vào bảng; không cài gì ở bước này.
2. **So với `docs/08`**: phiên bản yêu cầu vs phiên bản có. Lệch lớn (ví dụ Python khác minor) → báo cáo và đề xuất, không tự cài Python hệ thống.
3. **Tạo virtual environment trong repo** (`.venv/`, đã gitignore). Chỉ cài khi người dùng cho phép thực thi; nếu không, xuất lệnh để người dùng tự chạy.
4. **Cài dependency từ file khai báo** (`pyproject.toml` / `requirements*.txt` / lock file). Không `pip install --upgrade` hàng loạt.
5. **GPU** (nếu dự án cần): kiểm tra driver (`nvidia-smi`), rồi kiểm tra framework thấy GPU. Lệnh cài PyTorch bản CUDA phải lấy từ trang chính thức theo đúng CUDA của máy — ghi "cần xác minh" nếu không truy cập được.
6. **Kiểm tra theo tầng**: import → `pip check` → unit test → smoke test → kiểm tra secrets/dữ liệu không bị Git theo dõi.
7. **Ghi phiên bản thật** (`pip freeze` hoặc lock file) và cập nhật `docs/08` với bảng môi trường đã xác minh + ngày.
8. **Lỗi**: trích đúng thông báo lỗi → nguyên nhân → sửa trong phạm vi → chạy lại → ghi vào `docs/15_troubleshooting_and_operations.md` nếu là lỗi có thể gặp lại.

## Lệnh tham khảo

**Nhận diện (PowerShell — Windows)**

```powershell
$PSVersionTable.PSVersion; [System.Environment]::OSVersion.VersionString
python --version; git --version
Get-CimInstance Win32_Processor | Select-Object Name
"{0:N1} GB RAM" -f ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
nvidia-smi   # chỉ khi có GPU NVIDIA
```

**Nhận diện (bash — Linux / WSL2 / macOS)**

```bash
uname -a; cat /etc/os-release 2>/dev/null | head -3
python3 --version; git --version
nproc; free -h; df -h .
nvidia-smi   # chỉ khi có GPU NVIDIA
```

**Virtual environment** (chạy ở thư mục gốc dự án)

| Bước | PowerShell | bash |
|---|---|---|
| Tạo | `python -m venv .venv` | `python3 -m venv .venv` |
| Kích hoạt | `.\.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| Cập nhật pip | `python -m pip install --upgrade pip` | như bên trái |
| Cài dự án (dev) | `pip install -e ".[dev]"` | như bên trái |

Nếu PowerShell chặn script khi kích hoạt: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` — chỉ chạy khi người dùng đồng ý.

**Kiểm tra GPU từ framework (PyTorch)**

```bash
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')"
```

**Kiểm tra theo tầng**

```bash
python -c "import <pkg>; print('import OK')"
pip check
pytest -q
python -m <pkg>.cli --help          # smoke test entry point
git status --porcelain --ignored | grep -E '\.env$|\.pem$|\.key$|data/' || echo "không thấy file nhạy cảm bị theo dõi"
```

## Mẫu `scripts/check_env.py` (in bảng, thoát mã ≠ 0 khi thiếu)

```python
import importlib, platform, sys

REQUIRED = ["yaml"]          # lấy từ dependencies thật của dự án
OPTIONAL = ["torch"]

def main() -> int:
    print(f"OS: {platform.platform()} | Python: {sys.version.split()[0]}")
    missing = []
    for name in REQUIRED + OPTIONAL:
        try:
            mod = importlib.import_module(name)
            print(f"[OK] {name} {getattr(mod, '__version__', '')}")
        except ImportError:
            print(f"[{'MISSING' if name in REQUIRED else 'SKIP'}] {name}")
            if name in REQUIRED:
                missing.append(name)
    return 1 if missing else 0

if __name__ == "__main__":
    raise SystemExit(main())
```

## Bảng môi trường đã xác minh (ghi vào docs/08)

| Thành phần | Yêu cầu (docs/08) | Thực tế | Lệnh xác minh | Ngày | Trạng thái |
|---|---|---|---|---|---|
| OS / shell | Windows 11 / PowerShell 5.1 | … | `$PSVersionTable` | YYYY-MM-DD | `[ĐÃ XÁC MINH]` |
| Python | 3.11.x | … | `python --version` | | |
| PyTorch / CUDA | theo trang chính thức | … | lệnh GPU ở trên | | |

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Cài package vào Python hệ thống | Luôn dùng `.venv/` của dự án |
| Chép lệnh cài PyTorch CUDA từ trí nhớ | Lấy từ trang chính thức theo CUDA của máy |
| Chỉ đưa lệnh bash cho người dùng Windows | Ghi cả PowerShell và bash |
| `nvidia-smi` chạy được → kết luận "GPU OK" | Phải kiểm `torch.cuda.is_available()` (hoặc tương đương) |
| Báo "test pass" không kèm output | Dán số test pass/fail/skip thật |
| Lặng lẽ bỏ qua test lỗi | Báo test nào lỗi, vì sao, đã/chưa sửa |

## Đầu ra & tiêu chí đạt

- [ ] Bảng nhận diện OS, shell, Python, Git, phần cứng có output thật.
- [ ] `.venv/` tạo được, dependency cài từ file khai báo, `pip check` sạch.
- [ ] GPU (nếu cần) được framework nhận; nếu không có GPU ghi rõ "CPU only".
- [ ] Import, unit test, smoke test có output làm bằng chứng; test chưa chạy được có lý do.
- [ ] Không có `.env`, key, dữ liệu bị Git theo dõi.
- [ ] `docs/08` cập nhật bảng môi trường đã xác minh, lệnh cho cả PowerShell và bash.

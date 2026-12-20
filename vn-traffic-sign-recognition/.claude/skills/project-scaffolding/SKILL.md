---
name: project-scaffolding
description: Dựng khung codebase tối giản nhưng chạy được từ tài liệu đã duyệt — cây thư mục đúng docs/09, src layout, pyproject.toml, module config/logging/paths/errors, entry point, .gitignore, .env.example, test fixtures — tuỳ loại dự án (AI/ML pipeline, API backend, web fullstack), không tạo module rỗng hay placeholder vô chủ. Dùng khi khởi tạo repository, tạo skeleton theo docs/09_codebase_structure.md, thêm module nền tảng, hoặc review cấu trúc thư mục có khớp tài liệu không. Thuộc step 03 · Project Bootstrap.
---

# Project Scaffolding

> **Step 03 · Project Bootstrap** · Dùng trong: `prompts/01-implementation-bootstrap.md` (Giai đoạn B — skeleton, Giai đoạn D — module nền tảng) · Skill liên quan: `engineering-guardrails`, `environment-verification`

Nguyên tắc cốt lõi: **mỗi file sinh ra phải có lý do tồn tại**. Skeleton tốt là skeleton nhỏ nhất chạy được, test được và mở rộng đúng theo `docs/09` + `docs/10`.

## Khi nào dùng

- Repository mới, đã có `docs/` đã duyệt (step 01) và có thể có `docs/architecture/`, `docs/database/` (step 02).
- Thêm module nền tảng: config, logging, paths, error handling, entry point.
- Kiểm tra cấu trúc hiện có lệch với `docs/09` ở đâu.

## Đầu vào cần có

`docs/09_codebase_structure.md` (cây thư mục, quy tắc import), `docs/08` (Python/framework), `docs/10` (milestone M1), `docs/13` (interface), stack database từ `docs/database/` nếu có.

## Quy trình

1. **Đọc `docs/09` và kiểm kê thư mục hiện có.** Lập bảng: đường dẫn → có sẵn / cần tạo / lệch tài liệu. Lệch → báo cáo, không tự đổi kiến trúc.
2. **Xác định loại dự án** và chọn khuôn tương ứng (bảng bên dưới). Dự án lai (AI + API + web) → ghép các phần cần thiết, không lấy hết.
3. **Chỉ tạo thứ milestone M1 cần.** Module của M2+ chỉ xuất hiện khi milestone đó bắt đầu (step 05/06), trừ khi `docs/09` yêu cầu thư mục rỗng có `README.md` giải thích.
4. **Tạo file nền tảng** theo thứ tự: `pyproject.toml` (hoặc `package.json`) → `.gitignore` → `.env.example` → package `src/<tên_package>/` → `config` → `logging` → `paths` → `errors` → entry point → `tests/`.
5. **Mỗi module nền tảng** có: một trách nhiệm, type hints vào/ra, xử lý lỗi rõ ràng, docstring ngắn, ít nhất một unit test cho logic quan trọng.
6. **Cấu hình qua biến môi trường** (12-factor): giá trị mặc định an toàn trong code, giá trị bí mật chỉ qua env; `.env.example` chỉ có tên biến + giá trị mẫu vô hại.
7. **Đường dẫn** luôn tính từ gốc repository (không hardcode `C:\Users\...` hay `/home/...`).
8. **Chạy kiểm tra** bằng skill `environment-verification` (import, test, smoke) trước khi báo xong.

## Khuôn theo loại dự án

| Loại | Thành phần cốt lõi | Không tạo khi chưa cần |
|---|---|---|
| AI/ML pipeline | `configs/`, `src/<pkg>/data/`, `models/`, `training/`, `inference/`, `scripts/`, `data/` (gitignored), `artifacts/` (gitignored), `notebooks/` | Serving API, Dockerfile GPU, MLflow server |
| API backend | `src/<pkg>/api/` (routes), `services/`, `repositories/`, `schemas/`, `db/` + migration, `core/` (config, logging, errors) | Message broker, cache, microservice tách riêng |
| Web fullstack | `backend/` (như API) + `frontend/` (framework theo `docs/09`), API client dùng chung | Monorepo tooling phức tạp, design system riêng |

## Mẫu

**Cây tối thiểu (Python, src layout)**

```text
<project>/
├── pyproject.toml          # metadata, dependencies, cấu hình pytest/ruff
├── .gitignore
├── .env.example
├── README.md
├── configs/default.yaml    # giá trị không bí mật
├── src/<pkg>/
│   ├── __init__.py
│   ├── config.py           # đọc YAML + env, validate
│   ├── logging_setup.py
│   ├── paths.py
│   ├── errors.py
│   └── cli.py              # entry point
├── scripts/check_env.py    # do environment-verification tạo
└── tests/
    ├── conftest.py
    └── test_config.py
```

**`paths.py` — không hardcode đường dẫn máy**

```python
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]   # src/<pkg>/paths.py → gốc repo
DATA_DIR = ROOT_DIR / "data"
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
CONFIG_DIR = ROOT_DIR / "configs"
```

**`config.py` — env ghi đè file, thiếu biến bắt buộc thì báo lỗi rõ**

```python
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    app_env: str
    log_level: str
    database_url: str | None

def load_settings() -> Settings:
    settings = Settings(
        app_env=os.getenv("APP_ENV", "development"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        database_url=os.getenv("DATABASE_URL"),
    )
    if settings.app_env == "production" and not settings.database_url:
        raise RuntimeError("Thiếu biến môi trường DATABASE_URL (xem .env.example)")
    return settings
```

(Dùng `pydantic-settings` nếu `docs/08` đã chọn — không tự thêm dependency.)

**`.gitignore` tối thiểu**

```gitignore
.env
*.key
*.pem
.venv/
__pycache__/
*.pyc
.pytest_cache/
data/raw/
data/processed/
artifacts/
logs/
*.pt
*.onnx
.DS_Store
Thumbs.db
```

**`.env.example`**

```dotenv
APP_ENV=development
LOG_LEVEL=INFO
# postgresql://<user>:<password>@localhost:5432/<db> — điền giá trị thật vào .env, KHÔNG commit
DATABASE_URL=
```

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Tạo đủ 20 thư mục "cho đẹp" | Chỉ tạo thứ M1 cần; còn lại ghi kế hoạch |
| `def train(): pass` | Không tạo; hoặc `raise NotImplementedError("Issue #12 — M4")` và nêu trong báo cáo |
| `open("C:/Users/Nghia/data.csv")` | Dùng `paths.py` + config |
| Interface trừu tượng 3 tầng cho 1 implementation | Hàm/lớp cụ thể; trừu tượng hoá khi có implementation thứ hai |
| Thêm dependency vì "có thể cần" | Chỉ dependency có import thật; ghi vào `docs/08` |
| Đổi cấu trúc khác `docs/09` vì "hợp lý hơn" | Báo mâu thuẫn, đề xuất, chờ duyệt, ghi ADR |

## Đầu ra & tiêu chí đạt

- [ ] Bảng đối chiếu cấu trúc thực tế ↔ `docs/09`, không còn lệch chưa giải thích.
- [ ] Không có module rỗng, hàm chỉ `pass`, hay TODO không gắn issue/lý do.
- [ ] Config đọc từ env + file; không có secrets, không có đường dẫn máy cá nhân.
- [ ] `.gitignore` chặn `.env`, key, dữ liệu, artifact, model weights.
- [ ] Mỗi module nền tảng có type hints, xử lý lỗi, docstring, test cho logic quan trọng.
- [ ] Import package và chạy entry point thành công (bằng chứng từ `environment-verification`).

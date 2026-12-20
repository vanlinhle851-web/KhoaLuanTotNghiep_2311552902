"""Cấu hình ứng dụng — đọc từ biến môi trường / file .env (xem .env.example). Không hardcode secrets."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), env_prefix="VNTSR_", extra="ignore")

    app_name: str = "VN-TSR"
    env: str = "dev"                                 # dev | production — production từ chối secret/mật khẩu mặc định (BE-01)
    secret_key: str = "dev-only-change-me"          # BẮT BUỘC đổi qua VNTSR_SECRET_KEY khi chạy thật
    token_minutes: int = 720
    database_url: str = f"sqlite:///{(ROOT / 'backend' / 'storage' / 'vntsr.db').as_posix()}"
    storage_dir: Path = ROOT / "backend" / "storage"
    registry_file: Path = ROOT / "artifacts" / "models" / "registry.json"
    reports_dir: Path = ROOT / "artifacts" / "reports"
    frontend_dist: Path = ROOT / "frontend" / "dist"
    device: str = "auto"                             # auto | cpu | 0
    max_loaded_models: int = 4                       # = số model tối đa của /compare (BR-CMP-01, F-17); VRAM đo ở step 07
    max_upload_mb: int = 10
    max_image_side: int = 4096
    auto_accept_score: float = 0.60                  # BR-DET-05: điểm >= ngưỡng -> "tin cậy", thấp hơn -> "cần kiểm tra"
    admin_username: str = "admin"
    admin_password: str = "Admin@12345"              # tài khoản seed cho môi trường demo; đổi qua VNTSR_ADMIN_PASSWORD
    demo_username: str = "demo"
    demo_password: str = "Demo@12345"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"                          # mức log của logger 'vntsr' (gồm log truy cập vntsr.access)


DEFAULTS_FORBIDDEN_IN_PRODUCTION = {"secret_key": "dev-only-change-me", "admin_password": "Admin@12345", "demo_password": "Demo@12345"}


def insecure_defaults(s: Settings) -> list[str]:
    """Tên các biến còn giữ giá trị mặc định công khai (không trả giá trị)."""
    bad = [f"VNTSR_{k.upper()}" for k, v in DEFAULTS_FORBIDDEN_IN_PRODUCTION.items() if getattr(s, k) == v]
    if len(s.secret_key) < 32 and "VNTSR_SECRET_KEY" not in bad:
        bad.append("VNTSR_SECRET_KEY (ngắn hơn 32 ký tự)")
    for k in ("admin_password", "demo_password"):       # OPS-01: `VNTSR_ADMIN_PASSWORD=` rỗng sẽ tạo admin mật khẩu rỗng
        if len(getattr(s, k)) < 8:                       # cùng ngưỡng với RegisterIn
            bad.append(f"VNTSR_{k.upper()} (ngắn hơn 8 ký tự)")
    return sorted(set(bad))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

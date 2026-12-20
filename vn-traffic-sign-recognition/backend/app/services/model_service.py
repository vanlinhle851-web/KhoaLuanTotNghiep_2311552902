"""Registry model + bộ nhớ đệm engine (LRU) + suy luận tuần tự hoá trên GPU."""
from __future__ import annotations

import json
import threading
import time
from collections import OrderedDict

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import ROOT, get_settings
from backend.app.errors import AppError, bad_request, not_found
from backend.app.models import ModelSetting
from vntsr.engines import Engine, EngineError, create_engine


class ModelService:
    def __init__(self) -> None:
        self._engines: OrderedDict[str, Engine] = OrderedDict()
        self._load_lock = threading.Lock()
        self._infer_lock = threading.Lock()
        self._sync_lock = threading.Lock()
        self._cache: tuple[float, dict] | None = None
        self._synced_mtime: float | None = None      # mtime của registry ở lần đồng bộ model_settings gần nhất

    # ---- registry ---------------------------------------------------------
    def registry(self) -> dict[str, dict]:
        f = get_settings().registry_file
        if not f.exists():
            return {}
        mtime = f.stat().st_mtime
        if not self._cache or self._cache[0] != mtime:
            models = json.loads(f.read_text(encoding="utf-8")).get("models", [])
            self._cache = (mtime, {m["id"]: m for m in models if (ROOT / m["path"]).exists()})
        return self._cache[1]

    def _mtime(self) -> float | None:
        return self._cache[0] if self._cache else None

    def ensure_synced(self, db: Session) -> None:
        """F-01: registry được pipeline ghi lại khi server đang chạy -> đồng bộ lại model_settings ngay ở request kế tiếp
        (model mới có dòng cấu hình, model mặc định rời registry thì gán lại mặc định), không phải khởi động lại."""
        self.registry()
        if self._mtime() != self._synced_mtime:
            with self._sync_lock:
                if self._mtime() != self._synced_mtime:
                    self.sync_settings(db)

    def sync_settings(self, db: Session) -> None:
        """Bảo đảm mỗi model trong registry có dòng cấu hình và luôn có đúng một model mặc định (BR-MDL-01)."""
        reg = self.registry()
        rows = {r.model_id: r for r in db.scalars(select(ModelSetting))}
        for mid in reg:
            if mid not in rows:
                rows[mid] = ModelSetting(model_id=mid, enabled=True, is_default=False)
                db.add(rows[mid])
        live = [r for mid, r in rows.items() if mid in reg and r.enabled]
        for mid, r in rows.items():
            if mid not in reg:
                r.is_default = False
        if live and sum(r.is_default for r in live) != 1:
            for r in rows.values():
                r.is_default = False
            pick = next((r for r in live if reg[r.model_id].get("recommended")), live[0])
            pick.is_default = True
        db.commit()
        self._synced_mtime = self._mtime()

    def list(self, db: Session, include_disabled: bool = False) -> list[dict]:
        self.ensure_synced(db)
        reg = self.registry()
        rows = {r.model_id: r for r in db.scalars(select(ModelSetting))}
        out = []
        for mid, m in reg.items():
            s = rows.get(mid)
            enabled = s.enabled if s else True
            if enabled or include_disabled:
                out.append({**{k: v for k, v in m.items() if k != "path"}, "enabled": enabled,
                            "is_default": bool(s and s.is_default), "loaded": mid in self._engines})
        return out

    def default_id(self, db: Session) -> str:
        self.ensure_synced(db)
        row = db.scalar(select(ModelSetting).where(ModelSetting.is_default.is_(True), ModelSetting.enabled.is_(True)))
        if not row or row.model_id not in self.registry():
            raise AppError(503, "MODEL_UNAVAILABLE", "Chưa có model nào sẵn sàng. Hãy chạy pipeline huấn luyện / build registry.")
        return row.model_id

    def resolve(self, db: Session, model_id: str | None) -> dict:
        """BR-DET-03: chỉ dùng model có trong registry và đang bật; bỏ trống -> model mặc định."""
        self.ensure_synced(db)
        mid = model_id or self.default_id(db)
        reg = self.registry()
        if mid not in reg:
            raise not_found(f"model '{mid}'")
        s = db.get(ModelSetting, mid)
        if s and not s.enabled:
            raise bad_request("MODEL_DISABLED", f"Model '{mid}' đang bị tắt")
        return reg[mid]

    # ---- engines ----------------------------------------------------------
    def _device(self):
        d = get_settings().device
        if d == "auto":
            import torch

            return 0 if torch.cuda.is_available() else "cpu"
        return int(d) if d.isdigit() else d

    def device_name(self) -> str:
        d = self._device()
        return f"cuda:{d}" if isinstance(d, int) else str(d)

    def engine(self, spec: dict) -> Engine:
        mid = spec["id"]
        with self._load_lock:
            if mid in self._engines:
                self._engines.move_to_end(mid)
                return self._engines[mid]
            try:
                eng = create_engine(spec["family"], str(ROOT / spec["path"]), spec.get("imgsz", 640), device=self._device())
                eng.warmup(1)
            except EngineError as e:
                raise AppError(503, "MODEL_LOAD_FAILED", str(e)) from e
            self._engines[mid] = eng
            while len(self._engines) > get_settings().max_loaded_models:
                self._engines.popitem(last=False)
                try:
                    import torch

                    torch.cuda.empty_cache()
                except Exception:  # noqa: BLE001
                    pass
            return eng

    def predict(self, spec: dict, image_bgr: np.ndarray, conf: float, iou: float):
        eng = self.engine(spec)
        with self._infer_lock:
            t = time.perf_counter()
            try:
                dets = eng.predict(image_bgr, conf=conf, iou=iou)
            except EngineError as e:
                raise AppError(500, "INFERENCE_FAILED", str(e)) from e
            return dets, (time.perf_counter() - t) * 1000


model_service = ModelService()

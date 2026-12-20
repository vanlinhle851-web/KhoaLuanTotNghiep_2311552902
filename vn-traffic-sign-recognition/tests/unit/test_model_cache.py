"""NFR-004 (phần phục vụ): số engine nạp đồng thời không vượt VNTSR_MAX_LOADED_MODELS, loại model ít dùng nhất (LRU).

Bộ test API thay `model_service.engine` bằng engine giả nên không chạm tới bộ đệm này; test này gọi ModelService thật.
"""
from __future__ import annotations

from backend.app.config import get_settings
from backend.app.services import model_service as ms


class _Eng:
    loaded = 0

    def __init__(self, *a, **k):
        _Eng.loaded += 1

    def warmup(self, n=1):
        pass


def test_engine_cache_is_bounded_and_evicts_least_recently_used(monkeypatch):
    monkeypatch.setattr(ms, "create_engine", _Eng)
    monkeypatch.setattr(get_settings(), "max_loaded_models", 3)
    svc = ms.ModelService()
    specs = {m: {"id": m, "family": "fake", "path": f"{m}.pt"} for m in "abcde"}

    for m in "abc":
        svc.engine(specs[m])
    svc.engine(specs["a"])                                  # a vừa được dùng lại -> b là cũ nhất
    svc.engine(specs["d"])
    assert list(svc._engines) == ["c", "a", "d"]
    svc.engine(specs["e"])
    assert list(svc._engines) == ["a", "d", "e"] and len(svc._engines) == 3
    before = _Eng.loaded
    assert svc.engine(specs["d"]) is svc._engines["d"] and _Eng.loaded == before     # trúng cache: không nạp lại


def test_default_limit_equals_compare_maximum():
    assert get_settings().max_loaded_models == 4            # BR-CMP-01: so sánh tối đa 4 model không phải nạp lại giữa chừng

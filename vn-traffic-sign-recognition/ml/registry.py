"""Tra cứu thông tin một model theo id: thực nghiệm của dự án (E..), model tham chiếu có sẵn (X..), bản export (id@format)."""
from __future__ import annotations

from pathlib import Path

import yaml

from ml.common import EXP_CONFIG, ROOT, load_experiment

EXTERNAL_CONFIG = ROOT / "ml" / "configs" / "external_models.yaml"
EXPORT_SUFFIX = {"onnx": "best.onnx", "openvino": "best_openvino_model", "engine": "best.engine"}


def external_models() -> dict:
    if not EXTERNAL_CONFIG.exists():
        return {}
    return yaml.safe_load(EXTERNAL_CONFIG.read_text(encoding="utf-8")).get("models", {}) or {}


def resolve_model(model_id: str) -> dict:
    """Trả về {id, family, arch, path (tương đối gốc dự án), imgsz, format, source, ...}."""
    base_id, _, fmt = model_id.partition("@")
    ext = external_models()
    if base_id in ext:
        e = ext[base_id]
        spec = {"id": model_id, "family": e["family"], "arch": e["arch"], "path": e["path"], "imgsz": e["imgsz"],
                "format": "pytorch", "source": "external", "data": "data/processed/vnts/data.yaml", "provenance": {k: e.get(k) for k in ("author", "url", "license", "note")}}
    else:
        exp = load_experiment(base_id, EXP_CONFIG)
        fname = "best.pth" if exp["family"] == "torchvision" else "best.pt"
        spec = {"id": model_id, "family": exp["family"], "arch": exp["arch"], "imgsz": exp["imgsz"], "format": "pytorch",
                "path": f"{exp['models_dir']}/{base_id}/{fname}", "source": "fine-tuned", "role": exp.get("role"),
                "parent": exp.get("parent"), "hypothesis": exp.get("hypothesis"), "data": exp["data"]}
    if fmt:
        if fmt not in EXPORT_SUFFIX or spec["family"] != "ultralytics":
            raise KeyError(f"Định dạng export không hỗ trợ: {model_id}")
        spec["path"] = str(Path(spec["path"]).parent / EXPORT_SUFFIX[fmt]).replace("\\", "/")
        spec["format"] = fmt
    if not (ROOT / spec["path"]).exists():
        raise FileNotFoundError(f"Chưa có trọng số cho {model_id}: {spec['path']}")
    return spec

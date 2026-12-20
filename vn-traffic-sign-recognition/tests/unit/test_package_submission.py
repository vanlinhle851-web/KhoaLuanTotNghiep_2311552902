"""THS-01: gói nộp — danh sách chia tập lấy đúng từ manifest; zip có file sai lệch so với manifest thì bị chặn."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("package_submission", Path(__file__).parents[2] / "scripts" / "package_submission.py")
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)

IMG, LBL = b"\xff\xd8 fake jpeg", b"0 0.5 0.5 0.1 0.1\n"


def _manifest(tmp: Path) -> Path:
    row = {"width": 960, "height": 540, "n_boxes": 1, "sha1": hashlib.sha1(IMG).hexdigest(), "label_sha1": hashlib.sha1(LBL).hexdigest()}
    files = [{"stem": "0001", "split": "train", "scene": 0, **row}, {"stem": "0002", "split": "val", "scene": 1, **row},
             {"stem": "0003", "split": "test", "scene": 2, **row}]
    p = tmp / "manifest.json"
    p.write_text(json.dumps({"data_hash": "abc", "files": files}), encoding="utf-8")
    return p


def test_split_lists_follow_manifest(tmp_path):
    info = ps.write_split(_manifest(tmp_path), tmp_path / "out", "vnts")
    assert info["counts"] == {"train": 1, "val": 1, "test": 1} and info["data_hash"] == "abc"
    assert (tmp_path / "out" / "vnts_val.txt").read_text(encoding="utf-8").split() == ["0002.jpg"]


def _zip(path: Path, img: bytes) -> None:
    with zipfile.ZipFile(path, "w") as z:
        for stem in ("0001", "0002", "0003"):
            z.writestr(f"vnts/archive/images/{stem}.jpg", img)
            z.writestr(f"vnts/archive/labels/{stem}.txt", LBL)


def test_verify_raw_zip_accepts_exact_copy(tmp_path):
    _zip(tmp_path / "ok.zip", IMG)
    assert ps.verify_raw_zip(tmp_path / "ok.zip", _manifest(tmp_path), 6) == {"files": 6, "sha1_checked": 6}


def test_verify_raw_zip_rejects_altered_image(tmp_path):
    _zip(tmp_path / "bad.zip", IMG + b"x")
    with pytest.raises(SystemExit, match="không khớp manifest"):
        ps.verify_raw_zip(tmp_path / "bad.zip", _manifest(tmp_path), 6)

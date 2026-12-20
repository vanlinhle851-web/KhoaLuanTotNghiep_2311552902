"""Danh mục 52 lớp biển báo của bộ dữ liệu VNTS (mã, tên Việt/Anh, nhóm, mô tả tóm lược).

`id` trùng chỉ số lớp trong nhãn YOLO của bộ dữ liệu; `raw` là tên gốc trong classes.txt.
Mô tả là diễn giải tóm lược để tra cứu, không thay thế văn bản quy chuẩn báo hiệu đường bộ.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_DATA = Path(__file__).parent / "data" / "signs.json"

GROUP_COLORS = {"cam": "#D92D20", "nguy_hiem": "#F79009", "hieu_lenh": "#1570EF", "chi_dan": "#079455", "phu": "#667085", "khac": "#7A5AF8"}


@lru_cache(maxsize=1)
def load_catalog() -> list[dict]:
    return json.loads(_DATA.read_text(encoding="utf-8"))


def class_names() -> list[str]:
    return [c["code"] for c in load_catalog()]


def get_sign(class_id: int) -> dict:
    cat = load_catalog()
    if not 0 <= class_id < len(cat):
        raise KeyError(f"class_id {class_id} ngoài phạm vi 0..{len(cat) - 1}")
    return cat[class_id]

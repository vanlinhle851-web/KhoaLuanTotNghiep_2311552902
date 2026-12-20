"""Nghiệp vụ nhận diện: kiểm tra ảnh, gọi model, lưu lượt nhận diện + từng biển, phân loại tin cậy."""
from __future__ import annotations

import struct
import uuid
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.errors import AppError, bad_request
from backend.app.models import DetectionItem, DetectionRun, User, as_utc
from backend.app.services.model_service import model_service
from vntsr.catalog import get_sign

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
CONF_RANGE, IOU_RANGE = (0.05, 0.95), (0.1, 0.9)


def validate_thresholds(conf: float | None, iou: float | None, spec: dict) -> tuple[float, float]:
    """BR-DET-02: conf trong [0.05, 0.95], iou trong [0.1, 0.9]; bỏ trống conf -> ngưỡng vận hành của model."""
    conf = float(spec.get("operating_conf") or 0.25) if conf is None else conf
    iou = 0.7 if iou is None else iou
    if not CONF_RANGE[0] <= conf <= CONF_RANGE[1]:
        raise bad_request("INVALID_THRESHOLD", f"Ngưỡng tin cậy phải nằm trong [{CONF_RANGE[0]}, {CONF_RANGE[1]}]")
    if not IOU_RANGE[0] <= iou <= IOU_RANGE[1]:
        raise bad_request("INVALID_THRESHOLD", f"Ngưỡng IoU phải nằm trong [{IOU_RANGE[0]}, {IOU_RANGE[1]}]")
    return round(conf, 3), round(iou, 3)


_JPEG_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _jpeg_size(d: bytes) -> tuple[int, int] | None:
    i, steps = 2, 0
    while i + 4 <= len(d) and steps < 4096:            # ảnh thật chỉ có vài chục đoạn trước SOF; chặn file độn byte
        steps += 1
        if d[i] != 0xFF:
            return None
        marker = d[i + 1]
        if marker == 0xFF:                              # byte độn giữa các marker
            i += 1
            continue
        if marker in _JPEG_SOF:
            return (int.from_bytes(d[i + 7:i + 9], "big"), int.from_bytes(d[i + 5:i + 7], "big")) if i + 9 <= len(d) else None
        if marker in (0xD9, 0xDA):                      # hết ảnh / vào dữ liệu nén mà chưa gặp SOF
            return None
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:    # marker không mang độ dài
            i += 2
            continue
        seg = int.from_bytes(d[i + 2:i + 4], "big")
        if seg < 2:
            return None
        i += 2 + seg
    return None


def _webp_size(d: bytes) -> tuple[int, int] | None:
    if len(d) < 30:
        return None
    kind = d[12:16]
    if kind == b"VP8 " and d[23:26] == b"\x9d\x01\x2a":
        return int.from_bytes(d[26:28], "little") & 0x3FFF, int.from_bytes(d[28:30], "little") & 0x3FFF
    if kind == b"VP8L" and d[20] == 0x2F:
        bits = int.from_bytes(d[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return int.from_bytes(d[24:27], "little") + 1, int.from_bytes(d[27:30], "little") + 1
    return None


def _bmp_size(d: bytes) -> tuple[int, int] | None:
    dib = int.from_bytes(d[14:18], "little") if len(d) >= 18 else 0
    if dib == 12 and len(d) >= 22:                      # BITMAPCOREHEADER: 16 bit
        return struct.unpack("<HH", d[18:22])
    if dib >= 40 and len(d) >= 26:                      # BITMAPINFOHEADER trở lên: 32 bit có dấu, cao âm = top-down
        w, h = struct.unpack("<ii", d[18:26])
        return w, abs(h)
    return None


def sniff_image(d: bytes) -> tuple[str | None, tuple[int, int] | None]:
    """QA-01 / NFR-008: nhận định dạng theo CHỮ KÝ đầu file và đọc (rộng, cao) từ header — chưa giải mã gì.

    (None, None): không phải JPEG/PNG/WebP/BMP (TIFF, GIF, JPEG 2000… dù client khai image/jpeg).
    (fmt, None): đúng chữ ký nhưng header hỏng.
    """
    if d[:2] == b"\xff\xd8":
        return "jpeg", _jpeg_size(d)
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return "png", (struct.unpack(">II", d[16:24]) if len(d) >= 24 and d[12:16] == b"IHDR" else None)
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        return "webp", _webp_size(d)
    if d[:2] == b"BM":
        return "bmp", _bmp_size(d)
    return None, None


def _check_side(w: int, h: int, max_side: int) -> None:
    if min(w, h) < 32 or max(w, h) > max_side:
        raise bad_request("INVALID_IMAGE_SIZE", f"Kích thước ảnh phải có cạnh từ 32 đến {max_side} px")


def decode_image(data: bytes, content_type: str | None = None) -> np.ndarray:
    """BR-DET-01: chỉ nhận JPEG/PNG/WebP/BMP (theo nội dung, không chỉ theo Content-Type), <= max_upload_mb,
    cạnh trong [32, max_image_side] — kích thước kiểm từ header TRƯỚC khi giải mã để chặn bom giải nén."""
    s = get_settings()
    if content_type and content_type.split(";")[0].strip().lower() not in ALLOWED_TYPES:
        raise bad_request("UNSUPPORTED_MEDIA", "Chỉ hỗ trợ ảnh JPEG, PNG, WebP hoặc BMP")
    if not data:
        raise bad_request("EMPTY_FILE", "File ảnh rỗng")
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise bad_request("FILE_TOO_LARGE", f"Ảnh vượt quá {s.max_upload_mb} MB")
    fmt, size = sniff_image(data)
    if fmt is None or size is None:                 # giữ hợp đồng docs/13: UNSUPPORTED_MEDIA chỉ dành cho Content-Type
        raise bad_request("INVALID_IMAGE", "Không đọc được nội dung ảnh — chỉ hỗ trợ JPEG, PNG, WebP hoặc BMP")
    _check_side(*size, s.max_image_side)
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise bad_request("INVALID_IMAGE", "Không đọc được nội dung ảnh")
    _check_side(img.shape[1], img.shape[0], s.max_image_side)
    return img


async def read_upload(upload) -> bytes:
    """F-16: đọc tối đa (giới hạn + 1) byte — file quá lớn bị từ chối mà không phải nạp hết vào bộ nhớ."""
    return await upload.read(get_settings().max_upload_mb * 1024 * 1024 + 1)


def save_image(img: np.ndarray) -> str:
    s = get_settings()
    # F-16: thư mục theo tháng UTC, cùng quy ước với created_at
    rel = Path("uploads") / datetime.now(UTC).strftime("%Y%m") / f"{uuid.uuid4().hex}.jpg"
    path = s.storage_dir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return rel.as_posix()


def stored_score(d) -> float:
    """Điểm được lưu/trả về (4 chữ số). F-16: mọi so sánh ngưỡng dùng đúng giá trị này, tránh 0.59996 lưu 0.6 mà trusted=false."""
    return round(float(d.score), 4)


def detection_payload(d) -> dict:
    sign = get_sign(d.class_id)
    return {"class_id": d.class_id, "class_code": sign["code"], "name_vi": sign["name_vi"], "name_en": sign["name_en"],
            "group": sign["group"], "group_name": sign["group_name"], "score": stored_score(d),
            "box": [round(v, 1) for v in d.box], "trusted": stored_score(d) >= get_settings().auto_accept_score}


def build_run(user: User, img: np.ndarray, image_name: str, image_rel: str, spec: dict, conf: float, iou: float,
              dets: list, latency: float, kind: str = "image", compare_group: str | None = None) -> DetectionRun:
    """Dựng bản ghi lượt nhận diện (chưa ghi CSDL)."""
    auto = get_settings().auto_accept_score
    run = DetectionRun(user_id=user.id, kind=kind, compare_group=compare_group, model_id=spec["id"],
                       model_version=spec.get("version", ""), image_path=image_rel, image_name=image_name[:200],
                       image_w=img.shape[1], image_h=img.shape[0], conf=conf, iou=iou, n_detections=len(dets),
                       latency_ms=round(latency, 2),
                       # BR-DET-05: có ít nhất một biển dưới ngưỡng tự chấp nhận -> lượt cần người kiểm tra
                       review_status="needs_review" if any(stored_score(d) < auto for d in dets) else "auto")
    for d in dets:
        run.items.append(DetectionItem(class_id=d.class_id, class_code=get_sign(d.class_id)["code"], score=stored_score(d),
                                       x1=d.box[0], y1=d.box[1], x2=d.box[2], y2=d.box[3], trusted=stored_score(d) >= auto))
    return run


def persist_runs(db: Session, img: np.ndarray, make_runs) -> list[DetectionRun]:
    """Lưu ảnh một lần rồi ghi mọi lượt trong MỘT transaction; COMMIT lỗi -> xoá ảnh vừa ghi (không để file mồ côi)."""
    rel = save_image(img)
    try:
        runs = make_runs(rel)
        db.add_all(runs)
        db.commit()
    except Exception:
        db.rollback()
        (get_settings().storage_dir / rel).unlink(missing_ok=True)
        raise
    for r in runs:
        db.refresh(r)
    return runs


def run_detection(db: Session, user: User, img: np.ndarray, image_name: str, spec: dict, conf: float, iou: float,
                  kind: str = "image") -> DetectionRun:
    dets, latency = model_service.predict(spec, img, conf, iou)          # lỗi suy luận -> chưa ghi gì
    return persist_runs(db, img, lambda rel: [build_run(user, img, image_name, rel, spec, conf, iou, dets, latency, kind)])[0]


def run_compare(db: Session, user: User, img: np.ndarray, image_name: str,
                jobs: list[tuple[dict, float, float]]) -> tuple[str, list[DetectionRun], list[dict]]:
    """FR-040: cô lập lỗi từng model. Suy luận mọi model trước (chưa ghi gì); model lỗi được báo trong `errors`,
    các model thành công được lưu cùng một ảnh, cùng compare_group, trong MỘT transaction. Tất cả đều lỗi -> ném lỗi đầu tiên."""
    preds, errors, first_err = [], [], None
    for spec, c, i in jobs:
        try:
            preds.append((spec, c, i, *model_service.predict(spec, img, c, i)))
        except AppError as e:
            first_err = first_err or e
            errors.append({"model_id": spec["id"], "code": e.code, "message": e.message})
    if not preds:
        raise first_err
    group = uuid.uuid4().hex
    runs = persist_runs(db, img, lambda rel: [build_run(user, img, image_name, rel, spec, c, i, dets, lat, "compare", group)
                                              for spec, c, i, dets, lat in preds])
    return group, runs, errors


def run_to_dict(run: DetectionRun, with_items: bool = True) -> dict:
    out = {c: getattr(run, c) for c in ("id", "user_id", "kind", "compare_group", "model_id", "model_version", "image_name",
                                        "image_w", "image_h", "conf", "iou", "n_detections", "latency_ms", "review_status", "created_at")}
    out["created_at"] = as_utc(run.created_at).isoformat()
    out["username"] = run.user.username if run.user else None
    out["image_url"] = f"/api/v1/history/{run.id}/image"
    if with_items:
        out["items"] = []
        for it in run.items:
            sign = get_sign(it.class_id)
            out["items"].append({"id": it.id, "class_id": it.class_id, "class_code": it.class_code, "name_vi": sign["name_vi"],
                                 "name_en": sign["name_en"], "group": sign["group"], "group_name": sign["group_name"],
                                 "description": sign["description"], "score": it.score, "box": [it.x1, it.y1, it.x2, it.y2],
                                 "trusted": it.trusted, "feedback": it.feedback})
    return out

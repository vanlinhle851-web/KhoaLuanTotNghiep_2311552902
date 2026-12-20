"""QA-01 (BR-DET-01, NFR-008): kiểm định dạng theo nội dung và kích thước theo header trước khi giải mã.

Trước bản sửa: TIFF khai `image/jpeg` (hoặc gửi qua WebSocket) vẫn được nhận; PNG 7,7 KB kích thước 8000×8000 bị giải mã
ra 183 MiB rồi mới bị từ chối (bom giải nén).
"""
from __future__ import annotations

import struct
import zlib

import cv2
import numpy as np
import pytest

from backend.app.services import detection_service as ds

API = "/api/v1"


def _enc(ext: str, w: int = 120, h: int = 70, params: list[int] | None = None) -> bytes:
    img = np.random.default_rng(0).integers(0, 255, (h, w, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(ext, img, params or [])
    assert ok, ext
    return buf.tobytes()


def _png_1bit(w: int, h: int) -> bytes:
    raw = (b"\x00" + b"\x00" * ((w + 7) // 8)) * h

    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 1, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


@pytest.mark.parametrize("ext,params,fmt", [
    (".jpg", None, "jpeg"),
    (".jpg", [cv2.IMWRITE_JPEG_PROGRESSIVE, 1], "jpeg"),          # SOF2
    (".png", None, "png"),
    (".webp", [cv2.IMWRITE_WEBP_QUALITY, 80], "webp"),            # VP8 (lossy)
    (".webp", [cv2.IMWRITE_WEBP_QUALITY, 101], "webp"),           # VP8L (lossless)
    (".bmp", None, "bmp"),
], ids=["jpeg", "jpeg-progressive", "png", "webp-lossy", "webp-lossless", "bmp"])
def test_sniff_reads_size_from_header_matching_decoder(ext, params, fmt):
    data = _enc(ext, 120, 70, params)
    got_fmt, size = ds.sniff_image(data)
    assert got_fmt == fmt and tuple(size) == (120, 70)
    assert ds.decode_image(data).shape[:2] == (70, 120)


@pytest.mark.parametrize("data,expect", [
    (b"II*\x00" + b"\x00" * 64, (None, None)),                      # TIFF
    (b"GIF89a" + b"\x00" * 64, (None, None)),
    (b"\xff\xd8\xff\xe0\x00\x02", ("jpeg", None)),                  # JPEG cụt trước SOF
    (b"\xff\xd8" + b"\xff" * 20000, ("jpeg", None)),                # độn byte 0xFF: dừng sau giới hạn bước
    (b"\x89PNG\r\n\x1a\n\x00\x00", ("png", None)),
    (b"RIFF\x00\x00\x00\x00WEBPVP8Z", ("webp", None)),
], ids=["tiff", "gif", "jpeg-cut", "jpeg-ff-padding", "png-cut", "webp-unknown-chunk"])
def test_sniff_rejects_other_formats_and_truncated_headers(data, expect):
    got = ds.sniff_image(data)
    assert (got[0], got[1]) == expect


def test_tiff_declared_as_jpeg_is_rejected(client, demo):
    tif = _enc(".tiff")
    r = client.post(f"{API}/detect", files={"image": ("a.jpg", tif, "image/jpeg")}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_IMAGE"           # mã theo docs/13


def test_decompression_bomb_rejected_before_decoding(client, demo, monkeypatch):
    bomb = _png_1bit(8000, 8000)
    assert len(bomb) < 20 * 1024                                     # vài KB trên đĩa, 183 MiB nếu giải mã

    def _no_decode(*a, **k):
        raise AssertionError("cv2.imdecode không được gọi với ảnh vượt kích thước")

    monkeypatch.setattr(ds.cv2, "imdecode", _no_decode)
    r = client.post(f"{API}/detect", files={"image": ("b.png", bomb, "image/png")}, headers=demo)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_IMAGE_SIZE"


def test_realtime_frame_content_is_checked_too(client, demo):
    token = demo["Authorization"][7:]
    with client.websocket_connect(f"{API}/realtime?token={token}&model_id=fake_a") as ws:
        assert ws.receive_json()["type"] == "ready"
        ws.send_bytes(_enc(".tiff"))
        msg = ws.receive_json()
        assert msg["type"] == "error" and msg["code"] == "INVALID_IMAGE"
        ws.send_bytes(_png_1bit(8000, 8000))
        msg = ws.receive_json()
        assert msg["type"] == "error" and msg["code"] == "INVALID_IMAGE_SIZE"
        ws.send_bytes(_enc(".jpg", 320, 240))
        assert ws.receive_json()["type"] == "result"

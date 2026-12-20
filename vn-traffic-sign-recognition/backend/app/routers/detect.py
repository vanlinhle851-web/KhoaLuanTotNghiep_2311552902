from __future__ import annotations

import json
import time

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from backend.app.db import SessionLocal, get_db
from backend.app.deps import current_user, user_from_token
from backend.app.errors import AppError, bad_request
from backend.app.models import User
from backend.app.services import detection_service as ds
from backend.app.services.model_service import model_service

router = APIRouter(tags=["detect"])
REALTIME_RECHECK_S = 2.0      # F-02: chu kỳ kiểm lại tài khoản / token / model trong phiên realtime


@router.post("/detect")
async def detect(request: Request, image: UploadFile = File(...), model_id: str | None = Form(None), conf: float | None = Form(None),
                 iou: float | None = Form(None), kind: str = Form("image"), db: Session = Depends(get_db),
                 user: User = Depends(current_user)):
    """Nhận diện biển báo trên một ảnh bằng một model; lưu vào lịch sử của người dùng."""
    if kind not in ("image", "snapshot"):        # BR-DET-07; 422 như mọi lỗi validation khác (F-09)
        raise AppError(422, "VALIDATION_ERROR", "Dữ liệu gửi lên không hợp lệ",
                       [{"field": "kind", "message": "kind phải là image hoặc snapshot"}])
    spec = model_service.resolve(db, model_id)
    request.state.model_id = spec["id"]
    conf, iou = ds.validate_thresholds(conf, iou, spec)
    img = ds.decode_image(await ds.read_upload(image), image.content_type)
    run = await run_in_threadpool(ds.run_detection, db, user, img, image.filename or "image", spec, conf, iou, kind)
    return ds.run_to_dict(run)


@router.post("/compare")
async def compare(image: UploadFile = File(...), model_ids: str = Form(...), conf: float | None = Form(None),
                  iou: float | None = Form(None), db: Session = Depends(get_db), user: User = Depends(current_user)):
    """So sánh đa kiến trúc: chạy 2–4 model trên cùng một ảnh (BR-CMP-01), cùng ngưỡng nếu người dùng chỉ định."""
    ids = [m.strip() for m in model_ids.split(",") if m.strip()]
    if not 2 <= len(ids) <= 4 or len(set(ids)) != len(ids):
        raise bad_request("INVALID_MODEL_COUNT", "Cần chọn từ 2 đến 4 model khác nhau để so sánh")
    specs = [model_service.resolve(db, m) for m in ids]
    jobs = [(spec, *ds.validate_thresholds(conf, iou, spec)) for spec in specs]      # kiểm hết ngưỡng trước khi suy luận
    img = ds.decode_image(await ds.read_upload(image), image.content_type)
    # FR-040: model lỗi được báo riêng trong `errors`, không làm mất kết quả các model khác
    group, runs, errors = await run_in_threadpool(ds.run_compare, db, user, img, image.filename or "image", jobs)
    return {"compare_group": group, "runs": [ds.run_to_dict(r) for r in runs], "errors": errors}


@router.websocket("/realtime")
async def realtime(ws: WebSocket):
    """Nhận diện thời gian thực: client gửi khung JPEG (binary) hoặc JSON cấu hình; server trả JSON kết quả.

    Không lưu từng khung vào lịch sử (BR-RT-01); người dùng lưu khung cần giữ bằng POST /detect (kind=snapshot).
    """
    db = SessionLocal()
    token = ws.query_params.get("token")
    try:
        try:
            user = user_from_token(token, db)
            spec = model_service.resolve(db, ws.query_params.get("model_id") or None)
            conf, iou = ds.validate_thresholds(float(ws.query_params["conf"]) if ws.query_params.get("conf") else None, None, spec)
        except (AppError, ValueError) as e:
            await ws.accept()
            await ws.send_json({"type": "error", "code": getattr(e, "code", "VALIDATION_ERROR"), "message": str(e)})
            await ws.close(code=4401 if getattr(e, "status", 400) == 401 else 4400)
            return
        await ws.accept()
        await ws.send_json({"type": "ready", "model_id": spec["id"], "conf": conf, "user": user.username})
        checked = time.monotonic()
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.disconnect":
                break
            if time.monotonic() - checked >= REALTIME_RECHECK_S:
                # F-02: tài khoản bị khoá / token hết hạn / model bị tắt giữa phiên -> dừng phục vụ, không chờ client ngắt
                checked = time.monotonic()
                db.expire_all()
                try:
                    user = user_from_token(token, db)
                    spec = model_service.resolve(db, spec["id"])
                except AppError as e:
                    await ws.send_json({"type": "error", "code": e.code, "message": e.message})
                    await ws.close(code=4401 if e.status == 401 else 4400)
                    break
            if msg.get("text"):
                try:
                    cfg = json.loads(msg["text"])
                    if not isinstance(cfg, dict):           # F-07: '[1]' hay '"x"' không được làm rớt kết nối
                        raise ValueError("Cấu hình phải là một đối tượng JSON, ví dụ {\"conf\": 0.3}")
                    if "model_id" in cfg:
                        spec = model_service.resolve(db, cfg["model_id"])
                    conf, iou = ds.validate_thresholds(cfg.get("conf", conf), iou, spec)
                    await ws.send_json({"type": "ready", "model_id": spec["id"], "conf": conf, "user": user.username})
                except (AppError, ValueError, TypeError) as e:
                    await ws.send_json({"type": "error", "code": getattr(e, "code", "VALIDATION_ERROR"), "message": str(e)})
                continue
            data = msg.get("bytes")
            if not data:
                continue
            try:
                img = ds.decode_image(data)
                dets, latency = await run_in_threadpool(model_service.predict, spec, img, conf, iou)
                await ws.send_json({"type": "result", "model_id": spec["id"], "latency_ms": round(latency, 1), "image_w": img.shape[1],
                                    "image_h": img.shape[0], "detections": [ds.detection_payload(d) for d in dets]})
            except AppError as e:
                await ws.send_json({"type": "error", "code": e.code, "message": e.message})
    except WebSocketDisconnect:
        pass
    finally:
        db.close()

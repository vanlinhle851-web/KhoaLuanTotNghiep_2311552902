from __future__ import annotations

import csv
import io
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.config import get_settings
from backend.app.db import get_db
from backend.app.deps import audit, current_user, user_from_token
from backend.app.errors import AppError, forbidden, not_found
from backend.app.models import DetectionItem, DetectionRun, User, as_utc
from backend.app.schemas import FeedbackIn
from backend.app.services.detection_service import run_to_dict
from vntsr.catalog import GROUP_COLORS, load_catalog

router = APIRouter(tags=["history"])
_FORMULA_PREFIX = ("=", "+", "-", "@", "\t", "\r")


def csv_safe(v):
    """F-03: ô văn bản bắt đầu bằng = + - @ bị Excel hiểu là công thức (CSV injection) -> thêm dấu ' phía trước."""
    return "'" + v if isinstance(v, str) and v.startswith(_FORMULA_PREFIX) else v


def scoped(stmt, user: User, mine_only: bool = False):
    """BR-HIS-01: người dùng thường chỉ thấy dữ liệu của mình; admin thấy toàn bộ (lọc ở server)."""
    return stmt.where(DetectionRun.user_id == user.id) if user.role != "admin" or mine_only else stmt


def get_run(db: Session, run_id: int, user: User) -> DetectionRun:
    run = db.get(DetectionRun, run_id)
    if not run:
        raise not_found("lượt nhận diện")
    if user.role != "admin" and run.user_id != user.id:
        raise forbidden("Bạn không có quyền xem lượt nhận diện của người khác")
    return run


def apply_filters(stmt, model_id, kind, review_status, class_id, date_from, date_to):
    if model_id:
        stmt = stmt.where(DetectionRun.model_id == model_id)
    if kind:
        stmt = stmt.where(DetectionRun.kind == kind)
    if review_status:
        stmt = stmt.where(DetectionRun.review_status == review_status)
    if class_id is not None:
        stmt = stmt.where(DetectionRun.id.in_(select(DetectionItem.run_id).where(DetectionItem.class_id == class_id)))
    if date_from:
        stmt = stmt.where(DetectionRun.created_at >= date_from)
    if date_to:
        stmt = stmt.where(DetectionRun.created_at < date_to + timedelta(days=1))
    return stmt


@router.get("/history")
def history(page: int = Query(1, ge=1), page_size: int = Query(12, ge=1, le=100), model_id: str = "", kind: str = "",
            review_status: str = "", class_id: int | None = None, date_from: datetime | None = None, date_to: datetime | None = None,
            mine: bool = False, db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = apply_filters(scoped(select(DetectionRun), user, mine), model_id, kind, review_status, class_id, date_from, date_to)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.options(selectinload(DetectionRun.items), selectinload(DetectionRun.user))
                      .order_by(DetectionRun.created_at.desc(), DetectionRun.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [run_to_dict(r) for r in rows], "total": total, "page": page, "page_size": page_size}


@router.get("/history/export.csv")
def export_csv(model_id: str = "", kind: str = "", review_status: str = "", class_id: int | None = None,
               date_from: datetime | None = None, date_to: datetime | None = None, mine: bool = False,
               db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Xuất từng biển đã nhận diện (theo đúng bộ lọc và phạm vi quyền như GET /history) ra CSV UTF-8 có BOM để mở bằng Excel."""
    stmt = apply_filters(scoped(select(DetectionRun), user, mine), model_id, kind, review_status, class_id, date_from, date_to)
    rows = db.scalars(stmt.options(selectinload(DetectionRun.items), selectinload(DetectionRun.user)).order_by(DetectionRun.id)).all()
    cat = load_catalog()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["run_id", "thoi_gian_utc", "nguoi_dung", "model", "anh", "loai", "ma_bien", "ten_bien", "nhom", "do_tin_cay",
                "x1", "y1", "x2", "y2", "tin_cay", "phan_hoi", "do_tre_ms"])
    for r in rows:
        for it in r.items or [None]:
            base = [r.id, as_utc(r.created_at).isoformat(timespec="seconds"), r.user.username, r.model_id, r.image_name, r.kind]
            if it is None:
                w.writerow([csv_safe(v) for v in base + ["", "(không phát hiện biển)", "", "", "", "", "", "", "", "", r.latency_ms]])
            else:
                c = cat[it.class_id]
                w.writerow([csv_safe(v) for v in base + [it.class_code, c["name_vi"], c["group_name"], it.score, it.x1, it.y1, it.x2, it.y2,
                                   "có" if it.trusted else "cần kiểm tra", it.feedback or "", r.latency_ms]])
    audit(db, user, "history.export", "", f"runs={len(rows)}")
    db.commit()
    return StreamingResponse(iter(["﻿" + buf.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": 'attachment; filename="vntsr_history.csv"'})


@router.get("/history/{run_id}")
def history_detail(run_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return run_to_dict(get_run(db, run_id, user))


@router.get("/history/{run_id}/image")
def history_image(run_id: int, token: str | None = None, authorization: str | None = Header(default=None),
                  db: Session = Depends(get_db)):
    """Ảnh gốc của lượt nhận diện. Ưu tiên header Authorization (F-08); vẫn nhận ?token= cho thẻ <img> (GAP-10)."""
    bearer = authorization[7:] if authorization and authorization.lower().startswith("bearer ") else None
    user = user_from_token(bearer or token, db)
    run = get_run(db, run_id, user)
    path = get_settings().storage_dir / run.image_path
    if not path.exists():
        raise not_found("file ảnh")
    # Trình duyệt phải hỏi lại máy chủ (ETag) thay vì dùng bản cache: URL /history/{id}/image có thể ứng với lượt khác
    # nếu CSDL cũ tái sử dụng id sau khi xoá; "private" để proxy chung không giữ ảnh của người dùng.
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, no-cache"})


@router.delete("/history/{run_id}", status_code=204)
def delete_run(run_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    run = get_run(db, run_id, user)
    rel = run.image_path
    db.delete(run)
    audit(db, user, "history.delete", f"run:{run_id}")
    db.flush()
    # ảnh dùng chung trong một lượt so sánh chỉ xoá khi không còn lượt nào tham chiếu
    orphan = not db.scalar(select(func.count()).select_from(DetectionRun).where(DetectionRun.image_path == rel))
    db.commit()
    if orphan:      # xoá file SAU khi COMMIT: nếu commit lỗi thì bản ghi và ảnh vẫn còn nguyên
        (get_settings().storage_dir / rel).unlink(missing_ok=True)


@router.patch("/history/{run_id}/items/{item_id}")
def feedback(run_id: int, item_id: int, body: FeedbackIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Người dùng xác nhận đúng/sai cho một biển (human-in-the-loop). BR-DET-06: đủ phản hồi cho mọi biển chưa tin cậy -> 'reviewed'."""
    run = get_run(db, run_id, user)
    if "feedback" not in body.model_fields_set:      # F-13: thân {} không được âm thầm xoá phản hồi; bỏ phản hồi = gửi null
        raise AppError(422, "VALIDATION_ERROR", "Dữ liệu gửi lên không hợp lệ",
                       [{"field": "feedback", "message": "Bắt buộc: 'correct', 'wrong' hoặc null để bỏ phản hồi"}])
    item = next((i for i in run.items if i.id == item_id), None)
    if not item:
        raise not_found("biển trong lượt nhận diện")
    item.feedback = body.feedback
    if run.review_status != "auto":
        pending = [i for i in run.items if not i.trusted and i.feedback is None]
        run.review_status = "needs_review" if pending else "reviewed"
    audit(db, user, "detection.feedback", f"item:{item_id}", body.feedback or "cleared")
    db.commit()
    db.refresh(run)
    return run_to_dict(run)


@router.get("/stats/overview")
def stats(days: int = Query(14, ge=1, le=90), mine: bool = False, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Thống kê tổng hợp từ dữ liệu nhận diện thật trong CSDL (phạm vi theo quyền; kỳ tính theo giờ UTC)."""
    # Tối ưu (docs/database/QUERY_OPTIMIZATION.md): mỗi bảng chỉ quét MỘT lần bằng GROUP BY + SUM có điều kiện;
    # admin xem toàn hệ thống thì đọc thẳng detection_items, không cần join.
    scoped_all = user.role == "admin" and not mine
    runs = scoped(select(DetectionRun), user, mine).subquery()
    items_src = DetectionItem.__table__ if scoped_all else         select(DetectionItem).join(runs, DetectionItem.run_id == runs.c.id).subquery()
    cat = load_catalog()

    run_rows = db.execute(select(runs.c.model_id, runs.c.review_status, func.count(), func.sum(runs.c.latency_ms),
                                 func.sum(runs.c.n_detections)).group_by(runs.c.model_id, runs.c.review_status)).all()
    total_runs = sum(r[2] for r in run_rows)
    review, models = {}, {}
    for m, rs, n, lat, nd in run_rows:
        review[rs] = review.get(rs, 0) + n
        agg = models.setdefault(m, [0, 0.0, 0])
        agg[0] += n
        agg[1] += lat or 0.0
        agg[2] += nd or 0
    by_model = sorted(({"model_id": m, "runs": n, "avg_latency_ms": round(lat / n, 1), "avg_detections": round(nd / n, 2)}
                       for m, (n, lat, nd) in models.items()), key=lambda r: -r["runs"])

    c = items_src.c
    item_rows = db.execute(select(c.class_id, func.count(), func.sum(c.score),
                                  func.sum(case((c.trusted.is_(False), 1), else_=0)),
                                  func.sum(case((c.feedback == "correct", 1), else_=0)),
                                  func.sum(case((c.feedback == "wrong", 1), else_=0))).group_by(c.class_id)).all()
    total_items = sum(r[1] for r in item_rows)
    low_conf = sum(r[3] or 0 for r in item_rows)
    fb = {"correct": sum(r[4] or 0 for r in item_rows), "wrong": sum(r[5] or 0 for r in item_rows)}
    by_class = sorted(({"class_id": cid, "code": cat[cid]["code"], "name_vi": cat[cid]["name_vi"], "group": cat[cid]["group"],
                        "count": n, "avg_score": round(s / n, 4)} for cid, n, s, *_ in item_rows), key=lambda r: (-r["count"], r["class_id"]))
    by_group = {}
    for row in by_class:
        g = by_group.setdefault(row["group"], {"group": row["group"], "group_name": cat[row["class_id"]]["group_name"],
                                               "color": GROUP_COLORS[row["group"]], "count": 0})
        g["count"] += row["count"]

    since = datetime.now(UTC).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
    day = func.date(runs.c.created_at)
    per_day = {d: (n, nd or 0) for d, n, nd in db.execute(select(day, func.count(), func.sum(runs.c.n_detections))
                                                         .where(runs.c.created_at >= since).group_by(day))}
    by_day = [{"date": (since + timedelta(days=i)).date().isoformat(), "runs": per_day.get((since + timedelta(days=i)).date().isoformat(), (0, 0))[0],
               "detections": per_day.get((since + timedelta(days=i)).date().isoformat(), (0, 0))[1]} for i in range(days)]
    n_fb = fb["correct"] + fb["wrong"]
    return {"scope": "all" if scoped_all else "mine", "total_runs": total_runs, "total_detections": total_items,
            "avg_latency_ms": round(sum(m[1] for m in models.values()) / total_runs, 1) if total_runs else 0,
            "low_confidence_items": low_conf,
            "review": {k: review.get(k, 0) for k in ("auto", "needs_review", "reviewed")},
            "feedback": {"correct": fb.get("correct", 0), "wrong": fb.get("wrong", 0),
                         "confirmed_precision": round(fb.get("correct", 0) / n_fb, 4) if n_fb else None},
            "users": db.scalar(select(func.count()).select_from(User)) if scoped_all else None,
            "by_class": by_class, "by_group": list(by_group.values()), "by_model": by_model, "by_day": by_day}

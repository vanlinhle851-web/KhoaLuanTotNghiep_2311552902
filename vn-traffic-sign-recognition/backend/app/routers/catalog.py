from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.deps import audit, current_user, require_admin
from backend.app.errors import bad_request, not_found
from backend.app.models import ModelSetting, User
from backend.app.schemas import ModelPatch
from backend.app.services.model_service import model_service
from vntsr.catalog import GROUP_COLORS, load_catalog

router = APIRouter(tags=["catalog"])


@router.get("/signs")
def signs(q: str = "", group: str = ""):
    """Danh mục 52 lớp biển báo (công khai). Lọc theo nhóm và từ khoá (mã, tên Việt/Anh)."""
    ql = q.strip().lower()
    items = [c for c in load_catalog() if (not group or c["group"] == group)
             and (not ql or ql in c["code"].lower() or ql in c["name_vi"].lower() or ql in c["name_en"].lower())]
    groups = {}
    for c in load_catalog():
        g = groups.setdefault(c["group"], {"group": c["group"], "group_name": c["group_name"], "color": GROUP_COLORS[c["group"]], "count": 0})
        g["count"] += 1
    return {"items": items, "total": len(items), "groups": list(groups.values())}


@router.get("/signs/{class_id}")
def sign(class_id: int):
    cat = load_catalog()
    if not 0 <= class_id < len(cat):
        raise not_found("biển báo")
    return cat[class_id]


@router.get("/models")
def models(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Model đang bật (admin thấy cả model đã tắt)."""
    return {"items": model_service.list(db, include_disabled=user.role == "admin")}


@router.patch("/admin/models/{model_id}")
def patch_model(model_id: str, body: ModelPatch, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    if model_id not in model_service.registry():
        raise not_found(f"model '{model_id}'")
    model_service.ensure_synced(db)
    # F-01: dòng mới phải có giá trị tường minh (default của cột chỉ áp khi INSERT, trước đó enabled là None)
    row = db.get(ModelSetting, model_id) or ModelSetting(model_id=model_id, enabled=True, is_default=False)
    db.add(row)
    if body.enabled is False and (row.is_default or body.is_default):
        raise bad_request("CANNOT_DISABLE_DEFAULT", "Không thể tắt model mặc định. Hãy đặt model khác làm mặc định trước.")  # BR-MDL-02
    if body.is_default is False and row.is_default:
        raise bad_request("DEFAULT_REQUIRED", "Hệ thống phải luôn có một model mặc định. Hãy chọn model khác làm mặc định.")  # BR-MDL-01
    if body.enabled is not None:
        row.enabled = body.enabled
    if body.is_default:
        if not row.enabled:
            raise bad_request("MODEL_DISABLED", "Model đang tắt không thể đặt làm mặc định")   # BR-MDL-03
        for other in db.query(ModelSetting).filter(ModelSetting.model_id != model_id):
            other.is_default = False
        row.is_default = True
    row.updated_by = admin.id
    audit(db, admin, "admin.model.update", f"model:{model_id}", body.model_dump_json(exclude_none=True))
    db.commit()
    return next(m for m in model_service.list(db, include_disabled=True) if m["id"] == model_id)

"""MOD-06 Lịch sử & thống kê, MOD-08 Quản trị model, MOD-02 Danh mục, MOD-07 Kết quả thực nghiệm."""
import csv
import io

API = "/api/v1"


def _detect(client, hdr, upload, **data):
    r = client.post(f"{API}/detect", files=upload, data=data, headers=hdr)
    assert r.status_code == 200, r.text
    return r.json()


def test_BR_HIS_01_user_sees_only_own_runs_admin_sees_all(client, demo, other, admin, upload):
    mine = _detect(client, other, upload)
    theirs = _detect(client, demo, upload)
    ids_other = {r["id"] for r in client.get(f"{API}/history", headers=other, params={"page_size": 100}).json()["items"]}
    assert mine["id"] in ids_other and theirs["id"] not in ids_other
    for call in (client.get(f"{API}/history/{theirs['id']}", headers=other),
                 client.delete(f"{API}/history/{theirs['id']}", headers=other),
                 client.patch(f"{API}/history/{theirs['id']}/items/{theirs['items'][0]['id']}", json={"feedback": "correct"}, headers=other),
                 client.get(f"{API}/history/{theirs['id']}/image", params={"token": other["Authorization"][7:]})):
        assert call.status_code == 403 and call.json()["error"]["code"] == "FORBIDDEN"
    ids_admin = {r["id"] for r in client.get(f"{API}/history", headers=admin, params={"page_size": 100}).json()["items"]}
    assert {mine["id"], theirs["id"]} <= ids_admin
    assert client.get(f"{API}/history/{theirs['id']}", headers=admin).status_code == 200
    assert client.get(f"{API}/history/999999", headers=admin).status_code == 404


def test_history_pagination_and_filters(client, other, upload):
    for _ in range(3):
        _detect(client, other, upload, model_id="fake_c", conf="0.8")
    page = client.get(f"{API}/history", headers=other, params={"model_id": "fake_c", "page_size": 2, "page": 1}).json()
    assert page["total"] >= 3 and len(page["items"]) == 2 and page["page_size"] == 2
    assert all(r["model_id"] == "fake_c" for r in page["items"])
    ids = [r["id"] for r in page["items"]]
    assert ids == sorted(ids, reverse=True)                                   # mới nhất trước
    only_auto = client.get(f"{API}/history", headers=other, params={"review_status": "auto", "page_size": 100}).json()
    assert only_auto["total"] >= 3 and all(r["review_status"] == "auto" for r in only_auto["items"])
    by_class = client.get(f"{API}/history", headers=other, params={"class_id": 10, "page_size": 100}).json()
    assert all(any(i["class_id"] == 10 for i in r["items"]) for r in by_class["items"])
    assert client.get(f"{API}/history", headers=other, params={"date_from": "2999-01-01"}).json()["total"] == 0
    assert client.get(f"{API}/history", headers=other, params={"page_size": 1000}).status_code == 422


def test_RM_stats_reconcile_with_known_data(client, upload):
    reg = client.post(f"{API}/auth/register", json={"username": "stats_user", "password": "Stats@12345"}).json()
    hdr = {"Authorization": f"Bearer {reg['access_token']}"}
    _detect(client, hdr, upload, model_id="fake_a", conf="0.3")      # 2 biển (1 dưới ngưỡng tin cậy)
    _detect(client, hdr, upload, model_id="fake_a", conf="0.3")      # 2 biển
    r3 = _detect(client, hdr, upload, model_id="fake_c", conf="0.8")  # 1 biển
    client.patch(f"{API}/history/{r3['id']}/items/{r3['items'][0]['id']}", json={"feedback": "correct"}, headers=hdr)
    s = client.get(f"{API}/stats/overview", headers=hdr, params={"days": 7}).json()
    assert s["scope"] == "mine" and s["users"] is None
    assert s["total_runs"] == 3 and s["total_detections"] == 5 and s["low_confidence_items"] == 2
    assert s["review"] == {"auto": 1, "needs_review": 2, "reviewed": 0}
    assert {c["code"]: c["count"] for c in s["by_class"]} == {"P.102": 3, "P.130": 2}
    assert sum(g["count"] for g in s["by_group"]) == 5 and s["by_group"][0]["group"] == "cam"
    assert {m["model_id"]: m["runs"] for m in s["by_model"]} == {"fake_a": 2, "fake_c": 1}
    assert len(s["by_day"]) == 7 and sum(d["runs"] for d in s["by_day"]) == 3 and sum(d["detections"] for d in s["by_day"]) == 5
    assert s["feedback"] == {"correct": 1, "wrong": 0, "confirmed_precision": 1.0}


def test_admin_stats_scope_all_vs_mine(client, admin):
    all_ = client.get(f"{API}/stats/overview", headers=admin).json()
    mine = client.get(f"{API}/stats/overview", headers=admin, params={"mine": True}).json()
    assert all_["scope"] == "all" and mine["scope"] == "mine" and all_["users"] >= 2
    assert all_["total_runs"] >= mine["total_runs"]


def test_admin_stats_reconcile_with_independent_computation(client, admin, upload):
    """Thống kê toàn hệ thống (đường tối ưu, không join) phải khớp phép tính độc lập trên toàn bộ bản ghi ORM."""
    from collections import Counter

    from backend.app.db import SessionLocal
    from backend.app.models import DetectionItem, DetectionRun

    _detect(client, admin, upload, model_id="fake_b", conf="0.3")
    s = client.get(f"{API}/stats/overview", headers=admin).json()
    with SessionLocal() as db:
        runs, items = db.query(DetectionRun).all(), db.query(DetectionItem).all()
    assert s["total_runs"] == len(runs) and s["total_detections"] == len(items)
    assert s["low_confidence_items"] == sum(not i.trusted for i in items)
    assert s["review"] == {k: sum(r.review_status == k for r in runs) for k in ("auto", "needs_review", "reviewed")}
    assert s["avg_latency_ms"] == round(sum(r.latency_ms for r in runs) / len(runs), 1)
    assert {c["class_id"]: c["count"] for c in s["by_class"]} == dict(Counter(i.class_id for i in items))
    for c in s["by_class"]:
        sc = [i.score for i in items if i.class_id == c["class_id"]]
        assert c["avg_score"] == round(sum(sc) / len(sc), 4)
    assert {m["model_id"]: m["runs"] for m in s["by_model"]} == dict(Counter(r.model_id for r in runs))
    fb = Counter(i.feedback for i in items if i.feedback)
    assert (s["feedback"]["correct"], s["feedback"]["wrong"]) == (fb["correct"], fb["wrong"])


def test_export_csv_respects_scope_and_has_bom(client, other, admin):
    r = client.get(f"{API}/history/export.csv", headers=other)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert r.content.startswith("﻿".encode())
    rows = list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows and {x["nguoi_dung"] for x in rows} == {"other_user"}
    assert {"ma_bien", "ten_bien", "do_tin_cay", "model"} <= set(rows[0])
    rows_admin = list(csv.DictReader(io.StringIO(client.get(f"{API}/history/export.csv", headers=admin).content.decode("utf-8-sig"))))
    assert len({x["nguoi_dung"] for x in rows_admin}) >= 2


def test_delete_own_run(client, other, upload):
    run = _detect(client, other, upload)
    assert client.delete(f"{API}/history/{run['id']}", headers=other).status_code == 204
    assert client.get(f"{API}/history/{run['id']}", headers=other).status_code == 404


# ---- MOD-08 Quản trị model ---------------------------------------------------
def _models(client, hdr):
    return {m["id"]: m for m in client.get(f"{API}/models", headers=hdr).json()["items"]}


def test_BR_MDL_01_exactly_one_default(client, admin):
    ms = _models(client, admin)
    assert sum(m["is_default"] for m in ms.values()) == 1 and ms["fake_b"]["is_default"]
    r = client.patch(f"{API}/admin/models/fake_b", json={"is_default": False}, headers=admin)
    assert r.status_code == 400 and r.json()["error"]["code"] == "DEFAULT_REQUIRED"


def test_BR_MDL_02_cannot_disable_default(client, admin):
    r = client.patch(f"{API}/admin/models/fake_b", json={"enabled": False}, headers=admin)
    assert r.status_code == 400 and r.json()["error"]["code"] == "CANNOT_DISABLE_DEFAULT"


def test_BR_MDL_03_disabled_model_cannot_become_default(client, admin):
    assert client.patch(f"{API}/admin/models/fake_d", json={"enabled": False}, headers=admin).status_code == 200
    r = client.patch(f"{API}/admin/models/fake_d", json={"is_default": True}, headers=admin)
    assert r.status_code == 400 and r.json()["error"]["code"] == "MODEL_DISABLED"
    client.patch(f"{API}/admin/models/fake_d", json={"enabled": True}, headers=admin)


def test_switch_default_model_changes_detection_default(client, admin, demo, upload):
    assert client.patch(f"{API}/admin/models/fake_a", json={"is_default": True}, headers=admin).json()["is_default"] is True
    ms = _models(client, admin)
    assert sum(m["is_default"] for m in ms.values()) == 1 and not ms["fake_b"]["is_default"]
    assert _detect(client, demo, upload)["model_id"] == "fake_a"
    client.patch(f"{API}/admin/models/fake_b", json={"is_default": True}, headers=admin)
    assert client.patch(f"{API}/admin/models/khong_co", json={"enabled": True}, headers=admin).status_code == 404


def test_models_response_hides_filesystem_path(client, demo):
    assert all("path" not in m for m in client.get(f"{API}/models", headers=demo).json()["items"])


# ---- MOD-02 Danh mục & MOD-07 Kết quả thực nghiệm ---------------------------
def test_catalog_52_signs_filter_and_search(client):
    body = client.get(f"{API}/signs").json()
    assert body["total"] == 52 and len({s["code"] for s in body["items"]}) == 52
    assert sum(g["count"] for g in body["groups"]) == 52 and {g["group"] for g in body["groups"]} >= {"cam", "nguy_hiem", "hieu_lenh"}
    cam = client.get(f"{API}/signs", params={"group": "cam"}).json()
    assert cam["total"] == 23 and all(s["group"] == "cam" for s in cam["items"])
    speed = client.get(f"{API}/signs", params={"q": "tốc độ"}).json()
    assert speed["total"] == 4 and all(s["code"].startswith("P.127") for s in speed["items"])
    assert client.get(f"{API}/signs/2").json()["code"] == "P.102"
    assert client.get(f"{API}/signs/52").status_code == 404


def test_experiments_endpoints(client, demo):
    assert client.get(f"{API}/experiments/summary", headers=demo).json()["generated_at"] == "test"
    r = client.get(f"{API}/experiments/dataset", headers=demo)
    assert r.status_code == 404 and r.json()["error"]["code"] == "REPORT_NOT_READY"

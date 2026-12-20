"""Đo hiệu năng truy vấn CSDL qua API thật trên dữ liệu TỔNG HỢP (không phải dữ liệu người dùng).

    python -X utf8 scripts/bench_db.py --runs 50000 --users 20 --out docs/database/perf_results.json

Tạo một file SQLite tạm, chèn N lượt nhận diện (~3 biển/lượt) phân bố đều cho các người dùng trong 90 ngày,
rồi gọi các endpoint thật qua TestClient (đúng mã router + truy vấn ORM) và ghi thời gian p50/p95.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import random
import statistics
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=50000)
    ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--repeat", type=int, default=15)
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="vntsr_bench_"))
    os.environ.update(VNTSR_DATABASE_URL=f"sqlite:///{(tmp / 'bench.db').as_posix()}", VNTSR_STORAGE_DIR=str(tmp),
                      VNTSR_ADMIN_PASSWORD="Admin@12345", VNTSR_DEMO_PASSWORD="Demo@12345", VNTSR_SECRET_KEY="bench-only-key-0123456789abcdef")
    from fastapi.testclient import TestClient
    from sqlalchemy import insert

    from backend.app.db import engine
    from backend.app.main import app
    from backend.app.models import DetectionItem, DetectionRun, User
    from backend.app.security import hash_password

    rnd = random.Random(42)
    with TestClient(app) as client:                    # lifespan: tạo bảng + seed admin/demo
        t0 = time.perf_counter()
        with engine.begin() as conn:
            pw = hash_password("Bench@12345")
            conn.execute(insert(User), [{"username": f"bench{i}", "full_name": "", "password_hash": pw, "role": "user",
                                         "is_active": True, "created_at": datetime.utcnow()} for i in range(a.users)])
            uids = [r[0] for r in conn.exec_driver_sql("select id from users").all()]
            models = ["E02_yolov8n_noflip", "E05_yolo11s", "E08_frcnn_mnv3", "E07_rtdetr_l"]
            now = datetime.utcnow()
            runs, items = [], []
            for rid in range(1, a.runs + 1):
                n = rnd.choice([0, 1, 2, 3, 3, 4, 6])
                scores = [rnd.random() for _ in range(n)]
                runs.append({"id": rid, "user_id": rnd.choice(uids), "kind": rnd.choice(["image", "image", "compare", "snapshot"]),
                             "compare_group": None, "model_id": rnd.choice(models), "model_version": "bench", "image_path": f"uploads/x/{rid}.jpg",
                             "image_name": f"{rid}.jpg", "image_w": 960, "image_h": 540, "conf": 0.25, "iou": 0.7, "n_detections": n,
                             "latency_ms": rnd.uniform(8, 80), "review_status": "needs_review" if any(s < 0.6 for s in scores) else "auto",
                             "created_at": now - timedelta(seconds=rnd.randint(0, 90 * 86400))})
                for s in scores:
                    x, y = rnd.uniform(0, 900), rnd.uniform(0, 500)
                    items.append({"run_id": rid, "class_id": rnd.randrange(52), "class_code": "X", "score": s, "x1": x, "y1": y,
                                  "x2": x + 30, "y2": y + 30, "trusted": s >= 0.6, "feedback": rnd.choice([None, None, None, "correct", "wrong"])})
            conn.execute(insert(DetectionRun), runs)
            conn.execute(insert(DetectionItem), items)
        seed_s = time.perf_counter() - t0

        def login(u, p):
            r = client.post("/api/v1/auth/login", json={"username": u, "password": p})
            return {"Authorization": f"Bearer {r.json()['access_token']}"}

        admin, user = login("admin", "Admin@12345"), login("bench0", "Bench@12345")
        cases = [
            ("GET /history trang 1 (user)", "/api/v1/history?page=1&page_size=12", user),
            ("GET /history trang 1 (admin, toàn bộ)", "/api/v1/history?page=1&page_size=12", admin),
            ("GET /history trang 200 (admin)", "/api/v1/history?page=200&page_size=12", admin),
            ("GET /history lọc model + review_status (admin)", "/api/v1/history?model_id=E05_yolo11s&review_status=needs_review", admin),
            ("GET /history lọc class_id (admin)", "/api/v1/history?class_id=10", admin),
            ("GET /history lọc khoảng ngày 7 ngày (admin)", f"/api/v1/history?date_from={(now - timedelta(days=7)).date()}&date_to={now.date()}", admin),
            ("GET /stats/overview (user)", "/api/v1/stats/overview", user),
            ("GET /stats/overview (admin, toàn bộ)", "/api/v1/stats/overview", admin),
            ("GET /history/export.csv (user)", "/api/v1/history/export.csv", user),
        ]
        results = []
        for name, url, h in cases:
            r = client.get(url, headers=h)
            assert r.status_code == 200, (name, r.status_code, r.text[:200])
            ts = []
            for _ in range(a.repeat):
                t = time.perf_counter()
                client.get(url, headers=h)
                ts.append((time.perf_counter() - t) * 1000)
            ts.sort()
            results.append({"case": name, "url": url, "p50_ms": round(statistics.median(ts), 1),
                            "p95_ms": round(ts[min(len(ts) - 1, int(0.95 * len(ts)))], 1), "repeat": a.repeat,
                            "response_bytes": len(r.content)})
            print(f"{name:48s} p50={results[-1]['p50_ms']:8.1f} ms  p95={results[-1]['p95_ms']:8.1f} ms")
    out = {"generated_at": datetime.now().isoformat(timespec="seconds"), "synthetic": True,
           "dataset": {"runs": a.runs, "items": len(items), "users": a.users + 2, "days": 90, "seed": 42,
                       "db_size_mb": round((tmp / "bench.db").stat().st_size / 2**20, 1), "seed_seconds": round(seed_s, 1)},
           "environment": {"python": platform.python_version(), "os": platform.platform(), "cpu": platform.processor(),
                           "client": "FastAPI TestClient trong cùng tiến trình (không tính mạng)", "concurrency": 1},
           "results": results}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out["dataset"], ensure_ascii=False))


if __name__ == "__main__":
    main()

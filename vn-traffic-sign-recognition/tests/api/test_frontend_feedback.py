"""Hồi quy cho các vấn đề backend do vòng làm frontend phát hiện (docs/business/BR_COVERAGE.md mục 4.3: FE-01 … FE-11)."""
from __future__ import annotations

API = "/api/v1"


def _has_utc_zone(s: str) -> bool:
    return s.endswith("+00:00") or s.endswith("Z")


def test_FE02_datetimes_carry_utc_zone(client, demo, upload):
    r = client.post(f"{API}/detect", files=upload, headers=demo)
    assert r.status_code == 200, r.text
    run_id = r.json()["id"]
    assert _has_utc_zone(client.get(f"{API}/history/{run_id}", headers=demo).json()["created_at"])
    assert all(_has_utc_zone(x["created_at"]) for x in client.get(f"{API}/history", headers=demo).json()["items"])
    assert _has_utc_zone(client.get(f"{API}/auth/me", headers=demo).json()["created_at"])
    csv_rows = client.get(f"{API}/history/export.csv", headers=demo).text.splitlines()
    assert "+00:00" in csv_rows[1]


def test_FE01_deleted_run_id_is_not_reused_and_image_is_not_cached(client, demo, upload):
    first = client.post(f"{API}/detect", files=upload, headers=demo).json()
    rid = first["id"]
    img = client.get(f"{API}/history/{rid}/image", headers=demo)
    assert img.status_code == 200 and "no-cache" in img.headers["cache-control"] and "private" in img.headers["cache-control"]
    assert client.delete(f"{API}/history/{rid}", headers=demo).status_code == 204
    second = client.post(f"{API}/detect", files=upload, headers=demo).json()
    assert second["id"] > rid      # trước đây: SQLite cấp lại đúng id vừa xoá

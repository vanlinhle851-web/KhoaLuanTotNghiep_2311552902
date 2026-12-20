"""E2E khói giao diện VN-TSR bằng Playwright, chạy trên backend THẬT (không mock).

Chạy (backend đang chạy ở :8000, giao diện do backend hoặc Vite phục vụ):

    # giao diện do FastAPI phục vụ (sau `npm run build` và khởi động lại backend)
    python -m pytest tests/e2e -m e2e -v
    # hoặc qua Vite dev server (proxy /api, /reports sang :8000)
    VNTSR_E2E_URL=http://localhost:5173 python -m pytest tests/e2e -m e2e -v

Tài khoản seed: demo / Demo@12345 (user), admin / Admin@12345 (admin).
Lưu ý: test tạo dữ liệu thật trong lịch sử của tài khoản demo (lượt nhận diện, phản hồi) và tự xoá lượt nó tạo.
"""
from __future__ import annotations

import os
import pathlib
import re

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
expect = sync_api.expect

pytestmark = pytest.mark.e2e

BASE_URL = os.environ.get("VNTSR_E2E_URL", "http://localhost:8000").rstrip("/")
ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLE_IMAGE = ROOT / "data" / "processed" / "vnts" / "images" / "test" / "0510.jpg"
DEMO = ("demo", "Demo@12345")
ADMIN = ("admin", "Admin@12345")
INFER_TIMEOUT = 180_000  # CPU + lần đầu phải nạp model
# Các test làm đổi trạng thái dùng chung (tắt model, khoá tài khoản) chỉ chạy khi bật cờ này — dùng với backend tạm.
MUTATING = os.environ.get("VNTSR_E2E_MUTATING") == "1"


# ---- fixtures -----------------------------------------------------------------------


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_api.sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance):
    b = playwright_instance.chromium.launch()
    yield b
    b.close()


@pytest.fixture()
def page(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN")
    ctx.set_default_timeout(15_000)
    pg = ctx.new_page()
    pg.js_errors = []  # type: ignore[attr-defined]
    pg.on("pageerror", lambda e: pg.js_errors.append(str(e)))  # type: ignore[attr-defined]
    yield pg
    errors = list(pg.js_errors)  # type: ignore[attr-defined]
    ctx.close()
    assert not errors, f"Lỗi JavaScript trên trang: {errors}"


def login(page, creds=DEMO) -> None:
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Tên đăng nhập").fill(creds[0])
    page.locator("#login-password").fill(creds[1])
    page.get_by_role("button", name="Đăng nhập", exact=True).click()
    page.wait_for_url("**/detect")
    expect(page.get_by_role("heading", name="Nhận diện ảnh", level=1)).to_be_visible()


def api_token(page) -> str:
    token = page.evaluate("() => window.localStorage.getItem('vntsr.token')")
    assert token, "Không thấy token sau khi đăng nhập"
    return token


def history_row(page, run_id: int):
    """Dòng lịch sử của đúng một lượt — khớp theo tên nút, không theo chuỗi con (mã lượt đứng sát tên tệp)."""
    return page.get_by_test_id("history-row").filter(has=page.get_by_role("button", name=f"Xem lượt #{run_id}", exact=True))


def nav(page, name: str) -> None:
    page.get_by_role("navigation", name="Điều hướng chính").get_by_role("link", name=name).click()


# ---- đăng nhập / đăng ký ---------------------------------------------------------------


def test_guest_is_redirected_to_login(page):
    page.goto(f"{BASE_URL}/history")
    page.wait_for_url("**/login")
    expect(page.get_by_role("heading", name="Đăng nhập", level=1)).to_be_visible()


def test_login_shows_server_error_for_wrong_password(page):
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Tên đăng nhập").fill("demo")
    page.locator("#login-password").fill("sai-mat-khau-123")
    page.get_by_role("button", name="Đăng nhập", exact=True).click()
    expect(page.get_by_role("alert").filter(has_text="Sai tên đăng nhập hoặc mật khẩu")).to_be_visible()
    assert "/login" in page.url


def test_register_validates_like_server_before_sending(page):
    requests: list[str] = []
    page.on("request", lambda r: requests.append(r.url) if "/auth/register" in r.url else None)
    page.goto(f"{BASE_URL}/register")
    page.get_by_label("Tên đăng nhập").fill("a b")
    page.locator("#reg-password").fill("abcdefgh")  # đủ dài nhưng không có số
    page.locator("#reg-confirm").fill("abcdefgh")
    page.get_by_role("button", name="Đăng ký", exact=True).click()
    expect(page.get_by_text("Tên đăng nhập cần ít nhất 3 ký tự").or_(page.get_by_text("Chỉ dùng chữ không dấu, số và các ký tự _ . -")).first).to_be_visible()
    expect(page.get_by_text("Mật khẩu phải có cả chữ và số")).to_be_visible()
    assert requests == [], "Form không hợp lệ thì không được gọi API đăng ký"


# ---- luồng chính: nhận diện → lịch sử ----------------------------------------------------


def test_demo_detects_image_gives_feedback_and_finds_run_in_history(page):
    if not SAMPLE_IMAGE.exists():
        pytest.skip(f"Thiếu ảnh mẫu {SAMPLE_IMAGE}")
    login(page, DEMO)
    expect(page.locator("#detect-model")).to_be_visible()
    page.get_by_test_id("image-input").set_input_files(str(SAMPLE_IMAGE))
    page.get_by_test_id("detect-submit").click()

    result = page.get_by_test_id("detect-result")
    expect(result).to_be_visible(timeout=INFER_TIMEOUT)
    items = result.get_by_test_id("detection-item")
    expect(items.first).to_be_visible()
    assert items.count() >= 1
    run_id = int(re.search(r"lượt #(\d+)", result.inner_text()).group(1))

    # phản hồi Đúng cho biển đầu tiên → PATCH /history/{run}/items/{item}
    first = items.first
    with page.expect_response(lambda r: f"/history/{run_id}/items/" in r.url and r.request.method == "PATCH") as resp:
        first.get_by_role("button", name="Đúng").click()
    assert resp.value.status == 200
    assert resp.value.request.post_data_json == {"feedback": "correct"}
    expect(first.get_by_role("button", name="Đúng")).to_have_attribute("aria-pressed", "true")
    # bấm lại nút đang chọn = bỏ phản hồi: body phải có trường feedback = null (server từ chối body rỗng)
    with page.expect_response(lambda r: f"/history/{run_id}/items/" in r.url and r.request.method == "PATCH") as resp:
        first.get_by_role("button", name="Đúng").click()
    assert resp.value.status == 200
    assert resp.value.request.post_data_json == {"feedback": None}
    expect(first.get_by_role("button", name="Đúng")).to_have_attribute("aria-pressed", "false")
    with page.expect_response(lambda r: f"/history/{run_id}/items/" in r.url and r.request.method == "PATCH") as resp:
        first.get_by_role("button", name="Đúng").click()
    assert resp.value.status == 200

    # lịch sử có lượt vừa tạo, mở được chi tiết
    nav(page, "Lịch sử")
    expect(page.get_by_role("heading", name="Lịch sử nhận diện", level=1)).to_be_visible()
    row = history_row(page, run_id)
    expect(row).to_be_visible()
    expect(row).to_contain_text("0510.jpg")
    row.get_by_role("button", name=re.compile("^Xem lượt")).click()
    detail = page.get_by_test_id("run-detail")
    expect(detail.get_by_test_id("detection-item").first).to_be_visible()
    expect(detail.get_by_role("button", name="Đúng").first).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    expect(detail).to_be_hidden()

    # dọn dẹp: xoá lượt vừa tạo qua giao diện (có hộp xác nhận)
    row.get_by_role("button", name=re.compile("^Xoá lượt")).click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_contain_text(f"Xoá lượt #{run_id}?")
    with page.expect_response(lambda r: r.url.endswith(f"/history/{run_id}") and r.request.method == "DELETE") as resp:
        dialog.get_by_role("button", name="Xoá vĩnh viễn").click()
    assert resp.value.status == 204
    expect(history_row(page, run_id)).to_have_count(0)


def test_compare_runs_models_side_by_side_or_explains_requirement(page):
    if not SAMPLE_IMAGE.exists():
        pytest.skip(f"Thiếu ảnh mẫu {SAMPLE_IMAGE}")
    login(page, DEMO)
    nav(page, "So sánh kiến trúc")
    expect(page.get_by_role("heading", name="So sánh đa kiến trúc", level=1)).to_be_visible()
    models = page.request.get(f"{BASE_URL}/api/v1/models", headers={"Authorization": f"Bearer {api_token(page)}"}).json()["items"]
    enabled = [m for m in models if m["enabled"]]
    if len(enabled) < 2:
        expect(page.get_by_test_id("compare-needs-models")).to_contain_text("Cần ít nhất 2 model")
        return
    page.get_by_test_id("image-input").set_input_files(str(SAMPLE_IMAGE))
    with page.expect_response(lambda r: r.url.endswith("/api/v1/compare"), timeout=INFER_TIMEOUT * 2) as resp:
        page.get_by_role("button", name=re.compile(r"^So sánh \d model")).click()
    assert resp.value.status == 200
    body = resp.value.json()
    panels = page.get_by_test_id("compare-panels")
    expect(panels).to_be_visible()
    # mỗi model được yêu cầu có đúng một ô: kết quả hoặc thẻ lỗi
    assert panels.locator(":scope > *").count() == len(body["runs"]) + len(body.get("errors") or [])
    expect(page.get_by_role("heading", name="Bảng so sánh")).to_be_visible()
    # dọn dẹp các lượt so sánh vừa tạo
    for run in body["runs"]:
        r = page.request.delete(f"{BASE_URL}/api/v1/history/{run['id']}", headers={"Authorization": f"Bearer {api_token(page)}"})
        assert r.status == 204


# ---- kết quả nghiên cứu + danh mục ---------------------------------------------------------


def test_experiments_page_shows_leaderboard_from_real_report(page):
    login(page, DEMO)
    summary = page.request.get(f"{BASE_URL}/api/v1/experiments/summary", headers={"Authorization": f"Bearer {api_token(page)}"}).json()
    nav(page, "Kết quả nghiên cứu")
    board = page.get_by_test_id("leaderboard")
    expect(board).to_be_visible()
    external = [e for e in summary["experiments"] if e["source"] == "external"]
    # FR-008 / FR-070: model bên thứ ba không nằm trong bảng xếp hạng chính, hiển thị ở nhóm riêng kèm cảnh báo
    expect(board.get_by_test_id("leaderboard-row")).to_have_count(len(summary["experiments"]) - len(external))
    expect(board.get_by_test_id("reference-row")).to_have_count(len(external))
    if external:
        expect(board.get_by_test_id("reference-models").get_by_text("không xếp hạng, không so sánh công bằng")).to_be_visible()
    for exp in summary["experiments"]:
        expect(board.get_by_role("button", name=exp["id"], exact=True)).to_be_visible()
    if any(not e["comparable"] for e in summary["experiments"]):
        expect(board.get_by_text("Tham chiếu – không so sánh công bằng").first).to_be_visible()

    # sắp xếp theo cột + mở chi tiết một model
    board.get_by_role("button", name=re.compile("^mAP@0.5:0.95")).click()
    expect(board.locator("th[aria-sort='ascending']")).to_have_count(1)
    board.get_by_test_id("leaderboard-row").first.click()
    expect(page.get_by_test_id("model-detail")).to_be_visible()

    # các tab còn lại dựng được từ số liệu thật
    page.get_by_role("tab", name="Bộ dữ liệu").click()
    expect(page.get_by_text("Phân bố số hộp theo lớp")).to_be_visible()
    page.get_by_role("tab", name="Chính xác – tốc độ").click()
    expect(page.get_by_role("heading", name="Độ chính xác – độ trễ")).to_be_visible()
    page.get_by_role("tab", name="Huấn luyện").click()
    expect(page.get_by_role("heading", name="Đường cong huấn luyện")).to_be_visible()
    page.get_by_role("tab", name="Theo lớp biển").click()
    expect(page.get_by_role("heading", name="AP theo từng lớp biển")).to_be_visible()


def test_catalog_is_public_and_lists_52_signs(page):
    page.goto(f"{BASE_URL}/catalog")  # không đăng nhập
    cards = page.get_by_test_id("sign-card")
    expect(cards).to_have_count(52)
    expect(page.get_by_role("link", name="Đăng nhập").first).to_be_visible()
    # NFR-013: ghi nguồn dữ liệu + giấy phép hiện ở trang công khai
    credits = page.get_by_test_id("attribution")
    for text in ("Vietnamese Traffic Signs", "CC BY-SA 4.0", "Ultralytics", "AGPL-3.0", "BSD-3-Clause"):
        expect(credits).to_contain_text(text)
    expect(credits.get_by_role("link", name="CC BY-SA 4.0")).to_have_attribute("href", "https://creativecommons.org/licenses/by-sa/4.0/deed.en")

    # tìm kiếm ở server
    with page.expect_response(lambda r: "/api/v1/signs" in r.url and "q=P.102" in r.url):
        page.get_by_label("Tìm theo mã hoặc tên biển").fill("P.102")
    expect(cards).to_have_count(1)
    cards.first.click()
    detail = page.get_by_test_id("sign-detail")
    expect(detail).to_contain_text("Cấm đi ngược chiều")
    expect(detail).to_contain_text("No Entry")


# ---- phân quyền ---------------------------------------------------------------------------


def test_regular_user_cannot_open_admin(page):
    login(page, DEMO)
    expect(page.get_by_role("navigation", name="Điều hướng chính").get_by_role("link", name="Quản trị")).to_have_count(0)
    page.goto(f"{BASE_URL}/admin")
    expect(page.get_by_test_id("forbidden")).to_contain_text("Bạn không có quyền truy cập trang này")
    expect(page.get_by_test_id("admin-models")).to_have_count(0)
    # server mới là nơi quyết định
    r = page.request.get(f"{BASE_URL}/api/v1/admin/users", headers={"Authorization": f"Bearer {api_token(page)}"})
    assert r.status == 403


def test_admin_opens_admin_page_and_sees_models_and_users(page):
    login(page, ADMIN)
    nav(page, "Quản trị")
    expect(page.get_by_role("heading", name="Quản trị", level=1)).to_be_visible()
    rows = page.get_by_test_id("admin-model-row")
    expect(rows.first).to_be_visible()
    expect(page.get_by_test_id("admin-models").get_by_text("Đang là mặc định")).to_have_count(1)

    # lỗi nghiệp vụ từ server hiển thị nguyên văn: không thể tắt model mặc định (BR-MDL-02)
    default_row = rows.filter(has_text="Đang là mặc định")
    default_row.get_by_role("switch").click()
    expect(page.get_by_role("alert").filter(has_text="Không thể tắt model mặc định")).to_be_visible()
    expect(default_row.get_by_role("switch")).to_have_attribute("aria-checked", "true")

    page.get_by_role("radio", name="Người dùng").click()
    users = page.get_by_test_id("admin-users")
    expect(users.get_by_test_id("admin-user-row").filter(has_text="@demo")).to_be_visible()
    expect(users.get_by_test_id("admin-user-row").filter(has_text="@admin")).to_contain_text("(bạn)")


def test_stats_page_renders_real_numbers(page):
    login(page, DEMO)
    stats = page.request.get(f"{BASE_URL}/api/v1/stats/overview?days=14", headers={"Authorization": f"Bearer {api_token(page)}"}).json()
    nav(page, "Thống kê")
    expect(page.get_by_role("heading", name="Thống kê", level=1)).to_be_visible()
    if stats["total_runs"] == 0:
        expect(page.get_by_text("Chưa có dữ liệu để thống kê")).to_be_visible()
    else:
        expect(page.get_by_test_id("stats-tiles")).to_be_visible()
        expect(page.get_by_text("Hoạt động theo ngày")).to_be_visible()


# ---- thời gian thực (camera giả của Chromium, WebSocket thật) -----------------------------------


def test_realtime_streams_fake_camera_frames_over_websocket(playwright_instance):
    browser = playwright_instance.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    try:
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN", permissions=["camera"])
        ctx.set_default_timeout(15_000)
        page = ctx.new_page()
        login(page, DEMO)
        nav(page, "Thời gian thực")
        expect(page.get_by_text("Chưa có nguồn hình")).to_be_visible()
        page.get_by_role("button", name="Bật camera").first.click()
        expect(page.get_by_text("Đã kết nối")).to_be_visible(timeout=30_000)
        # ít nhất 2 khung đã đi hết vòng: gửi JPEG → nhận kết quả → gửi khung kế tiếp
        expect(page.get_by_test_id("rt-frames")).not_to_have_text(re.compile(r"^[01]$"), timeout=INFER_TIMEOUT)
        expect(page.get_by_test_id("rt-fps")).not_to_have_text("—")
        page.get_by_role("button", name="Dừng").click()
        expect(page.get_by_text("Chưa có nguồn hình")).to_be_visible()
        expect(page.get_by_text("Chưa kết nối")).to_be_visible()
        ctx.close()
    finally:
        browser.close()


# ---- quản trị: phạm vi lịch sử + xuất CSV ---------------------------------------------------------


def test_admin_history_scope_toggle_applies_to_list_and_csv_export(page):
    if not SAMPLE_IMAGE.exists():
        pytest.skip(f"Thiếu ảnh mẫu {SAMPLE_IMAGE}")
    login(page, ADMIN)
    auth = {"Authorization": f"Bearer {api_token(page)}"}
    # một lượt của chính quản trị viên để phạm vi "Của tôi" chắc chắn có dữ liệu (xoá ở cuối test)
    r = page.request.post(f"{BASE_URL}/api/v1/detect", headers=auth, timeout=INFER_TIMEOUT,
                          multipart={"image": {"name": SAMPLE_IMAGE.name, "mimeType": "image/jpeg", "buffer": SAMPLE_IMAGE.read_bytes()}})
    assert r.status == 200, r.text()
    run_id = r.json()["id"]
    try:
        with page.expect_response(lambda r: "/api/v1/history?" in r.url) as first:
            nav(page, "Lịch sử")
        expect(page.get_by_role("heading", name="Lịch sử nhận diện", level=1)).to_be_visible()
        assert "mine=" not in first.value.url          # mặc định quản trị viên xem toàn hệ thống
        total_all = first.value.json()["total"]
        with page.expect_response(lambda r: "/api/v1/history?" in r.url and "mine=true" in r.url) as resp:
            page.get_by_role("radio", name="Của tôi").click()
        assert resp.value.status == 200
        assert 1 <= resp.value.json()["total"] <= total_all
        expect(history_row(page, run_id)).to_be_visible()
        with page.expect_response(lambda r: "/history/export.csv" in r.url) as resp, page.expect_download() as dl:
            page.get_by_role("button", name="Xuất CSV").click()
        assert resp.value.status == 200
        assert "mine=true" in resp.value.url           # CSV theo đúng phạm vi đang xem
        assert dl.value.suggested_filename.endswith(".csv")
    finally:
        assert page.request.delete(f"{BASE_URL}/api/v1/history/{run_id}", headers=auth).status == 204


# ---- thời gian thực: server chủ động đóng phiên (đổi trạng thái -> chỉ chạy với backend tạm) -------------


def _realtime_page(playwright_instance, creds):
    browser = playwright_instance.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN", permissions=["camera"])
    ctx.set_default_timeout(15_000)
    page = ctx.new_page()
    login(page, creds)
    nav(page, "Thời gian thực")
    return browser, page


def _admin_headers(page) -> dict:
    r = page.request.post(f"{BASE_URL}/api/v1/auth/login", data={"username": ADMIN[0], "password": ADMIN[1]})
    assert r.status == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.mark.skipif(not MUTATING, reason="đổi trạng thái model — đặt VNTSR_E2E_MUTATING=1 và trỏ tới backend tạm")
def test_realtime_shows_reason_and_stops_when_model_is_disabled_mid_session(playwright_instance):
    browser, page = _realtime_page(playwright_instance, DEMO)
    try:
        admin = _admin_headers(page)
        models = page.request.get(f"{BASE_URL}/api/v1/models", headers=admin).json()["items"]
        victim = next((m for m in models if m["enabled"] and not m["is_default"]), None)
        if victim is None:
            pytest.skip("Cần ít nhất một model đang bật không phải mặc định")
        page.locator("#rt-model").select_option(victim["id"])
        page.get_by_role("button", name="Bật camera").first.click()
        expect(page.get_by_text("Đã kết nối")).to_be_visible(timeout=30_000)
        expect(page.get_by_test_id("rt-frames")).not_to_have_text(re.compile(r"^[0]$"), timeout=INFER_TIMEOUT)
        sockets: list[str] = []
        page.on("websocket", lambda ws: sockets.append(ws.url))
        try:
            r = page.request.patch(f"{BASE_URL}/api/v1/admin/models/{victim['id']}", headers=admin, data={"enabled": False})
            assert r.status == 200
            alert = page.get_by_test_id("realtime-stage").get_by_role("alert")
            expect(alert).to_be_visible(timeout=20_000)       # server kiểm tra lại mỗi 2 giây
            expect(alert).to_contain_text("Chọn model khác rồi bấm Kết nối lại")
            expect(alert.get_by_role("button", name="Kết nối lại")).to_be_visible()
            frames = page.get_by_test_id("rt-frames").inner_text()
            page.wait_for_timeout(3000)
            assert page.get_by_test_id("rt-frames").inner_text() == frames, "Không được gửi tiếp khung hình sau khi server đóng"
            assert sockets == [], "Không được tự kết nối lại"
        finally:
            r = page.request.patch(f"{BASE_URL}/api/v1/admin/models/{victim['id']}", headers=admin, data={"enabled": True})
            assert r.status == 200
    finally:
        browser.close()


@pytest.mark.skipif(not MUTATING, reason="tạo và khoá một tài khoản — đặt VNTSR_E2E_MUTATING=1 và trỏ tới backend tạm")
def test_realtime_signs_out_without_reconnect_loop_when_account_is_locked(playwright_instance):
    import uuid

    creds = (f"e2e_{uuid.uuid4().hex[:10]}", "E2e@12345")
    boot = playwright_instance.request.new_context()
    r = boot.post(f"{BASE_URL}/api/v1/auth/register", data={"username": creds[0], "password": creds[1], "full_name": "Tài khoản E2E"})
    assert r.status in (200, 201), r.text()
    boot.dispose()
    browser, page = _realtime_page(playwright_instance, creds)
    try:
        admin = _admin_headers(page)
        me = page.request.get(f"{BASE_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {api_token(page)}"}).json()
        page.get_by_role("button", name="Bật camera").first.click()
        expect(page.get_by_text("Đã kết nối")).to_be_visible(timeout=30_000)
        expect(page.get_by_test_id("rt-frames")).not_to_have_text(re.compile(r"^[0]$"), timeout=INFER_TIMEOUT)
        sockets: list[str] = []
        page.on("websocket", lambda ws: sockets.append(ws.url))
        r = page.request.patch(f"{BASE_URL}/api/v1/admin/users/{me['id']}", headers=admin, data={"is_active": False})
        assert r.status == 200
        page.wait_for_url("**/login", timeout=20_000)        # close 4401 -> đăng xuất, về trang đăng nhập
        expect(page.get_by_text("Vui lòng đăng nhập lại")).to_be_visible()
        page.wait_for_timeout(3000)
        assert sockets == [], "Không được tự kết nối lại sau khi bị đóng với mã 4401"
    finally:
        browser.close()

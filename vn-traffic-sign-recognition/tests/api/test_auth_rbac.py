"""MOD-01 Tài khoản & phân quyền — BR-IAM-01..04 và ma trận quyền."""
import pytest

API = "/api/v1"


def test_BR_IAM_01_username_unique_case_insensitive(client, other):
    r = client.post(f"{API}/auth/register", json={"username": "OTHER_USER", "password": "Other@12345"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "USERNAME_TAKEN"


@pytest.mark.parametrize("payload", [{"username": "ab", "password": "Abcdef12"},            # username < 3
                                     {"username": "bad name", "password": "Abcdef12"},      # ký tự không hợp lệ
                                     {"username": "user_x1", "password": "short1"},         # mật khẩu < 8
                                     {"username": "user_x2", "password": "onlyletters"},    # thiếu số
                                     {"username": "user_x3", "password": "1234567890"}])    # thiếu chữ
def test_BR_IAM_02_register_validation(client, payload):
    r = client.post(f"{API}/auth/register", json=payload)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert r.json()["error"]["details"]


def test_login_wrong_password_401(client):
    r = client.post(f"{API}/auth/login", json={"username": "demo", "password": "sai-mat-khau1"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_me_returns_profile(client, demo):
    r = client.get(f"{API}/auth/me", headers=demo)
    assert r.status_code == 200 and r.json()["username"] == "demo" and r.json()["role"] == "user"
    assert "password_hash" not in r.json()


def test_BR_IAM_03_locked_account_cannot_login_or_use_token(client, admin):
    reg = client.post(f"{API}/auth/register", json={"username": "to_lock", "password": "Lockme@123"}).json()
    hdr = {"Authorization": f"Bearer {reg['access_token']}"}
    assert client.patch(f"{API}/admin/users/{reg['user']['id']}", json={"is_active": False}, headers=admin).status_code == 200
    r = client.post(f"{API}/auth/login", json={"username": "to_lock", "password": "Lockme@123"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "ACCOUNT_LOCKED"
    assert client.get(f"{API}/auth/me", headers=hdr).status_code == 401      # token cũ mất hiệu lực


def test_BR_IAM_04_admin_cannot_lock_or_demote_self(client, admin):
    me = client.get(f"{API}/auth/me", headers=admin).json()
    for body in ({"is_active": False}, {"role": "user"}):
        r = client.patch(f"{API}/admin/users/{me['id']}", json=body, headers=admin)
        assert r.status_code == 400 and r.json()["error"]["code"] == "CANNOT_MODIFY_SELF"


def test_admin_can_change_role(client, admin):
    reg = client.post(f"{API}/auth/register", json={"username": "promote_me", "password": "Promote@123"}).json()
    r = client.patch(f"{API}/admin/users/{reg['user']['id']}", json={"role": "admin"}, headers=admin)
    assert r.status_code == 200 and r.json()["role"] == "admin"


PROTECTED = [("get", "/auth/me"), ("get", "/models"), ("get", "/history"), ("get", "/stats/overview"),
             ("get", "/experiments/summary"), ("get", "/experiments/dataset"), ("get", "/history/export.csv")]
ADMIN_ONLY = [("get", "/admin/users"), ("patch", "/admin/users/1"), ("patch", "/admin/models/fake_a")]


@pytest.mark.parametrize("method,path", PROTECTED + ADMIN_ONLY + [("post", "/detect"), ("post", "/compare")])
def test_matrix_anonymous_gets_401(client, method, path):
    r = getattr(client, method)(f"{API}{path}", headers={"Authorization": "Bearer khong-hop-le"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "UNAUTHENTICATED"
    assert getattr(client, method)(f"{API}{path}").status_code == 401


@pytest.mark.parametrize("method,path", ADMIN_ONLY)
def test_matrix_user_gets_403_on_admin_endpoints(client, demo, method, path):
    r = getattr(client, method)(f"{API}{path}", headers=demo, **({"json": {}} if method == "patch" else {}))
    assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"


def test_matrix_admin_allowed(client, admin):
    r = client.get(f"{API}/admin/users?q=demo", headers=admin)
    assert r.status_code == 200 and r.json()["total"] >= 1 and r.json()["items"][0]["username"] == "demo"


def test_public_endpoints_need_no_token(client):
    assert client.get(f"{API}/health").json()["status"] == "ok"
    assert client.get(f"{API}/signs").status_code == 200

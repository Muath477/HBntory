def test_admin_can_log_in(accounts):
    client, _ = accounts
    reply = client.post("/api/login", json={"username": "admin", "password": "Admin-test-only"})
    assert reply.status_code == 200
    assert reply.get_json()["role"] == "admin"
    assert reply.get_json()["token"]


def test_wrong_password_and_unknown_user_get_the_same_error(accounts):
    client, _ = accounts
    wrong = client.post("/api/login", json={"username": "admin", "password": "wrong"})
    missing = client.post("/api/login", json={"username": "missing", "password": "wrong"})
    assert wrong.status_code == missing.status_code == 401
    assert wrong.get_json() == missing.get_json()


def test_account_management_rejects_requests_without_a_token(accounts):
    client, _ = accounts
    assert client.get("/api/users").status_code == 401


def test_deleted_user_cannot_log_in_or_reuse_token(accounts, admin_headers, employee):
    client, _ = accounts
    credentials = {"username": "test-employee", "password": "Employee-test-only"}
    login = client.post("/api/login", json=credentials)
    assert login.status_code == 200
    employee_headers = {"Authorization": f"Bearer {login.get_json()['token']}"}
    deleted = client.delete(f"/api/users/{employee['id']}", headers=admin_headers)
    assert deleted.status_code == 204
    assert client.post("/api/login", json=credentials).status_code == 401
    assert client.get("/api/branches", headers=employee_headers).status_code == 401

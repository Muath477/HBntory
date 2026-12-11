def test_admin_creates_a_common_user(accounts, employee):
    _, branch_ids = accounts
    assert employee["role"] == "common"
    assert employee["branch_id"] == branch_ids["Paris"]
    assert "password_hash" not in employee


def test_common_user_cannot_manage_accounts(accounts, employee):
    client, _ = accounts
    reply = client.post("/api/login", json={
        "username": employee["username"], "password": "Employee-test-only",
    })
    assert reply.status_code == 200
    headers = {"Authorization": f"Bearer {reply.get_json()['token']}"}
    assert client.get("/api/users", headers=headers).status_code == 403


def test_admin_can_change_branch_and_password(accounts, admin_headers, employee):
    client, branch_ids = accounts
    reply = client.patch(f"/api/users/{employee['id']}", headers=admin_headers, json={
        "branch_id": branch_ids["Lyon"], "password": "Updated-test-only",
    })
    assert reply.status_code == 200, reply.get_json()
    login = client.post("/api/login", json={
        "username": employee["username"], "password": "Updated-test-only",
    })
    assert login.status_code == 200
    assert login.get_json()["branch_id"] == branch_ids["Lyon"]
    assert client.post("/api/login", json={
        "username": employee["username"], "password": "Employee-test-only",
    }).status_code == 401

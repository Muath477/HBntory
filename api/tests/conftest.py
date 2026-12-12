import pytest
from sqlalchemy import DefaultClause, create_engine, text
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def accounts(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("SECRET_KEY", "local-account-tests-key-not-for-production")
    monkeypatch.setenv("ADMIN_PASSWORD", "Admin-test-only")
    from app.main import app
    from app.models import Base, Branch, User
    from app.routes import auth, branches, users
    from app.seeds.seed_admin import insert_admin_user

    engine = create_engine("sqlite://")
    try:
        with monkeypatch.context() as schema:
            schema.setattr(
                User.__table__.c.updated_at,
                "server_default",
                DefaultClause(text("CURRENT_TIMESTAMP")),
            )
            Base.metadata.create_all(engine, tables=[Branch.__table__, User.__table__])
        session_factory = sessionmaker(bind=engine)
        for routes in (auth, branches, users):
            monkeypatch.setattr(routes, "open_database_session", session_factory)
        with session_factory.begin() as session:
            paris = Branch(name="Paris", address="Paris test address")
            lyon = Branch(name="Lyon", address="Lyon test address")
            session.add_all([paris, lyon])
            insert_admin_user(session)
            session.flush()
            branch_ids = {"Paris": paris.id, "Lyon": lyon.id}
        yield app.test_client(), branch_ids
    finally:
        engine.dispose()


@pytest.fixture
def admin_headers(accounts):
    client, _ = accounts
    reply = client.post("/api/login", json={"username": "admin", "password": "Admin-test-only"})
    assert reply.status_code == 200, reply.get_json()
    return {"Authorization": f"Bearer {reply.get_json()['token']}"}


@pytest.fixture
def employee(accounts, admin_headers):
    client, branch_ids = accounts
    reply = client.post("/api/users", headers=admin_headers, json={
        "username": "test-employee",
        "password": "Employee-test-only",
        "branch_id": branch_ids["Paris"],
    })
    assert reply.status_code == 201, reply.get_json()
    return reply.get_json()

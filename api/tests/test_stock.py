import pytest
from sqlalchemy import DefaultClause, create_engine, text
from sqlalchemy.orm import sessionmaker

PRODUCT_SKU = "HB-LAP-1001"
SERVICE_KEY = "test-service-key"


def fake_fetch_catalog_product(product_id):
    if product_id == PRODUCT_SKU:
        return {"sku": PRODUCT_SKU}
    return None


def login(client, username, password):
    reply = client.post("/api/login", json={"username": username, "password": password})
    token = reply.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def stock_api(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("SECRET_KEY", "local-stock-tests-key-not-for-production")
    monkeypatch.setenv("ADMIN_PASSWORD", "Admin-test-only")
    monkeypatch.setenv("SERVICE_API_KEY", SERVICE_KEY)

    from app.main import app
    from app.models import Base, Branch, Stock, User
    from app.routes import auth, branches, internal_stock, stock, users
    from app.seeds.seed_admin import insert_admin_user

    engine = create_engine("sqlite://")
    sqlite_time = DefaultClause(text("CURRENT_TIMESTAMP"))
    monkeypatch.setattr(User.__table__.c.updated_at, "server_default", sqlite_time)
    monkeypatch.setattr(Stock.__table__.c.updated_at, "server_default", sqlite_time)
    Base.metadata.create_all(engine, tables=[Branch.__table__, User.__table__, Stock.__table__])

    open_test_session = sessionmaker(bind=engine)
    for routes in (auth, branches, users, stock, internal_stock):
        monkeypatch.setattr(routes, "open_database_session", open_test_session)
    monkeypatch.setattr(stock, "fetch_catalog_product", fake_fetch_catalog_product)

    with open_test_session.begin() as session:
        paris = Branch(name="Paris", address="Paris test address")
        session.add(paris)
        insert_admin_user(session)
        session.flush()
        paris_id = paris.id

    client = app.test_client()
    admin_headers = login(client, "admin", "Admin-test-only")
    client.post("/api/users", headers=admin_headers, json={
        "username": "stock-employee", "password": "Employee-test-only", "branch_id": paris_id,
    })
    employee_headers = login(client, "stock-employee", "Employee-test-only")
    return client, employee_headers


def add_stock(client, headers, quantity):
    return client.post("/api/stock/add", headers=headers,
                       json={"product_id": PRODUCT_SKU, "quantity": quantity})


def test_add_stock(stock_api):
    client, headers = stock_api
    reply = add_stock(client, headers, 3)
    assert reply.status_code == 200
    assert reply.get_json()["quantity"] == 3


def test_add_stock_twice(stock_api):
    client, headers = stock_api
    add_stock(client, headers, 3)
    reply = add_stock(client, headers, 2)
    assert reply.get_json()["quantity"] == 5


def test_remove_more_than_stock(stock_api):
    client, headers = stock_api
    add_stock(client, headers, 5)
    reply = client.post("/api/stock/remove", headers=headers,
                        json={"product_id": PRODUCT_SKU, "quantity": 9})
    assert reply.status_code == 400


def test_add_unknown_product(stock_api):
    client, headers = stock_api
    reply = client.post("/api/stock/add", headers=headers,
                        json={"product_id": "HB-NOT-0000", "quantity": 1})
    assert reply.status_code == 404


def test_internal_stock_needs_key(stock_api):
    client, headers = stock_api
    add_stock(client, headers, 4)
    path = f"/api/internal/stock/product/{PRODUCT_SKU}"
    assert client.get(path).status_code == 401
    reply = client.get(path, headers={"X-API-Key": SERVICE_KEY})
    assert reply.get_json() == [{"branch_name": "Paris", "quantity": 4}]

from app.config import Settings


def test_health(client):
    assert client.get("/health/live").json()["status"] == "ok"
    assert client.get("/health/ready").status_code == 200


def test_ready_fails_without_database(client, monkeypatch):
    from sqlalchemy.exc import OperationalError

    def broken():
        raise OperationalError("SELECT 1", {}, Exception("down"))

    monkeypatch.setattr(client.app.state.engine, "connect", broken)
    assert client.get("/health/ready").status_code == 503


def test_order_reduces_stock_and_flags_low(client, product):
    r = client.post("/orders", json={"product_id": product["id"], "quantity": 8})
    assert r.status_code == 201
    assert r.json()["total_cents"] == 68000
    assert client.get("/products?low_stock=true").json()[0]["stock"] == 2


def test_cannot_oversell(client, product):
    r = client.post("/orders", json={"product_id": product["id"], "quantity": 11})
    assert r.status_code == 409
    assert client.get("/products").json()[0]["stock"] == 10


def test_bad_requests(client, product):
    assert client.post("/orders", json={"product_id": 999, "quantity": 1}).status_code == 404
    assert client.post("/orders", json={"product_id": product["id"], "quantity": 0}).status_code == 422
    dup = {"name": "Coffee", "price_cents": 1, "stock": 1}
    assert client.post("/products", json=dup).status_code == 409


def test_postgres_url_is_normalised(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host/db")
    assert Settings.from_env().database_url == "postgresql+psycopg://u:p@host/db"

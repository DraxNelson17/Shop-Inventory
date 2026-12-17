import os

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    # TEST_DATABASE_URL must point at a disposable database: it gets wiped.
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    app = create_app(Settings(url, "INFO", "test", "test"))
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(app.state.engine)
    app.state.engine.dispose()


@pytest.fixture
def product(client):
    body = {"name": "Coffee", "price_cents": 8500, "stock": 10, "reorder_level": 3}
    return client.post("/products", json=body).json()

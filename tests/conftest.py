"""Every test gets its own temporary database, never the real one."""
import pytest

from app import create_app, database, models


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db"), "SECRET_KEY": "test"})


@pytest.fixture
def db(app):
    conn = database.connect(app.config["DATABASE"])
    models.create_user(conn, "admin", "admin123", "admin")        # user_id 1
    models.create_user(conn, "cashier", "cashier123", "cashier")  # user_id 2
    for name, price, stock in [("Milk", 60, 10), ("Bread", 40, 5)]:
        models.add_product(conn, {"name": name, "category": "Food", "unit_price": price,
                                  "stock_qty": stock, "reorder_level": 3})
    yield conn
    conn.close()


@pytest.fixture
def client(app, db):
    return app.test_client()


def login(client, username="admin", password="admin123"):
    return client.post("/login", data={"username": username, "password": password},
                       follow_redirects=True)

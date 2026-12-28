import io
from datetime import date

import pytest

from app import models, reports
from app.utils import ValidationError
from tests.conftest import login

PRODUCT = {"name": "Rice", "category": "Grains", "unit_price": "100",
           "stock_qty": "10", "reorder_level": "2", "expiry_date": ""}


def test_password_is_hashed(db):
    stored = db.execute("SELECT password_hash FROM users WHERE username='admin'").fetchone()[0]
    assert stored != "admin123"


def test_login_success_and_failure(client):
    assert b"Wrong username or password" in login(client, password="nope").data
    assert b"Owner dashboard" in login(client).data


def test_pages_need_login(client):
    assert client.get("/products").status_code == 302


def test_cashier_can_only_bill(client):
    login(client, "cashier", "cashier123")
    assert client.get("/billing").status_code == 200
    for url in ("/products", "/reports", "/suppliers", "/reports/export/daily.csv"):
        assert client.get(url).status_code == 403


def test_add_edit_search_delete_product(db):
    models.add_product(db, PRODUCT)
    product = models.search_products(db, "ric")[0]
    models.update_product(db, product["product_id"], {**PRODUCT, "unit_price": "120"})
    assert models.search_products(db, "Rice")[0]["unit_price"] == 120
    models.delete_product(db, product["product_id"])
    assert models.search_products(db, "Rice") == []


@pytest.mark.parametrize("field, value", [
    ("stock_qty", "-1"), ("unit_price", "0"), ("unit_price", "inf"),
    ("expiry_date", "2026-02-30"), ("name", "  "), ("name", "milk"),
])
def test_invalid_product_is_rejected(db, field, value):
    with pytest.raises(ValidationError):
        models.add_product(db, {**PRODUCT, field: value})


def test_csv_import_skips_bad_rows(db):
    text = ("name,category,unit_price,stock_qty,reorder_level,expiry_date\n"
            "Salt,Spices,25,10,2,\nBad,Spices,-1,10,2,\n")
    added, errors = models.import_products_csv(db, io.StringIO(text))
    assert added == 1 and len(errors) == 1 and errors[0].startswith("Line 3")


def test_reports_add_up(db):
    models.create_sale(db, 2, [(1, 2), (2, 1)], 10)
    today = date.today().isoformat()
    sales = reports.load_sales(db, today, today)
    summary = reports.kpis(db, sales, today, today)
    assert summary["total_revenue"] == 144 and summary["average_bill"] == 144
    assert reports.top_products(sales, "quantity").iloc[0]["product"] == "Milk"
    assert reports.daily_sales(sales).iloc[0]["bills"] == 1
    assert reports.category_share(sales).iloc[0]["share_percent"] == 100


def test_bill_downloads_and_report_pages(client):
    login(client)
    response = client.post("/billing", data={"product_id": "1", "quantity": "1"})
    assert response.status_code == 302
    assert client.get("/bills/1.pdf").data.startswith(b"%PDF")
    assert b"Milk" in client.get("/bills/1.csv").data
    assert client.get("/reports").status_code == 200
    assert b"revenue" in client.get("/reports/export/daily.csv").data


def test_bad_input_never_crashes(client):
    login(client)
    for url in ("/reports?start=banana", "/reports?start=2026-05-05&end=2020-01-01",
                "/products?category=%27--"):
        assert client.get(url).status_code == 200
    response = client.post("/billing", data={"product_id": "x", "quantity": "-3", "discount": "?"})
    assert response.status_code == 200
    assert client.get("/bills/999").status_code == 404

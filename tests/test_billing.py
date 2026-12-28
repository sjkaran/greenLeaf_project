import pytest

from app import models
from app.utils import ValidationError


def stock(db, product_id):
    return models.get_product(db, product_id)["stock_qty"]


def test_totals_with_discount():
    assert models.calculate_totals([(60, 2), (40, 1)], 10) == (160, 16, 144)


def test_sale_reduces_stock_and_saves_total(db):
    sale_id = models.create_sale(db, 2, [(1, 2), (2, 1)], 10)
    assert stock(db, 1) == 8 and stock(db, 2) == 4
    assert models.get_bill(db, sale_id)["sale"]["total_amount"] == 144


def test_cannot_sell_more_than_stock_and_nothing_is_saved(db):
    with pytest.raises(ValidationError, match="Not enough stock"):
        models.create_sale(db, 2, [(1, 2), (2, 6)])
    assert stock(db, 1) == 10
    assert db.execute("SELECT COUNT(*) FROM sales").fetchone()[0] == 0


def test_same_product_twice_is_added_together(db):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [(2, 3), (2, 3)])


@pytest.mark.parametrize("quantity", [-1, 0, "abc", "1.5", ""])
def test_bad_quantity_is_rejected(db, quantity):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [(1, quantity)])


@pytest.mark.parametrize("discount", [-5, 101, "nan", "ten"])
def test_bad_discount_is_rejected(db, discount):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [(1, 1)], discount)


def test_expired_product_cannot_be_sold(db):
    db.execute("UPDATE products SET expiry_date = '2000-01-01' WHERE product_id = 1")
    db.commit()
    with pytest.raises(ValidationError, match="expired"):
        models.create_sale(db, 2, [(1, 1)])

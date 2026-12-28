# Test Report

Command: `python -m pytest -v`  
Date: 2026-12-28  
Python 3.13.18

```
============================= test session starts ==============================

rootdir: .
plugins: platformdirs-4.13.5, anyio-4.15.1
collecting ... collected 29 items

tests/test_app.py::test_password_is_hashed PASSED                        [  3%]
tests/test_app.py::test_login_success_and_failure PASSED                 [  6%]
tests/test_app.py::test_pages_need_login PASSED                          [ 10%]
tests/test_app.py::test_cashier_can_only_bill PASSED                     [ 13%]
tests/test_app.py::test_add_edit_search_delete_product PASSED            [ 17%]
tests/test_app.py::test_invalid_product_is_rejected[stock_qty--1] PASSED [ 20%]
tests/test_app.py::test_invalid_product_is_rejected[unit_price-0] PASSED [ 24%]
tests/test_app.py::test_invalid_product_is_rejected[unit_price-inf] PASSED [ 27%]
tests/test_app.py::test_invalid_product_is_rejected[expiry_date-2026-02-30] PASSED [ 31%]
tests/test_app.py::test_invalid_product_is_rejected[name-  ] PASSED      [ 34%]
tests/test_app.py::test_invalid_product_is_rejected[name-milk] PASSED    [ 37%]
tests/test_app.py::test_csv_import_skips_bad_rows PASSED                 [ 41%]
tests/test_app.py::test_reports_add_up PASSED                            [ 44%]
tests/test_app.py::test_bill_downloads_and_report_pages PASSED           [ 48%]
tests/test_app.py::test_bad_input_never_crashes PASSED                   [ 51%]
tests/test_billing.py::test_totals_with_discount PASSED                  [ 55%]
tests/test_billing.py::test_sale_reduces_stock_and_saves_total PASSED    [ 58%]
tests/test_billing.py::test_cannot_sell_more_than_stock_and_nothing_is_saved PASSED [ 62%]
tests/test_billing.py::test_same_product_twice_is_added_together PASSED  [ 65%]
tests/test_billing.py::test_bad_quantity_is_rejected[-1] PASSED          [ 68%]
tests/test_billing.py::test_bad_quantity_is_rejected[0] PASSED           [ 72%]
tests/test_billing.py::test_bad_quantity_is_rejected[abc] PASSED         [ 75%]
tests/test_billing.py::test_bad_quantity_is_rejected[1.5] PASSED         [ 79%]
tests/test_billing.py::test_bad_quantity_is_rejected[] PASSED            [ 82%]
tests/test_billing.py::test_bad_discount_is_rejected[-5] PASSED          [ 86%]
tests/test_billing.py::test_bad_discount_is_rejected[101] PASSED         [ 89%]
tests/test_billing.py::test_bad_discount_is_rejected[nan] PASSED         [ 93%]
tests/test_billing.py::test_bad_discount_is_rejected[ten] PASSED         [ 96%]
tests/test_billing.py::test_expired_product_cannot_be_sold PASSED        [100%]

============================== 29 passed in 5.49s ==============================
```

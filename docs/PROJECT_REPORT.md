# Project Report: GreenLeaf Grocers Inventory & Sales Management System

## 1. Problem
The store tracked stock and sales on paper and spreadsheets. This led to stock-outs, expiry
losses, billing errors and no clear view of sales.

## 2. Solution
A Flask web application with a SQLite database that records products and bills, reduces stock
on each sale, raises alerts and reports sales with pandas and matplotlib.

## 3. Design
**Layers.** Routes handle web requests, `models.py` holds data rules, `reports.py` does the
analysis and `utils.py` validates input. This lets the rules be tested without a browser.

**Database.** Five tables with primary keys, foreign keys and CHECK constraints (see
`er_diagram.png`). `sale_items` separates the many products on a bill from the bill itself.
`sale_items.price` keeps the price on the day of sale, so later price changes do not alter old
bills. `sales.total_amount` is stored as the amount actually charged.

**Additions to the required columns.** `products.supplier_id` links products to suppliers,
`products.is_active` allows safe deletion and `sales.discount_percent` records the discount.

## 4. Challenges and how they are handled
| Challenge | Approach |
|---|---|
| A bill must not be half saved | One database transaction, rolled back on any error |
| Two cashiers selling the last item | The database is locked (`BEGIN IMMEDIATE`) before stock is checked |
| Deleting a product that has sales | Soft delete: hidden, but history stays correct |
| Same product added twice to a bill | Quantities are combined before the stock check |
| Bad input | Server-side validation with friendly messages |
| Security | Hashed passwords, role checks, CSRF token, parameterised SQL |

## 5. Testing
29 pytest tests cover billing, stock deduction, validation, login, roles, product management,
CSV import, reports and downloads. All pass (see `TEST_REPORT.md`).

## 6. Limitations
- Stock history is not stored, so stock turnover is an approximation.
- Expiry is one date per product, not per batch.
- Any cashier can apply any discount from 0 to 100%.
- There is no screen for adding users; they are created by the seed script.
- Sample data is randomly generated, so it shows how the system works, not real shopping behaviour.

## 7. Learnings
- Keeping rules in one layer makes them easy to test.
- Transactions and constraints protect data even when the interface makes a mistake.
- pandas `groupby` turns individual sale lines into business reports.

## 8. Future work
7-day sales forecasting, barcode input, low-stock email alerts and Docker deployment.

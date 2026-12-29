# GreenLeaf Grocers: Inventory & Sales Management System

A web application for managing products and stock, billing customers and analysing sales.
Built with Flask, SQLite, pandas, matplotlib and reportlab.

## Features
- Login with two roles: **admin** (products, suppliers, reports, billing) and **cashier** (billing and own bills)
- Add, edit, delete, search and filter products; import products from CSV
- Multi-item bills with a discount; stock is reduced automatically
- Print a bill or download it as PDF or CSV
- Low-stock and near-expiry alerts
- Reports with a date range, charts (revenue or quantity), KPIs and CSV export

## Setup
Needs Python 3.9 or newer.

```bash
python -m venv venv
venv\Scripts\activate            # Windows
source venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
python seed_data.py              # creates greenleaf.db with sample data
python run.py                    # open http://127.0.0.1:5000
```

`seed_data.py` deletes and rebuilds the database: 55 products and 1500 bills over the last 180 days.

| Role | Username | Password |
|---|---|---|
| Admin | admin | admin123 |
| Cashier | cashier | cashier123 |

These are demo passwords. Change them before any real use.

## Deploy on Render (free)
1. Push this repository to GitHub.
2. On render.com choose **New > Blueprint**, select the repository and confirm. `render.yaml` holds the settings.

The free service sleeps after 15 minutes without visitors, so the first visit afterwards takes about a minute.
Its files are erased on restart, so the demo data is generated again and changes made on the live site are lost.

## Run the tests
```bash
python -m pytest -v
```
Tests use a temporary database, so your data is not touched. See [docs/TEST_REPORT.md](docs/TEST_REPORT.md).

## Project structure
```
run.py               starts the app
seed_data.py         generates sample data
app/__init__.py      app setup, CSRF check, error pages
app/database.py      tables and connection
app/models.py        products, users, suppliers, billing
app/reports.py       pandas analysis and charts
app/utils.py         validation and role checks
app/routes/          pages: auth, dashboard, products, billing, reports
app/templates/       HTML
app/static/          CSS
tests/               pytest tests
docs/                ER diagram, reports, screenshots
sample_data/         CSV file to try the import (has one bad row on purpose)
```

## Database design
![ER diagram](docs/er_diagram.png)

## How the numbers are defined
| Term | Definition |
|---|---|
| Revenue | quantity x sale price, after the bill discount |
| Average bill value | revenue / number of bills |
| Stock turnover | units sold in the period / units in stock now (approximation: stock history is not stored) |
| Low stock | stock below the reorder level |
| Near expiry | has stock and expires within 15 days (already expired items are listed too) |
| Slow-moving | 5 units or fewer sold in the last 30 days |

## Screenshots
| Login | Dashboard |
|---|---|
| ![](docs/screenshots/1_login.png) | ![](docs/screenshots/2_dashboard.png) |

| Products | Billing |
|---|---|
| ![](docs/screenshots/3_products.png) | ![](docs/screenshots/4_billing.png) |

| Bill | Reports by quantity |
|---|---|
| ![](docs/screenshots/5_bill.png) | ![](docs/screenshots/7_reports_quantity.png) |

![Full reports page](docs/screenshots/6_reports.png)

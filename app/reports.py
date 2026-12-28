"""Data analysis with pandas, and charts with matplotlib."""
import base64
import io
from datetime import date, timedelta

import matplotlib
matplotlib.use("Agg")                     # draw images without a screen
from matplotlib.figure import Figure      # noqa: E402
import pandas as pd                       # noqa: E402

from .models import expiry_window  # noqa: E402

SLOW_DAYS = 30
SLOW_MAX_UNITS = 5   # "little or no sales" = 5 units or fewer in 30 days


def load_sales(db, start, end):
    """One row per item sold. 'revenue' is after the bill's discount."""
    df = pd.read_sql_query(
        """SELECT s.sale_id, s.sale_date, p.product_id, p.name, p.category,
                  i.quantity, i.price, s.discount_percent
           FROM sale_items i
           JOIN sales s USING (sale_id)
           JOIN products p USING (product_id)
           WHERE s.sale_date BETWEEN ? AND ?""", db, params=(start, end))
    df["revenue"] = df["quantity"] * df["price"] * (1 - df["discount_percent"] / 100)
    return df


def _period_sales(df, key, label):
    if df.empty:
        return pd.DataFrame(columns=[label, "bills", "quantity", "revenue"])
    out = (df.groupby(key)
             .agg(bills=("sale_id", "nunique"), quantity=("quantity", "sum"),
                  revenue=("revenue", "sum"))
             .reset_index())
    out.columns = [label, "bills", "quantity", "revenue"]
    return out.round({"revenue": 2})


def daily_sales(df):
    return _period_sales(df, df["sale_date"], "date")


def monthly_sales(df):
    return _period_sales(df, df["sale_date"].str[:7], "month")


def top_products(df, by="revenue", n=10):
    if df.empty:
        return pd.DataFrame(columns=["product", "category", "quantity", "revenue"])
    out = (df.groupby(["product_id", "name", "category"])[["quantity", "revenue"]]
             .sum().reset_index()
             .sort_values([by, "name"], ascending=[False, True])
             .head(n))
    return out.rename(columns={"name": "product"}).drop(columns="product_id").round({"revenue": 2})


def category_share(df, by="revenue"):
    if df.empty:
        return pd.DataFrame(columns=["category", "quantity", "revenue", "share_percent"])
    out = df.groupby("category")[["quantity", "revenue"]].sum().reset_index()
    out["share_percent"] = (out[by] / out[by].sum() * 100).round(1)
    return out.sort_values(by, ascending=False).round({"revenue": 2})


def kpis(db, df, start, end):
    total = round(float(df["revenue"].sum()), 2)
    bills = int(df["sale_id"].nunique())
    stock = db.execute("SELECT COALESCE(SUM(stock_qty), 0) AS units, "
                       "COALESCE(SUM(stock_qty < reorder_level), 0) AS low "
                       "FROM products WHERE is_active = 1").fetchone()
    share = category_share(df)
    return {
        "total_revenue": total,
        "bills": bills,
        "average_bill": round(total / bills, 2) if bills else 0.0,
        # units sold in the period / units on the shelf now
        "stock_turnover": round(float(df["quantity"].sum()) / stock["units"], 2) if stock["units"] else 0.0,
        "low_stock_count": int(stock["low"]),
        "top_category": share.iloc[0]["category"] if len(share) else "-",
        "top_category_share": float(share.iloc[0]["share_percent"]) if len(share) else 0.0,
    }


def slow_moving(db):
    since = (date.today() - timedelta(days=SLOW_DAYS - 1)).isoformat()
    return pd.read_sql_query(
        """SELECT p.name AS product, p.category, p.stock_qty,
                  COALESCE(SUM(CASE WHEN s.sale_date >= ? THEN i.quantity END), 0) AS sold_30_days
           FROM products p
           LEFT JOIN sale_items i USING (product_id)
           LEFT JOIN sales s USING (sale_id)
           WHERE p.is_active = 1
           GROUP BY p.product_id
           HAVING sold_30_days <= ?
           ORDER BY sold_30_days, p.name""", db, params=(since, SLOW_MAX_UNITS))


def low_stock(db):
    return pd.read_sql_query(
        """SELECT p.name AS product, p.category, p.stock_qty, p.reorder_level,
                  s.name AS supplier, s.phone
           FROM products p LEFT JOIN suppliers s USING (supplier_id)
           WHERE p.is_active = 1 AND p.stock_qty < p.reorder_level
           ORDER BY p.stock_qty * 1.0 / p.reorder_level, p.name""", db)


def expiring(db):
    """Items with stock that expire within 15 days, including already expired ones."""
    df = pd.read_sql_query(
        """SELECT name AS product, category, stock_qty, expiry_date FROM products
           WHERE is_active = 1 AND stock_qty > 0 AND expiry_date IS NOT NULL
             AND expiry_date <= ? ORDER BY expiry_date, name""", db, params=(expiry_window()[1],))
    today = pd.Timestamp(date.today())
    df["days_left"] = (pd.to_datetime(df["expiry_date"]) - today).dt.days
    return df


def build_report(db, name, start, end, by="revenue"):
    """Used by the CSV export button."""
    builders = {
        "daily": lambda: daily_sales(load_sales(db, start, end)),
        "monthly": lambda: monthly_sales(load_sales(db, start, end)),
        "top": lambda: top_products(load_sales(db, start, end), by),
        "category": lambda: category_share(load_sales(db, start, end), by),
        "low_stock": lambda: low_stock(db),
        "expiry": lambda: expiring(db),
        "slow": lambda: slow_moving(db),
    }
    return builders[name]() if name in builders else None


# ---------- charts ----------
def _to_image(figure):
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
    return base64.b64encode(buffer.getvalue()).decode()


def bar_chart(labels, values, title, ylabel, horizontal=False):
    if len(labels) == 0:
        return None
    figure = Figure(figsize=(8, 4))
    axis = figure.subplots()
    if horizontal:
        axis.barh(list(labels)[::-1], list(values)[::-1], color="#2e7d32")
        axis.set_xlabel(ylabel)
    else:
        axis.bar(list(labels), list(values), color="#2e7d32")
        axis.set_ylabel(ylabel)
        axis.tick_params(axis="x", rotation=45)
    axis.set_title(title)
    axis.spines[["top", "right"]].set_visible(False)
    return _to_image(figure)


def line_chart(dates, values, title, ylabel):
    if len(dates) == 0:
        return None
    figure = Figure(figsize=(8, 4))
    axis = figure.subplots()
    axis.plot(pd.to_datetime(dates), values, color="#2e7d32", linewidth=1.4,
              marker="o" if len(dates) < 40 else None)
    axis.set_title(title)
    axis.set_ylabel(ylabel)
    axis.spines[["top", "right"]].set_visible(False)
    figure.autofmt_xdate()
    return _to_image(figure)



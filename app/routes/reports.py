from datetime import date, timedelta

from flask import Blueprint, Response, abort, flash, render_template, request

from .. import reports
from ..database import get_db
from ..utils import ValidationError, admin_required, date_range

bp = Blueprint("reports", __name__)


def _filters():
    # first day of the month two months ago: three calendar months in the charts
    default_start = (date.today().replace(day=1) - timedelta(days=32)).replace(day=1)
    try:
        start, end = date_range(request.args.get("start"), request.args.get("end"), default_start)
    except ValidationError as error:
        flash(str(error), "error")
        start, end = default_start.isoformat(), date.today().isoformat()
    by = "quantity" if request.args.get("by") == "quantity" else "revenue"
    return start, end, by


@bp.route("/reports")
@admin_required
def index():
    db = get_db()
    start, end, by = _filters()
    sales = reports.load_sales(db, start, end)
    daily = reports.daily_sales(sales)
    monthly = reports.monthly_sales(sales)
    top = reports.top_products(sales, by)
    share = reports.category_share(sales, by)
    label = "Revenue (₹)" if by == "revenue" else "Units sold"
    charts = [
        reports.line_chart(daily["date"], daily[by], f"Daily {by}", label),
        reports.bar_chart(monthly["month"], monthly[by], f"Monthly {by}", label),
        reports.bar_chart(top["product"], top[by], f"Top 10 products by {by}", label, horizontal=True),
        reports.bar_chart(share["category"], share[by], f"Category-wise {by}", label),
    ]
    return render_template(
        "reports.html", start=start, end=end, by=by,
        kpi=reports.kpis(db, sales, start, end), charts=[c for c in charts if c],
        daily=daily.iloc[::-1].to_dict("records"), monthly=monthly.to_dict("records"),
        top=top.to_dict("records"), share=share.to_dict("records"),
        low=reports.low_stock(db).to_dict("records"),
        expiry=reports.expiring(db).to_dict("records"),
        slow=reports.slow_moving(db).to_dict("records"))


@bp.route("/reports/export/<name>.csv")
@admin_required
def export(name):
    start, end, by = _filters()
    table = reports.build_report(get_db(), name, start, end, by)
    if table is None:
        abort(404)
    # stop spreadsheets from running text such as "=1+1" as a formula
    for column in table.columns:
        table[column] = table[column].map(
            lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v)
    return Response(table.to_csv(index=False), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={name}_report.csv"})

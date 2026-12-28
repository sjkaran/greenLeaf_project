from datetime import date

from flask import Blueprint, render_template, session

from .. import models, reports
from ..database import get_db
from ..utils import login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def home():
    db = get_db()
    today = date.today()
    if session["role"] != "admin":
        return render_template("cashier_home.html",
                               sales=models.recent_sales(db, session["user_id"], 10))
    month_start = today.replace(day=1).isoformat()
    month = reports.load_sales(db, month_start, today.isoformat())
    todays = month[month["sale_date"] == today.isoformat()]
    return render_template(
        "dashboard.html",
        today_revenue=float(todays["revenue"].sum()),
        today_bills=int(todays["sale_id"].nunique()),
        kpi=reports.kpis(db, month, month_start, today.isoformat()),
        low=reports.low_stock(db).to_dict("records"),
        expiry=reports.expiring(db).to_dict("records"),
    )

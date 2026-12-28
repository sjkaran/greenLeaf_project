import csv
import io
from datetime import date

from flask import (Blueprint, Response, abort, flash, redirect, render_template, request,
                   send_file, session, url_for)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .. import models
from ..database import get_db
from ..utils import ValidationError, login_required

bp = Blueprint("billing", __name__)


@bp.route("/billing", methods=["GET", "POST"])
@login_required
def new_bill():
    db = get_db()
    rows, discount = [], "0"
    if request.method == "POST":
        rows = list(zip(request.form.getlist("product_id"), request.form.getlist("quantity")))
        discount = request.form.get("discount", "").strip() or "0"
        try:
            sale_id = models.create_sale(db, session["user_id"], rows, discount)
            flash("Bill saved and stock updated.", "success")
            return redirect(url_for("billing.bill", sale_id=sale_id))
        except ValidationError as error:
            flash(str(error), "error")
    today = date.today().isoformat()
    sellable = [dict(p) for p in models.search_products(db)
                if p["stock_qty"] > 0 and (not p["expiry_date"] or p["expiry_date"] >= today)]
    return render_template("billing.html", products=sellable, rows=rows, discount=discount)


def _bill_or_404(sale_id):
    """A cashier may open only their own bills; the admin may open any."""
    bill_data = models.get_bill(get_db(), sale_id)
    if bill_data is None:
        abort(404)
    if session["role"] != "admin" and bill_data["sale"]["user_id"] != session["user_id"]:
        abort(403)
    return bill_data


@bp.route("/bills/<int:sale_id>")
@login_required
def bill(sale_id):
    return render_template("bill.html", **_bill_or_404(sale_id))


@bp.route("/bills/<int:sale_id>.csv")
@login_required
def bill_csv(sale_id):
    data = _bill_or_404(sale_id)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Bill", sale_id, data["sale"]["sale_date"], data["sale"]["sale_time"]])
    writer.writerow(["Item", "Quantity", "Price", "Amount"])
    for item in data["items"]:
        name = item["name"]
        if name.startswith(("=", "+", "-", "@")):   # stop spreadsheets running it as a formula
            name = "'" + name
        writer.writerow([name, item["quantity"], f"{item['price']:.2f}", f"{item['amount']:.2f}"])
    writer.writerow(["Subtotal", "", "", f"{data['subtotal']:.2f}"])
    writer.writerow(["Discount", "", "", f"{data['discount']:.2f}"])
    writer.writerow(["Total", "", "", f"{data['sale']['total_amount']:.2f}"])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=bill_{sale_id}.csv"})


@bp.route("/bills/<int:sale_id>.pdf")
@login_required
def bill_pdf(sale_id):
    data = _bill_or_404(sale_id)
    sale = data["sale"]
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    rows = [["Item", "Qty", "Price (Rs)", "Amount (Rs)"]]
    rows += [[i["name"], i["quantity"], f"{i['price']:.2f}", f"{i['amount']:.2f}"]
             for i in data["items"]]
    rows += [["Subtotal", "", "", f"{data['subtotal']:.2f}"],
             [f"Discount ({sale['discount_percent']:g}%)", "", "", f"-{data['discount']:.2f}"],
             ["Total", "", "", f"{sale['total_amount']:.2f}"]]
    table = Table(rows, colWidths=[220, 50, 80, 90], repeatRows=1)
    table.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.black),
        ("LINEABOVE", (0, -3), (-1, -3), 1, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]))
    SimpleDocTemplate(buffer).build([
        Paragraph("GreenLeaf Grocers", styles["Title"]),
        Paragraph(f"Bill #{sale_id} &nbsp; {sale['sale_date']} {sale['sale_time']}", styles["Normal"]),
        Paragraph(f"Cashier ID: {sale['user_id']}", styles["Normal"]),
        Spacer(1, 12), table])
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf", as_attachment=True,
                     download_name=f"bill_{sale_id}.pdf")

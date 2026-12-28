import io

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import models
from ..database import get_db
from ..utils import ValidationError, admin_required

bp = Blueprint("products", __name__)


@bp.route("/products")
@admin_required
def index():
    db = get_db()
    filters = {key: request.args.get(key, "").strip() for key in ("q", "category", "status")}
    return render_template(
        "products.html", filters=filters, categories=models.categories(db),
        products=models.search_products(db, filters["q"], filters["category"], filters["status"]))


def _form(product, product_id=None):
    return render_template("product_form.html", product=product, product_id=product_id,
                           suppliers=models.list_suppliers(get_db()),
                           categories=models.categories(get_db()))


@bp.route("/products/new", methods=["GET", "POST"])
@admin_required
def new():
    if request.method == "POST":
        try:
            models.add_product(get_db(), request.form)
            flash("Product added.", "success")
            return redirect(url_for("products.index"))
        except ValidationError as error:
            flash(str(error), "error")
    return _form(request.form)


@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(product_id):
    product = models.get_product(get_db(), product_id)
    if product is None:
        abort(404)
    if request.method == "POST":
        try:
            models.update_product(get_db(), product_id, request.form)
            flash("Product updated.", "success")
            return redirect(url_for("products.index"))
        except ValidationError as error:
            flash(str(error), "error")
            return _form(request.form, product_id)
    return _form(dict(product), product_id)


@bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def delete(product_id):
    models.delete_product(get_db(), product_id)
    flash("Product deleted.", "success")
    return redirect(url_for("products.index"))


@bp.route("/products/import", methods=["POST"])
@admin_required
def import_csv():
    upload = request.files.get("file")
    if not upload or not upload.filename.lower().endswith(".csv"):
        flash("Please choose a .csv file.", "error")
        return redirect(url_for("products.index"))
    try:
        text = upload.read().decode("utf-8-sig")
        added, errors = models.import_products_csv(get_db(), io.StringIO(text, newline=""))
        flash(f"Imported {added} product(s); {len(errors)} row(s) skipped.", "success")
        for message in errors[:10]:
            flash(message, "error")
    except (UnicodeDecodeError, ValidationError) as error:
        message = "The file is not UTF-8 text." if isinstance(error, UnicodeDecodeError) else str(error)
        flash(message, "error")
    return redirect(url_for("products.index"))


@bp.route("/suppliers", methods=["GET", "POST"])
@admin_required
def suppliers():
    if request.method == "POST":
        try:
            models.add_supplier(get_db(), request.form)
            flash("Supplier added.", "success")
            return redirect(url_for("products.suppliers"))
        except ValidationError as error:
            flash(str(error), "error")
    return render_template("suppliers.html", suppliers=models.list_suppliers(get_db()))

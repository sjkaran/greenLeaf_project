"""All reading and writing of data. Routes call these functions."""
import csv
from datetime import date, datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

from .utils import ValidationError, clean_text, to_date, to_float, to_int

EXPIRY_WINDOW_DAYS = 15
CSV_COLUMNS = ["name", "category", "unit_price", "stock_qty", "reorder_level", "expiry_date"]


# ---------- users ----------
def create_user(db, username, password, role):
    db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
               (username, generate_password_hash(password), role))
    db.commit()


def authenticate(db, username, password):
    user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


# ---------- products ----------
def validate_product(data):
    """Check raw form/CSV values and return clean ones."""
    return {
        "name": clean_text(data.get("name"), "Name"),
        "category": clean_text(data.get("category"), "Category", 50),
        "unit_price": round(to_float(data.get("unit_price"), "Unit price", 0.01), 2),
        "stock_qty": to_int(data.get("stock_qty"), "Stock quantity"),
        "reorder_level": to_int(data.get("reorder_level"), "Reorder level"),
        "expiry_date": to_date(data.get("expiry_date"), "Expiry date"),
    }


def _supplier_id(db, value):
    if not (value or "").strip():
        return None
    supplier_id = to_int(value, "Supplier", 1)
    if not db.execute("SELECT 1 FROM suppliers WHERE supplier_id = ?", (supplier_id,)).fetchone():
        raise ValidationError("Selected supplier does not exist.")
    return supplier_id


def _find_by_name(db, name):
    return db.execute("SELECT * FROM products WHERE name = ?", (name,)).fetchone()


def add_product(db, data, commit=True):
    product = validate_product(data)
    product["supplier_id"] = _supplier_id(db, data.get("supplier_id"))
    existing = _find_by_name(db, product["name"])
    if existing and existing["is_active"]:
        raise ValidationError(f"A product named '{product['name']}' already exists.")
    if existing:  # it was deleted earlier, so bring it back with the new values
        _write_product(db, existing["product_id"], product)
    else:
        db.execute(
            """INSERT INTO products (name, category, unit_price, stock_qty,
                                     reorder_level, expiry_date, supplier_id)
               VALUES (:name, :category, :unit_price, :stock_qty,
                       :reorder_level, :expiry_date, :supplier_id)""", product)
    if commit:
        db.commit()


def _write_product(db, product_id, product):
    db.execute(
        """UPDATE products SET name=:name, category=:category, unit_price=:unit_price,
               stock_qty=:stock_qty, reorder_level=:reorder_level,
               expiry_date=:expiry_date, supplier_id=:supplier_id, is_active=1
           WHERE product_id=:product_id""", {**product, "product_id": product_id})


def update_product(db, product_id, data):
    product = validate_product(data)
    product["supplier_id"] = _supplier_id(db, data.get("supplier_id"))
    other = _find_by_name(db, product["name"])
    if other and other["product_id"] != product_id:
        raise ValidationError(f"A product named '{product['name']}' already exists.")
    _write_product(db, product_id, product)
    db.commit()


def delete_product(db, product_id):
    """'Soft' delete: hide the product but keep old bills and reports correct."""
    db.execute("UPDATE products SET is_active = 0 WHERE product_id = ?", (product_id,))
    db.commit()


def get_product(db, product_id):
    return db.execute("SELECT * FROM products WHERE product_id = ? AND is_active = 1",
                      (product_id,)).fetchone()


def search_products(db, text="", category="", status=""):
    sql = """SELECT p.*, s.name AS supplier_name FROM products p
             LEFT JOIN suppliers s USING (supplier_id) WHERE p.is_active = 1"""
    params = []
    if text:
        sql += " AND p.name LIKE ?"
        params.append(f"%{text}%")
    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if status == "low":
        sql += " AND p.stock_qty < p.reorder_level"
    elif status == "expiring":
        sql += " AND p.expiry_date BETWEEN ? AND ?"
        params += expiry_window()
    elif status == "expired":
        sql += " AND p.expiry_date < ?"
        params.append(date.today().isoformat())
    return db.execute(sql + " ORDER BY p.name", params).fetchall()


def categories(db):
    rows = db.execute("SELECT DISTINCT category FROM products WHERE is_active = 1 ORDER BY category")
    return [row["category"] for row in rows]


def expiry_window():
    today = date.today()
    return [today.isoformat(), (today + timedelta(days=EXPIRY_WINDOW_DAYS)).isoformat()]


def import_products_csv(db, lines):
    """Add every good row, and report each bad row with its line number."""
    reader = csv.DictReader(lines)
    missing = set(CSV_COLUMNS) - set(reader.fieldnames or [])
    if missing:
        raise ValidationError("CSV is missing columns: " + ", ".join(sorted(missing)))
    added, errors = 0, []
    for row in reader:
        try:
            add_product(db, row, commit=False)
            added += 1
        except ValidationError as error:
            errors.append(f"Line {reader.line_num}: {error}")
    db.commit()
    return added, errors


# ---------- suppliers ----------
def list_suppliers(db):
    return db.execute("SELECT * FROM suppliers ORDER BY name").fetchall()


def add_supplier(db, data):
    name = clean_text(data.get("name"), "Supplier name")
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip()
    if phone and not (phone.lstrip("+").replace(" ", "").isdigit() and len(phone) <= 20):
        raise ValidationError("Phone may contain only digits, spaces and a leading +.")
    if email and "@" not in email:
        raise ValidationError("Email address is not valid.")
    if db.execute("SELECT 1 FROM suppliers WHERE name = ?", (name,)).fetchone():
        raise ValidationError("That supplier already exists.")
    db.execute("INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)", (name, phone, email))
    db.commit()


# ---------- billing ----------
def calculate_totals(lines, discount_percent):
    """lines is a list of (unit_price, quantity). Returns subtotal, discount, total."""
    subtotal = round(sum(price * qty for price, qty in lines), 2)
    discount = round(subtotal * discount_percent / 100, 2)
    return subtotal, discount, round(subtotal - discount, 2)


def create_sale(db, user_id, items, discount_percent=0):
    """Save a bill and reduce stock. items is a list of (product_id, quantity).

    Everything happens in one transaction: if any line fails, nothing is saved.
    """
    discount_percent = to_float(discount_percent, "Discount %", 0, 100)
    wanted = {}
    for product_id, quantity in items:
        product_id = to_int(product_id, "Product", 1)
        wanted[product_id] = wanted.get(product_id, 0) + to_int(quantity, "Quantity", 1)
    if not wanted:
        raise ValidationError("Add at least one item to the bill.")

    now = datetime.now()
    try:
        db.execute("BEGIN IMMEDIATE")  # lock so two cashiers cannot sell the same stock
        lines = []
        for product_id, quantity in wanted.items():
            product = get_product(db, product_id)
            if product is None:
                raise ValidationError("A selected product does not exist.")
            if product["expiry_date"] and product["expiry_date"] < now.date().isoformat():
                raise ValidationError(f"{product['name']} has expired and cannot be sold.")
            if quantity > product["stock_qty"]:
                raise ValidationError(
                    f"Not enough stock for {product['name']}: only {product['stock_qty']} left.")
            lines.append((product_id, quantity, product["unit_price"]))

        total = calculate_totals([(price, qty) for _, qty, price in lines], discount_percent)[2]
        sale_id = db.execute(
            """INSERT INTO sales (sale_date, sale_time, user_id, discount_percent, total_amount)
               VALUES (?, ?, ?, ?, ?)""",
            (now.date().isoformat(), now.strftime("%H:%M:%S"), user_id,
             discount_percent, total)).lastrowid
        for product_id, quantity, price in lines:
            db.execute("INSERT INTO sale_items (sale_id, product_id, quantity, price) "
                       "VALUES (?, ?, ?, ?)", (sale_id, product_id, quantity, price))
            db.execute("UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?",
                       (quantity, product_id))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return sale_id


def get_bill(db, sale_id):
    sale = db.execute("""SELECT s.*, u.username FROM sales s JOIN users u USING (user_id)
                         WHERE sale_id = ?""", (sale_id,)).fetchone()
    if sale is None:
        return None
    items = db.execute("""SELECT p.name, i.quantity, i.price, i.quantity * i.price AS amount
                          FROM sale_items i JOIN products p USING (product_id)
                          WHERE i.sale_id = ? ORDER BY i.sale_item_id""", (sale_id,)).fetchall()
    subtotal, discount, _ = calculate_totals(
        [(i["price"], i["quantity"]) for i in items], sale["discount_percent"])
    return {"sale": sale, "items": items, "subtotal": subtotal, "discount": discount}


def recent_sales(db, user_id=None, limit=20):
    sql = "SELECT s.*, u.username FROM sales s JOIN users u USING (user_id)"
    params = []
    if user_id:
        sql += " WHERE s.user_id = ?"
        params.append(user_id)
    sql += " ORDER BY sale_date DESC, sale_time DESC, sale_id DESC LIMIT ?"
    return db.execute(sql, params + [limit]).fetchall()

"""Create the database and fill it with sample data:  python seed_data.py

Every run deletes the old database and builds a new one. Dates are relative to
today, so alerts and reports always have something to show.
"""
import os
import random
from datetime import date, datetime, timedelta

from app import database, models

DB_PATH = os.environ.get("GREENLEAF_DB",
                         os.path.join(os.path.dirname(os.path.abspath(__file__)), "greenleaf.db"))

# category: (shelf life in days, or None, [(name, price), ...])
CATALOGUE = {
    "Dairy": (30, [("Milk 1L", 62), ("Curd 500g", 40), ("Paneer 200g", 90), ("Butter 100g", 58),
                   ("Cheese Slices", 135), ("Ghee 500ml", 340)]),
    "Bakery": (20, [("White Bread", 45), ("Brown Bread", 55), ("Buns (6)", 40), ("Rusk 300g", 50),
                    ("Chocolate Cake", 250)]),
    "Fruits": (20, [("Banana 1kg", 60), ("Apple 1kg", 180), ("Orange 1kg", 100),
                    ("Grapes 500g", 70), ("Pomegranate 1kg", 160)]),
    "Vegetables": (20, [("Potato 1kg", 35), ("Onion 1kg", 40), ("Tomato 1kg", 45),
                        ("Carrot 500g", 30), ("Spinach Bunch", 20), ("Cauliflower", 35)]),
    "Grains": (300, [("Basmati Rice 5kg", 620), ("Wheat Flour 5kg", 260), ("Toor Dal 1kg", 165),
                     ("Moong Dal 1kg", 140), ("Poha 500g", 48), ("Oats 1kg", 190)]),
    "Beverages": (200, [("Tea 500g", 270), ("Coffee 200g", 320), ("Orange Juice 1L", 120),
                        ("Cola 750ml", 45), ("Mineral Water 1L", 20), ("Green Tea Bags", 160)]),
    "Snacks": (150, [("Potato Chips", 20), ("Biscuits Pack", 30), ("Namkeen 400g", 110),
                     ("Instant Noodles", 14), ("Chocolate Bar", 50), ("Peanuts 500g", 95)]),
    "Spices": (365, [("Turmeric 200g", 60), ("Chilli Powder 200g", 85), ("Garam Masala 100g", 75),
                     ("Cumin 100g", 55), ("Salt 1kg", 25)]),
    "Household": (None, [("Dish Soap 500ml", 99), ("Detergent 1kg", 220), ("Floor Cleaner 1L", 180),
                         ("Garbage Bags", 80), ("Matchbox Pack", 12)]),
    "Personal Care": (500, [("Bath Soap", 40), ("Shampoo 340ml", 280), ("Toothpaste 150g", 95),
                            ("Toothbrush", 35), ("Hair Oil 200ml", 110)]),
}
FAST = {"Milk 1L", "White Bread", "Banana 1kg", "Potato 1kg", "Onion 1kg", "Tomato 1kg",
        "Instant Noodles", "Biscuits Pack"}
SLOW = {"Chocolate Cake", "Green Tea Bags", "Floor Cleaner 1L", "Ghee 500ml", "Garbage Bags"}
LOW_STOCK = {"Milk 1L", "Tomato 1kg", "Tea 500g", "Toothpaste 150g", "Butter 100g"}
EXPIRING = {"Curd 500g": 2, "Paneer 200g": 4, "Brown Bread": 3, "Spinach Bunch": 1,
            "Grapes 500g": 6, "Orange Juice 1L": 12, "Chocolate Cake": -1}
SUPPLIERS = ["Fresh Farms", "Daily Dairy Co", "City Wholesale", "Spice Route", "HomeCare Traders"]


def seed(path=DB_PATH, days=180, sales_count=1500, today=None):
    random.seed(42)                       # same data every time
    today = today or date.today()
    if os.path.exists(path):
        os.remove(path)
    database.init_db(path)
    db = database.connect(path)

    models.create_user(db, "admin", "admin123", "admin")
    models.create_user(db, "cashier", "cashier123", "cashier")
    models.create_user(db, "cashier2", "cashier123", "cashier")
    for number, name in enumerate(SUPPLIERS, 1):
        email = name.lower().replace(" ", "") + "@example.com"
        db.execute("INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)",
                   (name, f"90000000{number:02d}", email))

    products = []  # (id, price, popularity)
    for category, (shelf_life, items) in CATALOGUE.items():
        for name, price in items:
            reorder = random.randint(10, 25)
            stock = random.randint(3, reorder - 2) if name in LOW_STOCK else random.randint(30, 150)
            expiry = None
            if name in EXPIRING:
                expiry = today + timedelta(days=EXPIRING[name])
            elif shelf_life:
                expiry = today + timedelta(days=random.randint(max(16, shelf_life // 2),
                                                               max(20, shelf_life)))
            product_id = db.execute(
                """INSERT INTO products (name, category, unit_price, stock_qty, reorder_level,
                                         expiry_date, supplier_id) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (name, category, price, stock, reorder,
                 expiry.isoformat() if expiry else None,
                 random.randint(1, len(SUPPLIERS)))).lastrowid
            weight = 8 if name in FAST else 0.04 if name in SLOW else 1
            products.append((product_id, price, weight))

    # Past sales are history only: the stock above is today's shelf count.
    calendar = [today - timedelta(days=n) for n in range(days)]
    day_weights = [1.6 if d.weekday() >= 5 else 1.0 for d in calendar]   # busier weekends
    now_time = datetime.now().time()
    moments = []
    for day in random.choices(calendar, weights=day_weights, k=sales_count):
        hour, minute = random.randint(8, 21), random.randint(0, 59)
        moment = datetime(day.year, day.month, day.day, hour, minute, random.randint(0, 59))
        if day == today and moment.time() > now_time:
            moment = datetime.combine(day, now_time)
        moments.append(moment)

    for moment in sorted(moments):
        chosen = {}
        for product in random.choices(products, weights=[p[2] for p in products],
                                      k=random.randint(1, 6)):
            chosen[product] = chosen.get(product, 0) + random.randint(1, 3)
        discount = random.choices([0, 5, 10], weights=[80, 14, 6])[0]
        total = models.calculate_totals([(p[1], q) for p, q in chosen.items()], discount)[2]
        sale_id = db.execute(
            """INSERT INTO sales (sale_date, sale_time, user_id, discount_percent, total_amount)
               VALUES (?, ?, ?, ?, ?)""",
            (moment.date().isoformat(), moment.strftime("%H:%M:%S"), random.choice([2, 3]),
             discount, total)).lastrowid
        db.executemany(
            "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
            [(sale_id, p[0], q, p[1]) for p, q in chosen.items()])
    db.commit()
    counts = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("products", "sales", "sale_items")}
    db.close()
    return counts


if __name__ == "__main__":
    print("Sample data created:", seed())
    print("Logins -> admin / admin123   cashier / cashier123")

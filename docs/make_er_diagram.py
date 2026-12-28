"""Draws docs/er_diagram.png from the table design."""
import os

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

TABLES = {   # name: (x, y of top edge, columns)
    "users": (0.2, 7.4, ["user_id  PK", "username  UNIQUE", "password_hash", "role"]),
    "sales": (4.2, 7.4, ["sale_id  PK", "sale_date", "sale_time", "user_id  FK",
                         "discount_percent", "total_amount"]),
    "sale_items": (8.2, 7.4, ["sale_item_id  PK", "sale_id  FK", "product_id  FK",
                              "quantity", "price"]),
    "products": (8.2, 3.6, ["product_id  PK", "name  UNIQUE", "category", "unit_price",
                            "stock_qty", "reorder_level", "expiry_date", "supplier_id  FK",
                            "is_active"]),
    "suppliers": (4.2, 3.0, ["supplier_id  PK", "name  UNIQUE", "phone", "email"]),
}
figure = Figure(figsize=(11, 8))
axis = figure.subplots()
for name, (x, top, columns) in TABLES.items():
    height = 0.33 * len(columns) + 0.15
    axis.add_patch(Rectangle((x, top - height), 2.6, height, fill=False))
    axis.add_patch(Rectangle((x, top), 2.6, 0.45, color="#1b5e20"))
    axis.text(x + 1.3, top + 0.22, name, color="white", ha="center", va="center", weight="bold")
    for i, column in enumerate(columns):
        axis.text(x + 0.12, top - 0.25 - 0.33 * i, column, va="center", fontsize=9)


def link(start, end, one_at, many_at):
    axis.plot([start[0], end[0]], [start[1], end[1]], color="black", linewidth=1)
    axis.text(*one_at, "1", weight="bold")
    axis.text(*many_at, "N", weight="bold")


link((2.8, 6.8), (4.2, 6.8), (2.9, 6.9), (3.95, 6.9))          # users -> sales
link((6.8, 6.8), (8.2, 6.8), (6.9, 6.9), (7.95, 6.9))          # sales -> sale_items
link((9.5, 4.05), (9.5, 5.6), (9.6, 4.15), (9.6, 5.35))        # products -> sale_items
link((6.8, 2.2), (8.2, 2.2), (6.9, 2.3), (7.95, 2.3))          # suppliers -> products
axis.set_xlim(0, 11)
axis.set_ylim(0, 8.1)
axis.axis("off")
figure.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "er_diagram.png"),
               dpi=140, bbox_inches="tight")

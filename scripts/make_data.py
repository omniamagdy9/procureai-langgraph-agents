"""Fills the database with synthetic purchasing history."""
import random
import sqlite3

import config

DEPARTMENTS = [("Data", 5_000_000), ("HR", 1_000_000), ("Marketing", 3_000_000)]
PRODUCTS = [("Laptop", 42_000), ("Monitor", 9_000), ("Office Chair", 5_500), ("Printer", 18_000)]
FIRST = ["Nile", "Delta", "Horus", "Lotus", "Sphinx", "Oasis", "Sinai", "Luxor"]
SECOND = ["Supplies", "Trading", "Solutions", "Systems", "Group"]
N_REQUESTS = 5000


def add_history(conn, rng, n_vendors):
    for request_id in range(1, N_REQUESTS + 1):
        department_id = rng.randint(1, len(DEPARTMENTS))
        product_id = rng.randint(1, len(PRODUCTS))
        price = PRODUCTS[product_id - 1][1]
        quantity = rng.randint(1, 20)
        budget = int(price * quantity * rng.uniform(0.95, 1.4))
        conn.execute(
            "INSERT INTO requests VALUES (?, ?, ?, ?, ?)",
            (request_id, department_id, product_id, quantity, budget),
        )

        # three different vendors answer every request
        for vendor_id in rng.sample(range(1, n_vendors + 1), 3):
            total = int(price * quantity * rng.uniform(0.85, 1.25))
            conn.execute(
                "INSERT INTO quotes (request_id, vendor_id, total_price, delivery_days) VALUES (?, ?, ?, ?)",
                (request_id, vendor_id, total, rng.randint(2, 30)),
            )

    # cheapest quote that fits the budget, from a vendor the policy allows (rule 4.1)
    conn.execute("""
        INSERT INTO orders (request_id, quote_id)
        SELECT request_id, quote_id FROM (
            SELECT q.request_id, q.id AS quote_id, MIN(q.total_price)
            FROM quotes q
            JOIN requests r ON r.id = q.request_id
            JOIN vendors v ON v.id = q.vendor_id
            WHERE q.total_price <= r.budget AND v.rating >= 3
            GROUP BY q.request_id
        )
    """)


def make_data():
    rng = random.Random(42)
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))

    vendors = [(f"{a} {b}", round(rng.uniform(2.5, 5), 1)) for a in FIRST for b in SECOND]
    conn.executemany("INSERT INTO departments (name, budget) VALUES (?, ?)", DEPARTMENTS)
    conn.executemany("INSERT INTO products (name, price) VALUES (?, ?)", PRODUCTS)
    conn.executemany("INSERT INTO vendors (name, rating) VALUES (?, ?)", vendors)
    add_history(conn, rng, len(vendors))
    conn.commit()

    tables = ["departments", "products", "vendors", "requests", "quotes", "orders"]
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    conn.close()
    return counts

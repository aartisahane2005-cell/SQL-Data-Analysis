"""Build a deterministic Ecommerce_SQL_Database (SQLite + SQL seed + CSV exports)."""

from __future__ import annotations

import csv
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT_DIR / "sql"
DATA_DIR = ROOT_DIR / "data"
CSV_DIR = DATA_DIR / "csv"
SEED_SQL_PATH = SQL_DIR / "01_schema_and_seed.sql"
DB_PATH = DATA_DIR / "ecommerce.db"


def sql_literal(value: object) -> str:
    """Format a Python value as a safe SQLite literal."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"


def generate_dataset(seed: int = 42) -> dict[str, list[tuple]]:
    """Create deterministic, relational e-commerce tables."""
    rng = random.Random(seed)

    categories = [
        (1, "Electronics", "Tech & Computing", 28.0),
        (2, "Audio & Wearables", "Tech & Computing", 35.0),
        (3, "Home & Kitchen", "Lifestyle", 32.0),
        (4, "Office Gear", "Workspace", 38.0),
        (5, "Apparel & Accessories", "Fashion", 45.0),
        (6, "Fitness & Outdoors", "Wellness", 36.0),
    ]

    # Products 25 and 26 are intentionally kept out of order_items to demonstrate RIGHT JOIN.
    products = [
        (101, "UltraBook Pro 14 Laptop", 1, 1199.00, 840.00, 35, 1),
        (102, "27-Inch 4K IPS Monitor", 1, 389.00, 260.00, 52, 1),
        (103, "USB-C Thunderbolt Dock", 1, 149.00, 88.00, 90, 1),
        (104, "1TB NVMe Portable SSD", 1, 119.00, 72.00, 120, 1),
        (105, "Wireless Noise-Canceling Headphones", 2, 249.00, 145.00, 75, 1),
        (106, "Smart Fitness Watch V3", 2, 199.00, 115.00, 80, 1),
        (107, "True Wireless Earbuds Lite", 2, 79.00, 42.00, 160, 1),
        (108, "Studio Condenser USB Mic", 2, 129.00, 70.00, 65, 1),
        (109, "Programmable Espresso Maker", 3, 299.00, 185.00, 40, 1),
        (110, "HEPA Smart Air Purifier", 3, 179.00, 108.00, 58, 1),
        (111, "Digital Air Fryer 6L", 3, 129.00, 76.00, 85, 1),
        (112, "Electric Pour-Over Kettle", 3, 69.00, 38.00, 110, 1),
        (113, "Ergonomic Mesh Office Chair", 4, 349.00, 210.00, 28, 1),
        (114, "Dual-Motor Standing Desk", 4, 499.00, 315.00, 20, 1),
        (115, "Mechanical Keyboard RGB", 4, 115.00, 62.00, 95, 1),
        (116, "Precision Vertical Mouse", 4, 59.00, 30.00, 140, 1),
        (117, "Laptop Riser Aluminum Stand", 4, 45.00, 21.00, 180, 1),
        (118, "Merino Wool Crew Sweater", 5, 89.00, 44.00, 100, 1),
        (119, "Waterproof Commuter Backpack", 5, 109.00, 54.00, 90, 1),
        (120, "Polarized Classic Sunglasses", 5, 65.00, 29.00, 130, 1),
        (121, "Leather RFID Minimal Wallet", 5, 49.00, 20.00, 150, 1),
        (122, "Adjustable Dumbbell Set 24kg", 6, 229.00, 140.00, 34, 1),
        (123, "Insulated Trail Flask 1L", 6, 39.00, 17.00, 210, 1),
        (124, "Cork Alignment Yoga Mat", 6, 74.00, 36.00, 115, 1),
        (125, "Solar Camping Lantern Pro", 6, 54.00, 28.00, 45, 1),
        (126, "Smart Body Composition Scale", 6, 89.00, 50.00, 60, 0),
    ]

    # Customers 28, 29, 30 intentionally have 0 orders to demonstrate LEFT JOIN.
    customers_raw = [
        (1, "Aarav Sharma", "aarav.sharma@example.com", "Bengaluru", "India", "Enterprise", "2024-06-12", "REF-IND01"),
        (2, "Priya Nair", "priya.nair@example.com", "Mumbai", "India", "Consumer", "2024-07-03", None),
        (3, "Liam O'Connor", "liam.oconnor@example.com", "Austin", "USA", "Small Business", "2024-08-19", "REF-US02"),
        (4, "Sophia Martinez", "sophia.martinez@example.com", "Seattle", "USA", "Enterprise", "2024-05-21", "REF-US01"),
        (5, "Noah Williams", "noah.williams@example.com", "Chicago", "USA", "Consumer", "2024-09-14", None),
        (6, "Emma Johnson", "emma.johnson@example.com", "Toronto", "Canada", "Small Business", "2024-10-02", "REF-CA01"),
        (7, "Rohan Verma", "rohan.verma@example.com", "Hyderabad", "India", "Consumer", "2024-10-28", None),
        (8, "Olivia Brown", "olivia.brown@example.com", "London", "UK", "Enterprise", "2024-04-15", "REF-UK01"),
        (9, "Ethan Davis", "ethan.davis@example.com", "New York", "USA", "Consumer", "2024-11-05", "REF-US03"),
        (10, "Ananya Iyer", "ananya.iyer@example.com", "Chennai", "India", "Small Business", "2024-11-18", None),
        (11, "Lucas Weber", "lucas.weber@example.com", "Berlin", "Germany", "Enterprise", "2024-08-08", "REF-DE01"),
        (12, "Mia Chen", "mia.chen@example.com", "San Francisco", "USA", "Consumer", "2024-12-01", None),
        (13, "Kabir Mehta", "kabir.mehta@example.com", "Pune", "India", "Small Business", "2025-01-04", "REF-IND02"),
        (14, "Charlotte Taylor", "charlotte.taylor@example.com", "Manchester", "UK", "Consumer", "2025-01-12", None),
        (15, "Mason Clark", "mason.clark@example.com", "Denver", "USA", "Consumer", "2025-01-25", "REF-US04"),
        (16, "Diya Kulkarni", "diya.kulkarni@example.com", "Delhi", "India", "Enterprise", "2025-02-06", "REF-IND03"),
        (17, "Hannah Kim", "hannah.kim@example.com", "Vancouver", "Canada", "Small Business", "2025-02-19", None),
        (18, "Benjamin Moore", "benjamin.moore@example.com", "Boston", "USA", "Consumer", "2025-03-03", None),
        (19, "Vikram Reddy", "vikram.reddy@example.com", "Bengaluru", "India", "Small Business", "2025-03-17", "REF-IND04"),
        (20, "Amelia Schmidt", "amelia.schmidt@example.com", "Munich", "Germany", "Consumer", "2025-04-01", None),
        (21, "James Wilson", "james.wilson@example.com", "London", "UK", "Consumer", "2025-04-22", None),
        (22, "Sneha Gupta", "sneha.gupta@example.com", "Mumbai", "India", "Enterprise", "2025-05-09", "REF-IND05"),
        (23, "Daniel Lee", "daniel.lee@example.com", "Seattle", "USA", "Small Business", "2025-05-27", None),
        (24, "Grace Evans", "grace.evans@example.com", "Toronto", "Canada", "Consumer", "2025-06-14", "REF-CA02"),
        (25, "Arjun Malhotra", "arjun.malhotra@example.com", "Gurgaon", "India", "Consumer", "2025-07-02", None),
        (26, "Chloe Bernard", "chloe.bernard@example.com", "Berlin", "Germany", "Small Business", "2025-07-21", None),
        (27, "Samuel Harris", "samuel.harris@example.com", "Austin", "USA", "Consumer", "2025-08-11", "REF-US05"),
        (28, "Neha Joshi", "neha.joshi@example.com", "Jaipur", "India", "Consumer", "2025-10-15", None),
        (29, "Oliver Wright", "oliver.wright@example.com", "Bristol", "UK", "Small Business", "2025-11-02", "REF-UK02"),
        (30, "Zara Ali", None, "Calgary", "Canada", "Consumer", "2025-11-20", None),
    ]

    # Weight customers by segment so Enterprise/Small Business order more frequently.
    active_customer_ids = [c[0] for c in customers_raw if c[0] <= 27]
    customer_weights = []
    for c in customers_raw[:27]:
        seg = c[5]
        if seg == "Enterprise":
            customer_weights.append(4.0)
        elif seg == "Small Business":
            customer_weights.append(2.5)
        else:
            customer_weights.append(1.4)

    sold_products = [p for p in products if p[0] not in (125, 126)]
    product_price_map = {p[0]: p[3] for p in products}

    statuses = ["Completed", "Shipped", "Returned", "Cancelled"]
    status_weights = [0.76, 0.11, 0.08, 0.05]
    payment_methods = ["Credit Card", "UPI", "PayPal", "Net Banking"]
    payment_weights = [0.44, 0.26, 0.18, 0.12]
    coupons = [None, None, None, "WELCOME10", "FESTIVE15", "VIP20"]

    start_date = date(2025, 1, 5)
    orders = []
    order_items = []
    item_id = 1

    # Seasonality: heavier volume in Q4 (Oct-Dec) and mid-year sale (Jul).
    month_Pool = [1, 2, 3, 4, 5, 6, 7, 7, 8, 9, 10, 10, 11, 11, 11, 12, 12]

    for order_id in range(1001, 1141):
        cust_id = rng.choices(active_customer_ids, weights=customer_weights, k=1)[0]
        month = rng.choice(month_Pool)
        day = rng.randint(1, 28)
        order_dt = date(2025, month, day)
        if order_dt < start_date:
            order_dt = start_date + timedelta(days=rng.randint(0, 20))

        status = rng.choices(statuses, weights=status_weights, k=1)[0]
        pay_method = rng.choices(payment_methods, weights=payment_weights, k=1)[0]
        coupon = rng.choice(coupons)
        shipping = rng.choice([0.00, 0.00, 7.99, 12.99, 19.99])

        n_items = rng.choices([1, 2, 3, 4], weights=[0.35, 0.35, 0.20, 0.10], k=1)[0]
        chosen_products = rng.sample(sold_products, k=n_items)

        order_subtotal = 0.0
        temp_items = []
        for prod in chosen_products:
            prod_id = prod[0]
            unit_price = product_price_map[prod_id]
            qty = rng.choices([1, 2, 3], weights=[0.70, 0.22, 0.08], k=1)[0]
            line_disc = rng.choice([0.0, 0.0, 0.0, 5.0, 10.0, 15.0])
            line_net = qty * unit_price * (1.0 - line_disc / 100.0)
            order_subtotal += line_net
            temp_items.append((item_id, order_id, prod_id, qty, unit_price, line_disc))
            item_id += 1

        coupon_discount = 0.0
        if coupon == "WELCOME10":
            coupon_discount = round(order_subtotal * 0.10, 2)
        elif coupon == "FESTIVE15":
            coupon_discount = round(order_subtotal * 0.15, 2)
        elif coupon == "VIP20":
            coupon_discount = round(order_subtotal * 0.20, 2)

        orders.append(
            (
                order_id,
                cust_id,
                order_dt.isoformat(),
                status,
                shipping,
                coupon_discount,
                pay_method,
                coupon,
            )
        )
        order_items.extend(temp_items)

    return {
        "categories": categories,
        "products": products,
        "customers": customers_raw,
        "orders": orders,
        "order_items": order_items,
    }


def write_seed_sql(tables: dict[str, list[tuple]], path: Path) -> None:
    """Write DDL + deterministic INSERT statements to sql/01_schema_and_seed.sql."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "-- =============================================================================",
        "-- Task 3: SQL for Data Analysis - Ecommerce_SQL_Database Schema & Seed Data",
        "-- Engine: SQLite 3.50+ (compatible with PostgreSQL / MySQL with minor syntax tweaks)",
        "-- =============================================================================",
        "",
        "PRAGMA foreign_keys = ON;",
        "",
        "DROP VIEW IF EXISTS vw_category_performance;",
        "DROP VIEW IF EXISTS vw_customer_ltv;",
        "DROP VIEW IF EXISTS vw_order_line_details;",
        "",
        "DROP TABLE IF EXISTS order_items;",
        "DROP TABLE IF EXISTS orders;",
        "DROP TABLE IF EXISTS products;",
        "DROP TABLE IF EXISTS customers;",
        "DROP TABLE IF EXISTS categories;",
        "",
        "CREATE TABLE categories (",
        "    category_id       INTEGER PRIMARY KEY,",
        "    category_name     TEXT NOT NULL UNIQUE,",
        "    department        TEXT NOT NULL,",
        "    target_margin_pct REAL NOT NULL",
        ");",
        "",
        "CREATE TABLE products (",
        "    product_id   INTEGER PRIMARY KEY,",
        "    product_name TEXT NOT NULL,",
        "    category_id  INTEGER NOT NULL,",
        "    unit_price   REAL NOT NULL CHECK (unit_price > 0),",
        "    cost_price   REAL NOT NULL CHECK (cost_price >= 0),",
        "    stock_qty    INTEGER NOT NULL CHECK (stock_qty >= 0),",
        "    is_active    INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),",
        "    FOREIGN KEY (category_id) REFERENCES categories (category_id)",
        ");",
        "",
        "CREATE TABLE customers (",
        "    customer_id   INTEGER PRIMARY KEY,",
        "    full_name     TEXT NOT NULL,",
        "    email         TEXT UNIQUE,",
        "    city          TEXT NOT NULL,",
        "    country       TEXT NOT NULL,",
        "    segment       TEXT NOT NULL CHECK (segment IN ('Consumer', 'Small Business', 'Enterprise')),",
        "    signup_date   TEXT NOT NULL,",
        "    referral_code TEXT",
        ");",
        "",
        "CREATE TABLE orders (",
        "    order_id        INTEGER PRIMARY KEY,",
        "    customer_id     INTEGER NOT NULL,",
        "    order_date      TEXT NOT NULL,",
        "    status          TEXT NOT NULL CHECK (status IN ('Completed', 'Shipped', 'Returned', 'Cancelled')),",
        "    shipping_cost   REAL NOT NULL DEFAULT 0.0,",
        "    discount_amount REAL NOT NULL DEFAULT 0.0,",
        "    payment_method  TEXT NOT NULL,",
        "    coupon_code     TEXT,",
        "    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)",
        ");",
        "",
        "CREATE TABLE order_items (",
        "    order_item_id     INTEGER PRIMARY KEY,",
        "    order_id          INTEGER NOT NULL,",
        "    product_id        INTEGER NOT NULL,",
        "    quantity          INTEGER NOT NULL CHECK (quantity > 0),",
        "    unit_price        REAL NOT NULL CHECK (unit_price > 0),",
        "    line_discount_pct REAL NOT NULL DEFAULT 0.0,",
        "    FOREIGN KEY (order_id) REFERENCES orders (order_id),",
        "    FOREIGN KEY (product_id) REFERENCES products (product_id)",
        ");",
        "",
    ]

    column_map = {
        "categories": "(category_id, category_name, department, target_margin_pct)",
        "products": "(product_id, product_name, category_id, unit_price, cost_price, stock_qty, is_active)",
        "customers": "(customer_id, full_name, email, city, country, segment, signup_date, referral_code)",
        "orders": "(order_id, customer_id, order_date, status, shipping_cost, discount_amount, payment_method, coupon_code)",
        "order_items": "(order_item_id, order_id, product_id, quantity, unit_price, line_discount_pct)",
    }

    for table_name, rows in tables.items():
        lines.append(f"-- Seed {table_name} ({len(rows)} rows)")
        lines.append(f"INSERT INTO {table_name} {column_map[table_name]} VALUES")
        value_rows = [
            "    (" + ", ".join(sql_literal(v) for v in row) + ")"
            for row in rows
        ]
        lines.append(",\n".join(value_rows) + ";")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def export_csvs(tables: dict[str, list[tuple]], csv_dir: Path) -> None:
    """Export raw dataset tables as CSV files for easy GitHub inspection."""
    csv_dir.mkdir(parents=True, exist_ok=True)
    headers = {
        "categories": ["category_id", "category_name", "department", "target_margin_pct"],
        "products": ["product_id", "product_name", "category_id", "unit_price", "cost_price", "stock_qty", "is_active"],
        "customers": ["customer_id", "full_name", "email", "city", "country", "segment", "signup_date", "referral_code"],
        "orders": ["order_id", "customer_id", "order_date", "status", "shipping_cost", "discount_amount", "payment_method", "coupon_code"],
        "order_items": ["order_item_id", "order_id", "product_id", "quantity", "unit_price", "line_discount_pct"],
    }
    for name, rows in tables.items():
        with (csv_dir / f"{name}.csv").open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(headers[name])
            writer.writerows(rows)


def build_sqlite_db(seed_sql_path: Path, db_path: Path) -> None:
    """Create fresh SQLite database from schema + seed SQL."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    sql_script = seed_sql_path.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        conn.executescript(sql_script)
        conn.commit()


def main() -> None:
    tables = generate_dataset(seed=42)
    write_seed_sql(tables, SEED_SQL_PATH)
    export_csvs(tables, CSV_DIR)
    build_sqlite_db(SEED_SQL_PATH, DB_PATH)
    print(f"Database created at {DB_PATH}")
    for name, rows in tables.items():
        print(f"  - {name}: {len(rows)} rows")


if __name__ == "__main__":
    main()

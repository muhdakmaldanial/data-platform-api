"""
Seed the DuckDB warehouse with sample data for local development and testing.
Generates realistic e-commerce data matching the fct_orders and dim_customers schema.
"""

import random
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
from faker import Faker

SEED = 42
random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

DB_PATH = Path("data/warehouse.duckdb")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

NUM_CUSTOMERS = 2_000
NUM_ORDERS = 20_000

CATEGORIES = {
    "Electronics": ["Laptops", "Phones", "Tablets", "Headphones"],
    "Clothing": ["Shirts", "Pants", "Shoes", "Jackets"],
    "Home": ["Furniture", "Kitchen", "Bedding", "Lighting"],
    "Sports": ["Fitness", "Outdoor", "Cycling", "Running"],
    "Books": ["Fiction", "Non-Fiction", "Technical", "Children"],
}
STATUSES = ["pending", "confirmed", "shipped", "delivered", "refunded"]
CHANNELS = ["web", "mobile_app", "marketplace", "phone"]
SEGMENTS = ["consumer", "business", "enterprise"]
COUNTRIES = ["US", "GB", "DE", "MY", "SG", "AU", "CA", "IN", "JP"]


def main():
    print(f"Seeding warehouse at {DB_PATH}...")
    conn = duckdb.connect(str(DB_PATH))

    # Create tables
    conn.execute("""
        CREATE OR REPLACE TABLE fct_orders (
            order_id VARCHAR PRIMARY KEY,
            customer_id VARCHAR, product_id VARCHAR,
            order_date DATE, order_status VARCHAR, order_channel VARCHAR,
            quantity INTEGER, unit_price DECIMAL(12,2), net_amount DECIMAL(12,2),
            product_category VARCHAR, product_subcategory VARCHAR,
            country_code VARCHAR, customer_segment VARCHAR,
            discount_pct DECIMAL(5,2), gross_amount DECIMAL(12,2),
            outstanding_balance DECIMAL(12,2), is_fully_paid BOOLEAN,
            days_to_ship INTEGER, payment_count INTEGER,
            has_failed_payment BOOLEAN, is_pending_shipment BOOLEAN,
            order_year INTEGER, order_month INTEGER,
            order_day_of_week INTEGER, order_quarter VARCHAR
        )
    """)

    conn.execute("""
        CREATE OR REPLACE TABLE dim_customers (
            customer_id VARCHAR PRIMARY KEY,
            first_name VARCHAR, last_name VARCHAR,
            full_name VARCHAR, email VARCHAR, country_code VARCHAR,
            segment VARCHAR, customer_created_at TIMESTAMP,
            lifetime_orders INTEGER, lifetime_revenue DECIMAL(12,2),
            avg_order_value DECIMAL(12,2), first_order_date DATE,
            most_recent_order_date DATE, unique_categories_purchased INTEGER,
            refund_count INTEGER, purchase_frequency_tier VARCHAR,
            revenue_tier VARCHAR, is_active_90d BOOLEAN,
            days_since_last_order INTEGER
        )
    """)

    # Generate and insert orders
    print(f"  Generating {NUM_ORDERS} orders...")
    for i in range(1, NUM_ORDERS + 1):
        cust_id = f"CUST-{random.randint(1, NUM_CUSTOMERS):06d}"
        cat = random.choice(list(CATEGORIES.keys()))
        subcat = random.choice(CATEGORIES[cat])
        prod_id = f"PROD-{random.randint(1, 500):05d}"
        qty = random.randint(1, 10)
        price = round(random.uniform(10, 400), 2)
        discount = random.choice([0, 5, 10, 15, 20])
        gross = round(qty * price, 2)
        net = round(gross * (1 - discount / 100), 2)
        status = random.choices(STATUSES, weights=[5, 10, 10, 65, 10])[0]
        days_offset = random.randint(0, 730)
        order_date = datetime(2023, 1, 1) + timedelta(days=days_offset)
        ship_days = random.randint(1, 14) if status in ("shipped", "delivered") else None

        conn.execute("""
            INSERT INTO fct_orders VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, [
            f"ORD-{i:07d}", cust_id, prod_id,
            order_date.strftime("%Y-%m-%d"), status, random.choice(CHANNELS),
            qty, price, net, cat, subcat,
            random.choice(COUNTRIES), random.choice(SEGMENTS),
            discount, gross, 0.0, True,
            ship_days, random.randint(1, 3), False,
            status == "pending",
            order_date.year, order_date.month,
            order_date.weekday(), f"{order_date.year}-Q{(order_date.month - 1) // 3 + 1}",
        ])

    # Generate and insert customers
    print(f"  Generating {NUM_CUSTOMERS} customers...")
    for i in range(1, NUM_CUSTOMERS + 1):
        cust_id = f"CUST-{i:06d}"
        first = fake.first_name()
        last = fake.last_name()

        # Compute lifetime metrics from orders
        stats = conn.execute("""
            SELECT
                COUNT(*) as orders,
                COALESCE(SUM(net_amount), 0) as revenue,
                COALESCE(AVG(net_amount), 0) as aov,
                MIN(order_date) as first_date,
                MAX(order_date) as last_date,
                COUNT(DISTINCT product_category) as cats,
                SUM(CASE WHEN order_status = 'refunded' THEN 1 ELSE 0 END) as refunds
            FROM fct_orders WHERE customer_id = ?
        """, [cust_id]).fetchone()

        orders, revenue, aov, first_date, last_date, cats, refunds = stats
        revenue = round(float(revenue), 2)
        aov = round(float(aov), 2)

        if orders == 0:
            tier_freq = "never_purchased"
        elif orders == 1:
            tier_freq = "one_time"
        elif orders <= 5:
            tier_freq = "repeat"
        else:
            tier_freq = "loyal"

        if revenue == 0:
            tier_rev = "no_revenue"
        elif revenue < 100:
            tier_rev = "low_value"
        elif revenue < 500:
            tier_rev = "mid_value"
        elif revenue < 2000:
            tier_rev = "high_value"
        else:
            tier_rev = "vip"

        conn.execute("""
            INSERT INTO dim_customers VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, [
            cust_id, first, last, f"{first} {last}",
            fake.unique.email(), random.choice(COUNTRIES),
            random.choice(SEGMENTS),
            (datetime(2020, 1, 1) + timedelta(days=random.randint(0, 1460))).isoformat(),
            orders, revenue, aov,
            str(first_date) if first_date else None,
            str(last_date) if last_date else None,
            cats, refunds, tier_freq, tier_rev,
            True if orders > 0 else False,
            random.randint(1, 365) if orders > 0 else None,
        ])

    # Verify
    order_count = conn.execute("SELECT COUNT(*) FROM fct_orders").fetchone()[0]
    cust_count = conn.execute("SELECT COUNT(*) FROM dim_customers").fetchone()[0]
    conn.close()

    print(f"\nDone! Warehouse seeded at {DB_PATH}")
    print(f"  fct_orders:    {order_count:,} rows")
    print(f"  dim_customers: {cust_count:,} rows")


if __name__ == "__main__":
    main()

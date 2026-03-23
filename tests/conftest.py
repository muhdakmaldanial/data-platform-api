"""
Shared test fixtures.

Creates an in-memory DuckDB warehouse with seed data
and a test FastAPI client for integration testing.
"""

import pytest
import duckdb
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient
from src.main import create_app


@pytest.fixture
def seed_db(tmp_path):
    """Create an in-memory DuckDB with seed data for testing."""
    db_path = str(tmp_path / "test.duckdb")
    conn = duckdb.connect(db_path)

    conn.execute("""
        CREATE TABLE fct_orders (
            order_id VARCHAR, customer_id VARCHAR, product_id VARCHAR,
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
        CREATE TABLE dim_customers (
            customer_id VARCHAR, first_name VARCHAR, last_name VARCHAR,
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

    # Seed orders
    for i in range(1, 51):
        conn.execute("""
            INSERT INTO fct_orders VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, [
            f"ORD-{i:07d}", f"CUST-{(i % 10) + 1:06d}", f"PROD-{(i % 5) + 1:05d}",
            f"2024-01-{(i % 28) + 1:02d}", "delivered", "web",
            i % 5 + 1, 25.0 + i, (25.0 + i) * (i % 5 + 1) * 0.9,
            ["Electronics", "Clothing", "Home", "Sports", "Books"][i % 5],
            "Sub", "US", "consumer",
            10.0, (25.0 + i) * (i % 5 + 1),
            0.0, True, 3, 1, False, False,
            2024, 1, i % 7, "2024-Q1",
        ])

    # Seed customers
    for i in range(1, 11):
        conn.execute("""
            INSERT INTO dim_customers VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, [
            f"CUST-{i:06d}", f"First{i}", f"Last{i}",
            f"First{i} Last{i}", f"user{i}@example.com", "US",
            "consumer", "2023-01-01",
            i * 5, i * 500.0, 100.0,
            "2024-01-01", "2024-01-28", 3, 0,
            "repeat", "mid_value", True, 10,
        ])

    conn.close()
    return db_path


@pytest.fixture
def mock_cache():
    """Create a mock cache that always returns cache miss."""
    cache = AsyncMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock(return_value=True)
    cache.health_check = AsyncMock(return_value={"status": "healthy", "available": True})
    cache.close = AsyncMock()
    return cache


@pytest.fixture
def client(seed_db, mock_cache):
    """Create a test client with seeded database."""
    from src.services.warehouse import WarehouseService

    app = create_app()

    # Override lifespan-managed state
    app.state.warehouse = WarehouseService(seed_db)
    app.state.cache = mock_cache
    app.state.start_time = 1000000000.0

    with TestClient(app) as c:
        yield c

    app.state.warehouse.close()

"""
Warehouse Service — DuckDB query interface.

All SQL queries are parameterized. Connection is reused across requests.
"""

from typing import Any, Optional
import duckdb


class WarehouseService:
    """
    Query interface for the DuckDB analytical warehouse.

    Args:
        db_path: Path to the DuckDB database file.
    """

    def __init__(self, db_path: str = "data/warehouse.duckdb"):
        self.conn = duckdb.connect(db_path, read_only=True)

    def query(self, sql: str, params: Optional[list] = None) -> list[dict]:
        """
        Execute a parameterized SQL query and return results as dicts.

        Args:
            sql: SQL query string with ? placeholders.
            params: List of parameter values.

        Returns:
            List of row dicts.
        """
        if params:
            result = self.conn.execute(sql, params)
        else:
            result = self.conn.execute(sql)

        columns = [desc[0] for desc in result.description]
        rows = result.fetchall()
        return [dict(zip(columns, row)) for row in rows]

    def query_one(self, sql: str, params: Optional[list] = None) -> Optional[dict]:
        """Execute a query and return the first row or None."""
        results = self.query(sql, params)
        return results[0] if results else None

    def get_daily_revenue(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """Get daily revenue aggregations with optional date filtering."""
        conditions = []
        params = []

        if start_date:
            conditions.append("order_date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("order_date <= ?")
            params.append(end_date)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        # Get total count
        count_sql = f"SELECT COUNT(DISTINCT order_date) FROM fct_orders {where_clause}"
        total = self.conn.execute(count_sql, params).fetchone()[0]

        # Get paginated results
        sql = f"""
            SELECT
                order_date as date,
                ROUND(SUM(net_amount), 2) as total_revenue,
                COUNT(DISTINCT order_id) as order_count,
                ROUND(AVG(net_amount), 2) as avg_order_value,
                MODE(product_category) as top_category
            FROM fct_orders
            {where_clause}
            GROUP BY order_date
            ORDER BY order_date DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = self.query(sql, params)
        return rows, total

    def get_revenue_by_category(self) -> list[dict]:
        """Get revenue breakdown by product category."""
        sql = """
            SELECT
                product_category as category,
                ROUND(SUM(net_amount), 2) as total_revenue,
                COUNT(DISTINCT order_id) as order_count,
                ROUND(AVG(net_amount), 2) as avg_order_value,
                COUNT(DISTINCT customer_id) as unique_customers
            FROM fct_orders
            GROUP BY product_category
            ORDER BY total_revenue DESC
        """
        return self.query(sql)

    def get_orders(
        self,
        status: Optional[str] = None,
        customer_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """Get paginated order list with optional filters."""
        conditions = []
        params = []

        if status:
            conditions.append("order_status = ?")
            params.append(status)
        if customer_id:
            conditions.append("customer_id = ?")
            params.append(customer_id)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        count_sql = f"SELECT COUNT(*) FROM fct_orders {where_clause}"
        total = self.conn.execute(count_sql, params).fetchone()[0]

        sql = f"""
            SELECT
                order_id, customer_id, product_id,
                order_date, order_status, order_channel,
                quantity, unit_price, net_amount,
                product_category, country_code
            FROM fct_orders
            {where_clause}
            ORDER BY order_date DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = self.query(sql, params)
        return rows, total

    def get_order_by_id(self, order_id: str) -> Optional[dict]:
        """Get a single order by ID."""
        sql = "SELECT * FROM fct_orders WHERE order_id = ?"
        return self.query_one(sql, [order_id])

    def get_top_customers(self, limit: int = 20, sort_by: str = "revenue") -> list[dict]:
        """Get top customers by revenue or order count."""
        order_col = "lifetime_revenue" if sort_by == "revenue" else "lifetime_orders"
        sql = f"""
            SELECT
                customer_id, full_name, email, country_code, segment,
                lifetime_orders, lifetime_revenue, avg_order_value,
                purchase_frequency_tier, revenue_tier, is_active_90d
            FROM dim_customers
            WHERE lifetime_orders > 0
            ORDER BY {order_col} DESC
            LIMIT ?
        """
        return self.query(sql, [limit])

    def get_customer_by_id(self, customer_id: str) -> Optional[dict]:
        """Get a single customer profile."""
        sql = "SELECT * FROM dim_customers WHERE customer_id = ?"
        return self.query_one(sql, [customer_id])

    def get_trending_products(self, days: int = 30, limit: int = 20) -> list[dict]:
        """Get trending products by recent sales velocity."""
        sql = """
            SELECT
                product_id, product_category, product_subcategory,
                COUNT(DISTINCT order_id) as recent_orders,
                ROUND(SUM(net_amount), 2) as recent_revenue,
                SUM(quantity) as units_sold
            FROM fct_orders
            WHERE order_date >= CURRENT_DATE - INTERVAL (? || ' days')
            GROUP BY product_id, product_category, product_subcategory
            ORDER BY recent_orders DESC
            LIMIT ?
        """
        return self.query(sql, [str(days), limit])

    def get_table_count(self, table: str) -> int:
        """Get row count for a table (for health checks)."""
        try:
            result = self.conn.execute(f"SELECT COUNT(*) FROM {table}")
            return result.fetchone()[0]
        except Exception:
            return -1

    def close(self):
        self.conn.close()

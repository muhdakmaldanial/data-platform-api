"""Tests for revenue and order API endpoints."""

import pytest


class TestRevenueEndpoints:
    """Test the /api/v1/revenue/* endpoints."""

    def test_daily_revenue_returns_200(self, client):
        response = client.get("/api/v1/revenue/daily")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "pagination" in data
        assert "meta" in data

    def test_daily_revenue_with_date_filter(self, client):
        response = client.get(
            "/api/v1/revenue/daily",
            params={"start_date": "2024-01-01", "end_date": "2024-01-15"},
        )
        assert response.status_code == 200
        for row in response.json()["data"]:
            assert row["date"] >= "2024-01-01"
            assert row["date"] <= "2024-01-15"

    def test_daily_revenue_pagination(self, client):
        response = client.get(
            "/api/v1/revenue/daily",
            params={"page": 1, "per_page": 5},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) <= 5
        assert data["pagination"]["page"] == 1
        assert data["pagination"]["per_page"] == 5

    def test_daily_revenue_includes_meta(self, client):
        response = client.get("/api/v1/revenue/daily")
        meta = response.json()["meta"]
        assert "cached" in meta
        assert "query_time_ms" in meta

    def test_revenue_by_category_returns_200(self, client):
        response = client.get("/api/v1/revenue/by-category")
        assert response.status_code == 200
        data = response.json()["data"]
        assert len(data) > 0
        assert "category" in data[0]
        assert "total_revenue" in data[0]


class TestOrderEndpoints:
    """Test the /api/v1/orders/* endpoints."""

    def test_list_orders_returns_200(self, client):
        response = client.get("/api/v1/orders")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "pagination" in data
        assert data["pagination"]["total"] > 0

    def test_list_orders_with_status_filter(self, client):
        response = client.get("/api/v1/orders", params={"status": "delivered"})
        assert response.status_code == 200
        for order in response.json()["data"]:
            assert order["order_status"] == "delivered"

    def test_list_orders_with_customer_filter(self, client):
        response = client.get("/api/v1/orders", params={"customer_id": "CUST-000001"})
        assert response.status_code == 200
        for order in response.json()["data"]:
            assert order["customer_id"] == "CUST-000001"

    def test_get_order_by_id(self, client):
        response = client.get("/api/v1/orders/ORD-0000001")
        assert response.status_code == 200
        assert response.json()["data"]["order_id"] == "ORD-0000001"

    def test_get_nonexistent_order_returns_404(self, client):
        response = client.get("/api/v1/orders/ORD-9999999")
        assert response.status_code == 404


class TestCustomerEndpoints:
    """Test the /api/v1/customers/* endpoints."""

    def test_top_customers_returns_200(self, client):
        response = client.get("/api/v1/customers/top")
        assert response.status_code == 200
        data = response.json()["data"]
        assert len(data) > 0
        assert "lifetime_revenue" in data[0]

    def test_top_customers_sorted_by_revenue(self, client):
        response = client.get(
            "/api/v1/customers/top",
            params={"sort_by": "revenue", "limit": 5},
        )
        data = response.json()["data"]
        revenues = [c["lifetime_revenue"] for c in data]
        assert revenues == sorted(revenues, reverse=True)

    def test_get_customer_by_id(self, client):
        response = client.get("/api/v1/customers/CUST-000001")
        assert response.status_code == 200
        assert response.json()["data"]["customer_id"] == "CUST-000001"

    def test_get_nonexistent_customer_returns_404(self, client):
        response = client.get("/api/v1/customers/CUST-999999")
        assert response.status_code == 404


class TestHealthEndpoints:
    """Test the health check endpoints."""

    def test_health_returns_200(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "components" in data
        assert "warehouse" in data["components"]

    def test_readiness_probe(self, client):
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 200
        assert response.json()["ready"] is True


class TestResponseHeaders:
    """Test that middleware adds expected headers."""

    def test_request_id_header(self, client):
        response = client.get("/api/v1/health")
        assert "X-Request-ID" in response.headers

    def test_response_time_header(self, client):
        response = client.get("/api/v1/health")
        assert "X-Response-Time-Ms" in response.headers

    def test_rate_limit_headers(self, client):
        response = client.get("/api/v1/revenue/daily")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers

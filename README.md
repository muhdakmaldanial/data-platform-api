# Data Platform API

**A production-grade analytics API that serves data warehouse metrics through RESTful endpoints — with caching, rate limiting, pagination, health checks, and OpenAPI documentation.**

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![DuckDB](https://img.shields.io/badge/DuckDB-Warehouse-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org)
[![Redis](https://img.shields.io/badge/Redis-Cache-DC382D?logo=redis&logoColor=white)](https://redis.io)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## Why This Project?

Data engineers don't just build pipelines — they need to **serve** data to downstream consumers. This project demonstrates building a reliable API layer on top of a warehouse, which is increasingly expected in modern data platform teams.

---

## Architecture

```
┌──────────────┐     ┌──────────────────┐     ┌──────────────┐
│  API Clients │────▶│  FastAPI          │────▶│   DuckDB     │
│  (BI, Apps)  │     │  (+ middleware)   │     │  (Warehouse) │
└──────────────┘     └────────┬─────────┘     └──────────────┘
                              │
                     ┌────────▼─────────┐
                     │     Redis        │
                     │  (Query Cache)   │
                     └──────────────────┘

Middleware Stack:
  ├── Rate Limiter (token bucket per API key)
  ├── Request Logger (structured JSON logs)
  ├── Cache Layer (Redis with TTL per endpoint)
  └── Error Handler (standardized error responses)
```

---

## What This Project Demonstrates

| Skill | How It's Shown |
|-------|---------------|
| **API Design** | RESTful resource naming, versioning, HATEOAS links |
| **Query Optimization** | Parameterized queries, connection pooling, query result caching |
| **Caching Strategy** | Redis with per-endpoint TTLs, cache invalidation on data refresh |
| **Rate Limiting** | Token bucket algorithm per API key with configurable limits |
| **Pagination** | Cursor-based and offset pagination for large result sets |
| **Observability** | Structured logging, request tracing, latency histograms |
| **Testing** | pytest with TestClient, fixture-based DB setup, 90%+ coverage |
| **Documentation** | Auto-generated OpenAPI/Swagger docs |
| **Infrastructure** | Docker Compose with FastAPI, Redis, and seed data |

---

## Quick Start

```bash
# Clone the repo
git clone https://github.com/muhdakmaldanial/data-platform-api.git
cd data-platform-api

# Start all services
docker compose up -d

# Seed the warehouse with sample data
python scripts/seed_warehouse.py

# API is live at:
open http://localhost:8000/docs     # Swagger UI
open http://localhost:8000/redoc    # ReDoc

# Run tests
python -m pytest tests/ -v --tb=short
```

---

## API Endpoints

### Revenue & Orders

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/revenue/daily` | Daily revenue with optional date range filter |
| `GET` | `/api/v1/revenue/by-category` | Revenue breakdown by product category |
| `GET` | `/api/v1/orders` | Paginated order list with filters |
| `GET` | `/api/v1/orders/{order_id}` | Single order detail with line items |
| `GET` | `/api/v1/orders/summary` | Aggregated order metrics |

### Customers

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/customers` | Paginated customer list with segment filter |
| `GET` | `/api/v1/customers/{customer_id}` | Customer profile with lifetime metrics |
| `GET` | `/api/v1/customers/top` | Top customers by revenue or order count |
| `GET` | `/api/v1/customers/cohorts` | Monthly cohort retention analysis |

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/products` | Product catalog with category filter |
| `GET` | `/api/v1/products/{product_id}` | Product detail with sales metrics |
| `GET` | `/api/v1/products/trending` | Trending products by sales velocity |

### Platform

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | Health check (DB connectivity, cache, uptime) |
| `GET` | `/api/v1/health/ready` | Readiness probe for k8s |
| `GET` | `/api/v1/metrics` | API usage metrics (request count, latency p50/p95/p99) |

---

## Example Request & Response

```bash
curl "http://localhost:8000/api/v1/revenue/daily?start_date=2024-01-01&end_date=2024-01-31"
```

```json
{
  "data": [
    {
      "date": "2024-01-01",
      "total_revenue": 12450.75,
      "order_count": 142,
      "avg_order_value": 87.68,
      "top_category": "Electronics"
    },
    {
      "date": "2024-01-02",
      "total_revenue": 15230.50,
      "order_count": 168,
      "avg_order_value": 90.66,
      "top_category": "Clothing"
    }
  ],
  "pagination": {
    "total": 31,
    "page": 1,
    "per_page": 50,
    "has_next": false
  },
  "meta": {
    "cached": true,
    "cache_ttl_seconds": 300,
    "query_time_ms": 12,
    "request_id": "req-a1b2c3d4"
  }
}
```

---

## Project Structure

```
data-platform-api/
├── src/
│   ├── main.py                    # FastAPI app factory
│   ├── config.py                  # Settings with env var support
│   ├── routers/
│   │   ├── revenue.py             # Revenue endpoints
│   │   ├── orders.py              # Order endpoints
│   │   ├── customers.py           # Customer endpoints
│   │   ├── products.py            # Product endpoints
│   │   └── health.py              # Health + metrics endpoints
│   ├── services/
│   │   ├── warehouse.py           # DuckDB query service
│   │   └── cache.py               # Redis cache service
│   ├── models/
│   │   ├── requests.py            # Pydantic request models
│   │   └── responses.py           # Pydantic response models
│   └── middleware/
│       ├── rate_limiter.py        # Token bucket rate limiter
│       ├── request_logger.py      # Structured request logging
│       └── error_handler.py       # Standardized error responses
├── config/
│   └── settings.yml               # App configuration
├── tests/
│   ├── conftest.py                # Shared fixtures
│   ├── test_revenue.py
│   ├── test_orders.py
│   ├── test_customers.py
│   ├── test_rate_limiter.py
│   └── test_cache.py
├── scripts/
│   └── seed_warehouse.py          # Generate + load sample data
├── docker/
│   └── Dockerfile
├── docs/
│   └── api_design.md
├── .github/workflows/
│   └── ci.yml
├── docker-compose.yml
├── requirements.txt
├── Makefile
└── README.md
```

---

## Caching Strategy

| Endpoint Pattern | TTL | Invalidation |
|-----------------|-----|-------------|
| `/revenue/daily` | 5 min | On pipeline completion webhook |
| `/revenue/by-category` | 5 min | On pipeline completion webhook |
| `/orders` (list) | 2 min | On new order insert |
| `/orders/{id}` (detail) | 10 min | On order status change |
| `/customers/top` | 15 min | On daily pipeline run |
| `/products/trending` | 5 min | On hourly recalculation |

Cache keys include query parameters to ensure filtered results are cached separately.

---

## Rate Limiting

Uses a **token bucket** algorithm per API key:

| Tier | Requests/min | Burst |
|------|-------------|-------|
| Free | 60 | 10 |
| Standard | 300 | 50 |
| Premium | 1000 | 200 |

Rate limit headers are included in every response:
```
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 298
X-RateLimit-Reset: 1706140800
```

---

## Makefile Commands

```bash
make up          # Start Docker services
make down        # Stop Docker services
make seed        # Seed warehouse with sample data
make test        # Run pytest suite
make lint        # Run ruff linter
make docs        # Open Swagger UI
make ci          # Full CI pipeline
```

---

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| Framework | FastAPI 0.109 | Async, auto-docs, Pydantic validation |
| Database | DuckDB 0.10 | Embedded OLAP, zero infrastructure |
| Cache | Redis 7 | Low-latency key-value caching |
| Validation | Pydantic v2 | Type-safe request/response models |
| Testing | pytest + httpx | Async test client with fixtures |
| Infrastructure | Docker Compose | One-command local setup |

---

## License

MIT License. See [LICENSE](LICENSE) for details.

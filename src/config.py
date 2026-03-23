"""
Application settings loaded from environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    # Warehouse
    warehouse_path: str = os.getenv("WAREHOUSE_PATH", "data/warehouse.duckdb")

    # Redis
    redis_host: str = os.getenv("REDIS_HOST", "localhost")
    redis_port: int = int(os.getenv("REDIS_PORT", "6379"))

    # Rate limiting
    rate_limit_rpm: int = int(os.getenv("RATE_LIMIT_RPM", "300"))
    rate_limit_burst: int = int(os.getenv("RATE_LIMIT_BURST", "50"))

    # CORS
    cors_origins: list[str] = field(default_factory=lambda: ["*"])

    # Cache TTLs (seconds)
    cache_ttl_revenue: int = 300
    cache_ttl_orders_list: int = 120
    cache_ttl_orders_detail: int = 600
    cache_ttl_customers_top: int = 900
    cache_ttl_products_trending: int = 300


settings = Settings()

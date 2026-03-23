"""Product endpoints — catalog and trending products."""

import time
from fastapi import APIRouter, Query, Request
from src.config import settings
from src.services.cache import CacheService

router = APIRouter()


@router.get("/trending")
async def get_trending_products(
    request: Request,
    days: int = Query(30, ge=1, le=365, description="Lookback window in days"),
    limit: int = Query(20, ge=1, le=100),
):
    """Get trending products by recent sales velocity."""
    warehouse = request.app.state.warehouse
    cache: CacheService = request.app.state.cache

    cache_key = CacheService.make_key("products:trending", days=days, limit=limit)
    cached = await cache.get(cache_key)
    if cached:
        cached["meta"]["cached"] = True
        return cached

    query_start = time.time()
    rows = warehouse.get_trending_products(days=days, limit=limit)
    query_ms = round((time.time() - query_start) * 1000, 1)

    response = {
        "data": rows,
        "meta": {
            "cached": False,
            "lookback_days": days,
            "query_time_ms": query_ms,
            "request_id": getattr(request.state, "request_id", ""),
        },
    }

    await cache.set(cache_key, response, ttl_seconds=settings.cache_ttl_products_trending)
    return response

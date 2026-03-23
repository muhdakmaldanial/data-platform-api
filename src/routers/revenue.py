"""Revenue endpoints — daily revenue and category breakdown."""

import time
from typing import Optional

from fastapi import APIRouter, Query, Request

from src.config import settings
from src.services.cache import CacheService

router = APIRouter()


@router.get("/daily")
async def get_daily_revenue(
    request: Request,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=200, description="Results per page"),
):
    """
    Get daily revenue aggregations.

    Returns total revenue, order count, and average order value per day.
    Results are cached for 5 minutes.
    """
    cache: CacheService = request.app.state.cache
    warehouse = request.app.state.warehouse

    # Check cache
    cache_key = CacheService.make_key(
        "revenue:daily",
        start_date=start_date, end_date=end_date, page=page, per_page=per_page,
    )
    cached = await cache.get(cache_key)
    if cached:
        cached["meta"]["cached"] = True
        return cached

    # Query warehouse
    query_start = time.time()
    offset = (page - 1) * per_page
    rows, total = warehouse.get_daily_revenue(
        start_date=start_date,
        end_date=end_date,
        limit=per_page,
        offset=offset,
    )
    query_ms = round((time.time() - query_start) * 1000, 1)

    response = {
        "data": rows,
        "pagination": {
            "total": total,
            "page": page,
            "per_page": per_page,
            "has_next": offset + per_page < total,
        },
        "meta": {
            "cached": False,
            "cache_ttl_seconds": settings.cache_ttl_revenue,
            "query_time_ms": query_ms,
            "request_id": getattr(request.state, "request_id", ""),
        },
    }

    # Cache the result
    await cache.set(cache_key, response, ttl_seconds=settings.cache_ttl_revenue)
    return response


@router.get("/by-category")
async def get_revenue_by_category(request: Request):
    """
    Get revenue breakdown by product category.

    Returns total revenue, order count, and unique customers per category.
    """
    cache: CacheService = request.app.state.cache
    warehouse = request.app.state.warehouse

    cache_key = CacheService.make_key("revenue:by-category")
    cached = await cache.get(cache_key)
    if cached:
        cached["meta"]["cached"] = True
        return cached

    query_start = time.time()
    rows = warehouse.get_revenue_by_category()
    query_ms = round((time.time() - query_start) * 1000, 1)

    response = {
        "data": rows,
        "meta": {
            "cached": False,
            "query_time_ms": query_ms,
            "request_id": getattr(request.state, "request_id", ""),
        },
    }

    await cache.set(cache_key, response, ttl_seconds=settings.cache_ttl_revenue)
    return response

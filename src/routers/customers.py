"""Customer endpoints — list, detail, top customers, and cohorts."""

import time
from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query, Request

from src.config import settings
from src.services.cache import CacheService

router = APIRouter()


@router.get("/top")
async def get_top_customers(
    request: Request,
    sort_by: str = Query("revenue", enum=["revenue", "orders"]),
    limit: int = Query(20, ge=1, le=100),
):
    """Get top customers ranked by revenue or order count."""
    warehouse = request.app.state.warehouse
    cache: CacheService = request.app.state.cache

    cache_key = CacheService.make_key("customers:top", sort_by=sort_by, limit=limit)
    cached = await cache.get(cache_key)
    if cached:
        cached["meta"]["cached"] = True
        return cached

    query_start = time.time()
    rows = warehouse.get_top_customers(limit=limit, sort_by=sort_by)
    query_ms = round((time.time() - query_start) * 1000, 1)

    response = {
        "data": rows,
        "meta": {
            "cached": False,
            "sort_by": sort_by,
            "query_time_ms": query_ms,
            "request_id": getattr(request.state, "request_id", ""),
        },
    }

    await cache.set(cache_key, response, ttl_seconds=settings.cache_ttl_customers_top)
    return response


@router.get("/{customer_id}")
async def get_customer(request: Request, customer_id: str = Path(...)):
    """Get customer profile with lifetime metrics."""
    warehouse = request.app.state.warehouse

    row = warehouse.get_customer_by_id(customer_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")

    return {"data": row}

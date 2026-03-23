"""Order endpoints — list, detail, and summary."""

import time
from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query, Request

from src.config import settings
from src.services.cache import CacheService

router = APIRouter()


@router.get("")
async def list_orders(
    request: Request,
    status: Optional[str] = Query(None, description="Filter by order status"),
    customer_id: Optional[str] = Query(None, description="Filter by customer ID"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
):
    """Get paginated order list with optional filters."""
    warehouse = request.app.state.warehouse
    cache: CacheService = request.app.state.cache

    cache_key = CacheService.make_key(
        "orders:list", status=status, customer_id=customer_id,
        page=page, per_page=per_page,
    )
    cached = await cache.get(cache_key)
    if cached:
        cached["meta"]["cached"] = True
        return cached

    query_start = time.time()
    offset = (page - 1) * per_page
    rows, total = warehouse.get_orders(
        status=status, customer_id=customer_id,
        limit=per_page, offset=offset,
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
            "query_time_ms": query_ms,
            "request_id": getattr(request.state, "request_id", ""),
        },
    }

    await cache.set(cache_key, response, ttl_seconds=settings.cache_ttl_orders_list)
    return response


@router.get("/{order_id}")
async def get_order(request: Request, order_id: str = Path(...)):
    """Get a single order by ID."""
    warehouse = request.app.state.warehouse
    cache: CacheService = request.app.state.cache

    cache_key = CacheService.make_key("orders:detail", order_id=order_id)
    cached = await cache.get(cache_key)
    if cached:
        return cached

    row = warehouse.get_order_by_id(order_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")

    response = {"data": row}
    await cache.set(cache_key, response, ttl_seconds=settings.cache_ttl_orders_detail)
    return response

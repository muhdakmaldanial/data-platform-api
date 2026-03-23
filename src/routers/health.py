"""Health and metrics endpoints."""

import time
from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/health")
async def health_check(request: Request):
    """Full health check — DB connectivity, cache status, uptime."""
    warehouse = request.app.state.warehouse
    cache = request.app.state.cache
    uptime = time.time() - request.app.state.start_time

    db_status = "healthy"
    try:
        count = warehouse.get_table_count("fct_orders")
        db_rows = count
    except Exception as e:
        db_status = f"unhealthy: {e}"
        db_rows = -1

    cache_status = await cache.health_check()

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "uptime_seconds": round(uptime, 1),
        "components": {
            "warehouse": {"status": db_status, "fct_orders_rows": db_rows},
            "cache": cache_status,
        },
    }


@router.get("/health/ready")
async def readiness_probe(request: Request):
    """Kubernetes readiness probe — lightweight DB check."""
    try:
        request.app.state.warehouse.get_table_count("fct_orders")
        return {"ready": True}
    except Exception:
        return {"ready": False}

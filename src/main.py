"""
Data Platform API — FastAPI Application Factory

Creates and configures the FastAPI app with all routers,
middleware, and lifecycle handlers.
"""

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.config import settings
from src.routers import revenue, orders, customers, products, health
from src.services.warehouse import WarehouseService
from src.services.cache import CacheService
from src.middleware.rate_limiter import RateLimiterMiddleware
from src.middleware.request_logger import RequestLoggerMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle handler."""
    # Startup
    app.state.warehouse = WarehouseService(settings.warehouse_path)
    app.state.cache = CacheService(
        host=settings.redis_host,
        port=settings.redis_port,
    )
    app.state.start_time = time.time()
    print(f"API started | warehouse={settings.warehouse_path}")
    yield
    # Shutdown
    app.state.warehouse.close()
    await app.state.cache.close()
    print("API shutdown complete.")


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""

    app = FastAPI(
        title="Data Platform API",
        description="Analytics API serving warehouse data with caching and rate limiting.",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # --- Middleware (executed bottom-to-top) ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggerMiddleware)
    app.add_middleware(
        RateLimiterMiddleware,
        requests_per_minute=settings.rate_limit_rpm,
        burst=settings.rate_limit_burst,
    )

    # --- Request ID injection ---
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        request.state.request_id = request_id
        request.state.start_time = time.time()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        latency = (time.time() - request.state.start_time) * 1000
        response.headers["X-Response-Time-Ms"] = f"{latency:.1f}"
        return response

    # --- Global error handler ---
    @app.exception_handler(Exception)
    async def global_error_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", "unknown")
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred.",
                "request_id": request_id,
            },
        )

    # --- Routers ---
    app.include_router(health.router, prefix="/api/v1", tags=["Health"])
    app.include_router(revenue.router, prefix="/api/v1/revenue", tags=["Revenue"])
    app.include_router(orders.router, prefix="/api/v1/orders", tags=["Orders"])
    app.include_router(customers.router, prefix="/api/v1/customers", tags=["Customers"])
    app.include_router(products.router, prefix="/api/v1/products", tags=["Products"])

    return app


app = create_app()

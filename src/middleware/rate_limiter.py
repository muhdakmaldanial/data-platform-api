"""
Token Bucket Rate Limiter Middleware.

Limits requests per client IP with configurable rate and burst capacity.
"""

import time
from collections import defaultdict
from dataclasses import dataclass, field

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


@dataclass
class TokenBucket:
    """Token bucket for a single client."""
    tokens: float
    max_tokens: float
    refill_rate: float  # tokens per second
    last_refill: float = field(default_factory=time.time)

    def consume(self) -> bool:
        """Try to consume a token. Returns True if allowed."""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.max_tokens, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

    @property
    def remaining(self) -> int:
        return int(self.tokens)


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """
    Per-client rate limiter using the token bucket algorithm.

    Args:
        app: The ASGI application.
        requests_per_minute: Sustained request rate.
        burst: Maximum burst capacity above the sustained rate.
    """

    def __init__(self, app, requests_per_minute: int = 300, burst: int = 50):
        super().__init__(app)
        self.rpm = requests_per_minute
        self.burst = burst
        self.refill_rate = requests_per_minute / 60.0
        self._buckets: dict[str, TokenBucket] = defaultdict(
            lambda: TokenBucket(
                tokens=float(burst),
                max_tokens=float(burst),
                refill_rate=self.refill_rate,
            )
        )

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path.startswith("/api/v1/health"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        bucket = self._buckets[client_ip]

        if not bucket.consume():
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "message": f"Rate limit of {self.rpm} requests/minute exceeded.",
                    "retry_after_seconds": round(1.0 / self.refill_rate, 1),
                },
                headers={
                    "Retry-After": str(round(1.0 / self.refill_rate)),
                    "X-RateLimit-Limit": str(self.rpm),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.rpm)
        response.headers["X-RateLimit-Remaining"] = str(bucket.remaining)
        return response

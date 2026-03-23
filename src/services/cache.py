"""
Cache Service — Redis-backed query result caching.

Features:
    - Per-endpoint TTLs
    - Cache keys include query params for filtered results
    - Graceful degradation when Redis is unavailable
"""

import hashlib
import json
from typing import Any, Optional

import redis.asyncio as redis


class CacheService:
    """
    Async Redis cache with graceful fallback.

    If Redis is unavailable, all operations return None (cache miss)
    so the API continues to function without caching.
    """

    def __init__(self, host: str = "localhost", port: int = 6379):
        self.client = redis.Redis(host=host, port=port, decode_responses=True)
        self._available = True

    @staticmethod
    def make_key(prefix: str, **params) -> str:
        """
        Generate a cache key from endpoint prefix and query parameters.

        Args:
            prefix: Endpoint identifier (e.g., "revenue:daily").
            **params: Query parameters to include in the key.

        Returns:
            A deterministic cache key string.
        """
        param_str = json.dumps(params, sort_keys=True, default=str)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()[:12]
        return f"api:{prefix}:{param_hash}"

    async def get(self, key: str) -> Optional[Any]:
        """Get a cached value. Returns None on miss or Redis failure."""
        try:
            value = await self.client.get(key)
            if value:
                return json.loads(value)
            return None
        except (redis.ConnectionError, redis.TimeoutError):
            self._available = False
            return None

    async def set(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        """Cache a value with TTL. Returns False on failure."""
        try:
            serialized = json.dumps(value, default=str)
            await self.client.setex(key, ttl_seconds, serialized)
            self._available = True
            return True
        except (redis.ConnectionError, redis.TimeoutError):
            self._available = False
            return False

    async def delete(self, key: str) -> bool:
        """Delete a cached key."""
        try:
            await self.client.delete(key)
            return True
        except (redis.ConnectionError, redis.TimeoutError):
            return False

    async def invalidate_prefix(self, prefix: str) -> int:
        """Delete all keys matching a prefix pattern."""
        try:
            keys = []
            async for key in self.client.scan_iter(f"api:{prefix}:*"):
                keys.append(key)
            if keys:
                await self.client.delete(*keys)
            return len(keys)
        except (redis.ConnectionError, redis.TimeoutError):
            return 0

    async def health_check(self) -> dict:
        """Check Redis connectivity."""
        try:
            await self.client.ping()
            return {"status": "healthy", "available": True}
        except Exception as e:
            return {"status": "unhealthy", "available": False, "error": str(e)}

    async def close(self):
        await self.client.close()

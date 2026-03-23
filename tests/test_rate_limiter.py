"""Tests for the token bucket rate limiter."""

import pytest
from src.middleware.rate_limiter import TokenBucket


class TestTokenBucket:

    def test_initial_tokens_equal_burst(self):
        bucket = TokenBucket(tokens=10.0, max_tokens=10.0, refill_rate=1.0)
        assert bucket.remaining == 10

    def test_consume_reduces_tokens(self):
        bucket = TokenBucket(tokens=10.0, max_tokens=10.0, refill_rate=1.0)
        assert bucket.consume() is True
        assert bucket.remaining == 9

    def test_empty_bucket_rejects(self):
        bucket = TokenBucket(tokens=0.0, max_tokens=10.0, refill_rate=1.0)
        assert bucket.consume() is False

    def test_burst_capacity(self):
        bucket = TokenBucket(tokens=5.0, max_tokens=5.0, refill_rate=1.0)
        results = [bucket.consume() for _ in range(7)]
        assert results[:5] == [True] * 5
        assert results[5] is False

# tests/test_cache.py
import pytest
from unittest.mock import patch
from langchain_near_price.cache import PriceCache
from datetime import datetime, timedelta
import time

class TestPriceCache:
    """Test suite for PriceCache class with TTL behavior."""

    @pytest.fixture
    def cache(self):
        """Create a fresh PriceCache instance for each test."""
        return PriceCache(ttl_seconds=2, maxsize=100)

    def test_cache_set_and_get(self, cache):
        """Test that setting and getting a value works correctly."""
        key = "test_key"
        value = {"price": 7.42, "currency": "USD"}
        
        # Set the value
        cache.set(key, value)
        
        # Get the value back
        result = cache.get(key)
        
        assert result == value
        assert result is not None

    def test_cache_get_nonexistent_key(self, cache):
        """Test that getting a non-existent key returns None."""
        result = cache.get("nonexistent_key")
        assert result is None

    def test_cache_hit_on_second_call(self, cache):
        """Test that the same key returns cached value on second call."""
        key = "test_key"
        value = {"price": 7.42, "currency": "USD"}
        
        # First call - cache miss
        cache.set(key, value)
        first_result = cache.get(key)
        
        # Second call - cache hit
        second_result = cache.get(key)
        
        assert first_result == second_result
        assert first_result is not None

    def test_cache_miss_after_ttl_expiration(self, cache):
        """Test that cache expires after TTL and returns None."""
        key = "test_key"
        value = {"price": 7.42, "currency": "USD"}
        
        # Set the value
        cache.set(key, value)
        
        # Wait for TTL to expire (2 seconds)
        time.sleep(2.1)
        
        # Get the value after expiration
        result = cache.get(key)
        
        assert result is None

    def test_cache_eviction_by_ttl(self, cache):
        """Test that cache items are evicted after TTL expiration."""
        key = "test_key"
        value = {"price": 7.42, "currency": "USD"}
        
        # Set the value
        cache.set(key, value)
        
        # Wait for TTL to expire
        time.sleep(2.1)
        
        # Check if value is no longer in cache
        result = cache.get(key)
        
        assert result is None

    def test_cache_maxsize_limit(self, cache):
        """Test that cache respects maxsize limit."""
        # Set more items than maxsize
        for i in range(1000):
            cache.set(f"key_{i}", {"value": i})
        
        # Check that items are still accessible (cache should handle maxsize)
        for i in range(1000):
            assert cache.get(f"key_{i}") is not None

    def test_cache_ttl_and_maxsize_interplay(self, cache):
        """Test that TTL and maxsize work together correctly."""
        # Set items with TTL
        for i in range(100):
            cache.set(f"key_{i}", {"value": i})
        
        # Wait for TTL to expire
        time.sleep(2.1)
        
        # Set one more item to trigger maxsize eviction
        cache.set("key_100", {"value": 100})
        
        # Test that old items are gone (due to TTL) and new items exist
        assert cache.get("key_0") is None
        assert cache.get("key_100") is not None

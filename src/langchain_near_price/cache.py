# langchain_near_price/cache.py
from typing import Any, Optional
import cachetools
from datetime import datetime, timedelta

class PriceCache:
    """
    In-memory TTL cache for NEAR price data with configurable TTL and maxsize.
    Uses cachetools.TTLCache for time-based expiration.
    """
    
    def __init__(self, ttl_seconds: int = 15, maxsize: int = 1000) -> None:
        """
        Initialize the cache with specified TTL and maxsize.
        
        Args:
            ttl_seconds: Time-to-live in seconds (default: 15)
            maxsize: Maximum number of items in cache (default: 1000)
        """
        self.cache = cachetools.TTLCache(maxsize=maxsize, ttl=ttl_seconds)
    
    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve an item from the cache by key.
        
        Args:
            key: Cache key to retrieve
            
        Returns:
            Cached value if found and not expired, otherwise None
        """
        try:
            return self.cache.get(key)
        except Exception:
            return None
    
    def set(self, key: str, value: Any) -> None:
        """
        Store an item in the cache with the specified key.
        
        Args:
            key: Cache key
            value: Value to store
        """
        try:
            self.cache[key] = value
        except Exception as e:
            raise RuntimeError(f"Failed to set cache item {key}: {e}")

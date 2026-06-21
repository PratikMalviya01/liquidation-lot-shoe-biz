# backend/services/cache_manager.py
"""
Redis Cache Manager
Handles caching of price data with 24-hour TTL
Graceful fallback if Redis is unavailable
"""

import json
import logging
from typing import Optional, Dict, Any
from datetime import timedelta
import os

logger = logging.getLogger("CacheManager")

# Global Redis client (initialized once)
_redis_client = None
_redis_available = False


def initialize_redis():
    """
    Initialize Redis connection
    Uses environment variable REDIS_URL or defaults to localhost
    Falls back gracefully if Redis is not available
    """
    global _redis_client, _redis_available

    if _redis_client is not None:
        return _redis_available

    try:
        import redis
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")

        logger.info(f"🔗 Connecting to Redis: {redis_url}")

        _redis_client = redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )

        # Test connection
        _redis_client.ping()
        _redis_available = True

        logger.info("✅ Redis connection established")

    except ImportError:
        logger.warning("⚠️ redis-py not installed. Caching disabled.")
        logger.warning("   Install with: pip install redis")
        _redis_available = False

    except Exception as e:
        logger.warning(f"⚠️ Redis connection failed: {e}")
        logger.warning("   Continuing without cache. Install Redis or use Upstash.")
        _redis_available = False

    return _redis_available


def get_cached_prices(cache_key: str) -> Optional[Dict]:
    """
    Get cached price data from Redis

    Args:
        cache_key: Cache key (e.g., "prices:nike_air_force_1")

    Returns:
        Cached data dict, or None if cache miss or Redis unavailable
    """
    if not _redis_available:
        return None

    try:
        cached_data = _redis_client.get(cache_key)

        if cached_data:
            logger.info(f"✅ Cache HIT: {cache_key}")
            return json.loads(cached_data)
        else:
            logger.info(f"⏭️ Cache MISS: {cache_key}")
            return None

    except Exception as e:
        logger.error(f"❌ Cache read error: {e}")
        return None


def set_cached_prices(cache_key: str, data: Dict, ttl_hours: int = 24) -> bool:
    """
    Store price data in Redis with TTL

    Args:
        cache_key: Cache key
        data: Data to cache (will be JSON serialized)
        ttl_hours: Time-to-live in hours (default: 24)

    Returns:
        True if cached successfully, False otherwise
    """
    if not _redis_available:
        return False

    try:
        # Convert to JSON
        json_data = json.dumps(data, default=str)  # default=str handles datetime

        # Set with expiry (TTL in seconds)
        ttl_seconds = ttl_hours * 3600
        _redis_client.setex(cache_key, ttl_seconds, json_data)

        logger.info(f"✅ Cache SET: {cache_key} (TTL: {ttl_hours}h)")
        return True

    except Exception as e:
        logger.error(f"❌ Cache write error: {e}")
        return False


def delete_cached_prices(cache_key: str) -> bool:
    """
    Delete cached data (useful for invalidation)

    Args:
        cache_key: Cache key to delete

    Returns:
        True if deleted, False otherwise
    """
    if not _redis_available:
        return False

    try:
        _redis_client.delete(cache_key)
        logger.info(f"🗑️ Cache DELETE: {cache_key}")
        return True

    except Exception as e:
        logger.error(f"❌ Cache delete error: {e}")
        return False


def get_cache_key(brand: str, model: str, style_code: Optional[str] = None) -> str:
    """
    Generate cache key from sneaker info

    Args:
        brand: Sneaker brand
        model: Sneaker model
        style_code: Optional style code

    Returns:
        Cache key string (e.g., "prices:nike_air_force_1_dd1503101")
    """
    # Normalize to lowercase and remove spaces
    brand_clean = brand.lower().replace(" ", "_")
    model_clean = model.lower().replace(" ", "_")

    if style_code:
        style_clean = style_code.lower().replace("-", "").replace(" ", "")
        return f"prices:{brand_clean}_{model_clean}_{style_clean}"
    else:
        return f"prices:{brand_clean}_{model_clean}"


def get_cache_stats() -> Dict[str, Any]:
    """
    Get cache statistics (for monitoring)

    Returns:
        Dict with cache stats (keys count, memory usage, etc.)
    """
    if not _redis_available:
        return {
            "available": False,
            "message": "Redis not available"
        }

    try:
        info = _redis_client.info("stats")
        memory = _redis_client.info("memory")

        return {
            "available": True,
            "total_keys": _redis_client.dbsize(),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": round(
                info.get("keyspace_hits", 0) / max(info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0), 1) * 100,
                2
            ),
            "memory_used_mb": round(memory.get("used_memory", 0) / 1024 / 1024, 2),
        }

    except Exception as e:
        logger.error(f"❌ Cache stats error: {e}")
        return {
            "available": False,
            "error": str(e)
        }


# Initialize Redis on module import
initialize_redis()


def test_cache():
    """Test function for cache manager"""
    print("\n" + "="*60)
    print("Testing Redis Cache Manager")
    print("="*60 + "\n")

    # Test cache key generation
    print("Test 1: Cache Key Generation")
    print("-" * 60)
    key1 = get_cache_key("Nike", "Air Force 1", "DD1503-101")
    print(f"Key 1: {key1}")

    key2 = get_cache_key("Adidas", "Ultraboost")
    print(f"Key 2: {key2}")

    # Test cache set/get
    print("\nTest 2: Cache Set/Get")
    print("-" * 60)
    test_data = {
        "brand": "Nike",
        "model": "Air Force 1",
        "price": 4999,
        "timestamp": "2026-06-02T10:00:00"
    }

    cache_key = "test:nike_af1"
    print(f"Setting cache: {cache_key}")
    success = set_cached_prices(cache_key, test_data, ttl_hours=1)
    print(f"Result: {'✅ Success' if success else '❌ Failed'}")

    print(f"\nGetting cache: {cache_key}")
    cached = get_cached_prices(cache_key)
    if cached:
        print(f"✅ Retrieved: {cached}")
    else:
        print("❌ Cache miss")

    # Test cache miss
    print("\nTest 3: Cache Miss")
    print("-" * 60)
    cached = get_cached_prices("nonexistent:key")
    print(f"Result: {'❌ Cache miss (expected)' if not cached else '⚠️ Unexpected hit'}")

    # Test cache stats
    print("\nTest 4: Cache Statistics")
    print("-" * 60)
    stats = get_cache_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")

    # Cleanup
    if _redis_available:
        delete_cached_prices(cache_key)
        print("\n🧹 Test cache cleaned up")

    print("\n" + "="*60)


if __name__ == "__main__":
    test_cache()
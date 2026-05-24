#app/utils/redis/redis.py
from __future__ import annotations

import json
import time
from typing import Any, Optional

import redis.asyncio as redis

from app.config import settings

SELLING_PARTNER_ID_TTL = 86400  # 24 hours

# Global Redis client - initialized at startup
redis_client: Optional[redis.Redis] = None


async def init_redis() -> Optional[redis.Redis]:
    """Initialize Redis connection pool."""
    global redis_client

    if redis_client is not None:
        return redis_client

    try:
        redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"
        if settings.REDIS_PASSWORD:
            redis_url = (
                f"redis://:{settings.REDIS_PASSWORD}@"
                f"{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"
            )

        redis_client = redis.from_url(
            redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
            socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
            retry_on_timeout=True,
        )

        await redis_client.ping()
        print("Redis connected successfully")

        await _test_redis_operations()
        return redis_client

    except Exception as exc:
        print(f"Redis connection failed: {exc}")
        print("App will continue without cache")
        redis_client = None
        return None


async def get_redis_client() -> Optional[redis.Redis]:
    """Get or create Redis client (lazy initialization)."""
    global redis_client

    if redis_client is None:
        print("Redis client was None, initializing now...")
        await init_redis()

    return redis_client


async def _test_redis_operations():
    """Test basic Redis operations to ensure it's working."""
    if not redis_client:
        return

    try:
        test_key = f"health_check:{int(time.time())}"
        test_value = "test_data_123"

        await redis_client.setex(test_key, 10, test_value)
        print("Redis SET test passed")

        result = await redis_client.get(test_key)
        if result == test_value:
            print(f"Redis GET test passed (value: {result})")
        else:
            print(
                f"Redis GET test failed (expected: {test_value}, got: {result})"
            )

        test_json_key = f"health_check_json:{int(time.time())}"
        test_json_data = {"user_id": 123, "timestamp": int(time.time())}
        json_str = json.dumps(test_json_data)

        await redis_client.setex(test_json_key, 10, json_str)
        json_result = await redis_client.get(test_json_key)

        if json_result is None:
            raise Exception("Redis JSON GET returned None")

        parsed_result = json.loads(json_result)
        if parsed_result == test_json_data:
            print("Redis JSON test passed")
        else:
            print("Redis JSON test failed")

        await redis_client.delete(test_key, test_json_key)
        print("Redis DELETE test passed")

        info = await redis_client.info("server")
        print(f"Redis version: {info.get('redis_version', 'unknown')}")
        print(f"Redis mode: {info.get('redis_mode', 'unknown')}")

        memory_info = await redis_client.info("memory")
        used_memory_mb = memory_info.get("used_memory", 0) / (1024 * 1024)
        print(f"Redis memory used: {used_memory_mb:.2f} MB")

        print("All Redis health checks passed")

    except Exception as exc:
        print(f"Redis health check failed: {exc}")
        raise


async def close_redis():
    """Close Redis connection."""
    global redis_client
    if redis_client:
        close_method = getattr(redis_client, "aclose", None)
        if close_method is not None:
            await close_method()
        else:
            await redis_client.close()
        redis_client = None
        print("Redis connection closed")


async def get_cache(key: str) -> Optional[str]:
    """Get value from cache with error handling."""
    client = await get_redis_client()
    if not client:
        return None

    try:
        return await client.get(key)
    except Exception as exc:
        print(f"Redis GET error for key {key}: {exc}")
        return None


async def set_cache(key: str, value: str, ttl: int) -> bool:
    """Set value in cache with TTL."""
    client = await get_redis_client()
    if not client:
        return False

    try:
        await client.setex(key, ttl, value)
        return True
    except Exception as exc:
        print(f"Redis SET error for key {key}: {exc}")
        return False


async def delete_cache(*keys: str) -> bool:
    """Delete one or more keys from cache."""
    client = await get_redis_client()
    if not client or not keys:
        return False

    try:
        deleted = await client.delete(*keys)
        return deleted > 0
    except Exception as exc:
        print(f"Redis DELETE error: {exc}")
        return False


async def get_cached_json(key: str) -> Optional[Any]:
    """Get JSON value from cache."""
    data = await get_cache(key)
    if data:
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return None
    return None


async def set_cached_json(key: str, value: Any, ttl: int) -> bool:
    """Set JSON value in cache."""
    try:
        json_str = json.dumps(value, default=str)
    except (TypeError, ValueError) as exc:
        print(f"JSON serialization error: {exc}")
        return False

    return await set_cache(key, json_str, ttl)




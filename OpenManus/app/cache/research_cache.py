"""
Redis Cache Manager for Research Results

Provides unified caching interface for:
- Web search results (Google, DDG, Bing, Baidu, YouTube)
- Browser page content
- LLM synthesis results
- Evidence collection
"""
import hashlib
import json
from typing import Optional, Any, Dict
from datetime import timedelta
import asyncio

try:
    import redis.asyncio as redis
except ImportError:
    redis = None

from app.logger import logger


class ResearchCache:
    """Redis-powered cache for research results with graceful fallback."""
    
    DEFAULT_TTL = 3600 * 24 * 7  # 7 days
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        use_redis: bool = True,
        default_ttl: int = DEFAULT_TTL
    ):
        self.use_redis = use_redis and redis is not None
        self.redis_client: Optional[redis.Redis] = None
        self.default_ttl = default_ttl
        
        # Fallback in-memory cache
        self.memory_cache: Dict[str, Any] = {}
        
        if self.use_redis:
            try:
                self.redis_client = redis.from_url(redis_url, decode_responses=True)
                logger.info(f"✅ Research cache connected to Redis at {redis_url}")
            except Exception as e:
                logger.warning(f"⚠️ Redis connection failed: {e}. Using in-memory cache.")
                self.use_redis = False
    
    def _generate_cache_key(self, prefix: str, query: str, **kwargs) -> str:
        """Generate deterministic cache key from query and parameters."""
        # Sort kwargs for consistent hashing
        params_str = json.dumps(kwargs, sort_keys=True)
        content = f"{query}:{params_str}"
        hash_digest = hashlib.md5(content.encode()).hexdigest()
        return f"{prefix}:{hash_digest[:16]}"
    
    async def get(self, key: str) -> Optional[Any]:
        """Get cached value."""
        if self.use_redis and self.redis_client:
            try:
                value = await self.redis_client.get(key)
                if value:
                    logger.debug(f"🎯 Cache HIT: {key}")
                    return json.loads(value)
                logger.debug(f"❌ Cache MISS: {key}")
                return None
            except Exception as e:
                logger.error(f"Redis get error: {e}")
                return None
        else:
            # Fallback to memory
            value = self.memory_cache.get(key)
            if value:
                logger.debug(f"🎯 Memory cache HIT: {key}")
            return value
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set cached value with TTL."""
        ttl = ttl or self.default_ttl
        
        if self.use_redis and self.redis_client:
            try:
                serialized = json.dumps(value)
                await self.redis_client.set(key, serialized, ex=ttl)
                logger.debug(f"💾 Cache SET: {key} (TTL: {ttl}s)")
                return True
            except Exception as e:
                logger.error(f"Redis set error: {e}")
                return False
        else:
            # Fallback to memory (no TTL in memory cache for simplicity)
            self.memory_cache[key] = value
            logger.debug(f"💾 Memory cache SET: {key}")
            return True
    
    async def delete(self, key: str) -> bool:
        """Delete cached value."""
        if self.use_redis and self.redis_client:
            try:
                await self.redis_client.delete(key)
                logger.debug(f"🗑️ Cache DELETE: {key}")
                return True
            except Exception as e:
                logger.error(f"Redis delete error: {e}")
                return False
        else:
            self.memory_cache.pop(key, None)
            return True
    
    async def cache_search_results(
        self,
        query: str,
        results: Any,
        search_engine: str = "generic",
        ttl: Optional[int] = None
    ) -> bool:
        """Cache web search results."""
        key = self._generate_cache_key(f"search:{search_engine}", query)
        return await self.set(key, results, ttl)
    
    async def get_cached_search(
        self,
        query: str,
        search_engine: str = "generic"
    ) -> Optional[Any]:
        """Get cached search results."""
        key = self._generate_cache_key(f"search:{search_engine}", query)
        return await self.get(key)
    
    async def cache_page_content(
        self,
        url: str,
        content: str,
        ttl: Optional[int] = None
    ) -> bool:
        """Cache browser page content."""
        key = self._generate_cache_key("page", url)
        return await self.set(key, {"url": url, "content": content}, ttl)
    
    async def get_cached_page(self, url: str) -> Optional[Dict[str, Any]]:
        """Get cached page content."""
        key = self._generate_cache_key("page", url)
        return await self.get(key)
    
    async def cache_synthesis(
        self,
        evidence_hash: str,
        synthesis: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache research synthesis results."""
        key = f"synthesis:{evidence_hash}"
        return await self.set(key, synthesis, ttl)
    
    async def get_cached_synthesis(self, evidence_hash: str) -> Optional[Dict[str, Any]]:
        """Get cached synthesis."""
        key = f"synthesis:{evidence_hash}"
        return await self.get(key)
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if self.use_redis and self.redis_client:
            try:
                # Get all search keys
                search_keys = await self.redis_client.keys("search:*")
                page_keys = await self.redis_client.keys("page:*")
                synthesis_keys = await self.redis_client.keys("synthesis:*")  
                
                return {
                    "backend": "redis",
                    "total_keys": len(search_keys) + len(page_keys) + len(synthesis_keys),
                    "search_results_cached": len(search_keys),
                    "pages_cached": len(page_keys),
                    "syntheses_cached": len(synthesis_keys)
                }
            except Exception as e:
                logger.error(f"Redis stats error: {e}")
                return {"backend": "redis", "error": str(e)}
        else:
            return {
                "backend": "memory",
                "total_keys": len(self.memory_cache)
            }


# Global cache instance
_research_cache: Optional[ResearchCache] = None


def get_research_cache(redis_url: str = "redis://localhost:6379") -> ResearchCache:
    """Get or create global research cache instance."""
    global _research_cache
    if _research_cache is None:
        _research_cache = ResearchCache(redis_url=redis_url, use_redis=True)
    return _research_cache

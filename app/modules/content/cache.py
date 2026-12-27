"""Key Redis của danh sách bài Hiển thị. UC-44 đọc và ghi, UC-45 chỉ xóa."""

import logging
from asyncio import timeout

from redis.exceptions import RedisError

from app.redis.engine import get_redis

VISIBLE_ARTICLES = "content:visible_articles"

_logger = logging.getLogger(__name__)


async def invalidate() -> None:
    for attempt in range(4):
        try:
            async with timeout(1):
                await get_redis().delete(VISIBLE_ARTICLES)
            return
        except (RedisError, OSError, RuntimeError, TimeoutError) as exc:
            if attempt == 3:
                _logger.warning("Redis DEL %s failed after 4 attempts: %s", VISIBLE_ARTICLES, exc)

from collections.abc import AsyncGenerator

from redis.asyncio import Redis
from starlette.requests import Request


async def get_redis_pool(
    request: Request,
) -> AsyncGenerator[Redis]:
    """
    Returns connection pool.

    :param request: current request.
    :returns: redis connection pool.
    """
    return request.app.state.redis_pool

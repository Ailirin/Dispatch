"""Producer: публикация событий в Redis Stream."""

from redis.asyncio import Redis

from app.config import REDIS_URL, STREAM_KEY


async def publish_event(payload: str) -> str:
    """
    Опубликовать событие в Redis Stream.

    Возвращает message_id, присвоенный Redis (например, '1781471491908-0').
    """
    redis = Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_timeout=None,  # Явно отключаем socket timeout для единообразия с consumer
    )
    try:
        message_id = await redis.xadd(STREAM_KEY, {"payload": payload})
        return message_id
    finally:
        await redis.aclose()

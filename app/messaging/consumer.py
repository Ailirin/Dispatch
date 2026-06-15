"""Consumer: чтение событий из Redis Stream и сохранение в PostgreSQL."""

import asyncio

from redis.asyncio import Redis
from redis.exceptions import ResponseError

from app.config import REDIS_URL, STREAM_KEY, GROUP_NAME
from app.db.repository import EventRepository


async def ensure_consumer_group(redis: Redis) -> None:
    """
    Создать consumer group в Redis Stream.

    Если группа уже существует (BUSYGROUP), ошибка игнорируется.
    """
    try:
        await redis.xgroup_create(
            STREAM_KEY,
            GROUP_NAME,
            id="0",
            mkstream=True,
        )
    except ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise


async def run_consumer(consumer_name: str) -> None:
    """
    Запустить бесконечный цикл обработки сообщений для одного consumer.

    Читает из consumer group, сохраняет в PostgreSQL, подтверждает через XACK.
    """
    redis = Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_timeout=None,  # обязательно для XREADGROUP с block
    )
    await ensure_consumer_group(redis)

    print(f"[{consumer_name}] started")

    try:
        while True:
            try:
                # Ожидание новых сообщений для группы (до 5 секунд)
                messages = await redis.xreadgroup(
                    groupname=GROUP_NAME,
                    consumername=consumer_name,
                    streams={STREAM_KEY: ">"},
                    count=1,
                    block=5000,
                )

                if not messages:
                    continue

                for _stream, entries in messages:
                    for message_id, data in entries:
                        payload = data.get("payload", "")
                        print(f"[{consumer_name}] got {message_id}: {payload}")

                        await EventRepository.save_processed(
                            message_id=message_id,
                            payload=payload,
                            consumer=consumer_name,
                        )

                        await redis.xack(STREAM_KEY, GROUP_NAME, message_id)
                        print(f"[{consumer_name}] ack {message_id}")

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[{consumer_name}] error: {e}")
                await asyncio.sleep(1)
    finally:
        await redis.aclose()
        print(f"[{consumer_name}] stopped")

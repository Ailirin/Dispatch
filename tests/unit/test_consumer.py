"""Unit-тесты consumer: consumer group, обработка сообщений, XACK."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from redis.exceptions import ResponseError

from app.config import GROUP_NAME, STREAM_KEY
from app.messaging.consumer import ensure_consumer_group, run_consumer


@pytest.mark.asyncio
async def test_ensure_consumer_group_creates_group():
    """ensure_consumer_group создаёт группу в Redis Stream."""
    redis = AsyncMock()

    await ensure_consumer_group(redis)

    redis.xgroup_create.assert_awaited_once_with(
        STREAM_KEY,
        GROUP_NAME,
        id="0",
        mkstream=True,
    )


@pytest.mark.asyncio
async def test_ensure_consumer_group_ignores_busygroup():
    """Повторное создание группы (BUSYGROUP) не вызывает ошибку."""
    redis = AsyncMock()
    redis.xgroup_create = AsyncMock(
        side_effect=ResponseError("BUSYGROUP Consumer Group name already exists")
    )

    await ensure_consumer_group(redis)


@pytest.mark.asyncio
async def test_ensure_consumer_group_reraises_other_errors():
    """Другие ошибки Redis пробрасываются наверх."""
    redis = AsyncMock()
    redis.xgroup_create = AsyncMock(side_effect=ResponseError("NOGROUP"))

    with pytest.raises(ResponseError, match="NOGROUP"):
        await ensure_consumer_group(redis)


@pytest.mark.asyncio
async def test_run_consumer_processes_message_and_acks():
    """Consumer сохраняет событие в БД и подтверждает через XACK."""
    mock_redis = AsyncMock()
    calls = {"count": 0}

    async def xreadgroup_side_effect(*args, **kwargs):
        if calls["count"] == 0:
            calls["count"] += 1
            return [("events:stream", [("1781471491908-0", {"payload": "hello"})])]
        raise asyncio.CancelledError()

    mock_redis.xreadgroup = AsyncMock(side_effect=xreadgroup_side_effect)
    mock_save = AsyncMock(return_value=1)

    with (
        patch("app.messaging.consumer.Redis.from_url", return_value=mock_redis),
        patch("app.messaging.consumer.EventRepository.save_processed", mock_save),
    ):
        await run_consumer("consumer-1")

    mock_save.assert_awaited_once_with(
        message_id="1781471491908-0",
        payload="hello",
        consumer="consumer-1",
    )
    mock_redis.xack.assert_awaited_once_with(
        STREAM_KEY,
        GROUP_NAME,
        "1781471491908-0",
    )
    mock_redis.aclose.assert_awaited_once()


@pytest.mark.asyncio
async def test_run_consumer_skips_empty_batches():
    """Пустой ответ XREADGROUP не вызывает сохранение в БД."""
    mock_redis = AsyncMock()
    calls = {"count": 0}

    async def xreadgroup_side_effect(*args, **kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            return []
        raise asyncio.CancelledError()

    mock_redis.xreadgroup = AsyncMock(side_effect=xreadgroup_side_effect)
    mock_save = AsyncMock()

    with (
        patch("app.messaging.consumer.Redis.from_url", return_value=mock_redis),
        patch("app.messaging.consumer.EventRepository.save_processed", mock_save),
    ):
        await run_consumer("consumer-2")

    mock_save.assert_not_awaited()
    assert mock_redis.xreadgroup.await_count == 2

"""Unit-тесты producer: публикация в Redis Stream."""

from unittest.mock import AsyncMock, patch

import pytest

from app.config import STREAM_KEY
from app.messaging.producer import publish_event


@pytest.mark.asyncio
async def test_publish_event_sends_payload_to_stream():
    """publish_event вызывает XADD с правильным payload."""
    mock_redis = AsyncMock()
    mock_redis.xadd = AsyncMock(return_value="1781471491908-0")

    with patch("app.messaging.producer.Redis.from_url", return_value=mock_redis):
        message_id = await publish_event("hello")

    assert message_id == "1781471491908-0"
    mock_redis.xadd.assert_awaited_once_with(STREAM_KEY, {"payload": "hello"})
    mock_redis.aclose.assert_awaited_once()


@pytest.mark.asyncio
async def test_publish_event_closes_connection_on_error():
    """Соединение с Redis закрывается даже при ошибке."""
    mock_redis = AsyncMock()
    mock_redis.xadd = AsyncMock(side_effect=RuntimeError("redis down"))

    with patch("app.messaging.producer.Redis.from_url", return_value=mock_redis):
        with pytest.raises(RuntimeError, match="redis down"):
            await publish_event("hello")

    mock_redis.aclose.assert_awaited_once()

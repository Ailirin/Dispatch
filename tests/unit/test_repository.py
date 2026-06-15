"""Unit-тесты EventRepository: сохранение и чтение событий."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.repository import EventRepository


def _make_session_mock() -> AsyncMock:
    """Создать мок асинхронной сессии SQLAlchemy."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.execute = AsyncMock()
    session.refresh = AsyncMock()
    return session


def _session_context(session: AsyncMock) -> MagicMock:
    """Обёртка async context manager для мок-сессии."""
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=session)
    context.__aexit__ = AsyncMock(return_value=None)
    return context


@pytest.mark.asyncio
async def test_save_processed_returns_event_id():
    """Успешное сохранение возвращает id записи."""
    session = _make_session_mock()

    async def refresh_side_effect(event):
        event.id = 42

    session.refresh.side_effect = refresh_side_effect

    with patch("app.db.repository.new_session", return_value=_session_context(session)):
        result = await EventRepository.save_processed(
            message_id="1781471491908-0",
            payload="hello",
            consumer="consumer-1",
        )

    assert result == 42
    session.add.assert_called_once()
    session.commit.assert_awaited_once()
    session.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_save_processed_returns_none_on_duplicate():
    """Дубликат message_id возвращает None без исключения."""
    session = _make_session_mock()
    session.commit = AsyncMock(side_effect=IntegrityError("insert", {}, Exception()))

    with patch("app.db.repository.new_session", return_value=_session_context(session)):
        result = await EventRepository.save_processed(
            message_id="1781471491908-0",
            payload="hello",
            consumer="consumer-1",
        )

    assert result is None
    session.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_find_all_returns_events():
    """find_all возвращает список Event-схем."""
    session = _make_session_mock()
    row = MagicMock()
    row.id = 1
    row.message_id = "1781471491908-0"
    row.payload = "hello"
    row.consumer = "consumer-1"
    row.processed_at = datetime(2026, 6, 14, 12, 0, tzinfo=timezone.utc)

    scalars = MagicMock()
    scalars.all.return_value = [row]
    result = MagicMock()
    result.scalars.return_value = scalars
    session.execute = AsyncMock(return_value=result)

    with patch("app.db.repository.new_session", return_value=_session_context(session)):
        events = await EventRepository.find_all()

    assert len(events) == 1
    assert events[0].id == 1
    assert events[0].message_id == "1781471491908-0"
    assert events[0].payload == "hello"
    assert events[0].consumer == "consumer-1"

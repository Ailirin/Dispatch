"""Unit-тесты Pydantic-схем."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.api.schemas import Event, EventCreate, EventPublished


def test_event_create_valid():
    """EventCreate принимает корректный payload."""
    event = EventCreate(payload="hello")

    assert event.payload == "hello"


def test_event_create_requires_payload():
    """EventCreate требует обязательное поле payload."""
    with pytest.raises(ValidationError):
        EventCreate()


def test_event_published_defaults():
    """EventPublished по умолчанию ok=True."""
    published = EventPublished(message_id="1781471491908-0")

    assert published.ok is True
    assert published.message_id == "1781471491908-0"


def test_event_from_attributes():
    """Event корректно создаётся из ORM-объекта (from_attributes)."""
    class Row:
        id = 1
        message_id = "1781471491908-0"
        payload = "hello"
        consumer = "consumer-1"
        processed_at = datetime(2026, 6, 14, 12, 0, tzinfo=timezone.utc)

    event = Event.model_validate(Row())

    assert event.id == 1
    assert event.message_id == "1781471491908-0"
    assert event.payload == "hello"
    assert event.consumer == "consumer-1"
    assert event.processed_at == Row.processed_at

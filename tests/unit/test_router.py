"""Unit-тесты HTTP-роутера с моками producer и repository."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.router import router
from app.api.schemas import Event


def _make_client() -> TestClient:
    """Создать TestClient только с роутером событий (без lifespan)."""
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_create_event_returns_published_response():
    """POST /events возвращает EventPublished."""
    with patch("app.api.router.publish_event", new_callable=AsyncMock) as mock_publish:
        mock_publish.return_value = "1781471491908-0"
        client = _make_client()

        response = client.post("/events", json={"payload": "hello"})

    assert response.status_code == 200
    assert response.json() == {"ok": True, "message_id": "1781471491908-0"}
    mock_publish.assert_awaited_once_with("hello")


def test_create_event_validation_error():
    """POST /events без payload возвращает 422."""
    client = _make_client()

    response = client.post("/events", json={})

    assert response.status_code == 422


def test_get_events_returns_repository_data():
    """GET /events возвращает данные из EventRepository."""
    sample_event = Event(
        id=1,
        message_id="1781471491908-0",
        payload="hello",
        consumer="consumer-1",
        processed_at=datetime(2026, 6, 14, 12, 0, tzinfo=timezone.utc),
    )

    with patch("app.api.router.EventRepository.find_all", new_callable=AsyncMock) as mock_find:
        mock_find.return_value = [sample_event]
        client = _make_client()

        response = client.get("/events")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["message_id"] == "1781471491908-0"
    assert data[0]["payload"] == "hello"
    mock_find.assert_awaited_once()

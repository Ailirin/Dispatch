"""Интеграционные тесты: полный поток API → Redis → consumers → PostgreSQL.

Требуют запущенный сервер на http://127.0.0.1:8000.
"""

import time

import httpx
import pytest

BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def api_client():
    """HTTP-клиент для обращения к запущенному API."""
    try:
        with httpx.Client(base_url=BASE_URL, timeout=15.0) as client:
            response = client.get("/docs")
            if response.status_code != 200:
                pytest.skip("API server is not running on http://127.0.0.1:8000")
            yield client
    except httpx.ConnectError:
        pytest.skip("API server is not running on http://127.0.0.1:8000")


def test_post_event_returns_message_id(api_client):
    """POST /events возвращает ok и message_id."""
    response = api_client.post("/events", json={"payload": "pytest-hello"})

    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert data["message_id"]


def test_post_and_get_event_flow(api_client):
    """Событие проходит цепочку: Redis → consumer → PostgreSQL → GET /events."""
    response = api_client.post("/events", json={"payload": "pytest-flow"})
    assert response.status_code == 200
    message_id = response.json()["message_id"]

    time.sleep(2)

    response = api_client.get("/events")
    assert response.status_code == 200
    events = response.json()

    assert len(events) >= 1
    saved = next(e for e in events if e["message_id"] == message_id)
    assert saved["payload"] == "pytest-flow"
    assert saved["consumer"] in {"consumer-1", "consumer-2", "consumer-3"}
    assert saved["processed_at"]


def test_multiple_events_processed_by_consumer_group(api_client):
    """Несколько событий обрабатываются consumer group."""
    payloads = [f"pytest-batch-{i}" for i in range(3)]

    for payload in payloads:
        response = api_client.post("/events", json={"payload": payload})
        assert response.status_code == 200

    time.sleep(3)

    response = api_client.get("/events")
    assert response.status_code == 200
    events = response.json()

    saved_payloads = {e["payload"] for e in events}
    assert set(payloads).issubset(saved_payloads)

    consumers = {e["consumer"] for e in events if e["payload"] in payloads}
    assert len(consumers) >= 1


def test_post_event_validation_error(api_client):
    """Пустое тело запроса возвращает 422."""
    response = api_client.post("/events", json={})

    assert response.status_code == 422

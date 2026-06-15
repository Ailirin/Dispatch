"""HTTP-роутер: эндпоинты для публикации и получения событий."""

from fastapi import APIRouter

from app.messaging.producer import publish_event
from app.db.repository import EventRepository
from app.api.schemas import EventCreate, EventPublished, Event

router = APIRouter(
    prefix="/events",
    tags=["Events"],
)


@router.post("")
async def create_event(event: EventCreate) -> EventPublished:
    """Опубликовать событие в Redis Stream (producer)."""
    message_id = await publish_event(event.payload)
    return EventPublished(message_id=message_id)


@router.get("")
async def get_events() -> list[Event]:
    """Получить список обработанных событий из PostgreSQL."""
    return await EventRepository.find_all()

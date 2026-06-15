"""Репозиторий для сохранения и чтения обработанных событий из PostgreSQL."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.database import new_session
from app.api.schemas import Event
from app.db.models import EventOrm


class EventRepository:
    """Слой доступа к данным для сущности Event."""

    @classmethod
    async def save_processed(
        cls,
        message_id: str,
        payload: str,
        consumer: str,
    ) -> int | None:
        """
        Сохранить обработанное событие в БД.

        Возвращает id записи или None, если message_id уже существует (дубликат).
        """
        async with new_session() as session:
            event = EventOrm(
                message_id=message_id,
                payload=payload,
                consumer=consumer,
            )
            session.add(event)
            try:
                await session.commit()
                await session.refresh(event)
                return event.id
            except IntegrityError:
                await session.rollback()
                return None

    @classmethod
    async def find_all(cls) -> list[Event]:
        """Получить все обработанные события, отсортированные по id."""
        async with new_session() as session:
            query = select(EventOrm).order_by(EventOrm.id)
            result = await session.execute(query)
            rows = result.scalars().all()
            return [Event.model_validate(row) for row in rows]

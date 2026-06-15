"""Pydantic-схемы для валидации запросов и ответов API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventCreate(BaseModel):
    """Тело запроса на создание события."""

    payload: str


class EventPublished(BaseModel):
    """Ответ после успешной публикации события в Redis."""

    ok: bool = True
    message_id: str


class Event(BaseModel):
    """Обработанное событие из PostgreSQL."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    message_id: str
    payload: str
    consumer: str
    processed_at: datetime

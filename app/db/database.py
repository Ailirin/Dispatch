"""Подключение к PostgreSQL: engine, фабрика сессий, создание и удаление таблиц."""

import asyncio

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.config import DATABASE_URL
from app.db.models import Base

# Асинхронный движок SQLAlchemy
engine = create_async_engine(DATABASE_URL)

# Фабрика сессий для работы с БД
new_session = async_sessionmaker(engine, expire_on_commit=False)


async def create_tables() -> None:
    """Создать таблицы в PostgreSQL. Повторяет попытку, если БД ещё не готова."""
    for attempt in range(10):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            return
        except Exception:
            if attempt == 9:
                raise
            await asyncio.sleep(2)


async def delete_tables() -> None:
    """Удалить все таблицы (используется при старте в режиме разработки)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

"""Точка входа FastAPI: инициализация БД, запуск consumer group, подключение роутера."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import router
from app.messaging.consumer import run_consumer
from app.db.database import create_tables, delete_tables
from app.config import CONSUMER_NAMES


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Жизненный цикл приложения: подготовка БД, старт и остановка consumers."""
    # Пересоздание таблиц при старте (только для разработки)
    await delete_tables()
    print("PostgreSQL cleared")
    await create_tables()
    print("PostgreSQL ready")

    # Запуск трёх фоновых consumers
    tasks = [
        asyncio.create_task(run_consumer(name))
        for name in CONSUMER_NAMES
    ]
    print("3 consumers started")

    yield

    # Корректная остановка consumers при выключении
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    print("Shutdown started")


app = FastAPI(lifespan=lifespan)
app.include_router(router)

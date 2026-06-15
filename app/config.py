"""Конфигурация приложения: подключения к Redis и PostgreSQL, параметры очереди."""

import os

# URL подключения к Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# URL подключения к PostgreSQL (asyncpg)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://dispatch:dispatch@localhost:5432/dispatch",
)

# Ключ Redis Stream, в который producer публикует события
STREAM_KEY = "events:stream"

# Имя consumer group — все воркеры читают из одной группы
GROUP_NAME = "dispatch-group"

# Имена трёх consumers в группе
CONSUMER_NAMES = ["consumer-1", "consumer-2", "consumer-3"]

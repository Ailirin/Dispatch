# Dispatch

Асинхронный сервис на **FastAPI** для приёма и обработки событий через очередь.

HTTP API выступает **producer** — принимает события и публикует их в **Redis Streams**. Три воркера в одной **consumer group** забирают сообщения из потока (каждое сообщение обрабатывает только один воркер) и сохраняют результат в **PostgreSQL**.

---

## Содержание

- [Архитектура](#архитектура)
- [Стек](#стек)
- [Структура проекта](#структура-проекта)
- [Быстрый старт](#быстрый-старт)
- [API](#api)
- [Переменные окружения](#переменные-окружения)
- [Тесты](#тесты)
- [Разработка](#разработка)

---

## Архитектура

```mermaid
flowchart LR
    Client -->|POST /events| API[FastAPI]
    API -->|XADD| Redis[(Redis Stream)]
    Redis -->|XREADGROUP| C1[consumer-1]
    Redis -->|XREADGROUP| C2[consumer-2]
    Redis -->|XREADGROUP| C3[consumer-3]
    C1 & C2 & C3 -->|INSERT| PG[(PostgreSQL)]
    Client -->|GET /events| API
    API -->|SELECT| PG
```

| Компонент | Назначение |
|-----------|------------|
| **Producer** | `POST /events` — публикует событие в Redis Stream |
| **Consumer group** | 3 воркера с общим `group_id` — распределяют нагрузку |
| **PostgreSQL** | Хранит обработанные события |
| **FastAPI** | HTTP API, запуск consumers при старте приложения |

Поток: `POST /events` → Redis → один из consumers → PostgreSQL → `GET /events`.

---

## Стек

- [FastAPI](https://fastapi.tiangolo.com/) — HTTP API
- [Redis Streams](https://redis.io/docs/data-types/streams/) — очередь сообщений и consumer group
- [PostgreSQL](https://www.postgresql.org/) — постоянное хранилище
- [SQLAlchemy 2.0](https://www.sqlalchemy.org/) (async) + [asyncpg](https://github.com/MagicStack/asyncpg)
- [Docker Compose](https://docs.docker.com/compose/) — инфраструктура

---

## Структура проекта

```
Dispatch/
├── app/
│   ├── main.py              # Точка входа, lifespan, запуск consumers
│   ├── config.py            # Настройки (Redis, PostgreSQL, stream, group)
│   ├── api/
│   │   ├── router.py        # HTTP-эндпоинты
│   │   └── schemas.py       # Pydantic-схемы
│   ├── messaging/
│   │   ├── producer.py      # Публикация в Redis Stream
│   │   └── consumer.py      # Чтение из consumer group
│   └── db/
│       ├── database.py      # Engine, сессии, создание таблиц
│       ├── models.py        # ORM-модели
│       └── repository.py    # Работа с БД
├── tests/
│   ├── test_events.py       # Интеграционные тесты
│   └── unit/
│       ├── test_schemas.py
│       ├── test_producer.py
│       ├── test_consumer.py
│       ├── test_repository.py
│       └── test_router.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── pytest.ini
```

---

## Быстрый старт

### Требования

- Python 3.12+
- Docker и Docker Compose

### Вариант 1 — всё в Docker

```bash
docker compose up --build
```

Сервис будет доступен на http://localhost:8000  
Документация API: http://localhost:8000/docs

### Вариант 2 — API локально, инфраструктура в Docker

```bash
# 1. Поднять Redis и PostgreSQL
docker compose up redis postgres -d

# 2. Виртуальное окружение и зависимости
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux / macOS
pip install -r requirements.txt

# 3. Запуск API
uvicorn app.main:app --reload
```

### Проверка работы

**PowerShell:**

```powershell
Invoke-RestMethod -Uri http://localhost:8000/events -Method POST `
  -ContentType "application/json" -Body '{"payload": "hello"}'

Invoke-RestMethod -Uri http://localhost:8000/events -Method GET
```

**curl (Linux / macOS / Git Bash):**

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{"payload": "hello"}'

curl http://localhost:8000/events
```

Пример ответа `POST /events`:

```json
{
  "ok": true,
  "message_id": "1781471491908-0"
}
```

Пример ответа `GET /events`:

```json
[
  {
    "id": 1,
    "message_id": "1781471491908-0",
    "payload": "hello",
    "consumer": "consumer-2",
    "processed_at": "2026-06-14T12:00:00+00:00"
  }
]
```

---

## API

| Метод | Путь | Описание |
|-------|------|----------|
| `POST` | `/events` | Опубликовать событие в Redis Stream |
| `GET` | `/events` | Получить список обработанных событий из PostgreSQL |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc |

### POST /events

**Тело запроса:**

```json
{
  "payload": "текст события"
}
```

**Ответ `200`:**

```json
{
  "ok": true,
  "message_id": "1781471491908-0"
}
```

### GET /events

**Ответ `200`:** массив объектов `Event` с полями `id`, `message_id`, `payload`, `consumer`, `processed_at`.

---

## Переменные окружения

| Переменная | По умолчанию (локально) | Описание |
|------------|-------------------------|----------|
| `REDIS_URL` | `redis://localhost:6379/0` | Подключение к Redis |
| `DATABASE_URL` | `postgresql+asyncpg://dispatch:dispatch@localhost:5432/dispatch` | Подключение к PostgreSQL |

В Docker значения задаются в `docker-compose.yml`.

Дополнительные настройки (stream, consumer group) — в `app/config.py`:

| Параметр | Значение |
|----------|----------|
| `STREAM_KEY` | `events:stream` |
| `GROUP_NAME` | `dispatch-group` |
| `CONSUMER_NAMES` | `consumer-1`, `consumer-2`, `consumer-3` |

---

## Тесты

### Unit-тесты (без Docker и запущенного API)

Проверяют отдельные модули с моками — Redis, PostgreSQL и внешние зависимости не нужны.

```bash
pytest tests/unit -v
```

| Файл | Что проверяет |
|------|---------------|
| `tests/unit/test_schemas.py` | валидация Pydantic-схем |
| `tests/unit/test_producer.py` | публикация в Redis Stream |
| `tests/unit/test_consumer.py` | consumer group, обработка и ack |
| `tests/unit/test_repository.py` | сохранение и чтение из БД |
| `tests/unit/test_router.py` | HTTP-эндпоинты с моками |

### Интеграционные тесты

Проверяют полный поток: API → Redis → consumers → PostgreSQL.  
Требуют **запущенный** API на `http://127.0.0.1:8000`.

```bash
# Терминал 1
docker compose up redis postgres -d
uvicorn app.main:app --reload

# Терминал 2
pytest tests/test_events.py -v
```

Если сервер не запущен, интеграционные тесты будут пропущены (`skipped`).

### Все тесты сразу

```bash
pytest -v
```

---

## Разработка

### Как это работает внутри

1. При старте приложения создаются таблицы в PostgreSQL и запускаются 3 фоновых consumer'а.
2. `POST /events` через producer выполняет `XADD` в Redis Stream.
3. Один из consumers читает сообщение через `XREADGROUP`, сохраняет его в PostgreSQL и подтверждает обработку через `XACK`.
4. `GET /events` возвращает все сохранённые записи из базы.

### Важно

- При каждом старте в режиме разработки таблицы **пересоздаются** (`delete_tables` → `create_tables` в `lifespan`). Данные не сохраняются между перезапусками.
- Для production уберите `delete_tables()` из `app/main.py` и используйте миграции (например, Alembic).
- Поле `message_id` в PostgreSQL уникально — повторная доставка одного и того же сообщения из Redis не создаст дубликат.

---

## Лицензия

Учебный / pet-проект. Лицензия не указана.

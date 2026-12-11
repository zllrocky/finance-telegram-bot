# Telegram Finance Bot

Асинхронный Telegram-бот для учёта личных доходов и расходов с хранением данных в PostgreSQL, автоматическими миграциями и развёртыванием через Docker Compose.

## Функционал
- Учёт доходов и расходов с точностью до копеек (`Decimal` / `NUMERIC(10, 2)`).
- Базовый набор категорий при первом запуске (`/start`), а также создание, переименование и удаление пользовательских категорий.
- Установка общего месячного лимита и индивидуальных лимитов по категориям с уведомлением при превышении.
- Статистика: расходы за день, за месяц, по категориям и общий баланс за всё время.
- Просмотр последних операций, редактирование суммы или категории и удаление транзакций по ID.

## Стек технологий
- **Python 3.14**, **aiogram 3** (FSM, Router, Middleware)
- **PostgreSQL 15**, **SQLAlchemy 2.0** (асинхронная работа через `asyncpg`)
- **Alembic** (управление миграциями БД)
- **Pydantic Settings** (валидация конфигурации из `.env`)
- **Docker** & **Docker Compose** (`db`, `migrate`, `backend`)

## Структура проекта
```text
├── alembic/               # Конфигурация и файлы миграций БД
├── core/
│   ├── config.py          # Настройки приложения и БД (Pydantic)
│   ├── db.py              # Асинхронный движок и фабрика сессий SQLAlchemy
│   └── middlewares.py     # Инъекция AsyncSession в хендлеры
├── app.py                 # Точка входа и запуск polling
├── constants.py           # Базовые справочники категорий и кнопок
├── handlers.py            # Обработчики команд, сообщений и callback-кнопок
├── keyboards.py           # Reply и Inline клавиатуры
├── models.py              # ORM-модели (User, Category, Transaction)
├── services.py            # Бизнес-логика и SQL-запросы к БД
├── states.py              # Состояния FSM
├── Dockerfile             # Образ приложения
├── docker-compose.yaml    # Оркестрация БД, миграций и бота
├── requirements.txt       # Основные зависимости для продакшена
└── requirements-dev.txt   # Зависимости для разработки (flake8 и др.)
```

## Запуск проекта (Docker Compose)

1. Клонируйте репозиторий:
   ```bash
   git clone [https://github.com/zllrocky/finance-telegram-bot.git](https://github.com/zllrocky/finance-telegram-bot.git)
   cd finance-telegram-bot
   ```

2. Создайте файл `.env` на основе шаблона и укажите свой `TELEGRAM_BOT_TOKEN` и пароль для БД:
   ```bash
   cp .env.example .env
   ```

3. Соберите образы и запустите контейнеры:
   ```bash
   docker compose up -d --build
   ```
   Compose автоматически дождётся готовности PostgreSQL (`healthcheck`), применит миграции через одноразовый сервис `migrate` (`alembic upgrade head`) и запустит бота (`backend`).

4. Проверка логов:
   ```bash
   docker compose logs -f backend
   ```

## Локальная разработка и миграции

Установка зависимостей для разработки:
```bash
python -m venv .venv
source .venv/bin/activate  # для Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Создание новой миграции после изменения `models.py`:
```bash
docker compose run --rm migrate alembic revision --autogenerate -m "describe changes"
docker compose up -d
```

Проверка стиля кода:
```bash
flake8
```
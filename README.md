# Telegram Finance Bot

Asynchronous Telegram bot for tracking personal income and expenses with PostgreSQL storage, automated database migrations, and Docker Compose deployment.

## Features

- Accurate income and expense tracking down to cents (`Decimal` / `NUMERIC(10, 2)`).
- Default set of categories on first launch (`/start`), as well as creating, renaming, and deleting custom categories.
- Configurable total monthly budget limit and individual category limits with alerts when exceeded.
- Financial statistics: daily expenses, monthly expenses, breakdown by category, and overall all-time balance.
- Viewing recent transactions, editing transaction amount or category, and deleting entries by ID.

## Tech Stack

- **Language & Framework:** Python 3.14, aiogram 3 (FSM, Router, Middleware)
- **Database & ORM:** PostgreSQL 15, SQLAlchemy 2.0 (async via `asyncpg`)
- **Migrations:** Alembic
- **Configuration:** Pydantic Settings (`.env` validation)
- **Containerization:** Docker & Docker Compose (`db`, `migrate`, `backend`)

## Project Structure

```text
├── alembic/               # Database migration configuration and versions
├── core/
│   ├── config.py          # Application and database settings (Pydantic)
│   ├── db.py              # Async SQLAlchemy engine and session factory
│   └── middlewares.py     # AsyncSession injection into handlers
├── app.py                 # Entry point and polling startup
├── constants.py           # Default categories and button labels
├── handlers.py            # Command, message, and callback query handlers
├── keyboards.py           # Reply and Inline keyboards
├── models.py              # ORM models (User, Category, Transaction)
├── services.py            # Business logic and database queries
├── states.py              # FSM states
├── Dockerfile             # Application container image
├── docker-compose.yaml    # Orchestration for DB, migrations, and bot
├── requirements.txt       # Production dependencies
└── requirements-dev.txt   # Development dependencies (flake8, etc.)
```

## Getting Started (Docker Compose)

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/zllrocky/finance-telegram-bot.git](https://github.com/zllrocky/finance-telegram-bot.git)
   cd finance-telegram-bot
   ```

2. **Configure environment variables:**
   Create a `.env` file from the template and set your `TELEGRAM_BOT_TOKEN` and database password:
   ```bash
   cp .env.example .env
   ```

3. **Build images and start containers:**
   ```bash
   docker compose up -d --build
   ```
   Docker Compose automatically waits for PostgreSQL to pass its `healthcheck`, applies migrations via the one-off `migrate` service (`alembic upgrade head`), and starts the bot (`backend`).

4. **Check logs:**
   ```bash
   docker compose logs -f backend
   ```

## Local Development & Migrations

- **Install development dependencies:**
  ```bash
  python -m venv .venv
  source .venv/bin/activate  # For Windows: .\.venv\Scripts\Activate.ps1
  pip install -r requirements-dev.txt
  ```

- **Generate a new migration after updating `models.py`:**
  ```bash
  docker compose run --rm migrate alembic revision --autogenerate -m "describe changes"
  docker compose up -d
  ```

- **Run linter:**
  ```bash
  flake8
  ```

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from core.config import get_settings, setup_logging
from handlers import router
from core.db import async_session_maker
from core.middlewares import DbSessionMiddleware


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.middleware(DbSessionMiddleware(session_pool=async_session_maker))
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())

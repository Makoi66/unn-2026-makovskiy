import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation

from bot.handlers import get_routers

logger = logging.getLogger(__name__)


def build_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher(
        storage=MemoryStorage(),
        events_isolation=SimpleEventIsolation(),
    )
    dispatcher.include_routers(*get_routers())
    return dispatcher


async def amain() -> None:
    base_url = os.environ.get("TELEGRAM_BASE_URL", "https://api.telegram.org").rstrip(
        "/"
    )
    session = AiohttpSession(
        api=TelegramAPIServer.from_base(base_url),
        timeout=60.0,
        limit=100,
    )
    bot = Bot(token=os.environ["TELEGRAM_TOKEN"], session=session)
    dispatcher = build_dispatcher()
    logger.info("Bot started")
    await dispatcher.start_polling(
        bot,
        polling_timeout=30,
        handle_as_tasks=True,
        allowed_updates=["message", "callback_query"],
        tasks_concurrency_limit=None,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        logger.info("Bye-bye!")


if __name__ == "__main__":
    main()

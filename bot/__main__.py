import asyncio
import logging
import os

import aiohttp

from bot.dispatcher import Dispatcher
from bot.handlers import get_handlers
from bot.long_polling import start_long_polling
from bot.sqlite_storage import SqliteStorage
from bot.telegram_messenger import REQUEST_TIMEOUT, TelegramMessenger

logger = logging.getLogger(__name__)


async def amain() -> None:
    timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        messenger = TelegramMessenger(
            token=os.environ["TELEGRAM_TOKEN"],
            base_url=os.environ.get("TELEGRAM_BASE_URL", "https://api.telegram.org"),
            session=session,
        )
        storage = await SqliteStorage.create(
            os.environ.get("DB_PATH", "data/bot.sqlite3")
        )
        try:
            dispatcher = Dispatcher(messenger)
            dispatcher.add_handlers(*get_handlers(storage))
            logger.info("Bot started")
            await start_long_polling(dispatcher, messenger)
        finally:
            await storage.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        logger.info("Bye-bye!")


if __name__ == "__main__":
    main()

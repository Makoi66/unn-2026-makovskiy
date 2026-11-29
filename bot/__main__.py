import logging
import os

from bot.dispatcher import Dispatcher
from bot.handlers import get_handlers
from bot.long_polling import start_long_polling
from bot.sqlite_storage import SqliteStorage
from bot.telegram_messenger import TelegramMessenger

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)

    messenger = TelegramMessenger(
        token=os.environ["TELEGRAM_TOKEN"],
        base_url=os.environ.get("TELEGRAM_BASE_URL", "https://api.telegram.org"),
    )

    dispatcher = Dispatcher(messenger)
    storage = SqliteStorage(os.environ.get("DB_PATH", "data/bot.sqlite3"))
    dispatcher.add_handlers(*get_handlers(storage))
    logger.info("Bot started")
    try:
        start_long_polling(dispatcher, messenger)
    except KeyboardInterrupt:
        logger.info("Bye-bye!")


if __name__ == "__main__":
    main()

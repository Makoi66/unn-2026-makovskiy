import logging
import time

from bot.dispatcher import Dispatcher
from bot.messenger import Messenger

RETRY_DELAY = 5

logger = logging.getLogger(__name__)


def poll_once(dispatcher: Dispatcher, messenger: Messenger, offset: int) -> int:
    updates = messenger.get_updates(
        offset=offset,
        limit=10,
        timeout=30,
        allowed_updates=["message", "callback_query"],
    )
    for update in updates:
        offset = max(offset, update["update_id"] + 1)
        try:
            dispatcher.dispatch(update)
        except Exception:
            logger.exception("Failed to handle update %s", update["update_id"])
    return offset


def start_long_polling(dispatcher: Dispatcher, messenger: Messenger) -> None:
    offset = 0
    while True:
        try:
            offset = poll_once(dispatcher, messenger, offset)
        except Exception:
            logger.exception("Polling failed! Retrying in %s s", RETRY_DELAY)
            time.sleep(RETRY_DELAY)

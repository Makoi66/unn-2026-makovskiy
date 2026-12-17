from typing import Any

from bot.catalog import PIZZAS, keyboard
from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger
from bot.storage import Order, Storage


class StartHandler(Handler):
    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def can_handle(self, update: dict[str, Any]) -> bool:
        message = update.get("message")
        return isinstance(message, dict) and message.get("text") == "/start"

    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        message = update["message"]
        await self._storage.save_order(message["from"]["id"], Order())
        await messenger.send_message(
            chat_id=message["chat"]["id"],
            text="Выберите пиццу:",
            reply_markup=keyboard(PIZZAS),
        )
        return HandlerStatus.STOP

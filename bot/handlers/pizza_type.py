from typing import Any

from bot.catalog import PIZZAS, SIZES, keyboard
from bot.handlers.callback import callback_data, next_step
from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger
from bot.storage import Order, Storage


class PizzaTypeHandler(Handler):
    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def can_handle(self, update: dict[str, Any]) -> bool:
        return callback_data(update) in PIZZAS

    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        cq = update["callback_query"]
        await self._storage.save_order(cq["from"]["id"], Order(pizza=cq["data"]))
        await next_step(messenger, cq, "Выберите размер:", keyboard(SIZES))
        return HandlerStatus.STOP

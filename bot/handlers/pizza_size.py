from typing import Any

from bot.catalog import DRINKS, SIZES, keyboard
from bot.handlers.callback import callback_data, next_step
from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger
from bot.storage import Storage


class PizzaSizeHandler(Handler):
    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def can_handle(self, update: dict[str, Any]) -> bool:
        return callback_data(update) in SIZES

    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        cq = update["callback_query"]
        order = await self._storage.get_order(cq["from"]["id"])
        if order is None or order.pizza is None:
            return HandlerStatus.CONTINUE
        order.size = cq["data"]
        await self._storage.save_order(cq["from"]["id"], order)
        await next_step(messenger, cq, "Выберите напиток:", keyboard(DRINKS))
        return HandlerStatus.STOP

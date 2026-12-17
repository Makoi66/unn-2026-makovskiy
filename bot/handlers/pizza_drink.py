from typing import Any

from bot.catalog import DRINKS, PIZZAS, SIZES
from bot.handlers.callback import callback_data, next_step
from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger
from bot.storage import Storage


class PizzaDrinkHandler(Handler):
    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def can_handle(self, update: dict[str, Any]) -> bool:
        return callback_data(update) in DRINKS

    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        cq = update["callback_query"]
        order = await self._storage.get_order(cq["from"]["id"])
        if order is None or order.pizza is None or order.size is None:
            return HandlerStatus.CONTINUE
        text = (
            "Ваш заказ:\n"
            f"Пицца: {PIZZAS[order.pizza]}\n"
            f"Размер: {SIZES[order.size]}\n"
            f"Напиток: {DRINKS[cq['data']]}"
        )
        await next_step(messenger, cq, text)
        await self._storage.delete_order(cq["from"]["id"])
        return HandlerStatus.STOP

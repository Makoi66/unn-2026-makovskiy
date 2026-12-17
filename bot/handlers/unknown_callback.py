from typing import Any

from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger


class UnknownCallbackHandler(Handler):
    def can_handle(self, update: dict[str, Any]) -> bool:
        cq = update.get("callback_query")
        return isinstance(cq, dict) and "id" in cq

    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        await messenger.answer_callback_query(
            callback_query_id=update["callback_query"]["id"],
            text="Эта кнопка не работает, отправьте /start",
        )
        return HandlerStatus.STOP

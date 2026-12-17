from typing import Any

from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger


class OtherMessageHandler(Handler):
    def can_handle(self, update: dict[str, Any]) -> bool:
        message = update.get("message")
        return isinstance(message, dict) and isinstance(message.get("chat"), dict)

    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        await messenger.send_message(
            chat_id=update["message"]["chat"]["id"],
            text="Чтобы заказать пиццу, отправьте /start",
        )
        return HandlerStatus.STOP

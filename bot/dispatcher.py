import asyncio
from typing import Any

from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger


def _user_id(update: dict[str, Any]) -> int | None:
    for field in ("message", "callback_query"):
        obj = update.get(field)
        if isinstance(obj, dict):
            sender = obj.get("from")
            if isinstance(sender, dict):
                uid = sender.get("id")
                if isinstance(uid, int):
                    return uid
    return None


class Dispatcher:
    def __init__(self, messenger: Messenger) -> None:
        self._messenger = messenger
        self._handlers: list[Handler] = []
        self._user_locks: dict[int, asyncio.Lock] = {}

    def add_handlers(self, *handlers: Handler) -> None:
        self._handlers.extend(handlers)

    async def dispatch(self, update: dict[str, Any]) -> None:
        user_id = _user_id(update)
        if user_id is None:
            await self._run_handlers(update)
            return
        lock = self._user_locks.setdefault(user_id, asyncio.Lock())
        async with lock:
            await self._run_handlers(update)

    async def _run_handlers(self, update: dict[str, Any]) -> None:
        for handler in self._handlers:
            if not handler.can_handle(update):
                continue
            if await handler.handle(update, self._messenger) == HandlerStatus.STOP:
                break

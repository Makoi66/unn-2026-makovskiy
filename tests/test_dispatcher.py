import asyncio
import unittest
from typing import Any, override

from fake import Fake

from bot.dispatcher import Dispatcher
from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger


class RecordingHandler(Handler):
    def __init__(self, name: str, calls: list[str], status: HandlerStatus) -> None:
        self._name = name
        self._calls = calls
        self._status = status

    @override
    def can_handle(self, update: dict[str, Any]) -> bool:
        return "message" in update

    @override
    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        self._calls.append(self._name)
        return self._status


class BlockingHandler(Handler):
    def __init__(self) -> None:
        self.events: list[str] = []
        self.entered = asyncio.Event()
        self.release = asyncio.Event()

    @override
    def can_handle(self, update: dict[str, Any]) -> bool:
        return "message" in update

    @override
    async def handle(
        self, update: dict[str, Any], messenger: Messenger
    ) -> HandlerStatus:
        tag = update["message"]["text"]
        self.events.append(f"start:{tag}")
        self.entered.set()
        await self.release.wait()
        self.events.append(f"end:{tag}")
        return HandlerStatus.STOP


class DispatcherChainTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.calls: list[str] = []
        self.dispatcher = Dispatcher(Fake({}))
        self.update = {"update_id": 1, "message": {"text": "hi"}}

    async def test_continue_passes_update_to_next_handler(self) -> None:
        self.dispatcher.add_handlers(
            RecordingHandler("first", self.calls, HandlerStatus.CONTINUE),
            RecordingHandler("second", self.calls, HandlerStatus.CONTINUE),
        )

        await self.dispatcher.dispatch(self.update)

        self.assertEqual(self.calls, ["first", "second"])

    async def test_stop_breaks_chain(self) -> None:
        self.dispatcher.add_handlers(
            RecordingHandler("first", self.calls, HandlerStatus.STOP),
            RecordingHandler("second", self.calls, HandlerStatus.CONTINUE),
        )

        await self.dispatcher.dispatch(self.update)

        self.assertEqual(self.calls, ["first"])

    async def test_update_without_matching_handler_is_ignored(self) -> None:
        self.dispatcher.add_handlers(
            RecordingHandler("first", self.calls, HandlerStatus.STOP)
        )

        await self.dispatcher.dispatch({"update_id": 1, "callback_query": {}})

        self.assertEqual(self.calls, [])

    async def test_same_user_updates_run_sequentially(self) -> None:
        handler = BlockingHandler()
        self.dispatcher.add_handlers(handler)
        first = {"update_id": 1, "message": {"from": {"id": 1}, "text": "a"}}
        second = {"update_id": 2, "message": {"from": {"id": 1}, "text": "b"}}

        t1 = asyncio.create_task(self.dispatcher.dispatch(first))
        await handler.entered.wait()
        t2 = asyncio.create_task(self.dispatcher.dispatch(second))
        await asyncio.sleep(0)

        self.assertEqual(handler.events, ["start:a"])
        handler.release.set()
        await asyncio.gather(t1, t2)
        self.assertEqual(handler.events, ["start:a", "end:a", "start:b", "end:b"])

    async def test_different_users_run_concurrently(self) -> None:
        handler = BlockingHandler()
        self.dispatcher.add_handlers(handler)
        first = {"update_id": 1, "message": {"from": {"id": 1}, "text": "u1"}}
        second = {"update_id": 2, "message": {"from": {"id": 2}, "text": "u2"}}

        t1 = asyncio.create_task(self.dispatcher.dispatch(first))
        t2 = asyncio.create_task(self.dispatcher.dispatch(second))
        await asyncio.sleep(0)
        await asyncio.sleep(0)

        self.assertEqual(sorted(handler.events), ["start:u1", "start:u2"])
        handler.release.set()
        await asyncio.gather(t1, t2)

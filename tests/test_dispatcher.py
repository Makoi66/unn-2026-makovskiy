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
    def handle(self, update: dict[str, Any], messenger: Messenger) -> HandlerStatus:
        self._calls.append(self._name)
        return self._status


class DispatcherChainTest(unittest.TestCase):
    def setUp(self) -> None:
        self.calls: list[str] = []
        self.dispatcher = Dispatcher(Fake({}))
        self.update = {"update_id": 1, "message": {"text": "hi"}}

    def test_continue_passes_update_to_next_handler(self) -> None:
        self.dispatcher.add_handlers(
            RecordingHandler("first", self.calls, HandlerStatus.CONTINUE),
            RecordingHandler("second", self.calls, HandlerStatus.CONTINUE),
        )

        self.dispatcher.dispatch(self.update)

        self.assertEqual(self.calls, ["first", "second"])

    def test_stop_breaks_chain(self) -> None:
        self.dispatcher.add_handlers(
            RecordingHandler("first", self.calls, HandlerStatus.STOP),
            RecordingHandler("second", self.calls, HandlerStatus.CONTINUE),
        )

        self.dispatcher.dispatch(self.update)

        self.assertEqual(self.calls, ["first"])

    def test_update_without_matching_handler_is_ignored(self) -> None:
        self.dispatcher.add_handlers(
            RecordingHandler("first", self.calls, HandlerStatus.STOP)
        )

        self.dispatcher.dispatch({"update_id": 1, "callback_query": {}})

        self.assertEqual(self.calls, [])

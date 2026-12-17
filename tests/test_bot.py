import asyncio
import itertools
import unittest
from collections.abc import AsyncGenerator
from typing import Any

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import TelegramMethod
from aiogram.methods.base import TelegramType
from aiogram.types import InlineKeyboardMarkup, Message, Update

from bot.__main__ import build_dispatcher
from bot.catalog import DRINKS, PIZZAS, SIZES

USER_ID = 7
CHAT_ID = 100
MENU_MESSAGE_ID = 55
THREE_CALLS = ["answerCallbackQuery", "deleteMessage", "sendMessage"]


class RecordingSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[str, TelegramMethod[Any]]] = []

    async def close(self) -> None:
        return None

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,
    ) -> TelegramType:
        del bot, timeout
        name = method.__api_method__
        self.calls.append((name, method))
        if name == "sendMessage":
            return Message.model_validate(
                {
                    "message_id": MENU_MESSAGE_ID,
                    "date": 1700000000,
                    "chat": {
                        "id": getattr(method, "chat_id", CHAT_ID),
                        "type": "private",
                    },
                    "text": getattr(method, "text", ""),
                }
            )
        return True

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,
        chunk_size: int = 65536,
        raise_for_status: bool = True,
    ) -> AsyncGenerator[bytes]:
        del url, headers, timeout, chunk_size, raise_for_status
        if False:
            yield b""

    def methods(self) -> list[str]:
        return [name for name, _ in self.calls]

    def call(self, method_name: str) -> TelegramMethod[Any]:
        found = [m for name, m in self.calls if name == method_name]
        assert len(found) == 1, f"{method_name} called {len(found)} times"
        return found[0]


class BarrierSession(RecordingSession):
    def __init__(self, expected: int) -> None:
        super().__init__()
        self._expected = expected
        self.in_flight: list[str] = []
        self.all_started = asyncio.Event()
        self.release = asyncio.Event()

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,
    ) -> TelegramType:
        self.in_flight.append(method.__api_method__)
        if len(self.in_flight) >= self._expected:
            self.all_started.set()
        await self.release.wait()
        return await super().make_request(bot, method, timeout)


def text_update(text: str, user_id: int = USER_ID, chat_id: int = CHAT_ID) -> Update:
    return Update.model_validate(
        {
            "update_id": 1,
            "message": {
                "message_id": 1,
                "date": 1700000000,
                "from": {"id": user_id, "is_bot": False, "first_name": "U"},
                "chat": {"id": chat_id, "type": "private"},
                "text": text,
            },
        }
    )


def press_update(data: str, user_id: int = USER_ID, chat_id: int = CHAT_ID) -> Update:
    return Update.model_validate(
        {
            "update_id": 2,
            "callback_query": {
                "id": f"cb-{data}",
                "from": {"id": user_id, "is_bot": False, "first_name": "U"},
                "chat_instance": "ci",
                "message": {
                    "message_id": MENU_MESSAGE_ID,
                    "date": 1700000000,
                    "chat": {"id": chat_id, "type": "private"},
                    "text": "menu",
                },
                "data": data,
            },
        }
    )


def buttons(markup: InlineKeyboardMarkup) -> list[tuple[str, str]]:
    return [
        (button.callback_data or "", button.text)
        for row in markup.inline_keyboard
        for button in row
    ]


class AiogramPizzaBotTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.session = RecordingSession()
        self.bot = Bot(token="123456:TESTTOKEN", session=self.session)
        self.dispatcher = build_dispatcher()

    async def send(self, update: Update) -> RecordingSession:
        self.session.calls.clear()
        await self.dispatcher.feed_update(self.bot, update)
        return self.session

    async def test_start_sends_pizza_menu(self) -> None:
        session = await self.send(text_update("/start"))

        self.assertEqual(session.methods(), ["sendMessage"])
        call = session.call("sendMessage")
        self.assertEqual(call.chat_id, CHAT_ID)
        self.assertTrue(call.text)
        self.assertEqual(buttons(call.reply_markup), list(PIZZAS.items()))

    async def test_pizza_press_makes_three_calls_concurrently(self) -> None:
        await self.send(text_update("/start"))
        barrier = BarrierSession(expected=3)
        bot = Bot(token="123456:TESTTOKEN", session=barrier)

        task = asyncio.create_task(
            self.dispatcher.feed_update(bot, press_update("margherita"))
        )
        await asyncio.wait_for(barrier.all_started.wait(), timeout=1)

        self.assertEqual(sorted(barrier.in_flight), THREE_CALLS)
        barrier.release.set()
        await task

    async def test_all_combinations_give_summary_with_button_labels(self) -> None:
        for pizza, size, drink in itertools.product(PIZZAS, SIZES, DRINKS):
            with self.subTest(pizza=pizza, size=size, drink=drink):
                await self.send(text_update("/start"))
                await self.send(press_update(pizza))
                await self.send(press_update(size))

                session = await self.send(press_update(drink))

                self.assertEqual(sorted(session.methods()), THREE_CALLS)
                text = session.call("sendMessage").text
                self.assertIn(PIZZAS[pizza], text)
                self.assertIn(SIZES[size], text)
                self.assertIn(DRINKS[drink], text)

    async def test_repeated_start_forgets_previous_choice(self) -> None:
        await self.send(text_update("/start"))
        await self.send(press_update("margherita"))

        await self.send(text_update("/start"))
        session = await self.send(press_update("small"))

        self.assertEqual(session.methods(), ["answerCallbackQuery"])

    async def test_same_user_updates_run_sequentially(self) -> None:
        await self.send(text_update("/start"))
        barrier = BarrierSession(expected=3)
        bot = Bot(token="123456:TESTTOKEN", session=barrier)

        t1 = asyncio.create_task(
            self.dispatcher.feed_update(bot, press_update("pepperoni"))
        )
        await asyncio.wait_for(barrier.all_started.wait(), timeout=1)
        t2 = asyncio.create_task(
            self.dispatcher.feed_update(bot, press_update("large"))
        )
        await asyncio.sleep(0.05)

        self.assertEqual(len(barrier.in_flight), 3)
        barrier.release.set()
        await asyncio.gather(t1, t2)
        self.assertEqual(len(barrier.in_flight), 6)

    async def test_different_users_run_concurrently(self) -> None:
        barrier = BarrierSession(expected=2)
        bot = Bot(token="123456:TESTTOKEN", session=barrier)

        t1 = asyncio.create_task(
            self.dispatcher.feed_update(
                bot, text_update("/start", user_id=1, chat_id=11)
            )
        )
        t2 = asyncio.create_task(
            self.dispatcher.feed_update(
                bot, text_update("/start", user_id=2, chat_id=22)
            )
        )
        await asyncio.wait_for(barrier.all_started.wait(), timeout=1)

        self.assertEqual(barrier.in_flight, ["sendMessage", "sendMessage"])
        barrier.release.set()
        await asyncio.gather(t1, t2)

    async def test_other_text_gets_hint(self) -> None:
        for text in ["hello", "/start now", "/Start"]:
            with self.subTest(text=text):
                session = await self.send(text_update(text))

                self.assertEqual(session.methods(), ["sendMessage"])
                self.assertIn("/start", session.call("sendMessage").text)

    async def test_unknown_button_is_only_answered(self) -> None:
        session = await self.send(press_update("pineapple"))

        self.assertEqual(session.methods(), ["answerCallbackQuery"])

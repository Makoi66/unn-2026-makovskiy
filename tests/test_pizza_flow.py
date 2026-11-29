import itertools
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fake import RecordingMessenger

from bot.catalog import DRINKS, PIZZAS, SIZES
from bot.dispatcher import Dispatcher
from bot.handlers import get_handlers
from bot.sqlite_storage import SqliteStorage
from bot.storage import Order

USER_ID = 7
CHAT_ID = 100
MENU_MESSAGE_ID = 55
THREE_CALLS = ["answerCallbackQuery", "deleteMessage", "sendMessage"]


def text_message(text: str) -> dict[str, Any]:
    return {
        "update_id": 1,
        "message": {
            "message_id": 1,
            "from": {"id": USER_ID},
            "chat": {"id": CHAT_ID},
            "text": text,
        },
    }


def press(data: str) -> dict[str, Any]:
    return {
        "update_id": 2,
        "callback_query": {
            "id": f"cb-{data}",
            "from": {"id": USER_ID},
            "message": {"message_id": MENU_MESSAGE_ID, "chat": {"id": CHAT_ID}},
            "data": data,
        },
    }


def buttons(params: dict[str, Any]) -> list[tuple[str, str]]:
    rows = params["reply_markup"]["inline_keyboard"]
    return [(button["callback_data"], button["text"]) for row in rows for button in row]


class PizzaFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = str(Path(tmp.name) / "bot.sqlite3")
        self.storage, self.messenger, self.dispatcher = self.start_bot()

    def start_bot(self) -> tuple[SqliteStorage, RecordingMessenger, Dispatcher]:
        storage = SqliteStorage(self.db_path)
        self.addCleanup(storage.close)
        messenger = RecordingMessenger()
        dispatcher = Dispatcher(messenger)
        dispatcher.add_handlers(*get_handlers(storage))
        return storage, messenger, dispatcher

    def send(self, update: dict[str, Any]) -> RecordingMessenger:
        self.messenger.calls.clear()
        self.dispatcher.dispatch(update)
        return self.messenger

    def test_start_sends_pizza_menu(self) -> None:
        messenger = self.send(text_message("/start"))

        self.assertEqual(messenger.methods(), ["sendMessage"])
        params = messenger.params("sendMessage")
        self.assertEqual(params["chat_id"], CHAT_ID)
        self.assertTrue(params["text"])
        self.assertEqual(buttons(params), list(PIZZAS.items()))

    def test_pizza_press_makes_three_calls_and_shows_sizes(self) -> None:
        self.send(text_message("/start"))

        messenger = self.send(press("margherita"))

        self.assertEqual(sorted(messenger.methods()), THREE_CALLS)
        self.assertEqual(
            messenger.params("deleteMessage"),
            {"chat_id": CHAT_ID, "message_id": MENU_MESSAGE_ID},
        )
        self.assertEqual(
            messenger.params("answerCallbackQuery"),
            {"callback_query_id": "cb-margherita"},
        )
        params = messenger.params("sendMessage")
        self.assertEqual(params["chat_id"], CHAT_ID)
        self.assertEqual(buttons(params), list(SIZES.items()))

    def test_size_press_shows_drinks(self) -> None:
        self.send(text_message("/start"))
        self.send(press("pepperoni"))

        messenger = self.send(press("medium"))

        self.assertEqual(sorted(messenger.methods()), THREE_CALLS)
        self.assertEqual(buttons(messenger.params("sendMessage")), list(DRINKS.items()))

    def test_all_combinations_give_summary_with_button_labels(self) -> None:
        for pizza, size, drink in itertools.product(PIZZAS, SIZES, DRINKS):
            with self.subTest(pizza=pizza, size=size, drink=drink):
                self.send(text_message("/start"))
                self.send(press(pizza))
                self.send(press(size))

                messenger = self.send(press(drink))

                self.assertEqual(sorted(messenger.methods()), THREE_CALLS)
                text = messenger.params("sendMessage")["text"]
                self.assertIn(PIZZAS[pizza], text)
                self.assertIn(SIZES[size], text)
                self.assertIn(DRINKS[drink], text)
                self.assertIsNone(self.storage.get_order(USER_ID))

    def test_summary_without_drink_uses_none_label(self) -> None:
        self.send(text_message("/start"))
        self.send(press("hawaiian"))
        self.send(press("large"))

        messenger = self.send(press("none"))

        self.assertIn("Без напитка", messenger.params("sendMessage")["text"])

    def test_repeated_start_forgets_previous_choice(self) -> None:
        self.send(text_message("/start"))
        self.send(press("margherita"))

        self.send(text_message("/start"))

        self.assertEqual(self.storage.get_order(USER_ID), Order())
        messenger = self.send(press("small"))
        self.assertEqual(messenger.methods(), ["answerCallbackQuery"])

    def test_order_survives_restart(self) -> None:
        self.send(text_message("/start"))
        self.send(press("napoletano"))
        self.storage.close()

        self.storage, self.messenger, self.dispatcher = self.start_bot()
        messenger = self.send(press("large"))

        self.assertEqual(buttons(messenger.params("sendMessage")), list(DRINKS.items()))

    def test_order_is_stored_by_user_and_reply_goes_to_chat(self) -> None:
        self.send(text_message("/start"))
        self.send(press("four_cheese"))

        self.assertEqual(self.storage.get_order(USER_ID), Order(pizza="four_cheese"))
        self.assertIsNone(self.storage.get_order(CHAT_ID))

    def test_other_text_gets_hint(self) -> None:
        for text in ["hello", "/start now", "/Start"]:
            with self.subTest(text=text):
                messenger = self.send(text_message(text))

                self.assertEqual(messenger.methods(), ["sendMessage"])
                self.assertIn("/start", messenger.params("sendMessage")["text"])

    def test_message_without_text_gets_hint(self) -> None:
        update = {
            "update_id": 1,
            "message": {
                "message_id": 1,
                "from": {"id": USER_ID},
                "chat": {"id": CHAT_ID},
                "sticker": {"file_id": "abc"},
            },
        }

        messenger = self.send(update)

        self.assertEqual(messenger.methods(), ["sendMessage"])

    def test_unknown_button_is_only_answered(self) -> None:
        messenger = self.send(press("pineapple"))

        self.assertEqual(messenger.methods(), ["answerCallbackQuery"])

    def test_size_before_pizza_is_unknown(self) -> None:
        messenger = self.send(press("small"))

        self.assertEqual(messenger.methods(), ["answerCallbackQuery"])

    def test_drink_before_size_is_unknown(self) -> None:
        self.send(text_message("/start"))
        self.send(press("margherita"))

        messenger = self.send(press("tea"))

        self.assertEqual(messenger.methods(), ["answerCallbackQuery"])

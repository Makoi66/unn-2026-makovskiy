import tempfile
import unittest
from pathlib import Path

from bot.sqlite_storage import SqliteStorage
from bot.storage import Order


class SqliteStorageTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = str(Path(tmp.name) / "nested" / "bot.sqlite3")
        self.storage = self.open()

    def open(self) -> SqliteStorage:
        storage = SqliteStorage(self.path)
        self.addCleanup(storage.close)
        return storage

    def test_unknown_user_has_no_order(self) -> None:
        self.assertIsNone(self.storage.get_order(1))

    def test_save_and_get(self) -> None:
        self.storage.save_order(1, Order(pizza="margherita"))

        self.assertEqual(self.storage.get_order(1), Order(pizza="margherita"))

    def test_save_replaces_previous_order(self) -> None:
        self.storage.save_order(1, Order(pizza="margherita"))
        self.storage.save_order(1, Order(pizza="hawaiian", size="large"))

        self.assertEqual(
            self.storage.get_order(1), Order(pizza="hawaiian", size="large")
        )

    def test_delete(self) -> None:
        self.storage.save_order(1, Order(pizza="margherita"))

        self.storage.delete_order(1)

        self.assertIsNone(self.storage.get_order(1))

    def test_users_are_independent(self) -> None:
        self.storage.save_order(1, Order(pizza="margherita"))
        self.storage.save_order(2, Order(pizza="pepperoni"))

        self.storage.delete_order(1)

        self.assertEqual(self.storage.get_order(2), Order(pizza="pepperoni"))

    def test_order_survives_reopen(self) -> None:
        self.storage.save_order(1, Order(pizza="four_cheese", size="small"))
        self.storage.close()

        reopened = self.open()

        self.assertEqual(
            reopened.get_order(1), Order(pizza="four_cheese", size="small")
        )

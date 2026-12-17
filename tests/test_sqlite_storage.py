import tempfile
import unittest
from pathlib import Path

from bot.sqlite_storage import SqliteStorage
from bot.storage import Order


class SqliteStorageTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = str(Path(tmp.name) / "nested" / "bot.sqlite3")
        self.storage = await self.open()

    async def open(self) -> SqliteStorage:
        storage = await SqliteStorage.create(self.path)
        self.addAsyncCleanup(storage.close)
        return storage

    async def test_unknown_user_has_no_order(self) -> None:
        self.assertIsNone(await self.storage.get_order(1))

    async def test_save_and_get(self) -> None:
        await self.storage.save_order(1, Order(pizza="margherita"))

        self.assertEqual(await self.storage.get_order(1), Order(pizza="margherita"))

    async def test_save_replaces_previous_order(self) -> None:
        await self.storage.save_order(1, Order(pizza="margherita"))
        await self.storage.save_order(1, Order(pizza="hawaiian", size="large"))

        self.assertEqual(
            await self.storage.get_order(1), Order(pizza="hawaiian", size="large")
        )

    async def test_delete(self) -> None:
        await self.storage.save_order(1, Order(pizza="margherita"))

        await self.storage.delete_order(1)

        self.assertIsNone(await self.storage.get_order(1))

    async def test_users_are_independent(self) -> None:
        await self.storage.save_order(1, Order(pizza="margherita"))
        await self.storage.save_order(2, Order(pizza="pepperoni"))

        await self.storage.delete_order(1)

        self.assertEqual(await self.storage.get_order(2), Order(pizza="pepperoni"))

    async def test_order_survives_reopen(self) -> None:
        await self.storage.save_order(1, Order(pizza="four_cheese", size="small"))
        await self.storage.close()

        reopened = await self.open()

        self.assertEqual(
            await reopened.get_order(1), Order(pizza="four_cheese", size="small")
        )

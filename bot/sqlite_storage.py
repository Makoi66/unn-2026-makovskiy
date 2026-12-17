import asyncio
from pathlib import Path

import aiosqlite

from bot.storage import Order, Storage


class SqliteStorage(Storage):
    def __init__(self, conn: aiosqlite.Connection) -> None:
        self._conn = conn
        self._lock = asyncio.Lock()

    @classmethod
    async def create(cls, path: str) -> SqliteStorage:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        conn = await aiosqlite.connect(path)
        await conn.execute(
            "CREATE TABLE IF NOT EXISTS orders"
            "(user_id INTEGER PRIMARY KEY, pizza TEXT, size TEXT)"
        )
        await conn.commit()
        return cls(conn)

    async def get_order(self, user_id: int) -> Order | None:
        async with (
            self._lock,
            self._conn.execute(
                "SELECT pizza, size FROM orders WHERE user_id = ?", (user_id,)
            ) as cursor,
        ):
            row = await cursor.fetchone()
        if row is None:
            return None
        return Order(pizza=row[0], size=row[1])

    async def save_order(self, user_id: int, order: Order) -> None:
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO orders (user_id, pizza, size) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE "
                "SET pizza = excluded.pizza, size = excluded.size",
                (user_id, order.pizza, order.size),
            )
            await self._conn.commit()

    async def delete_order(self, user_id: int) -> None:
        async with self._lock:
            await self._conn.execute("DELETE FROM orders WHERE user_id = ?", (user_id,))
            await self._conn.commit()

    async def close(self) -> None:
        await self._conn.close()

import sqlite3
from pathlib import Path

from bot.storage import Order, Storage


class SqliteStorage(Storage):
    def __init__(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path)
        with self._conn:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS orders"
                "(user_id INTEGER PRIMARY KEY, pizza TEXT, size TEXT)"
            )

    def get_order(self, user_id: int) -> Order | None:
        row = self._conn.execute(
            "SELECT pizza, size FROM orders WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row is None:
            return None
        return Order(pizza=row[0], size=row[1])

    def save_order(self, user_id: int, order: Order) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO orders (user_id, pizza, size) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE "
                "SET pizza = excluded.pizza, size = excluded.size",
                (user_id, order.pizza, order.size),
            )

    def delete_order(self, user_id: int) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM orders WHERE user_id = ?", (user_id,))

    def close(self) -> None:
        self._conn.close()

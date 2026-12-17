import asyncio
import contextlib
import unittest
from typing import Any

from fake import Fake

from bot.dispatcher import Dispatcher
from bot.long_polling import fetch_updates, start_long_polling
from bot.messenger import Messenger


class FetchUpdatesTest(unittest.IsolatedAsyncioTestCase):
    async def test_requests_updates_with_offset(self) -> None:
        update = {"update_id": 10, "message": {"chat": {"id": 1}, "text": "hi"}}
        requested: list[dict[str, Any]] = []

        async def fake_get_updates(**params: object) -> list[dict[str, Any]]:
            requested.append(dict(params))
            return [update]

        messenger: Messenger = Fake({"get_updates": fake_get_updates})

        updates, next_offset = await fetch_updates(messenger, offset=5)

        self.assertEqual(
            requested,
            [
                {
                    "offset": 5,
                    "limit": 100,
                    "timeout": 30,
                    "allowed_updates": ["message", "callback_query"],
                }
            ],
        )
        self.assertEqual(updates, [update])
        self.assertEqual(next_offset, 11)

    async def test_no_updates_keeps_offset(self) -> None:
        async def fake_get_updates(**_: object) -> list[dict[str, Any]]:
            return []

        messenger: Messenger = Fake({"get_updates": fake_get_updates})

        updates, next_offset = await fetch_updates(messenger, offset=7)

        self.assertEqual(updates, [])
        self.assertEqual(next_offset, 7)

    async def test_offset_is_max_update_id_plus_one(self) -> None:
        batch = [{"update_id": 100}, {"update_id": 50}]

        async def fake_get_updates(**_: object) -> list[dict[str, Any]]:
            return batch

        messenger: Messenger = Fake({"get_updates": fake_get_updates})

        updates, next_offset = await fetch_updates(messenger, offset=0)

        self.assertEqual(updates, batch)
        self.assertEqual(next_offset, 101)

    async def test_next_poll_starts_before_dispatch_finishes(self) -> None:
        offsets: list[object] = []
        second_poll = asyncio.Event()
        dispatch_started = asyncio.Event()
        finish_dispatch = asyncio.Event()

        async def fake_get_updates(**params: object) -> list[dict[str, Any]]:
            offsets.append(params["offset"])
            if len(offsets) == 1:
                return [{"update_id": 41}, {"update_id": 42}]
            second_poll.set()
            await asyncio.Future()
            return []

        async def fake_dispatch(_update: dict[str, Any]) -> None:
            dispatch_started.set()
            await finish_dispatch.wait()

        messenger: Messenger = Fake({"get_updates": fake_get_updates})
        dispatcher: Dispatcher = Fake({"dispatch": fake_dispatch})

        task = asyncio.create_task(start_long_polling(dispatcher, messenger))
        try:
            await asyncio.wait_for(second_poll.wait(), timeout=1)
            await asyncio.wait_for(dispatch_started.wait(), timeout=1)
            self.assertEqual(offsets, [0, 43])
        finally:
            finish_dispatch.set()
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

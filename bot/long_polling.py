import asyncio
import logging
from typing import Any

from bot.dispatcher import Dispatcher
from bot.messenger import Messenger

RETRY_DELAY = 5
QUEUE_MAXSIZE = 100

logger = logging.getLogger(__name__)


async def fetch_updates(
    messenger: Messenger, offset: int
) -> tuple[list[dict[str, Any]], int]:
    updates = await messenger.get_updates(
        offset=offset,
        limit=QUEUE_MAXSIZE,
        timeout=30,
        allowed_updates=["message", "callback_query"],
    )
    next_offset = offset
    for update in updates:
        next_offset = max(next_offset, update["update_id"] + 1)
    return updates, next_offset


async def produce_updates(
    messenger: Messenger,
    queue: asyncio.Queue[dict[str, Any]],
    offset: int = 0,
) -> None:
    while True:
        try:
            updates, next_offset = await fetch_updates(messenger, offset)
            for update in updates:
                await queue.put(update)
            offset = next_offset
        except Exception:
            logger.exception("Polling failed! Retrying in %s s", RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)


async def consume_updates(
    dispatcher: Dispatcher,
    queue: asyncio.Queue[dict[str, Any]],
) -> None:
    tasks: set[asyncio.Task[None]] = set()
    while True:
        update = await queue.get()
        task = asyncio.create_task(_dispatch_one(dispatcher, queue, update))
        tasks.add(task)
        task.add_done_callback(tasks.discard)


async def _dispatch_one(
    dispatcher: Dispatcher,
    queue: asyncio.Queue[dict[str, Any]],
    update: dict[str, Any],
) -> None:
    try:
        await dispatcher.dispatch(update)
    except Exception:
        logger.exception("Failed to handle update %s", update.get("update_id"))
    finally:
        queue.task_done()


async def start_long_polling(dispatcher: Dispatcher, messenger: Messenger) -> None:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=QUEUE_MAXSIZE)
    async with asyncio.TaskGroup() as group:
        group.create_task(produce_updates(messenger, queue))
        group.create_task(consume_updates(dispatcher, queue))

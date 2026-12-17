import asyncio
from typing import Any

from bot.messenger import Messenger


def callback_data(update: dict[str, Any]) -> str | None:
    cq = update.get("callback_query")
    if not isinstance(cq, dict) or not isinstance(cq.get("message"), dict):
        return None
    data = cq.get("data")
    return data if isinstance(data, str) else None


async def next_step(
    messenger: Messenger,
    cq: dict[str, Any],
    text: str,
    markup: dict[str, Any] | None = None,
) -> None:
    chat_id = cq["message"]["chat"]["id"]
    send = (
        messenger.send_message(chat_id=chat_id, text=text)
        if markup is None
        else messenger.send_message(chat_id=chat_id, text=text, reply_markup=markup)
    )
    await asyncio.gather(
        messenger.delete_message(
            chat_id=chat_id, message_id=cq["message"]["message_id"]
        ),
        send,
        messenger.answer_callback_query(callback_query_id=cq["id"]),
    )

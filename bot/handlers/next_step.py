import asyncio

from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


async def next_step(
    callback: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    message = callback.message
    bot = callback.bot
    if not isinstance(message, Message) or bot is None:
        return
    await asyncio.gather(
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id),
        bot.send_message(chat_id=message.chat.id, text=text, reply_markup=reply_markup),
        bot.answer_callback_query(callback_query_id=callback.id),
    )

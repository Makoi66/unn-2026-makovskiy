from aiogram import Router
from aiogram.types import CallbackQuery, Message


def create_router() -> Router:
    router = Router()

    @router.callback_query()
    async def unknown_callback(callback: CallbackQuery) -> None:
        await callback.answer("Эта кнопка не работает, отправьте /start")

    @router.message()
    async def other_message(message: Message) -> None:
        await message.answer("Чтобы заказать пиццу, отправьте /start")

    return router

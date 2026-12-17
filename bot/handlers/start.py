from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.catalog import PIZZAS, keyboard
from bot.states import OrderState


def create_router() -> Router:
    router = Router()

    @router.message(F.text == "/start")
    async def start(message: Message, state: FSMContext) -> None:
        await state.set_state(OrderState.pizza)
        await state.set_data({})
        await message.answer("Выберите пиццу:", reply_markup=keyboard(PIZZAS))

    return router

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.catalog import DRINKS, PIZZAS, SIZES, keyboard
from bot.handlers.next_step import next_step
from bot.states import OrderState


def create_router() -> Router:
    router = Router()

    @router.callback_query(StateFilter(None, OrderState.pizza), F.data.in_(PIZZAS))
    async def choose_pizza(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(OrderState.size)
        await state.set_data({"pizza": callback.data})
        await next_step(callback, "Выберите размер:", keyboard(SIZES))

    @router.callback_query(OrderState.size, F.data.in_(SIZES))
    async def choose_size(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(OrderState.drink)
        await state.update_data(size=callback.data)
        await next_step(callback, "Выберите напиток:", keyboard(DRINKS))

    @router.callback_query(OrderState.drink, F.data.in_(DRINKS))
    async def choose_drink(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        await state.clear()
        drink = callback.data or ""
        text = (
            "Ваш заказ:\n"
            f"Пицца: {PIZZAS[data['pizza']]}\n"
            f"Размер: {SIZES[data['size']]}\n"
            f"Напиток: {DRINKS[drink]}"
        )
        await next_step(callback, text)

    return router

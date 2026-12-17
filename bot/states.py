from aiogram.fsm.state import State, StatesGroup


class OrderState(StatesGroup):
    pizza = State()
    size = State()
    drink = State()

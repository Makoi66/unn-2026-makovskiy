from bot.handlers.handler import Handler
from bot.handlers.other_message import OtherMessageHandler
from bot.handlers.pizza_drink import PizzaDrinkHandler
from bot.handlers.pizza_size import PizzaSizeHandler
from bot.handlers.pizza_type import PizzaTypeHandler
from bot.handlers.start import StartHandler
from bot.handlers.unknown_callback import UnknownCallbackHandler
from bot.storage import Storage


def get_handlers(storage: Storage) -> list[Handler]:
    return [
        StartHandler(storage),
        PizzaTypeHandler(storage),
        PizzaSizeHandler(storage),
        PizzaDrinkHandler(storage),
        UnknownCallbackHandler(),
        OtherMessageHandler(),
    ]

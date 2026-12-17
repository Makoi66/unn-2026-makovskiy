from aiogram import Router

from bot.handlers import fallback, order, start


def get_routers() -> list[Router]:
    return [start.create_router(), order.create_router(), fallback.create_router()]

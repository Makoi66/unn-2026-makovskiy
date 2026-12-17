from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

PIZZAS = {
    "margherita": "Маргарита",
    "pepperoni": "Пепперони",
    "four_cheese": "4 сыра",
    "hawaiian": "Гавайская",
    "napoletano": "Неаполитанская",
}
SIZES = {"small": "Маленькая", "medium": "Средняя", "large": "Большая"}
DRINKS = {
    "juice": "Сок",
    "mors": "Морс",
    "tea": "Чай",
    "cola": "Кола",
    "none": "Без напитка",
}


def keyboard(items: dict[str, str]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=code)]
            for code, label in items.items()
        ]
    )

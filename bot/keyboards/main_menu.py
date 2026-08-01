from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from bot.i18n import t


def main_menu_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t(user_id, "menu.library")),
                KeyboardButton(text=t(user_id, "menu.help")),
            ],
            [
                KeyboardButton(text=t(user_id, "menu.language")),
                KeyboardButton(text=t(user_id, "menu.cancel")),
            ],
        ],
        resize_keyboard=True,
    )


def start_inline_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "menu.library"),
                    callback_data="menu:library",
                ),
                InlineKeyboardButton(
                    text=t(user_id, "menu.help"),
                    callback_data="menu:help",
                ),
            ],
        ]
    )

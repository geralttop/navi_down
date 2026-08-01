from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import SUPPORTED_LANGS, t


def language_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, f"lang.{lang}"),
                    callback_data=f"menu:lang:{lang}",
                )
            ]
            for lang in SUPPORTED_LANGS
        ],
    )

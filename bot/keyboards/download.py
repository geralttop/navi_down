from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import t


def link_conflict_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "dl.replace"),
                    callback_data="dl:replace",
                ),
                InlineKeyboardButton(
                    text=t(user_id, "common.cancel"),
                    callback_data="dl:cancel",
                ),
            ],
        ]
    )


def failed_tracks_keyboard(user_id: int, *, allow_skip: bool) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=t(user_id, "dl.retry_failed"),
                callback_data="dl:retry_failed",
            ),
        ],
    ]
    if allow_skip:
        rows.append(
            [
                InlineKeyboardButton(
                    text=t(user_id, "dl.skip_failed"),
                    callback_data="dl:skip_failed",
                ),
            ],
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def save_failed_prompt_keyboard(user_id: int, *, action: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "dl.save_failed_yes"),
                    callback_data=f"dl:save_failed:yes:{action}",
                ),
                InlineKeyboardButton(
                    text=t(user_id, "dl.save_failed_no"),
                    callback_data=f"dl:save_failed:no:{action}",
                ),
            ],
        ]
    )


def lyrics_backlog_keyboard(user_id: int, *, context: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.backlog.yes"),
                    callback_data=f"lyrics_backlog:yes:{context}",
                ),
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.backlog.no"),
                    callback_data=f"lyrics_backlog:no:{context}",
                ),
            ],
        ]
    )

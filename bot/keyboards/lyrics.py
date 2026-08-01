from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import t
from bot.models import LyricsCandidate
from bot.services.lyrics import candidate_label


def lyrics_confirm_mode_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.auto_mode"),
                    callback_data="lyrics:confirm_mode:auto",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.interactive_mode"),
                    callback_data="lyrics:confirm_mode:interactive",
                ),
            ],
            [InlineKeyboardButton(text=t(user_id, "common.cancel"), callback_data="lyrics:cancel")],
        ]
    )


def lyrics_overwrite_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.only_empty"),
                    callback_data="lyrics:mode:empty_only",
                ),
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.replace_all"),
                    callback_data="lyrics:mode:all",
                ),
            ],
            [InlineKeyboardButton(text=t(user_id, "common.cancel"), callback_data="lyrics:cancel")],
        ]
    )


def lyrics_confirm_replace_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "lyrics.replace"),
                    callback_data="lyrics:confirm:yes",
                ),
                InlineKeyboardButton(text=t(user_id, "common.cancel"), callback_data="lyrics:cancel"),
            ],
        ]
    )


def lyrics_picker_keyboard(
    user_id: int,
    candidates: list[LyricsCandidate],
    track_index: int,
) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=candidate_label(candidate),
                callback_data=f"lyrics:pick:{idx}:{track_index}",
            )
        ]
        for idx, candidate in enumerate(candidates)
    ]
    rows.append([
        InlineKeyboardButton(
            text=t(user_id, "lyrics.custom_query"),
            callback_data=f"lyrics:custom:{track_index}",
        ),
        InlineKeyboardButton(
            text=t(user_id, "lyrics.skip"),
            callback_data=f"lyrics:skip:{track_index}",
        ),
        InlineKeyboardButton(text=t(user_id, "common.cancel"), callback_data="lyrics:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def lyrics_not_found_keyboard(
    user_id: int,
    track_index: int,
    *,
    album_mode: bool,
) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=t(user_id, "lyrics.custom_query"),
                callback_data=f"lyrics:custom:{track_index}",
            ),
        ],
    ]
    if album_mode:
        rows.append([
            InlineKeyboardButton(
                text=t(user_id, "lyrics.skip"),
                callback_data=f"lyrics:notfound_skip:{track_index}",
            ),
        ])
    rows.append([
        InlineKeyboardButton(text=t(user_id, "common.cancel"), callback_data="lyrics:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

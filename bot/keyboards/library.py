from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import t
from bot.services.library import LIBRARY_PAGE_SIZE, page_count


def library_keyboard(
    user_id: int,
    labels: list[str],
    current_page: int,
    page_size: int = LIBRARY_PAGE_SIZE,
    *,
    search_active: bool = False,
) -> InlineKeyboardMarkup:
    total_pages = page_count(len(labels), page_size)
    start = current_page * page_size
    chunk = labels[start : start + page_size]

    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"lib:t:{start + index}",
            )
        ]
        for index, label in enumerate(chunk)
    ]

    if total_pages > 1:
        prev_page = (current_page - 1) % total_pages
        next_page = (current_page + 1) % total_pages
        rows.append([
            InlineKeyboardButton(text="◀", callback_data=f"lib:p:{prev_page}"),
            InlineKeyboardButton(
                text=f"{current_page + 1}/{total_pages}",
                callback_data="lib:noop",
            ),
            InlineKeyboardButton(text="▶", callback_data=f"lib:p:{next_page}"),
        ])

    search_row = [InlineKeyboardButton(text=t(user_id, "library.search"), callback_data="lib:search")]
    if search_active:
        search_row.append(
            InlineKeyboardButton(text=t(user_id, "library.reset"), callback_data="lib:search:clear")
        )
    rows.append(search_row)

    rows.append([
        InlineKeyboardButton(text=t(user_id, "library.refresh"), callback_data="lib:refresh"),
        InlineKeyboardButton(text=t(user_id, "library.close"), callback_data="lib:close"),
    ])
    rows.append([
        InlineKeyboardButton(
            text=t(user_id, "library.lyrics_queue"),
            callback_data="lib:lyrics_queue",
        ),
    ])

    return InlineKeyboardMarkup(inline_keyboard=rows)

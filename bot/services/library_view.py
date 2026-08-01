from aiogram.types import Message

from bot.i18n import plural, t
from bot.keyboards.library import library_keyboard
from bot.models import DownloadSession
from bot.services.library import LIBRARY_PAGE_SIZE, filter_library, page_count, scan_library


def library_text(session: DownloadSession) -> str:
    user_id = session.user_id
    total = len(session.library_paths)
    pages = page_count(total, LIBRARY_PAGE_SIZE)
    header = t(
        user_id,
        "library.title",
        count=total,
        tracks=plural(user_id, "track", total),
    )
    if session.library_search_query:
        header += t(user_id, "library.search_active", query=session.library_search_query)
    return (
        f"{header}\n"
        f"{t(user_id, 'library.page', current=session.library_page + 1, total=max(pages, 1))}\n\n"
        f"{t(user_id, 'library.select')}"
    )


def refresh_library_lists(session: DownloadSession) -> None:
    paths, labels = scan_library()
    if session.library_search_query:
        paths, labels = filter_library(paths, labels, session.library_search_query)
    session.library_paths = paths
    session.library_labels = labels
    pages = page_count(len(paths), LIBRARY_PAGE_SIZE)
    if pages == 0:
        session.library_page = 0
    elif session.library_page >= pages:
        session.library_page = pages - 1


async def send_library_page(message: Message, session: DownloadSession) -> None:
    await message.answer(
        library_text(session),
        reply_markup=library_keyboard(
            session.user_id,
            session.library_labels,
            session.library_page,
            search_active=bool(session.library_search_query),
        ),
    )


async def edit_library_page(message: Message, session: DownloadSession) -> None:
    await message.edit_text(
        library_text(session),
        reply_markup=library_keyboard(
            session.user_id,
            session.library_labels,
            session.library_page,
            search_active=bool(session.library_search_query),
        ),
    )

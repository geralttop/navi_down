import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import settings
from bot.handlers.metadata import show_metadata_card
from bot.i18n import t
from bot.services.library import filter_library, scan_library
from bot.services.library_view import (
    edit_library_page,
    refresh_library_lists,
    send_library_page,
)
from bot.services.session import sessions
from bot.services.tags import cleanup_temp, read_metadata
from bot.states import LibraryStates

logger = logging.getLogger(__name__)

router = Router()


@router.message(Command("library"))
async def cmd_library(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return

    await state.clear()
    await open_library(message, message.from_user.id)


@router.callback_query(F.data == "lib:noop")
async def library_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data == "lib:close")
async def library_close(callback: CallbackQuery, state: FSMContext) -> None:
    user_id = callback.from_user.id if callback.from_user else 0
    if callback.from_user:
        session = sessions.clear(callback.from_user.id)
        if session:
            cleanup_temp(session.temp_dir)
    await state.clear()
    if callback.message:
        await callback.message.edit_text(t(user_id, "library.closed"))
    await callback.answer()


@router.callback_query(F.data == "lib:refresh")
async def library_refresh(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session or not session.library_paths:
        await state.clear()
        await _open_library(callback.message, uid, edit=True)
        await callback.answer(t(uid, "library.refreshed"))
        return

    await state.clear()
    refresh_library_lists(session)
    await edit_library_page(callback.message, session)
    await callback.answer(t(uid, "library.refreshed"))


@router.callback_query(F.data == "lib:search")
async def library_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session or not session.library_paths:
        await callback.answer(t(uid, "common.open_library_again"), show_alert=True)
        return

    await state.set_state(LibraryStates.waiting_search_query)
    await callback.message.answer(t(uid, "library.search_prompt"))
    await callback.answer()


@router.callback_query(F.data == "lib:search:clear")
async def library_search_clear(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session:
        await callback.answer(t(uid, "common.open_library_again"), show_alert=True)
        return

    session.library_search_query = ""
    session.library_page = 0
    refresh_library_lists(session)
    await state.clear()
    await edit_library_page(callback.message, session)
    await callback.answer(t(uid, "library.search_cleared"))


@router.message(LibraryStates.waiting_search_query, F.text)
async def library_search_submit(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return

    uid = message.from_user.id
    session = sessions.get(uid)
    if not session:
        await message.answer(t(uid, "common.open_library_again"))
        await state.clear()
        return

    query = message.text.strip()
    session.library_search_query = query
    paths, labels = scan_library()
    session.library_paths, session.library_labels = filter_library(paths, labels, query)
    session.library_page = 0
    await state.clear()

    if not session.library_paths:
        await message.answer(t(uid, "library.search_none", query=query))
        session.library_search_query = ""
        refresh_library_lists(session)

    await send_library_page(message, session)


@router.message(LibraryStates.waiting_search_query)
async def library_search_invalid(message: Message) -> None:
    if not message.from_user:
        return
    await message.answer(t(message.from_user.id, "library.search_invalid"))


@router.callback_query(F.data.startswith("lib:p:"))
async def library_page(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session or not session.library_paths:
        await callback.answer(t(uid, "common.open_library_again"), show_alert=True)
        return

    session.library_page = int(callback.data.split(":")[-1])
    await edit_library_page(callback.message, session)
    await callback.answer()


@router.callback_query(F.data == "lib:back")
async def library_back(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session or not session.library_paths:
        await callback.answer(t(uid, "common.open_library"), show_alert=True)
        return

    cleanup_temp(session.temp_dir)
    session.edit_mode = False
    session.tracks = []
    session.card_message_id = None
    await state.clear()

    await edit_library_page(callback.message, session)
    await callback.answer()


@router.callback_query(F.data.startswith("lib:t:"))
async def library_select_track(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session or not session.library_paths:
        await callback.answer(t(uid, "common.open_library_again"), show_alert=True)
        return

    index = int(callback.data.split(":")[-1])
    if index < 0 or index >= len(session.library_paths):
        await callback.answer(t(uid, "common.track_not_found"), show_alert=True)
        return

    path = session.library_paths[index]
    if not path.exists():
        await callback.answer(t(uid, "library.file_removed"), show_alert=True)
        return

    session.edit_mode = True
    session.album_mode = False
    session.per_track_mode = False
    session.tracks = [read_metadata(path)]
    session.common_metadata = None
    session.card_message_id = None

    await callback.answer()
    await callback.message.edit_text(
        t(uid, "library.editing", path=path),
        parse_mode="Markdown",
    )
    await show_metadata_card(callback.message, session, state)


async def open_library(message: Message, user_id: int, *, edit: bool = False) -> None:
    await _open_library(message, user_id, edit=edit)


async def _open_library(message: Message, user_id: int, *, edit: bool = False) -> None:
    paths, labels = scan_library()

    if not paths:
        text = t(user_id, "library.empty")
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    existing = sessions.get(user_id)
    if existing:
        cleanup_temp(existing.temp_dir)
        sessions.clear(user_id)

    session = sessions.create(user_id, settings.temp_dir)
    session.library_paths = paths
    session.library_labels = labels
    session.library_page = 0
    session.library_search_query = ""

    if edit:
        await edit_library_page(message, session)
    else:
        await send_library_page(message, session)

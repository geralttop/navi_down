import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import settings
from bot.i18n import t
from bot.keyboards.download import lyrics_backlog_keyboard
from bot.services.library import scan_library
from bot.services.lyrics_backlog_store import library_relative_path, lyrics_backlog_store
from bot.services.tags import read_metadata

logger = logging.getLogger(__name__)

router = Router()

PENDING_LYRICS_BACKLOG = "pending_lyrics_backlog"


def build_backlog_item(path: Path, meta) -> dict:
    return {
        "library_path": library_relative_path(path),
        "title": meta.title,
        "artist": meta.artist,
        "album": meta.album,
        "track_number": meta.track_number,
    }


def scan_library_without_lyrics() -> list[dict]:
    paths, _ = scan_library(settings.music_dir)
    known = lyrics_backlog_store.known_paths()
    items: list[dict] = []

    for path in paths:
        rel = library_relative_path(path)
        if rel in known:
            continue
        meta = read_metadata(path)
        if meta.lyrics:
            continue
        items.append(build_backlog_item(path, meta))

    return items


async def offer_lyrics_backlog_prompt(
    message: Message,
    state: FSMContext,
    user_id: int,
    items: list[dict],
    *,
    context: str,
) -> None:
    if not items:
        return

    await state.update_data({PENDING_LYRICS_BACKLOG: items})
    prompt_key = (
        "lyrics.backlog.prompt_on_apply"
        if context == "on_apply"
        else "lyrics.backlog.scan_prompt"
    )
    await message.answer(
        t(user_id, prompt_key, count=len(items)),
        reply_markup=lyrics_backlog_keyboard(user_id, context=context),
    )


@router.message(Command("lyrics_queue"))
async def cmd_lyrics_queue(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return

    uid = message.from_user.id
    items = scan_library_without_lyrics()
    if not items:
        await message.answer(t(uid, "lyrics.backlog.none"))
        return

    await offer_lyrics_backlog_prompt(message, state, uid, items, context="scan")


@router.callback_query(F.data == "lib:lyrics_queue")
async def library_lyrics_queue(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    items = scan_library_without_lyrics()
    if not items:
        await callback.answer(t(uid, "lyrics.backlog.none"), show_alert=True)
        return

    await callback.answer()
    await offer_lyrics_backlog_prompt(callback.message, state, uid, items, context="scan")


@router.callback_query(F.data.startswith("lyrics_backlog:yes:"))
async def lyrics_backlog_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    data = await state.get_data()
    items = data.get(PENDING_LYRICS_BACKLOG, [])
    if not items:
        await callback.answer(t(uid, "common.session_expired"), show_alert=True)
        return

    context = callback.data.split(":")[-1] if callback.data else "scan"
    source = "on_apply" if context == "on_apply" else "library_scan"
    added = lyrics_backlog_store.add_entries(user_id=uid, items=items, source=source)
    await state.update_data({PENDING_LYRICS_BACKLOG: None})

    if added:
        await callback.message.edit_text(t(uid, "lyrics.backlog.added", count=added))
    else:
        await callback.message.edit_text(t(uid, "lyrics.backlog.none"))
    await callback.answer()


@router.callback_query(F.data.startswith("lyrics_backlog:no:"))
async def lyrics_backlog_decline(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    await state.update_data({PENDING_LYRICS_BACKLOG: None})
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await callback.answer()

import asyncio
import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.handlers.metadata import (
    lyrics_saved_message,
    persist_track_to_file,
    show_metadata_card,
)
from bot.i18n import t
from bot.keyboards.lyrics import (
    lyrics_confirm_mode_keyboard,
    lyrics_confirm_replace_keyboard,
    lyrics_not_found_keyboard,
    lyrics_overwrite_keyboard,
    lyrics_picker_keyboard,
)
from bot.models import DownloadSession
from bot.services.lyrics import (
    apply_lyrics_to_track,
    fetch_genius_lyrics,
    overwrite_mode_label,
    search_for_track,
    search_genius_by_query,
    should_apply_in_batch,
)
from bot.services.session import sessions
from bot.states import LyricsStates

logger = logging.getLogger(__name__)

router = Router()


@router.callback_query(F.data == "meta:lyrics")
async def start_lyrics_fetch(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    uid = session.user_id
    is_album = session.album_mode and len(session.tracks) > 1
    if is_album:
        if _any_track_has_lyrics(session):
            await callback.message.answer(
                t(uid, "lyrics.overwrite_prompt"),
                reply_markup=lyrics_overwrite_keyboard(uid),
            )
            await callback.answer()
            return
        session.lyrics_overwrite_mode = "empty_only"
        await callback.answer()
        await _ask_confirm_mode(callback.message, session)
        return

    track = session.tracks[0]
    if track.lyrics:
        await callback.message.answer(
            t(uid, "lyrics.replace_prompt"),
            reply_markup=lyrics_confirm_replace_keyboard(uid),
        )
        await callback.answer()
        return

    await callback.answer()
    await _process_single_track(callback.message, session, state, track_index=0)


@router.callback_query(F.data == "lyrics:mode:empty_only")
async def lyrics_mode_empty(callback: CallbackQuery, state: FSMContext) -> None:
    await _start_album_with_mode(callback, state, "empty_only")


@router.callback_query(F.data == "lyrics:mode:all")
async def lyrics_mode_all(callback: CallbackQuery, state: FSMContext) -> None:
    await _start_album_with_mode(callback, state, "all")


@router.callback_query(F.data == "lyrics:confirm_mode:auto")
async def lyrics_confirm_mode_auto(callback: CallbackQuery, state: FSMContext) -> None:
    await _start_album_with_confirm_mode(callback, state, no_confirm=True)


@router.callback_query(F.data == "lyrics:confirm_mode:interactive")
async def lyrics_confirm_mode_interactive(callback: CallbackQuery, state: FSMContext) -> None:
    await _start_album_with_confirm_mode(callback, state, no_confirm=False)


@router.callback_query(F.data == "lyrics:confirm:yes")
async def lyrics_confirm_yes(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    await callback.answer()
    await _process_single_track(callback.message, session, state, track_index=0)


@router.callback_query(F.data == "lyrics:cancel")
async def lyrics_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if callback.message and callback.from_user:
        await callback.message.edit_text(t(callback.from_user.id, "lyrics.cancelled"))
    await callback.answer()


@router.callback_query(F.data.startswith("lyrics:custom:"))
async def lyrics_custom_query_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    track_index = int(callback.data.split(":")[-1])
    if track_index < 0 or track_index >= len(session.tracks):
        await callback.answer(t(session.user_id, "common.track_not_found"), show_alert=True)
        return

    await state.set_state(LyricsStates.waiting_custom_query)
    await state.update_data(lyrics_track_index=track_index)
    await callback.message.answer(t(session.user_id, "lyrics.custom_hint"))
    await callback.answer()


@router.message(LyricsStates.waiting_custom_query, F.text)
async def lyrics_custom_query_submit(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return

    user_id = message.from_user.id
    session = sessions.get(user_id)
    if not session or not session.tracks:
        await message.answer(t(user_id, "common.session_expired"))
        await state.clear()
        return

    data = await state.get_data()
    track_index = data.get("lyrics_track_index")
    if track_index is None:
        await message.answer(t(user_id, "lyrics.search_expired"))
        await state.clear()
        return

    query = message.text.strip()
    if not query:
        await message.answer(t(user_id, "lyrics.query_empty"))
        return

    track = session.tracks[track_index]
    status = await message.answer(t(user_id, "lyrics.searching_query", query=query))

    try:
        candidates = await asyncio.to_thread(search_genius_by_query, query)
    except Exception as exc:
        await status.edit_text(t(user_id, "lyrics.error", error=exc))
        return

    if not candidates:
        await status.edit_text(t(user_id, "lyrics.not_found_query"))
        return

    is_album = session.album_mode and len(session.tracks) > 1
    if is_album and session.lyrics_pending_index is None:
        session.lyrics_pending_index = track_index + 1

    await state.clear()
    await _show_candidates_picker(
        message,
        session,
        track_index,
        candidates,
        status_message=status,
    )


@router.message(LyricsStates.waiting_custom_query)
async def lyrics_custom_query_invalid(message: Message) -> None:
    if not message.from_user:
        return
    await message.answer(t(message.from_user.id, "lyrics.query_invalid"))


@router.callback_query(F.data.startswith("lyrics:pick:"))
async def lyrics_pick(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    uid = session.user_id
    _, _, candidate_idx, track_idx = callback.data.split(":")
    candidate_idx = int(candidate_idx)
    track_idx = int(track_idx)

    if candidate_idx >= len(session.lyrics_candidates):
        await callback.answer(t(uid, "lyrics.candidate_missing"), show_alert=True)
        return

    candidate = session.lyrics_candidates[candidate_idx]
    await callback.answer(t(uid, "lyrics.loading"))

    try:
        lyrics = await asyncio.to_thread(fetch_genius_lyrics, candidate.genius_id)
    except Exception as exc:
        await callback.message.answer(t(uid, "lyrics.error", error=exc))
        return

    apply_lyrics_to_track(session.tracks[track_idx], lyrics)
    session.lyrics_candidates = []

    try:
        await asyncio.to_thread(persist_track_to_file, session, session.tracks[track_idx])
    except Exception as exc:
        await callback.message.answer(t(uid, "lyrics.save_error", error=exc))
        return

    is_album = session.album_mode and len(session.tracks) > 1
    if is_album and session.lyrics_pending_index is not None:
        session.lyrics_batch_stats["found"] = session.lyrics_batch_stats.get("found", 0) + 1
        await _run_album_batch(
            callback.message,
            session,
            state,
            start_index=session.lyrics_pending_index,
        )
        return

    await callback.message.answer(lyrics_saved_message(session))
    await show_metadata_card(callback.message, session, state)


@router.callback_query(F.data.startswith("lyrics:skip:"))
async def lyrics_skip(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    await callback.answer(t(session.user_id, "common.skipped"))

    is_album = session.album_mode and len(session.tracks) > 1
    if is_album and session.lyrics_pending_index is not None:
        session.lyrics_batch_stats["skipped"] = session.lyrics_batch_stats.get("skipped", 0) + 1
        await _run_album_batch(
            callback.message,
            session,
            state,
            start_index=session.lyrics_pending_index,
        )
        return

    await show_metadata_card(callback.message, session, state)


@router.callback_query(F.data.startswith("lyrics:notfound_skip:"))
async def lyrics_notfound_skip(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    await callback.answer(t(session.user_id, "common.skipped"))

    is_album = session.album_mode and len(session.tracks) > 1
    if is_album and session.lyrics_pending_index is not None:
        session.lyrics_batch_stats["not_found"] = session.lyrics_batch_stats.get("not_found", 0) + 1
        await _run_album_batch(
            callback.message,
            session,
            state,
            start_index=session.lyrics_pending_index,
        )
        return

    await show_metadata_card(callback.message, session, state)


async def _start_album_with_mode(
    callback: CallbackQuery,
    state: FSMContext,
    mode: str,
) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    uid = session.user_id
    session.lyrics_overwrite_mode = mode
    mode_text = t(uid, "lyrics.mode_empty") if mode == "empty_only" else t(uid, "lyrics.mode_all")
    await callback.message.edit_text(mode_text)
    await callback.answer()
    await _ask_confirm_mode(callback.message, session)


async def _ask_confirm_mode(message: Message, session: DownloadSession) -> None:
    uid = session.user_id
    await message.answer(
        t(uid, "lyrics.confirm_mode_prompt"),
        reply_markup=lyrics_confirm_mode_keyboard(uid),
    )


async def _start_album_with_confirm_mode(
    callback: CallbackQuery,
    state: FSMContext,
    *,
    no_confirm: bool,
) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    uid = session.user_id
    session.lyrics_no_confirm = no_confirm
    mode_text = t(uid, "lyrics.auto_mode_selected") if no_confirm else t(uid, "lyrics.interactive_mode_selected")
    await callback.message.edit_text(mode_text)
    await callback.answer()
    await _run_album_batch(callback.message, session, state, start_index=0)


async def _show_candidates_picker(
    message: Message,
    session: DownloadSession,
    track_index: int,
    candidates: list,
    *,
    status_message: Message | None = None,
) -> None:
    uid = session.user_id
    track = session.tracks[track_index]
    session.lyrics_candidates = candidates

    header = t(
        uid,
        "lyrics.pick_header",
        title=track.title,
        score=candidates[0].score,
    )
    if status_message:
        await status_message.edit_text(header)
    else:
        await message.answer(header)

    await message.answer(
        t(uid, "lyrics.pick_title"),
        reply_markup=lyrics_picker_keyboard(uid, candidates, track_index),
    )


async def _show_not_found(
    message: Message,
    session: DownloadSession,
    track_index: int,
    *,
    status_message: Message | None = None,
) -> None:
    uid = session.user_id
    track = session.tracks[track_index]
    is_album = session.album_mode and len(session.tracks) > 1
    text = t(uid, "lyrics.not_found", title=track.title or track.path.stem)

    if is_album:
        session.lyrics_pending_index = track_index + 1

    if status_message:
        await status_message.edit_text(text)
    else:
        await message.answer(text)

    await message.answer(
        t(uid, "lyrics.try_custom"),
        reply_markup=lyrics_not_found_keyboard(uid, track_index, album_mode=is_album),
    )


async def _process_single_track(
    message: Message,
    session: DownloadSession,
    state: FSMContext,
    track_index: int,
) -> None:
    uid = session.user_id
    track = session.tracks[track_index]
    status = await message.answer(
        t(uid, "lyrics.searching", title=track.title or track.path.stem)
    )

    try:
        candidates = await asyncio.to_thread(search_for_track, track)
    except Exception as exc:
        await status.edit_text(t(uid, "lyrics.error", error=exc))
        return

    if not candidates:
        await _show_not_found(message, session, track_index, status_message=status)
        return

    session.lyrics_pending_index = None
    await _show_candidates_picker(
        message,
        session,
        track_index,
        candidates,
        status_message=status,
    )


async def _update_lyrics_progress(
    message: Message,
    session: DownloadSession,
    *,
    current_index: int | None = None,
    current_status: str = "",
) -> None:
    uid = session.user_id
    stats = session.lyrics_batch_stats or {}
    total = len(session.tracks)
    processed = (
        stats.get("found", 0)
        + stats.get("skipped", 0)
        + stats.get("not_found", 0)
    )
    lines = [
        t(uid, "lyrics.progress.header", done=processed, total=total),
        t(
            uid,
            "lyrics.progress.stats",
            found=stats.get("found", 0),
            skipped=stats.get("skipped", 0),
            not_found=stats.get("not_found", 0),
        ),
    ]
    if current_status:
        lines.append(current_status)
    elif current_index is not None and current_index < total:
        track = session.tracks[current_index]
        lines.append(
            t(uid, "lyrics.progress.now", title=track.title or track.path.stem)
        )

    text = "\n".join(lines)
    if session.lyrics_progress_message_id and session.lyrics_progress_chat_id:
        try:
            await message.bot.edit_message_text(
                text=text,
                chat_id=session.lyrics_progress_chat_id,
                message_id=session.lyrics_progress_message_id,
            )
            return
        except Exception:
            logger.debug("Failed to edit lyrics progress", exc_info=True)

    progress = await message.answer(text)
    session.lyrics_progress_message_id = progress.message_id
    session.lyrics_progress_chat_id = progress.chat.id


async def _run_album_batch(
    message: Message,
    session: DownloadSession,
    state: FSMContext,
    start_index: int,
) -> None:
    uid = session.user_id
    if not session.lyrics_batch_stats:
        session.lyrics_batch_stats = {"found": 0, "skipped": 0, "not_found": 0}

    if start_index == 0:
        session.lyrics_progress_message_id = None
        session.lyrics_progress_chat_id = None

    mode = overwrite_mode_label(session.lyrics_overwrite_mode)
    total = len(session.tracks)

    for index in range(start_index, total):
        track = session.tracks[index]
        if mode == "empty_only" and track.lyrics:
            session.lyrics_batch_stats["skipped"] += 1
            await _update_lyrics_progress(
                message,
                session,
                current_index=index + 1 if index + 1 < total else index,
                current_status=t(
                    uid,
                    "lyrics.progress.skipped_has",
                    title=track.title,
                ),
            )
            continue

        await _update_lyrics_progress(
            message,
            session,
            current_index=index,
            current_status=t(uid, "lyrics.progress.searching"),
        )

        try:
            candidates = await asyncio.to_thread(search_for_track, track)
        except Exception as exc:
            if session.lyrics_no_confirm:
                session.lyrics_batch_stats["not_found"] += 1
                await _update_lyrics_progress(
                    message,
                    session,
                    current_status=t(uid, "lyrics.progress.error", error=exc),
                )
                continue
            await _update_lyrics_progress(
                message,
                session,
                current_status=t(uid, "lyrics.progress.error", error=exc),
            )
            session.lyrics_pending_index = index + 1
            return

        if not candidates:
            if session.lyrics_no_confirm:
                session.lyrics_batch_stats["not_found"] += 1
                await _update_lyrics_progress(
                    message,
                    session,
                    current_status=t(uid, "lyrics.progress.not_found", title=track.title),
                )
                continue
            session.lyrics_pending_index = index + 1
            await _update_lyrics_progress(
                message,
                session,
                current_status=t(uid, "lyrics.progress.not_found", title=track.title),
            )
            await message.answer(
                t(uid, "lyrics.try_custom"),
                reply_markup=lyrics_not_found_keyboard(uid, index, album_mode=True),
            )
            return

        if should_apply_in_batch(candidates, no_confirm=session.lyrics_no_confirm):
            try:
                lyrics = await asyncio.to_thread(
                    fetch_genius_lyrics,
                    candidates[0].genius_id,
                )
            except Exception as exc:
                if session.lyrics_no_confirm:
                    session.lyrics_batch_stats["not_found"] += 1
                    await _update_lyrics_progress(
                        message,
                        session,
                        current_status=t(uid, "lyrics.progress.error", error=exc),
                    )
                    continue
                await _update_lyrics_progress(
                    message,
                    session,
                    current_status=t(uid, "lyrics.progress.error", error=exc),
                )
                session.lyrics_pending_index = index + 1
                return

            apply_lyrics_to_track(track, lyrics)
            try:
                await asyncio.to_thread(persist_track_to_file, session, track)
            except Exception as exc:
                if session.lyrics_no_confirm:
                    track.lyrics = ""
                    track.lyrics_source = ""
                    session.lyrics_batch_stats["not_found"] += 1
                    await _update_lyrics_progress(
                        message,
                        session,
                        current_status=t(uid, "lyrics.progress.error", error=exc),
                    )
                    continue
                await _update_lyrics_progress(
                    message,
                    session,
                    current_status=t(uid, "lyrics.progress.error", error=exc),
                )
                session.lyrics_pending_index = index + 1
                return

            session.lyrics_batch_stats["found"] += 1
            await _update_lyrics_progress(
                message,
                session,
                current_index=index,
                current_status=t(
                    uid,
                    "lyrics.progress.added",
                    title=track.title,
                    score=candidates[0].score,
                ),
            )
            continue

        if session.lyrics_no_confirm:
            session.lyrics_batch_stats["not_found"] += 1
            await _update_lyrics_progress(
                message,
                session,
                current_status=t(
                    uid,
                    "lyrics.progress.low_score",
                    title=track.title,
                    score=candidates[0].score,
                ),
            )
            continue

        session.lyrics_candidates = candidates
        session.lyrics_pending_index = index + 1
        await _update_lyrics_progress(
            message,
            session,
            current_index=index,
            current_status=t(uid, "lyrics.progress.awaiting", title=track.title),
        )
        await message.answer(
            t(uid, "lyrics.pick_title"),
            reply_markup=lyrics_picker_keyboard(uid, candidates, index),
        )
        return

    stats = session.lyrics_batch_stats
    session.lyrics_pending_index = None
    session.lyrics_candidates = []
    await _update_lyrics_progress(
        message,
        session,
        current_status=t(
            uid,
            "lyrics.progress.done",
            found=stats.get("found", 0),
            skipped=stats.get("skipped", 0),
            not_found=stats.get("not_found", 0),
        ),
    )
    session.lyrics_batch_stats = {}
    session.lyrics_progress_message_id = None
    session.lyrics_progress_chat_id = None
    session.lyrics_no_confirm = False

    if stats.get("not_found", 0) > 0:
        failed_titles = [
            track.title or track.path.stem
            for track in session.tracks
            if not track.lyrics
        ]
        if failed_titles:
            await message.answer(
                t(uid, "lyrics.manual_remaining", titles="\n".join(f"• {title}" for title in failed_titles)),
            )

    await show_metadata_card(message, session, state)


def _any_track_has_lyrics(session: DownloadSession) -> bool:
    return any(track.lyrics for track in session.tracks)

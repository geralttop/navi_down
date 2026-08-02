import asyncio
import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot.config import settings
from bot.i18n import field_label, t
from bot.handlers.lyrics_backlog import build_backlog_item, offer_lyrics_backlog_prompt
from bot.keyboards.main_menu import main_menu_keyboard
from bot.keyboards.metadata import delete_confirm_keyboard, metadata_keyboard
from bot.models import DownloadSession, TrackMetadata
from bot.services.download_control import download_control
from bot.services.library import delete_library_track
from bot.services.library_view import edit_library_page, refresh_library_lists, send_library_page
from bot.services.session import apply_common_metadata, sessions
from bot.services.lyrics import apply_manual_lyrics_to_track
from bot.services.tags import cleanup_temp, save_to_library, update_in_library, write_metadata
from bot.states import MetadataStates

logger = logging.getLogger(__name__)

router = Router()

METADATA_FIELDS = frozenset({"title", "artist", "album", "genre", "year", "cover", "track_number"})


def lyrics_button_text(session: DownloadSession) -> str:
    uid = session.user_id
    if session.album_mode and len(session.tracks) > 1:
        filled = sum(1 for track in session.tracks if track.lyrics)
        if filled == len(session.tracks):
            return t(uid, "meta.lyrics.update")
        return t(uid, "meta.lyrics.add")
    if session.tracks and session.tracks[0].lyrics:
        return t(uid, "meta.lyrics.update")
    return t(uid, "meta.lyrics.add")


def lyrics_status(session: DownloadSession) -> str:
    uid = session.user_id
    if session.album_mode and len(session.tracks) > 1:
        count = sum(1 for track in session.tracks if track.lyrics)
        if count == 0:
            return t(uid, "meta.lyrics.status_none")
        return t(
            uid,
            "meta.lyrics.status_count",
            count=count,
            total=len(session.tracks),
        )
    if session.tracks and session.tracks[0].lyrics:
        return t(uid, "meta.lyrics.status_chars", count=len(session.tracks[0].lyrics))
    return t(uid, "meta.lyrics.status_none")


def format_metadata_card(session: DownloadSession) -> str:
    uid = session.user_id
    dash = t(uid, "meta.dash")

    if session.edit_mode and session.tracks:
        meta = session.tracks[0]
        header = t(uid, "meta.card.edit_header")
    elif session.album_mode and session.per_track_mode and session.tracks:
        meta = session.tracks[session.current_index]
        header = t(
            uid,
            "meta.card.track_header",
            current=session.current_index + 1,
            total=len(session.tracks),
        )
    elif session.album_mode and session.common_metadata:
        meta = session.common_metadata
        header = t(uid, "meta.card.album_header", count=len(session.tracks))
    elif session.tracks:
        meta = session.tracks[0]
        header = ""
    else:
        return t(uid, "meta.card.no_data")

    cover_status = (
        t(uid, "meta.yes")
        if meta.cover_path and meta.cover_path.exists()
        else t(uid, "meta.no")
    )
    show_track_number = (
        session.edit_mode
        or not session.album_mode
        or session.per_track_mode
    )
    track_number_line = ""
    if show_track_number:
        track_num = meta.track_number if meta.track_number is not None else dash
        track_number_line = f"{t(uid, 'meta.card.track_number', value=track_num)}\n"
    return (
        f"{header}"
        f"{t(uid, 'meta.card.title', value=meta.title or dash)}\n"
        f"{t(uid, 'meta.card.artist', value=meta.artist or dash)}\n"
        f"{t(uid, 'meta.card.album', value=meta.album or dash)}\n"
        f"{track_number_line}"
        f"{t(uid, 'meta.card.genre', value=meta.genre or dash)}\n"
        f"{t(uid, 'meta.card.year', value=meta.year or dash)}\n"
        f"{t(uid, 'meta.card.cover', value=cover_status)}\n"
        f"{t(uid, 'meta.card.lyrics', value=lyrics_status(session))}"
    )


def get_active_metadata(session: DownloadSession) -> TrackMetadata | None:
    if session.edit_mode and session.tracks:
        return session.tracks[0]
    if session.album_mode and session.per_track_mode and session.tracks:
        return session.tracks[session.current_index]
    if session.album_mode and session.common_metadata:
        return session.common_metadata
    if session.tracks:
        return session.tracks[0]
    return None


def get_lyrics_target_track(session: DownloadSession) -> tuple[TrackMetadata, int] | None:
    if session.album_mode and session.per_track_mode and session.tracks:
        return session.tracks[session.current_index], session.current_index
    if session.tracks:
        return session.tracks[0], 0
    return None


def persist_track_to_file(session: DownloadSession, track: TrackMetadata) -> Path:
    old_path = track.path.resolve()
    write_metadata(track)
    if not session.edit_mode:
        return track.path

    new_path = update_in_library(track, settings.music_dir)
    if session.library_paths:
        for index, path in enumerate(session.library_paths):
            if path.resolve() == old_path:
                session.library_paths[index] = new_path
                break
    return new_path


def edit_saved_message(session: DownloadSession) -> str:
    if session.edit_mode:
        return t(session.user_id, "meta.saved_file")
    return t(session.user_id, "meta.updated_apply")


def lyrics_saved_message(session: DownloadSession) -> str:
    if session.edit_mode:
        return t(session.user_id, "meta.lyrics_saved_file")
    return t(session.user_id, "meta.lyrics_added_apply")


async def _persist_metadata_changes(
    session: DownloadSession,
    meta: TrackMetadata,
) -> None:
    if (
        session.album_mode
        and not session.per_track_mode
        and session.common_metadata is meta
    ):
        apply_common_metadata(session.tracks, session.common_metadata)
        for track in session.tracks:
            await asyncio.to_thread(persist_track_to_file, session, track)
        return

    await asyncio.to_thread(persist_track_to_file, session, meta)


async def show_metadata_card(
    message: Message,
    session: DownloadSession,
    state: FSMContext,
) -> None:
    text = format_metadata_card(session)
    keyboard = metadata_keyboard(
        session.user_id,
        album_mode=session.album_mode,
        per_track_mode=session.per_track_mode,
        current_index=session.current_index,
        total_tracks=len(session.tracks),
        edit_mode=session.edit_mode,
        lyrics_button=lyrics_button_text(session),
    )

    if session.card_message_id:
        try:
            await message.bot.edit_message_text(
                text=text,
                chat_id=message.chat.id,
                message_id=session.card_message_id,
                reply_markup=keyboard,
            )
            return
        except Exception:
            logger.debug("Could not edit metadata card, sending new one")

    card = await message.answer(text, reply_markup=keyboard)
    session.card_message_id = card.message_id


@router.callback_query(F.data == "meta:noop")
async def noop_callback(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data == "meta:toggle_mode")
async def toggle_mode(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session:
        await callback.answer(t(callback.from_user.id, "common.session_expired_link"), show_alert=True)
        return

    session.per_track_mode = not session.per_track_mode
    alert = (
        t(session.user_id, "meta.mode.per_track_alert")
        if session.per_track_mode
        else t(session.user_id, "meta.mode.common_alert")
    )
    await callback.answer(alert)
    await show_metadata_card(callback.message, session, state)


@router.callback_query(F.data.startswith("meta:nav:"))
async def navigate_track(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    index = int(callback.data.split(":")[-1])
    session.current_index = max(0, min(index, len(session.tracks) - 1))
    await callback.answer()
    await show_metadata_card(callback.message, session, state)


@router.callback_query(F.data == "meta:lyrics:paste")
async def start_manual_lyrics_paste(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    target = get_lyrics_target_track(session)
    if not target:
        await callback.answer(t(session.user_id, "common.no_active_track"), show_alert=True)
        return

    track, track_index = target
    if session.album_mode and len(session.tracks) > 1 and not session.per_track_mode:
        await callback.message.answer(t(session.user_id, "meta.paste_album_hint"))
        await callback.answer()
        return

    await state.set_state(MetadataStates.waiting_manual_lyrics)
    await state.update_data(lyrics_track_index=track_index)
    label = track.title or track.path.stem
    await callback.message.answer(t(session.user_id, "meta.paste_prompt", title=label))
    await callback.answer()


@router.message(MetadataStates.waiting_manual_lyrics, F.text)
async def submit_manual_lyrics_text(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return

    await _save_manual_lyrics(message, state, message.text)


@router.message(MetadataStates.waiting_manual_lyrics, F.document)
async def submit_manual_lyrics_file(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.document:
        return

    document = message.document
    file_name = (document.file_name or "").lower()
    if not file_name.endswith(".txt"):
        await message.answer(t(message.from_user.id, "meta.paste_invalid"))
        return

    session = sessions.get(message.from_user.id)
    if not session:
        await message.answer(t(message.from_user.id, "common.session_expired"))
        await state.clear()
        return

    temp_path = session.temp_dir / f"lyrics_{document.file_unique_id}.txt"
    temp_path.parent.mkdir(parents=True, exist_ok=True)
    await message.bot.download(document, destination=temp_path)
    lyrics = temp_path.read_text(encoding="utf-8", errors="replace").strip()
    if not lyrics:
        await message.answer(t(message.from_user.id, "meta.paste_empty_file"))
        return

    await _save_manual_lyrics(message, state, lyrics)


@router.message(MetadataStates.waiting_manual_lyrics)
async def submit_manual_lyrics_invalid(message: Message) -> None:
    if not message.from_user:
        return
    await message.answer(t(message.from_user.id, "meta.paste_invalid_type"))


async def _save_manual_lyrics(message: Message, state: FSMContext, lyrics: str) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    session = sessions.get(user_id)
    if not session or not session.tracks:
        await message.answer(t(user_id, "common.session_expired"))
        await state.clear()
        return

    data = await state.get_data()
    track_index = data.get("lyrics_track_index", 0)
    if track_index < 0 or track_index >= len(session.tracks):
        await message.answer(t(user_id, "common.track_not_found"))
        await state.clear()
        return

    text = lyrics.strip()
    if not text:
        await message.answer(t(user_id, "meta.paste_empty"))
        return

    track = session.tracks[track_index]
    apply_manual_lyrics_to_track(track, text)

    try:
        await asyncio.to_thread(persist_track_to_file, session, track)
    except Exception:
        logger.exception("Failed to persist manual lyrics")
        await message.answer(t(user_id, "meta.paste_error"))
        return

    await state.clear()
    await message.answer(lyrics_saved_message(session))
    await show_metadata_card(message, session, state)


@router.callback_query(F.data == "meta:play")
async def play_track(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.edit_mode or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    track = session.tracks[0]
    if not track.path.exists():
        await callback.answer(t(session.user_id, "common.file_not_found"), show_alert=True)
        return

    await callback.answer(t(session.user_id, "meta.sending"))
    await callback.message.answer_audio(
        FSInputFile(track.path),
        title=track.title or track.path.stem,
        performer=track.artist or "Unknown",
    )


@router.callback_query(F.data == "meta:delete")
async def delete_track_prompt(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.edit_mode or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    track = session.tracks[0]
    label = f"{track.artist or '?'} — {track.title or track.path.stem}"
    await callback.message.answer(
        t(session.user_id, "meta.delete_prompt", label=label),
        reply_markup=delete_confirm_keyboard(session.user_id),
    )
    await callback.answer()


@router.callback_query(F.data == "meta:delete:yes")
async def delete_track_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    session = sessions.get(callback.from_user.id)
    if not session or not session.edit_mode or not session.tracks:
        await callback.answer(t(callback.from_user.id, "common.session_expired"), show_alert=True)
        return

    track = session.tracks[0]
    deleted_path = track.path

    try:
        delete_library_track(track.path, settings.music_dir)
    except Exception:
        logger.exception("Failed to delete track %s", track.path)
        await callback.message.answer(t(session.user_id, "meta.delete_failed"))
        await callback.answer()
        return

    cleanup_temp(session.temp_dir)
    session.edit_mode = False
    session.tracks = []
    session.card_message_id = None
    await state.clear()

    refresh_library_lists(session)
    await callback.message.answer(
        t(session.user_id, "meta.deleted", path=deleted_path),
        parse_mode="Markdown",
    )
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    if session.library_paths:
        await send_library_page(callback.message, session)
    else:
        await callback.message.answer(t(session.user_id, "meta.library_empty"))

    await callback.answer(t(session.user_id, "meta.deleted_alert"))


@router.callback_query(F.data == "meta:delete:no")
async def delete_track_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    await callback.message.edit_text(t(callback.from_user.id, "meta.delete_cancelled"))
    await callback.answer()


@router.callback_query(F.data.startswith("meta:"))
async def handle_metadata_action(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.data or not callback.from_user or not callback.message:
        await callback.answer()
        return

    action = callback.data.split(":", 1)[1]

    if action in {"noop"}:
        await callback.answer()
        return

    if action.startswith("nav:"):
        return

    session = sessions.get(callback.from_user.id)
    if not session:
        await callback.answer(t(callback.from_user.id, "common.session_expired_link"), show_alert=True)
        return

    if action == "cancel":
        await _cancel_session(callback, state)
        return

    if action == "apply":
        await _apply_metadata(callback, state)
        return

    if action == "toggle_mode":
        return

    if action not in METADATA_FIELDS:
        await callback.answer()
        return

    if action == "track_number" and session.album_mode and not session.per_track_mode:
        await callback.answer(t(session.user_id, "meta.track_number_common_hint"), show_alert=True)
        return

    await state.update_data(editing_field=action)
    if action == "cover":
        await state.set_state(MetadataStates.waiting_cover)
        await callback.message.answer(t(session.user_id, "meta.cover_prompt"))
    else:
        await state.set_state(MetadataStates.editing_field)
        await callback.message.answer(
            t(session.user_id, "meta.field_prompt", field=field_label(session.user_id, action))
        )
    await callback.answer()


@router.message(MetadataStates.editing_field, F.text)
async def edit_text_field(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return

    user_id = message.from_user.id
    session = sessions.get(user_id)
    if not session:
        await message.answer(t(user_id, "common.session_expired_link"))
        await state.clear()
        return

    data = await state.get_data()
    field = data.get("editing_field")
    if not field:
        await state.clear()
        return

    meta = get_active_metadata(session)
    if not meta:
        await message.answer(t(user_id, "common.no_active_track"))
        await state.clear()
        return

    if field == "track_number":
        try:
            value = int(message.text.strip())
        except ValueError:
            await message.answer(t(user_id, "meta.invalid_track_number"))
            return
        if value < 1:
            await message.answer(t(user_id, "meta.invalid_track_number"))
            return
        meta.track_number = value
    else:
        setattr(meta, field, message.text.strip())
    await state.clear()

    try:
        await _persist_metadata_changes(session, meta)
    except Exception:
        logger.exception("Failed to persist metadata edit")
        await message.answer(t(user_id, "common.error_save"))
        return

    await message.answer(edit_saved_message(session))
    await show_metadata_card(message, session, state)


@router.message(MetadataStates.waiting_cover, F.photo)
async def edit_cover(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.photo:
        return

    user_id = message.from_user.id
    session = sessions.get(user_id)
    if not session:
        await message.answer(t(user_id, "common.session_expired_link"))
        await state.clear()
        return

    meta = get_active_metadata(session)
    if not meta:
        await message.answer(t(user_id, "common.no_active_track"))
        await state.clear()
        return

    photo = message.photo[-1]
    cover_path = session.temp_dir / f"cover_{photo.file_unique_id}.jpg"
    await message.bot.download(photo, destination=cover_path)
    meta.cover_path = cover_path

    await state.clear()

    try:
        await _persist_metadata_changes(session, meta)
    except Exception:
        logger.exception("Failed to persist cover edit")
        await message.answer(t(user_id, "common.error_save"))
        return

    msg_key = "meta.cover_saved" if session.edit_mode else "meta.cover_updated"
    await message.answer(t(user_id, msg_key))
    await show_metadata_card(message, session, state)


@router.message(MetadataStates.waiting_cover)
async def edit_cover_invalid(message: Message) -> None:
    if not message.from_user:
        return
    await message.answer(t(message.from_user.id, "meta.cover_invalid"))


@router.message(Command("cancel"))
async def cancel_operation(message: Message, state: FSMContext) -> None:
    await cancel_user_operation(message, state)


async def cancel_user_operation(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    session = sessions.get(user_id)
    if session and session.edit_mode:
        cleanup_temp(session.temp_dir)
        session.edit_mode = False
        session.tracks = []
        session.card_message_id = None
        await state.clear()
        await message.answer(
            t(user_id, "meta.edit_cancelled"),
            reply_markup=main_menu_keyboard(user_id),
        )
        if session.library_paths:
            await send_library_page(message, session)
        return

    await download_control.cancel(user_id)
    session = sessions.clear(user_id)
    await state.clear()

    if session:
        cleanup_temp(session.temp_dir)

    await message.answer(
        t(user_id, "common.operation_cancelled"),
        reply_markup=main_menu_keyboard(user_id),
    )


async def _cancel_session(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user:
        return
    user_id = callback.from_user.id
    session = sessions.get(user_id)
    if not session:
        await callback.answer()
        return

    if session.edit_mode:
        cleanup_temp(session.temp_dir)
        session.edit_mode = False
        session.tracks = []
        session.common_metadata = None
        session.card_message_id = None
        await state.clear()
        text = t(user_id, "meta.edit_cancelled")
        if callback.message and session.library_paths:
            await callback.message.edit_text(text)
            await edit_library_page(callback.message, session)
        elif callback.message:
            await callback.message.edit_text(text)
        await callback.answer()
        return

    await download_control.cancel(user_id)
    session = sessions.clear(user_id)
    await state.clear()
    if session:
        cleanup_temp(session.temp_dir)
    if callback.message:
        await callback.message.edit_text(t(user_id, "common.operation_cancelled"))
    await callback.answer()


async def _apply_metadata(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    user_id = callback.from_user.id
    session = sessions.get(user_id)
    if not session or not session.tracks:
        await callback.answer(t(user_id, "common.session_expired"), show_alert=True)
        return

    await callback.answer(t(user_id, "common.saving"))

    if session.edit_mode:
        try:
            track = session.tracks[0]
            write_metadata(track)
            new_path = update_in_library(track, settings.music_dir)
            track.path = new_path
        except Exception:
            logger.exception("Failed to update track")
            await callback.message.answer(t(user_id, "common.error_save"))
            return

        cleanup_temp(session.temp_dir)
        session.edit_mode = False
        session.tracks = []
        session.card_message_id = None
        await state.clear()

        await callback.message.answer(
            t(user_id, "meta.saved_path", path=new_path),
            parse_mode="Markdown",
        )
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass

        if not track.lyrics:
            await offer_lyrics_backlog_prompt(
                callback.message,
                state,
                user_id,
                [build_backlog_item(new_path, track)],
                context="on_apply",
            )

        if session.library_paths:
            refresh_library_lists(session)
            await edit_library_page(callback.message, session)
        return

    if session.album_mode and not session.per_track_mode and session.common_metadata:
        apply_common_metadata(session.tracks, session.common_metadata)

    saved_items: list[tuple[TrackMetadata, Path]] = []
    try:
        for track in session.tracks:
            write_metadata(track)
            saved_path = save_to_library(track, settings.music_dir)
            track.path = saved_path
            saved_items.append((track, saved_path))
    except Exception:
        logger.exception("Failed to save tracks")
        await callback.message.answer(t(user_id, "common.error_save"))
        return

    backlog_items = [
        build_backlog_item(path, track)
        for track, path in saved_items
        if not track.lyrics
    ]

    cleanup_temp(session.temp_dir)
    sessions.clear(user_id)
    await state.clear()

    if len(saved_items) == 1:
        await callback.message.answer(
            t(user_id, "meta.saved_path", path=saved_items[0][1]),
            parse_mode="Markdown",
        )
    else:
        lines = "\n".join(f"• `{path}`" for _, path in saved_items[:10])
        extra = ""
        if len(saved_items) > 10:
            extra = t(user_id, "meta.saved_extra", count=len(saved_items) - 10)
        await callback.message.answer(
            t(user_id, "meta.saved_many", count=len(saved_items), lines=lines, extra=extra),
            parse_mode="Markdown",
        )

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    if backlog_items:
        await offer_lyrics_backlog_prompt(
            callback.message,
            state,
            user_id,
            backlog_items,
            context="on_apply",
        )

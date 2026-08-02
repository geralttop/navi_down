import asyncio
import logging

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.config import settings
from bot.handlers.metadata import show_metadata_card
from bot.i18n import plural, t
from bot.keyboards.download import failed_tracks_keyboard
from bot.models import DownloadResult, LinkType, ParsedUrl
from bot.services.download_control import download_control
from bot.services.downloader import DownloadError, download_tracks, retry_failed_tracks
from bot.services.failed_tracks_store import failed_tracks_store
from bot.services.session import build_common_metadata, sessions
from bot.services.tags import cleanup_temp

logger = logging.getLogger(__name__)


def _format_failed_list(failed_titles: list[str]) -> str:
    return "\n".join(f"• {title}" for title in failed_titles)


def _merge_tracks(session, new_tracks) -> None:
    existing_paths = {track.path for track in session.tracks}
    for track in new_tracks:
        if track.path not in existing_paths:
            session.tracks.append(track)
    session.tracks.sort(key=lambda item: (item.track_number or 999, item.title.lower()))


def save_failed_to_file(session, user_id: int) -> None:
    if not session.failed_tracks or not session.parsed_url:
        return
    failed_tracks_store.add_entry(
        user_id=user_id,
        parsed_url=session.parsed_url,
        expected_total=session.expected_track_count,
        downloaded_count=len(session.tracks),
        failed_tracks=session.failed_tracks,
    )


async def _finalize_download(
    message: Message,
    state: FSMContext,
    session,
    status_msg,
    *,
    parsed: ParsedUrl | None,
    success_label: str | None,
) -> None:
    user_id = message.from_user.id if message.from_user else session.user_id

    if not sessions.is_active(user_id, session.session_id):
        return

    if parsed is not None:
        session.album_mode = (
            parsed.link_type in {LinkType.ALBUM, LinkType.PLAYLIST} or len(session.tracks) > 1
        )
        type_label = {
            LinkType.TRACK: t(user_id, "dl.type.track"),
            LinkType.ALBUM: t(user_id, "dl.type.album"),
            LinkType.PLAYLIST: t(user_id, "dl.type.playlist"),
        }[parsed.link_type]
        success_label = success_label or type_label
    else:
        session.album_mode = len(session.tracks) > 1
        success_label = success_label or t(user_id, "dl.type.file")

    session.common_metadata = build_common_metadata(session.tracks)
    session.status_message_id = status_msg.message_id
    session.failed_tracks = []
    session.parsed_url = None
    session.downloading = False

    count = len(session.tracks)
    await status_msg.edit_text(
        t(
            user_id,
            "dl.downloaded",
            count=count,
            tracks=plural(user_id, "track", count),
            label=success_label,
        )
    )
    await show_metadata_card(message, session, state)


async def _show_failed_tracks_prompt(
    status_msg,
    user_id: int,
    *,
    downloaded: int,
    expected_total: int,
    failed_titles: list[str],
    all_failed: bool,
) -> None:
    failed_list = _format_failed_list(failed_titles)
    if all_failed:
        text = t(user_id, "dl.all_failed", failed_list=failed_list)
    else:
        text = t(
            user_id,
            "dl.partial",
            downloaded=downloaded,
            total=expected_total,
            tracks=plural(user_id, "track", downloaded),
            failed_list=failed_list,
        )

    await status_msg.edit_text(
        text,
        reply_markup=failed_tracks_keyboard(user_id),
    )


async def _handle_download_result(
    message: Message,
    state: FSMContext,
    session,
    status_msg,
    result: DownloadResult,
    *,
    parsed: ParsedUrl | None,
    success_label: str | None,
) -> None:
    user_id = message.from_user.id if message.from_user else session.user_id
    if not sessions.is_active(user_id, session.session_id):
        cleanup_temp(session.temp_dir)
        return

    expected_total = result.expected_total or len(result.tracks) + len(result.failed)

    session.tracks = result.tracks
    session.failed_tracks = result.failed
    session.parsed_url = parsed
    session.expected_track_count = expected_total
    session.downloading = False

    if result.failed:
        failed_titles = [item.title for item in result.failed]
        await _show_failed_tracks_prompt(
            status_msg,
            user_id,
            downloaded=len(result.tracks),
            expected_total=expected_total,
            failed_titles=failed_titles,
            all_failed=not result.tracks,
        )
        return

    await _finalize_download(
        message,
        state,
        session,
        status_msg,
        parsed=parsed,
        success_label=success_label,
    )


async def process_download(
    message: Message,
    state: FSMContext,
    *,
    parsed: ParsedUrl | None = None,
    tracks_loader=None,
    status_text: str | None = None,
    success_label: str | None = None,
) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id

    async def _run() -> None:
        if status_text is None:
            status = t(user_id, "dl.getting_audio")
        else:
            status = status_text

        existing = sessions.get(user_id)
        if existing:
            cleanup_temp(existing.temp_dir)
            sessions.clear(user_id)

        await state.clear()

        session = sessions.create(user_id, settings.temp_dir)
        session.downloading = True
        status_msg = await message.answer(status)
        loop = asyncio.get_running_loop()

        async def _update_progress(text: str) -> None:
            if not sessions.is_active(user_id, session.session_id):
                return
            try:
                await status_msg.edit_text(text)
            except Exception:
                logger.debug("Failed to update progress message", exc_info=True)

        def progress_callback(current: int, total: int, title: str) -> None:
            asyncio.run_coroutine_threadsafe(
                _update_progress(
                    t(user_id, "dl.downloading", current=current, total=total, title=title)
                ),
                loop,
            )

        try:
            if tracks_loader is not None:
                tracks = await tracks_loader(session.temp_dir, progress_callback)
                result = DownloadResult(
                    tracks=tracks,
                    failed=[],
                    expected_total=len(tracks),
                )
            elif parsed is not None:
                result = await download_tracks(
                    parsed,
                    session.temp_dir,
                    progress_callback=progress_callback,
                )
            else:
                raise DownloadError("No download source")
        except asyncio.CancelledError:
            if sessions.is_active(user_id, session.session_id):
                cleanup_temp(session.temp_dir)
                sessions.clear(user_id)
            raise
        except DownloadError as exc:
            if not sessions.is_active(user_id, session.session_id):
                cleanup_temp(session.temp_dir)
                return
            cleanup_temp(session.temp_dir)
            sessions.clear(user_id)
            session.downloading = False
            await status_msg.edit_text(t(user_id, "dl.download_error", error=exc))
            return
        except Exception:
            logger.exception("Unexpected download error")
            if not sessions.is_active(user_id, session.session_id):
                cleanup_temp(session.temp_dir)
                return
            cleanup_temp(session.temp_dir)
            sessions.clear(user_id)
            session.downloading = False
            await status_msg.edit_text(t(user_id, "dl.unexpected_error"))
            return

        if not sessions.is_active(user_id, session.session_id):
            cleanup_temp(session.temp_dir)
            return

        if not result.tracks and not result.failed:
            cleanup_temp(session.temp_dir)
            sessions.clear(user_id)
            await status_msg.edit_text(t(user_id, "dl.download_failed"))
            return

        await _handle_download_result(
            message,
            state,
            session,
            status_msg,
            result,
            parsed=parsed,
            success_label=success_label,
        )

    try:
        await download_control.run_exclusive(user_id, _run)
    except asyncio.CancelledError:
        pass


async def process_retry_failed(
    message: Message,
    state: FSMContext,
    session,
    status_msg,
) -> None:
    if not message.from_user or not session.parsed_url or not session.failed_tracks:
        return

    user_id = message.from_user.id
    if not sessions.is_active(user_id, session.session_id):
        return

    session.downloading = True
    loop = asyncio.get_running_loop()

    async def _update_progress(text: str) -> None:
        if not sessions.is_active(user_id, session.session_id):
            return
        try:
            await status_msg.edit_text(text)
        except Exception:
            logger.debug("Failed to update progress message", exc_info=True)

    def progress_callback(current: int, total: int, title: str) -> None:
        asyncio.run_coroutine_threadsafe(
            _update_progress(
                t(user_id, "dl.retrying", current=current, total=total, title=title)
            ),
            loop,
        )

    try:
        result = await retry_failed_tracks(
            session.parsed_url,
            session.temp_dir,
            session.failed_tracks,
            progress_callback=progress_callback,
        )
    except DownloadError as exc:
        session.downloading = False
        if not sessions.is_active(user_id, session.session_id):
            return
        await status_msg.edit_text(
            t(user_id, "dl.download_error", error=exc),
            reply_markup=failed_tracks_keyboard(user_id),
        )
        return
    except Exception:
        logger.exception("Unexpected retry error")
        session.downloading = False
        if not sessions.is_active(user_id, session.session_id):
            return
        await status_msg.edit_text(
            t(user_id, "dl.unexpected_error"),
            reply_markup=failed_tracks_keyboard(user_id),
        )
        return

    if not sessions.is_active(user_id, session.session_id):
        return

    _merge_tracks(session, result.tracks)
    session.failed_tracks = result.failed
    session.downloading = False

    if result.failed:
        failed_titles = [item.title for item in result.failed]
        await _show_failed_tracks_prompt(
            status_msg,
            user_id,
            downloaded=len(session.tracks),
            expected_total=session.expected_track_count,
            failed_titles=failed_titles,
            all_failed=not session.tracks,
        )
        return

    await _finalize_download(
        message,
        state,
        session,
        status_msg,
        parsed=session.parsed_url,
        success_label=None,
    )


async def process_skip_failed(
    message: Message,
    state: FSMContext,
    session,
    status_msg,
) -> None:
    user_id = message.from_user.id if message.from_user else session.user_id
    if not sessions.is_active(user_id, session.session_id):
        return

    if not session.tracks:
        cleanup_temp(session.temp_dir)
        sessions.clear(user_id)
        await state.clear()
        await status_msg.edit_text(t(user_id, "common.operation_cancelled"))
        return

    await _finalize_download(
        message,
        state,
        session,
        status_msg,
        parsed=session.parsed_url,
        success_label=None,
    )

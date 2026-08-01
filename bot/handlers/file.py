import asyncio
import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.handlers.download_flow import process_download
from bot.i18n import t
from bot.services.download_queue import has_active_work
from bot.services.session import sessions
from bot.services.tags import AUDIO_EXTENSIONS, read_metadata
from bot.states import LibraryStates, LyricsStates, MetadataStates

logger = logging.getLogger(__name__)

router = Router()

AUDIO_MIME_PREFIXES = ("audio/",)


@router.message(F.audio)
async def handle_audio(message: Message, state: FSMContext) -> None:
    if await _should_skip(message, state):
        return
    if not message.audio or not message.from_user:
        return

    uid = message.from_user.id
    if has_active_work(sessions.get(uid)):
        await message.answer(t(uid, "file.busy"))
        return

    file_name = message.audio.file_name or f"{message.audio.file_unique_id}.mp3"
    if Path(file_name).suffix.lower() not in AUDIO_EXTENSIONS:
        file_name = f"{Path(file_name).stem}.mp3"

    async def loader(temp_dir: Path, progress_callback):
        temp_dir.mkdir(parents=True, exist_ok=True)
        path = temp_dir / _sanitize_filename(file_name)
        await message.bot.download(message.audio, destination=path)
        if progress_callback:
            progress_callback(1, 1, path.stem)
        return [read_metadata(path)]

    await process_download(
        message,
        state,
        tracks_loader=loader,
        status_text=t(uid, "dl.getting_audio"),
        success_label=t(uid, "dl.type.file"),
    )


@router.message(F.document)
async def handle_document(message: Message, state: FSMContext) -> None:
    if await _should_skip(message, state):
        return
    if not message.document or not message.from_user:
        return

    uid = message.from_user.id
    document = message.document
    file_name = document.file_name or f"{document.file_unique_id}"
    suffix = Path(file_name).suffix.lower()
    mime = (document.mime_type or "").lower()

    if suffix not in AUDIO_EXTENSIONS and not mime.startswith(AUDIO_MIME_PREFIXES):
        return

    if has_active_work(sessions.get(uid)):
        await message.answer(t(uid, "file.busy"))
        return

    async def loader(temp_dir: Path, progress_callback):
        temp_dir.mkdir(parents=True, exist_ok=True)
        path = temp_dir / _sanitize_filename(file_name)
        await message.bot.download(document, destination=path)
        if progress_callback:
            progress_callback(1, 1, path.stem)
        return [read_metadata(path)]

    await process_download(
        message,
        state,
        tracks_loader=loader,
        status_text=t(uid, "dl.getting_file"),
        success_label=t(uid, "dl.type.file"),
    )


async def _should_skip(message: Message, state: FSMContext) -> bool:
    if not message.from_user:
        return True

    current = await state.get_state()
    if current in {
        MetadataStates.editing_field.state,
        MetadataStates.waiting_cover.state,
        MetadataStates.waiting_manual_lyrics.state,
        LibraryStates.waiting_search_query.state,
        LyricsStates.waiting_custom_query.state,
    }:
        return True

    return False


def _sanitize_filename(name: str) -> str:
    path = Path(name)
    stem = "".join(
        char for char in path.stem if char.isalnum() or char in " ._-()"
    ).strip()
    suffix = path.suffix.lower()
    if suffix not in AUDIO_EXTENSIONS:
        suffix = ".mp3"
    return (stem or "track") + suffix

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.handlers.download_flow import (
    process_download,
    process_retry_failed,
    process_skip_failed,
    save_failed_to_file,
)
from bot.i18n import t
from bot.keyboards.download import link_conflict_keyboard, save_failed_prompt_keyboard
from bot.services.download_control import download_control
from bot.services.session import sessions
from bot.services.tags import cleanup_temp
from bot.services.url_parser import parse_url

logger = logging.getLogger(__name__)

router = Router()

PENDING_URL_KEY = "pending_download_url"


async def offer_link_conflict(message: Message, state: FSMContext, url: str) -> None:
    if not message.from_user:
        return
    uid = message.from_user.id
    await state.update_data({PENDING_URL_KEY: url})
    await message.answer(
        t(uid, "dl.conflict"),
        reply_markup=link_conflict_keyboard(uid),
    )


@router.callback_query(F.data == "dl:replace")
async def download_replace(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    data = await state.get_data()
    url = data.get(PENDING_URL_KEY)
    if not url:
        await callback.answer(t(uid, "dl.link_not_found"), show_alert=True)
        return

    parsed = parse_url(url)
    if not parsed:
        await callback.answer(t(uid, "dl.link_invalid"), show_alert=True)
        return

    await state.clear()
    await callback.message.edit_text(t(uid, "dl.replacing"))
    await callback.answer()
    await process_download(callback.message, state, parsed=parsed)


@router.callback_query(F.data == "dl:cancel")
async def download_conflict_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user:
        await state.update_data({PENDING_URL_KEY: None})
    if callback.message and callback.from_user:
        await callback.message.edit_text(t(callback.from_user.id, "dl.link_cancelled"))
    await callback.answer()


@router.callback_query(F.data == "dl:retry_failed")
async def download_retry_failed(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session or not session.failed_tracks or not session.parsed_url:
        await callback.answer(t(uid, "common.session_expired"), show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(
        t(uid, "dl.save_failed_prompt", count=len(session.failed_tracks)),
        reply_markup=save_failed_prompt_keyboard(uid, action="retry"),
    )


@router.callback_query(F.data == "dl:skip_failed")
async def download_skip_failed(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session:
        await callback.answer(t(uid, "common.session_expired"), show_alert=True)
        return

    if not session.tracks:
        await callback.answer()
        if session.failed_tracks:
            await callback.message.edit_text(
                t(uid, "dl.save_failed_prompt", count=len(session.failed_tracks)),
                reply_markup=save_failed_prompt_keyboard(uid, action="abandon"),
            )
        else:
            await process_skip_failed(callback.message, state, session, callback.message)
        return

    if not session.failed_tracks:
        await callback.answer()
        await process_skip_failed(callback.message, state, session, callback.message)
        return

    await callback.answer()
    await callback.message.edit_text(
        t(uid, "dl.save_failed_prompt", count=len(session.failed_tracks)),
        reply_markup=save_failed_prompt_keyboard(uid, action="skip"),
    )


@router.callback_query(F.data.startswith("dl:save_failed:"))
async def download_save_failed(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    uid = callback.from_user.id
    session = sessions.get(uid)
    if not session:
        await callback.answer(t(uid, "common.session_expired"), show_alert=True)
        return

    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer()
        return

    save_choice = parts[2]
    action = parts[3]

    if save_choice == "yes" and session.failed_tracks and session.parsed_url:
        save_failed_to_file(session, uid)
        await callback.message.edit_text(t(uid, "dl.save_failed_done"))

    await callback.answer()

    if action == "retry":
        await process_retry_failed(callback.message, state, session, callback.message)
    elif action == "skip":
        await process_skip_failed(callback.message, state, session, callback.message)
    elif action == "abandon":
        cleanup_temp(session.temp_dir)
        sessions.clear(uid)
        await state.clear()
        if save_choice != "yes":
            await callback.message.edit_text(t(uid, "common.operation_cancelled"))

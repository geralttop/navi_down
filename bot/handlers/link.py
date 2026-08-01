import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.handlers.download_flow import process_download
from bot.handlers.download_queue import offer_link_conflict
from bot.i18n import all_menu_texts, t
from bot.keyboards.main_menu import start_inline_keyboard
from bot.services.download_queue import has_active_work
from bot.services.session import sessions
from bot.services.url_parser import parse_url

logger = logging.getLogger(__name__)

router = Router()


@router.message(F.text)
async def handle_link(message: Message, state: FSMContext) -> None:
    if not message.text or message.text.startswith("/"):
        return

    if not message.from_user:
        return

    if message.text in all_menu_texts():
        return

    parsed = parse_url(message.text)
    if not parsed:
        current = await state.get_state()
        if current is None:
            uid = message.from_user.id
            await message.answer(
                t(uid, "link.unknown"),
                reply_markup=start_inline_keyboard(uid),
            )
        return

    session = sessions.get(message.from_user.id)
    if has_active_work(session):
        await offer_link_conflict(message, state, message.text)
        return

    await process_download(message, state, parsed=parsed)

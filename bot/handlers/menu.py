from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.handlers.library import open_library
from bot.handlers.start import send_help, send_language_picker, send_welcome
from bot.i18n import all_menu_texts, SUPPORTED_LANGS, resolve_menu_action, set_lang, t
from bot.i18n.commands import apply_user_commands
from bot.handlers.metadata import cancel_user_operation

router = Router()


@router.message(F.text.in_(all_menu_texts()))
async def handle_menu_button(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return

    action = resolve_menu_action(message.text)
    if not action:
        return

    user_id = message.from_user.id

    if action == "library":
        await state.clear()
        await open_library(message, user_id)
        return

    if action == "help":
        await send_help(message, user_id)
        return

    if action == "language":
        await send_language_picker(message, user_id)
        return

    if action == "cancel":
        await cancel_user_operation(message, state)


@router.callback_query(F.data == "menu:library")
async def menu_library_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    await state.clear()
    await open_library(callback.message, callback.from_user.id)
    await callback.answer()


@router.callback_query(F.data == "menu:help")
async def menu_help_callback(callback: CallbackQuery) -> None:
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    await send_help(callback.message, callback.from_user.id)
    await callback.answer()


@router.callback_query(F.data.startswith("menu:lang:"))
async def menu_language_callback(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        await callback.answer()
        return

    lang = callback.data.split(":")[-1]
    if lang not in SUPPORTED_LANGS:
        await callback.answer()
        return

    user_id = callback.from_user.id
    set_lang(user_id, lang)
    await apply_user_commands(callback.bot, user_id)

    await callback.message.edit_text(
        t(user_id, "lang.changed", language=t(user_id, f"lang.{lang}")),
    )
    await send_welcome(callback.message, user_id)
    await callback.answer()

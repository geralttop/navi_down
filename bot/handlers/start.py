from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.i18n import has_lang, plural, t
from bot.i18n.commands import apply_user_commands
from bot.keyboards.language import language_keyboard
from bot.keyboards.main_menu import main_menu_keyboard, start_inline_keyboard
from bot.services.library import scan_library

router = Router()


async def send_welcome(message: Message, user_id: int) -> None:
    paths, _ = scan_library()
    count = len(paths)
    text = t(user_id, "welcome.body")
    if count:
        text += t(
            user_id,
            "welcome.library_count",
            count=count,
            tracks=plural(user_id, "track", count),
        )
    await message.answer(text, reply_markup=main_menu_keyboard(user_id))
    await message.answer(
        t(user_id, "welcome.quick_access"),
        reply_markup=start_inline_keyboard(user_id),
    )


async def send_help(message: Message, user_id: int) -> None:
    await message.answer(t(user_id, "help.body"), reply_markup=main_menu_keyboard(user_id))


async def send_language_picker(message: Message, user_id: int) -> None:
    await message.answer(
        t(user_id, "lang.pick"),
        reply_markup=language_keyboard(user_id),
    )


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    if not has_lang(user_id):
        await send_language_picker(message, user_id)
        return

    await apply_user_commands(message.bot, user_id)
    await send_welcome(message, user_id)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    if not message.from_user:
        return

    await send_help(message, message.from_user.id)


@router.message(Command("language"))
async def cmd_language(message: Message) -> None:
    if not message.from_user:
        return

    await send_language_picker(message, message.from_user.id)

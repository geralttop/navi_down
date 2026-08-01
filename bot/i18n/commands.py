from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeChat

from bot.i18n import get_lang, t


async def apply_user_commands(bot: Bot, user_id: int) -> None:
    commands = [
        BotCommand(command="start", description=t(user_id, "cmd.start")),
        BotCommand(command="library", description=t(user_id, "cmd.library")),
        BotCommand(command="help", description=t(user_id, "cmd.help")),
        BotCommand(command="language", description=t(user_id, "cmd.language")),
        BotCommand(command="cancel", description=t(user_id, "cmd.cancel")),
        BotCommand(command="lyrics_queue", description=t(user_id, "cmd.lyrics_queue")),
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeChat(chat_id=user_id))

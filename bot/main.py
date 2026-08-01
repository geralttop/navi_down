import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from bot.config import settings
from bot.handlers import download_queue, file, library, link, lyrics, lyrics_backlog, menu, metadata, start
from bot.i18n import DEFAULT_LANG, MESSAGES
from bot.middlewares.auth import AuthMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

DEFAULT_COMMANDS = [
    BotCommand(command="start", description=MESSAGES[DEFAULT_LANG]["cmd.start"]),
    BotCommand(command="library", description=MESSAGES[DEFAULT_LANG]["cmd.library"]),
    BotCommand(command="help", description=MESSAGES[DEFAULT_LANG]["cmd.help"]),
    BotCommand(command="language", description=MESSAGES[DEFAULT_LANG]["cmd.language"]),
    BotCommand(command="cancel", description=MESSAGES[DEFAULT_LANG]["cmd.cancel"]),
]


async def main() -> None:
    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.middleware(AuthMiddleware())
    dp.callback_query.middleware(AuthMiddleware())

    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(library.router)
    dp.include_router(download_queue.router)
    dp.include_router(lyrics.router)
    dp.include_router(lyrics_backlog.router)
    dp.include_router(metadata.router)
    dp.include_router(file.router)
    dp.include_router(link.router)

    await bot.set_my_commands(DEFAULT_COMMANDS)
    logger.info("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

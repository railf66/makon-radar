import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, BotCommandScopeChat

from bot.config import config
from bot.db import db
from bot.autopost_handlers import router as autopost_router
from bot.handlers import router
from bot.i18n import COMMANDS
from bot.journal import ADMIN_COMMANDS, router as journal_router
from bot.dilnoza import dilnoza_loop
from bot.scheduler import poll_loop, region_loop


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not config.bot_token:
        raise SystemExit("Нет BOT_TOKEN. Скопируйте .env.example в .env и впишите токен.")
    await db.connect()
    bot = Bot(config.bot_token)
    dp = Dispatcher()
    # Автопостинг первым: в его режимах (ждём фото, текст поста) обычный текст не должен уходить админам
    dp.include_router(autopost_router)
    dp.include_router(journal_router)
    dp.include_router(router)
    # Кнопка «Меню» у поля ввода: работает и на телефоне, и на компьютере
    for lang, code in (("ru", None), ("uz", "uz")):
        await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in COMMANDS[lang]],
                                  language_code=code)
    # У админа в том же меню ещё и его команды
    for admin_id in config.admin_ids:
        try:
            await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in ADMIN_COMMANDS + COMMANDS["ru"]],
                                      scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception:
            logging.warning("Не смог поставить меню команд админу %s", admin_id)
    tasks = [asyncio.create_task(poll_loop(bot)), asyncio.create_task(region_loop(bot)),
             asyncio.create_task(dilnoza_loop(bot))]
    try:
        await dp.start_polling(bot)
    finally:
        for task in tasks:
            task.cancel()
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

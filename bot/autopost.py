"""Автопостинг: агент присылает боту фото и описание объекта, бот делает пост на узбекском и русском
и публикует его в каналах агентства (бот должен быть там администратором).

Текст пишет Claude через сценарий Make (ссылка вебхука хранится в базе, админ задаёт её командой
/autopost_hook). Без ссылки или при сбое пост собирается из текста агента как есть.
"""
import json
import logging
import re

import aiohttp
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InputMediaPhoto

from .config import config
from .db import db

log = logging.getLogger(__name__)

MAX_PHOTOS = 10
CAPTION_MAX = 1024  # лимит подписи к фото в Telegram
TEXT_MAX = 4096

PROMPT = """Ты пишешь посты для Telegram-канала агентства недвижимости в Узбекистане.
Из заметок агента сделай продающий, но честный пост на двух языках: узбекском (латиница) и русском.

Как писать:
- Первая строка: эмодзи и суть, например «🏠 Продаётся 2-комнатная квартира, Чиланзар» / «🏠 Chilonzorda 2 xonali kvartira sotiladi».
- Дальше факты, каждый с новой строки со значком: 📍 город или район и ориентир, 🛏 комнаты, 📐 площадь, 🏢 этаж/этажность, 🛠 состояние/ремонт, 💰 цена, другие важные детали.
- Потом 1–2 коротких предложения, чем объект хорош, и призыв написать или позвонить.
- В конце 2–3 хештега по району и типу, например #Chilonzor #kvartira.
- Пиши только то, что есть в заметках. Ничего не придумывай: ни цены, ни площади, ни ремонта, ни ориентиров. Чего нет, того не пиши.
- Телефон и контакты пиши, только если они есть в заметках.
- Без Markdown: никаких звёздочек, решёток для заголовков и ссылок в скобках.
- Каждый вариант не длиннее 430 символов, чтобы оба вместе поместились в подпись к фото.

Ответь только JSON без пояснений: {"uz": "текст на узбекском", "ru": "текст на русском"}"""

# Добавка, когда пост делаем из чужого объявления с OLX (хозяин согласен, объект ведёт агентство)
OLX_NOTE = """
Заметки взяты из объявления собственника на OLX, хозяин согласился, чтобы объект продавало агентство.
Не пиши имя, телефон, ссылки и слова собственника о себе («продаю сам», «без посредников» и т. п.):
связываться будут с агентством, его контакт стоит в подписи. Не упоминай OLX."""


async def get_hook() -> str:
    return await db.get_setting("autopost_hook") or config.autopost_webhook


def build_payload(notes: str, from_olx: bool = False) -> str:
    return json.dumps({
        "model": config.autopost_model,
        "max_tokens": 1500,
        "system": PROMPT + (OLX_NOTE if from_olx else ""),
        "messages": [{"role": "user", "content": f"Заметки агента:\n{notes}"}],
    }, ensure_ascii=False)


def parse_reply(text: str) -> dict | None:
    """Достаёт {"uz": ..., "ru": ...} из ответа (Claude иногда оборачивает JSON в ```)."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group())
    except ValueError:
        return None
    uz, ru = (data.get("uz") or "").strip(), (data.get("ru") or "").strip()
    return {"uz": uz, "ru": ru} if uz and ru else None


async def write_post(notes: str, from_olx: bool = False) -> dict | None:
    """Пост на двух языках или None, если сценарий не настроен или не ответил."""
    hook = await get_hook()
    if not hook:
        return None
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(hook, json={"payload": build_payload(notes, from_olx)},
                              timeout=aiohttp.ClientTimeout(total=120)) as r:
                text = await r.text()
                if r.status >= 400:
                    log.warning("Автопостинг: сценарий ответил %s", r.status)
                    return None
    except Exception as e:
        log.warning("Автопостинг: сценарий недоступен: %s", e)
        return None
    post = parse_reply(text)
    if not post:
        log.warning("Автопостинг: не разобрал ответ %r", text[:300])
    return post


def compose(post: dict | None, notes: str, signature: str) -> str:
    """Готовый текст поста: узбекский, потом русский, потом подпись агентства."""
    if post:
        body = f"🇺🇿 {post['uz']}\n\n🇷🇺 {post['ru']}"
    else:
        body = notes.strip()
    if signature:
        body += f"\n\n{signature.strip()}"
    return body[:TEXT_MAX]


async def publish(bot: Bot, chat_id: int, photos: list[str], text: str):
    """Фото альбомом с текстом в подписи. Длинный текст отдельным сообщением после альбома.
    Если Telegram не принял фото (например, ссылку OLX), публикуем без них."""
    try:
        await _publish(bot, chat_id, photos[:MAX_PHOTOS], text)
    except TelegramBadRequest as e:
        if not photos:
            raise
        log.warning("Автопостинг: фото не приняты (%s), публикую текстом", e)
        await bot.send_message(chat_id, text)


async def _publish(bot: Bot, chat_id: int, photos: list[str], text: str):
    if not photos:
        await bot.send_message(chat_id, text)
        return
    fits = len(text) <= CAPTION_MAX
    if len(photos) == 1:
        if fits:
            await bot.send_photo(chat_id, photos[0], caption=text)
            return
        await bot.send_photo(chat_id, photos[0])
    else:
        media = [InputMediaPhoto(media=p) for p in photos]
        if fits:
            media[0].caption = text
        await bot.send_media_group(chat_id, media)
        if fits:
            return
    await bot.send_message(chat_id, text)


async def check_channel(bot: Bot, chat_id: int | str) -> tuple[int, str] | str:
    """(id, название), если бот может публиковать в этом канале или группе; иначе код ошибки."""
    try:
        chat = await bot.get_chat(chat_id)
        me = await bot.get_me()
        member = await bot.get_chat_member(chat.id, me.id)
    except TelegramBadRequest:
        return "not_found"
    except Exception:
        log.exception("Не проверил канал %s", chat_id)
        return "not_found"
    if chat.type == "channel":
        if member.status != "administrator" or not getattr(member, "can_post_messages", False):
            return "no_rights"
    elif member.status not in ("administrator", "member", "creator"):
        return "no_rights"
    return chat.id, chat.title or str(chat.id)

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from .billing import user_level
from .config import config
from .db import db
from .dilnoza import push_listing
from .filters import format_listing
from .i18n import t
from .owner_msg import owner_message

log = logging.getLogger(__name__)


def btn(text, data):
    return InlineKeyboardButton(text=text, callback_data=data)

# Pro: пометка «ниже рынка», если цена за м² ниже медианы района на столько процентов
BELOW_MARKET_PCT = 15
# и если для сравнения есть хотя бы столько объявлений
MIN_SAMPLE = 5


async def market_badge(item: dict, lang: str) -> str:
    if not (item.get("price_usd") and item.get("area") and item.get("district")):
        return ""
    median, n = await db.median_ppm(item)
    if n < MIN_SAMPLE or not median:
        return ""
    pct = round((1 - item["price_usd"] / item["area"] / median) * 100)
    return t("below_market", lang).format(pct=pct) if pct >= BELOW_MARKET_PCT else ""


async def auto_dilnoza(user: dict, item: dict) -> bool:
    """Объект собственника сразу в каталог Дильнозы, если агент включил это в фильтрах.
    True — объект уже у Дильнозы (передали сейчас или раньше)."""
    if not config.can_dilnoza(user["id"]):
        return False
    if await db.in_dilnoza(item["id"]):
        return True
    if not (user["filters"].get("dz_auto") and item.get("is_owner")):
        return False
    return await push_listing(item, user.get("name") or str(user["id"]))


def owner_kb(item: dict, lang: str, edit: bool = True) -> InlineKeyboardMarkup:
    """Под текстом собственнику: открыть объявление и «✏️ Изменить» (поправить текст перед отправкой)."""
    row = [InlineKeyboardButton(text=t("open", lang), url=item["url"])]
    if edit:
        row.append(btn(t("om_edit_btn", lang), f"ome:{item['id']}"))
    return InlineKeyboardMarkup(inline_keyboard=[row])


async def send_owner_text(bot: Bot, user: dict, item: dict, reply_to: int | None = None):
    await bot.send_message(user["id"], owner_message(item, user), parse_mode="HTML",
                           reply_markup=owner_kb(item, user["lang"]),
                           reply_to_message_id=reply_to, allow_sending_without_reply=True)


async def send_listing(bot: Bot, user: dict, item: dict, auto: bool = True):
    """auto=False — без автоматических действий (тестовая рассылка demo.py)."""
    lang = user["lang"]
    text = format_listing(item, lang)
    if user_level(user) == "pro":
        try:
            if badge := await market_badge(item, lang):
                text += "\n" + badge
        except Exception:
            log.exception("Не посчитал цену рынка для %s", item.get("id"))
    at_dilnoza = False
    if auto:
        try:
            at_dilnoza = await auto_dilnoza(user, item)
        except Exception:
            log.exception("Не передал Дильнозе %s", item.get("id"))
    mode = user["filters"].get("owner_msg", "pick")
    row = [InlineKeyboardButton(text=t("open", lang), url=item["url"])]
    if config.can_dilnoza(user["id"]):
        row.append(btn(t("dz_done_btn", lang), "dz_done") if at_dilnoza else btn(t("dz_btn", lang), f"dz:{item['id']}"))
    rows = [row]
    extra = []
    if item.get("is_owner") and mode == "pick":
        extra.append(btn(t("om_btn", lang), f"om:{item['id']}"))
    if await db.channels(user.get("agency_id") or -user["id"]):
        extra.append(btn(t("apo_btn", lang), f"apo:{item['id']}"))
    if extra:
        rows.append(extra)
    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    try:
        sent = None
        if item.get("photo"):
            try:
                sent = await bot.send_photo(user["id"], item["photo"], caption=text, parse_mode="HTML", reply_markup=kb)
            except TelegramBadRequest:
                pass  # фото не загрузилось — шлём текстом
        if sent is None:
            sent = await bot.send_message(user["id"], text, parse_mode="HTML", reply_markup=kb)
        if auto and item.get("is_owner") and mode == "auto":
            await send_owner_text(bot, user, item, reply_to=sent.message_id)
    except TelegramForbiddenError:
        log.info("Пользователь %s заблокировал бота, ставлю на паузу", user["id"])
        await db.update_user(user["id"], active=0)

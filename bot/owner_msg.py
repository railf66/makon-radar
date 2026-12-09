"""Готовое сообщение собственнику объявления.

OLX не даёт программам писать в чужие объявления, а телефон продавца скрыт за входом в аккаунт.
Поэтому бот не пишет собственнику сам: он сразу даёт агенту готовый текст, агент нажимает на него
(текст копируется), открывает объявление и отправляет в чат OLX со своего аккаунта.

Режимы (filters["owner_msg"]):
  off  — выключено;
  pick — под объявлением собственника кнопка «✉️ Собственнику», текст по нажатию;
  auto — текст приходит сразу следом за каждым объявлением собственника.
"""
import re
from html import escape

from .i18n import district_name, t

MODES = ("off", "pick", "auto")
# Своё сообщение агента не длиннее этого (чат OLX и так режет длинные тексты)
TPL_MAX = 800
# Слова-заготовки, которые можно вставить в своё сообщение
PLACEHOLDERS = ("{объект}", "{район}", "{цена}")

DEFAULT = {
    ("ru", "sale"): (
        "Здравствуйте! Пишу по вашему объявлению на OLX: «{объект}». Я риелтор, у нас есть покупатели, "
        "которые ищут такие объекты в этом районе. Можно договориться о просмотре? Если хотите, поможем "
        "продать быстрее и без лишних хлопот. Когда вам удобно поговорить?"
    ),
    ("ru", "rent"): (
        "Здравствуйте! Пишу по вашему объявлению на OLX: «{объект}». Я риелтор, у нас есть клиенты, "
        "которые хотят снять такой объект в этом районе. Можно договориться о просмотре? Поможем быстро "
        "найти надёжных арендаторов. Когда вам удобно поговорить?"
    ),
    ("uz", "sale"): (
        "Assalomu alaykum! OLX dagi e’loningiz bo‘yicha yozyapman: «{объект}». Men rieltorman, bu hududda "
        "shunday obyektni sotib olmoqchi bo‘lgan mijozlarimiz bor. Ko‘rishga kelsak bo‘ladimi? Xohlasangiz, "
        "tezroq va qulay sotishga yordam beramiz. Qachon gaplashsak bo‘ladi?"
    ),
    ("uz", "rent"): (
        "Assalomu alaykum! OLX dagi e’loningiz bo‘yicha yozyapman: «{объект}». Men rieltorman, bu hududda "
        "shunday obyektni ijaraga olmoqchi bo‘lgan mijozlarimiz bor. Ko‘rishga kelsak bo‘ladimi? Ishonchli "
        "ijarachi topishga yordam beramiz. Qachon gaplashsak bo‘ladi?"
    ),
}

_CYR = re.compile(r"[а-яё]", re.I)
_UZ_CYR = re.compile(r"[ўқғҳ]", re.I)


def owner_lang(item: dict) -> str:
    """На каком языке писать собственнику: на том, на котором он написал объявление."""
    title = item.get("title") or ""
    if _UZ_CYR.search(title):
        return "uz"
    return "ru" if _CYR.search(title) else "uz"


def owner_text(item: dict, tpl: str = "") -> str:
    """Текст собственнику. tpl — своё сообщение агента; пусто — стандартное на языке объявления."""
    if not tpl:
        tpl = DEFAULT[(owner_lang(item), "rent" if item.get("deal") == "rent" else "sale")]
    lang = owner_lang(item)
    district = district_name(item["district"], lang) if item.get("district") else (item.get("district_raw") or "")
    return (tpl.replace("{объект}", (item.get("title") or "").strip())
               .replace("{район}", district)
               .replace("{цена}", item.get("price_text") or ""))


def owner_message(item: dict, user: dict) -> str:
    """Сообщение агенту: подсказка и текст, который копируется нажатием."""
    text = owner_text(item, user["filters"].get("owner_tpl") or "")
    return f"{t('om_head', user['lang'])}\n\n<code>{escape(text)}</code>\n\n{t('om_hint', user['lang'])}"


def next_mode(mode: str) -> str:
    return MODES[(MODES.index(mode) + 1) % len(MODES)] if mode in MODES else "pick"

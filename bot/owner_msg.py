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
from .places import CITIES

MODES = ("off", "pick", "auto")
# Своё сообщение агента не длиннее этого (чат OLX и так режет длинные тексты)
TPL_MAX = 800
# Слова-заготовки, которые можно вставить в своё сообщение
PLACEHOLDERS = ("{детали}", "{объект}", "{район}", "{комнаты}", "{площадь}", "{этаж}", "{цена}")

# {детали} — описание объекта из объявления, например
# «2-комнатную квартиру в Чиланзарском районе (54 м², этаж 3/9) за 60 000 у.е.»
DEFAULT = {
    ("ru", "sale"): (
        "Здравствуйте! Пишу по вашему объявлению на OLX: вы продаёте {детали}. Я риелтор, работаю в этом "
        "районе. Могу помочь продать быстрее: покажу объект своим клиентам и возьму на себя показы. "
        "Если интересно, когда вам удобно поговорить?"
    ),
    ("ru", "rent"): (
        "Здравствуйте! Пишу по вашему объявлению на OLX: вы сдаёте {детали}. Я риелтор, работаю в этом "
        "районе. Могу помочь быстрее найти надёжных арендаторов: покажу объект своим клиентам и возьму на "
        "себя показы. Если интересно, когда вам удобно поговорить?"
    ),
    ("uz", "sale"): (
        "Assalomu alaykum! OLX dagi e’loningiz bo‘yicha yozyapman: {детали} sotayotgan ekansiz. Men "
        "rieltorman, shu hududda ishlayman. Tezroq sotishga yordam bera olaman: obyektni mijozlarimga "
        "ko‘rsataman va ko‘rsatuvlarni o‘z zimmamga olaman. Qiziq bo‘lsa, qachon gaplashsak bo‘ladi?"
    ),
    ("uz", "rent"): (
        "Assalomu alaykum! OLX dagi e’loningiz bo‘yicha yozyapman: {детали} ijaraga berayotgan ekansiz. "
        "Men rieltorman, shu hududda ishlayman. Ishonchli ijarachini tezroq topishga yordam bera olaman: "
        "obyektni mijozlarimga ko‘rsataman va ko‘rsatuvlarni o‘z zimmamga olaman. Qiziq bo‘lsa, qachon "
        "gaplashsak bo‘ladi?"
    ),
}

# Что за объект: (ru винительный, ru «такой …», uz с -ni, uz «shunday …»)
NOUNS = {
    "flat": ("квартиру", "такую квартиру", "kvartirani", "shunday kvartirani"),
    "house": ("дом", "такой дом", "hovli uyni", "shunday uyni"),
    "commercial": ("помещение", "такое помещение", "tijorat joyini", "shunday joyni"),
}


def _district_ru(key: str) -> str:
    """«Чиланзарский» → «в Чиланзарском районе»."""
    name = district_name(key, "ru")
    if key in CITIES:  # названия городов не склоняем
        return f", {name}"
    return f"в {name[:-2]}ом районе" if name.endswith("ий") else f"в районе {name}"


def _price(item: dict, lang: str) -> str:
    p = (item.get("price_text") or "").strip()
    return p.replace("у.е.", "y.e.").replace("сум", "so‘m") if lang == "uz" else p


def details(item: dict, lang: str) -> str:
    """Объект своими словами: комнаты, тип, район, площадь, этаж, цена. Чего нет в объявлении, пропускаем."""
    ru_noun, _, uz_noun, _ = NOUNS.get(item.get("ptype"), NOUNS["flat"])
    rooms, area, floor = item.get("rooms"), item.get("area"), item.get("floor")
    if lang == "uz":
        parts = []
        if item.get("district"):
            name = district_name(item["district"], "uz")
            parts.append(f"{name} hududidagi" if item["district"] in CITIES else f"{name} tumanidagi")
        if rooms and item.get("ptype") != "commercial":
            parts.append(f"{rooms} xonali")
        parts.append(uz_noun)
        extra = [f"{area:g} m²" if area else "", f"{floor}-qavat" if floor else ""]
        text = " ".join(parts)
        if extra := ", ".join(x for x in extra if x):
            text += f" ({extra})"
        if price := _price(item, "uz"):
            text += f" {price}ga"
        return text
    parts = []
    if rooms and item.get("ptype") != "commercial":
        parts.append(f"{rooms}-комнатн{'ую' if item.get('ptype') == 'flat' else 'ый'}")
    parts.append(ru_noun)
    if item.get("district"):
        parts.append(_district_ru(item["district"]))
    text = " ".join(parts).replace(" ,", ",")
    extra = [f"{area:g} м²" if area else "", f"этаж {floor}" if floor else ""]
    if extra := ", ".join(x for x in extra if x):
        text += f" ({extra})"
    if price := _price(item, "ru"):
        text += f" за {price}"
    return text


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
    lang = owner_lang(item)
    if not tpl:
        tpl = DEFAULT[(lang, "rent" if item.get("deal") == "rent" else "sale")]
    _, ru_such, _, uz_such = NOUNS.get(item.get("ptype"), NOUNS["flat"])
    district = district_name(item["district"], lang) if item.get("district") else (item.get("district_raw") or "")
    values = {
        "{детали}": details(item, lang),
        "{такой}": uz_such if lang == "uz" else ru_such,
        "{объект}": (item.get("title") or "").strip(),
        "{район}": district,
        "{комнаты}": str(item.get("rooms") or ""),
        "{площадь}": f"{item['area']:g}" if item.get("area") else "",
        "{этаж}": item.get("floor") or "",
        "{цена}": _price(item, lang),
    }
    for key, value in values.items():
        tpl = tpl.replace(key, value)
    # цена «у.е.» в конце предложения даёт две точки подряд
    return re.sub(r"(?<!\.)\.\.(?!\.)", ".", tpl)


def owner_message(item: dict, user: dict) -> str:
    """Сообщение агенту: подсказка и текст, который копируется нажатием."""
    text = owner_text(item, user["filters"].get("owner_tpl") or "")
    return f"{t('om_head', user['lang'])}\n\n<code>{escape(text)}</code>\n\n{t('om_hint', user['lang'])}"


def next_mode(mode: str) -> str:
    return MODES[(MODES.index(mode) + 1) % len(MODES)] if mode in MODES else "pick"

"""Сбор объявлений с OLX.uz.

OLX не даёт открытого API для чтения объявлений, поэтому берём те же данные,
что получает сайт в браузере (внутренний JSON api/v1/offers).
ВАЖНО: структура ответа ещё не проверена на живом olx.uz (нет доступа из среды
разработки). Разбор написан осторожно и проверяется командой `python -m bot.check_olx`.
"""
import asyncio
import logging
import random
import re

import aiohttp

from .config import OLX_BASE, OLX_CITY_ID, OLX_REGION_ID, OLX_SECTIONS, config
from .i18n import DISTRICTS
from .places import DEFAULT_REGION, REGIONS, TASHKENT_CITY_ID, city_key

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/129.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "ru,uz;q=0.9",
}

# Слова, по которым видно посредника, даже если OLX пишет «частное лицо»
AGENT_WORDS = [
    "агентств", "риелтор", "риэлтор", "realtor", "rieltor", "agentlik", "комисси",
    "услуги агент", "vositachi xizmat",
]


def _param(offer: dict, *keys):
    for p in offer.get("params", []):
        if p.get("key") in keys:
            return p.get("value") or {}
    return {}


def _num(v):
    if v is None:
        return None
    m = re.search(r"\d+(?:[.,]\d+)?", str(v).replace(" ", ""))
    return float(m.group().replace(",", ".")) if m else None


def _floor(offer: dict) -> str | None:
    floor = _num(_param(offer, "floor").get("key"))
    total = _num(_param(offer, "total_floors").get("key"))
    if floor and total:
        return f"{floor:g}/{total:g}"
    return f"{floor:g}" if floor else None


def detect_district(text: str) -> str | None:
    low = (text or "").lower()
    for key, (_, _, aliases) in DISTRICTS.items():
        if any(a in low for a in aliases):
            return key
    return None


def detect_owner(offer: dict) -> bool:
    text = f"{offer.get('title', '')} {offer.get('description', '')}".lower()
    # Посредники часто пишут «без посредников», поэтому флаг OLX «бизнес» важнее слов
    if offer.get("business") or any(w in text for w in AGENT_WORDS):
        return False
    return True


# Виды коммерции, которые можно выбрать в фильтре: 1 этаж / отдельное здание / бизнес-центр.
# OLX не даёт такого поля, поэтому ищем слова в заголовке, описании и параметрах объявления.
COMM_WORDS = {
    "ground": [
        "первый этаж", "первом этаже", "первого этажа", "нежил", "фасад", "красной лини", "красная лини",
        "красную лини", "birinchi qavat", "noturar", "qizil chiziq",
    ],
    "building": [
        "отдельно стоящ", "отдельностоящ", "отдельное здание", "здание", "особняк",
        "alohida bino", "alohida turgan", "bino",
    ],
    "bc": [
        "бизнес центр", "бизнес-центр", "бизнесцентр", "бизнес центре", "бизнес-центре", "бц ", "бц,", "бц.",
        "офисный центр", "офисном центре", "business center", "business centre", "biznes markaz",
        "biznes-markaz", "biznes sentr", "biznes center", "ofis markaz",
    ],
}
COMM_KINDS = tuple(COMM_WORDS)
# «1 этаж», «1-й этаж», «на 1-м этаже», «1-qavat», но не «11 этаж» и не «1/9»
GROUND_RE = re.compile(r"(?<![\d/])1\s*-?\s*(?:й|ый|ом|м)?\s*(?:этаж|qavat)")


def detect_comm(offer: dict, floor: str | None) -> str:
    """Виды коммерции через запятую, например "ground,bc". Пусто — не поняли."""
    params = " ".join(
        f"{p.get('name', '')} {(p.get('value') or {}).get('label', '')}" for p in offer.get("params", [])
    )
    own = re.sub(r"<[^>]+>", " ", f" {offer.get('title', '')} {offer.get('description', '')} ".lower())
    text = f"{own} {params.lower()} "
    kinds = {k for k, words in COMM_WORDS.items() if any(w in text for w in words)}
    # «1 этаж» ищем только в тексте продавца: в параметрах рядом стоят «Комнат 1 Этаж 3»
    if GROUND_RE.search(own) or (floor and floor.split("/")[0] == "1"):
        kinds.add("ground")
    return ",".join(k for k in COMM_KINDS if k in kinds)


def parse_offer(offer: dict, section: dict, region: str = DEFAULT_REGION) -> dict:
    price = _param(offer, "price")
    amount = price.get("value")
    currency = (price.get("currency") or "").upper()
    if amount is None:
        price_usd, price_text = None, price.get("label") or ""
    elif currency in ("UZS", "СУМ", "SUM"):
        price_usd = float(amount) / config.uzs_per_usd
        price_text = price.get("label") or f"{amount:,.0f} сум".replace(",", " ")
    else:  # UYE (у.е.) или USD
        price_usd = float(amount)
        price_text = f"{amount:,.0f} у.е.".replace(",", " ")

    loc = offer.get("location") or {}
    district_raw = " ".join(
        str((loc.get(k) or {}).get("name", "")) for k in ("district", "city")
    ).strip()
    if region == DEFAULT_REGION:
        district = detect_district(district_raw) or detect_district(offer.get("title", ""))
    else:  # вне Ташкента вместо района город
        district = city_key((loc.get("city") or {}).get("id"))

    photos = offer.get("photos") or []
    photo = None
    if photos:
        photo = photos[0].get("link", "").replace("{width}", "800").replace("{height}", "600") or None

    rooms = _num(_param(offer, "number_of_rooms", "rooms", "komnat").get("key")
                 or _param(offer, "number_of_rooms", "rooms").get("label"))

    floor = _floor(offer)
    return {
        "id": str(offer["id"]),
        "deal": section["deal"],
        "ptype": section["ptype"],
        "title": offer.get("title", ""),
        "url": offer.get("url", ""),
        "price_usd": price_usd,
        "price_text": price_text,
        "rooms": int(rooms) if rooms else None,
        "area": _num(_param(offer, "total_area", "area").get("key")
                     or _param(offer, "total_area", "area").get("label")),
        "floor": floor,
        "comm": detect_comm(offer, floor) if section["ptype"] == "commercial" else "",
        "region": region,
        "district": district,
        "district_raw": district_raw,
        "is_owner": 1 if detect_owner(offer) else 0,
        "seller_id": str((offer.get("user") or {}).get("id") or "") or None,
        "photo": photo,
        "created_at": offer.get("created_time") or offer.get("last_refresh_time"),
    }


async def fetch_section(session: aiohttp.ClientSession, section: dict, limit: int = 40,
                        region: str = DEFAULT_REGION, offset: int = 0) -> list[dict]:
    params = {"offset": offset, "limit": limit, "sort_by": "created_at:desc"}
    if section.get("category_id"):
        params["category_id"] = section["category_id"]
    if region != DEFAULT_REGION:
        params["region_id"] = REGIONS[region][0]
    else:
        if OLX_REGION_ID:
            params["region_id"] = OLX_REGION_ID
        if OLX_CITY_ID:
            params["city_id"] = OLX_CITY_ID
    async with session.get(f"{OLX_BASE}/api/v1/offers/", params=params, headers=HEADERS,
                           timeout=aiohttp.ClientTimeout(total=30)) as r:
        r.raise_for_status()
        data = await r.json()
    items = []
    for offer in data.get("data", []):
        try:
            if region != DEFAULT_REGION and ((offer.get("location") or {}).get("city") or {}).get("id") == TASHKENT_CITY_ID:
                continue  # на OLX город Ташкент входит в Ташкентскую область, его собираем отдельно
            items.append(parse_offer(offer, section, region))
        except Exception:  # одно кривое объявление не должно ломать весь сбор
            log.exception("Не разобрал объявление %s", offer.get("id"))
    return items


# В выдаче Ташкентской области большинство объявлений из самого Ташкента, поэтому берём больше страниц
REGION_PAGES = {"tashobl": 3}


async def fetch_all(region: str = DEFAULT_REGION) -> tuple[list[dict], list[str]]:
    """Возвращает (объявления, ошибки по разделам) одного региона."""
    result, errors = [], []
    async with aiohttp.ClientSession() as session:
        for section in OLX_SECTIONS:
            for page in range(REGION_PAGES.get(region, 1)):
                try:
                    result += await fetch_section(session, section, region=region, offset=page * 40)
                except Exception as e:
                    log.warning("Раздел %s, %s: ошибка %s", section["path"], region, e)
                    errors.append(f"{section['path']}: {e}")
                await asyncio.sleep(random.uniform(2, 5))  # бережём OLX, не спамим запросами
    return result, errors


# Телефоны Узбекистана: +998, код оператора или Ташкента, 7 цифр. Цену без пробелов из 9 цифр с таким
# началом тоже уберём, но цена в пост идёт отдельно, из данных объявления.
PHONE_RE = re.compile(r"(?<!\d)(?:\+?998[\s\-()]*)?\(?(?:20|33|50|55|71|77|88|9\d)\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}(?!\d)")


def strip_contacts(text: str) -> str:
    """Убирает телефоны, ссылки и @ники продавца, чтобы они не попали в пост агентства."""
    text = PHONE_RE.sub("", text or "")
    text = re.sub(r"https?://\S+|t\.me/\S+|@\w{4,}", "", text)
    return re.sub(r"[ \t]{2,}", " ", text).strip()


async def fetch_offer(listing_id: str) -> dict | None:
    """Описание, параметры и все фото объявления. None — OLX не ответил."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{OLX_BASE}/api/v1/offers/{listing_id}/", headers=HEADERS,
                                   timeout=aiohttp.ClientTimeout(total=30)) as r:
                if r.status != 200:
                    return None
                data = (await r.json(content_type=None)).get("data") or {}
    except Exception as e:
        log.warning("Не получил объявление %s: %s", listing_id, e)
        return None
    desc = re.sub(r"<br\s*/?>", "\n", data.get("description") or "", flags=re.I)
    desc = re.sub(r"<[^>]+>", " ", desc)
    params = []
    for p in data.get("params") or []:
        label = (p.get("value") or {}).get("label")
        if p.get("name") and label:
            params.append(f"{p['name']}: {label}")
    photos = [(ph.get("link") or "").replace("{width}", "1000").replace("{height}", "750")
              for ph in data.get("photos") or []]
    return {"description": strip_contacts(desc)[:2500], "params": params, "photos": [p for p in photos if p][:10]}

import asyncio
import re
from html import escape
from datetime import date, timedelta

from aiogram import F, Router
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (BufferedInputFile, CallbackQuery, InlineKeyboardButton,
                           InlineKeyboardMarkup, KeyboardButton, Message,
                           ReplyKeyboardMarkup)

from .billing import level_name, log_payment, money, new_until, user_level
from .config import LEVELS, config
from .db import db
from .dilnoza import push_listing
from .export import build_excel
from .filters import format_listing, matches
from .olx import COMM_KINDS
from .i18n import DISTRICTS, T, district_name, t
from .places import DEFAULT_REGION, OFFERED, city_keys, region_name, user_region
from .owner_msg import DEFAULT as OWNER_DEFAULT, TPL_MAX, next_mode
from .sender import owner_kb, send_listing, send_owner_text
from .similar import similar

router = Router()


class S(StatesGroup):
    code = State()
    price = State()
    tpl = State()
    om_edit = State()
    city = State()


def btn(text, data):
    return InlineKeyboardButton(text=text, callback_data=data)


def lang_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[btn("🇷🇺 Русский", "lang:ru"), btn("🇺🇿 O‘zbekcha", "lang:uz")]])


def main_kb(user):
    lang = user["lang"]
    pause = t("menu_pause", lang) if user["active"] else t("menu_resume", lang)
    return ReplyKeyboardMarkup(resize_keyboard=True, is_persistent=True, keyboard=[
        [KeyboardButton(text=t("menu_filters", lang)), KeyboardButton(text=t("menu_latest", lang))],
        [KeyboardButton(text=t("menu_export", lang)), KeyboardButton(text=pause)],
        [KeyboardButton(text=t("menu_team", lang)), KeyboardButton(text=t("menu_tariff", lang))],
        [KeyboardButton(text=t("menu_post", lang)), KeyboardButton(text=t("menu_lang", lang))],
    ])


def mark(on: bool, text: str) -> str:
    return f"✅ {text}" if on else text


def welcome_text(user) -> str:
    return t("welcome", user["lang"]).format(region=region_name(user_region(user["filters"]), user["lang"]))


def filters_kb(user):
    f, lang = user["filters"], user["lang"]
    region = user_region(f)
    price = t("any", lang)
    if f["price_min"] or f["price_max"]:
        price = f"{f['price_min'] or 0:,}–{f['price_max'] or '∞'}".replace(",", " ")
    districts = ", ".join(district_name(d, lang) for d in f["districts"]) or t("any", lang)
    if len(districts) > 30:
        districts = f"{len(f['districts'])} ✓"
    rows = [
        [btn(mark(region == DEFAULT_REGION, region_name(DEFAULT_REGION, lang)), f"rg:{DEFAULT_REGION}"),
         btn(t("f_uzbekistan", lang) if region == DEFAULT_REGION else mark(True, region_name(region, lang)), "regions")],
        [btn(mark(d in f["deal"], t(f"deal_{d}", lang)), f"tg:deal:{d}") for d in ("sale", "rent")],
        [btn(mark(p in f["ptype"], t(f"ptype_{p}", lang)), f"tg:ptype:{p}") for p in ("flat", "house", "commercial")],
        [btn(mark(r in f["rooms"], f"{r}{'+' if r == 4 else ''}"), f"tg:rooms:{r}") for r in (1, 2, 3, 4)],
    ]
    if "commercial" in f["ptype"]:
        # Вид коммерции показываем, только когда выбрана коммерция
        rows.append([btn(mark(k in f["comm"], t(f"comm_{k}", lang)), f"tg:comm:{k}") for k in COMM_KINDS])
    rows += [
        [btn(f"📍 {t('f_districts' if region == DEFAULT_REGION else 'f_cities', lang)}: {districts}", "districts")],
        [btn(f"💰 {t('f_price', lang)}: {price}", "price")],
        [btn(mark(f["owner_only"], t("f_owner", lang)), "owner")],
        [btn(f"{t('f_om', lang)}: {t('om_' + f.get('owner_msg', 'pick'), lang)}", "om_mode")],
    ]
    if f.get("owner_msg", "pick") != "off":
        rows.append([btn(t("f_om_tpl", lang), "om_tpl")])
    if config.can_dilnoza(user["id"]):
        rows.append([btn(mark(f.get("dz_auto"), t("f_dz_auto", lang)), "dz_auto")])
    rows.append([btn(t("done", lang), "done")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def districts_kb(user):
    f, lang = user["filters"], user["lang"]
    region = user_region(f)
    keys = list(DISTRICTS) if region == DEFAULT_REGION else city_keys(region)
    rows = [[btn(mark(k in f["districts"], district_name(k, lang)), f"tg:districts:{k}") for k in keys[i:i + 2]]
            for i in range(0, len(keys), 2)]
    rows.append([btn(t("back", lang), "filters")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def regions_kb(user):
    lang, current = user["lang"], user_region(user["filters"])
    keys = [k for k in OFFERED if k != DEFAULT_REGION]
    rows = [[btn(mark(k == current, region_name(k, lang)), f"rg:{k}") for k in keys[i:i + 2]]
            for i in range(0, len(keys), 2)]
    rows.append([btn(t("city_ask_btn", lang), "city_ask")])
    rows.append([btn(t("back", lang), "filters")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def menu_texts(key):
    return set(T[key].values())


def agency_over(agency: dict) -> bool:
    return bool(agency.get("until")) and date.today() > date.fromisoformat(agency["until"])


def trial_over(user: dict) -> bool:
    """Срок общий на агентство; админы без ограничений."""
    if user["id"] in config.admin_ids:
        return False
    if user.get("agency"):
        return agency_over(user["agency"])
    if not user.get("trial_until"):
        return False
    return date.today() > date.fromisoformat(user["trial_until"])


def plan_name(plan: str | None, lang: str = "ru") -> str:
    return level_name(plan if plan in LEVELS else None, lang)


def plan_seats(seats: int, lang: str) -> str:
    return t("plan_seats", lang).format(n=seats) if seats else t("plan_unlimited", lang)


def tariff_btn_kb(lang: str):
    return InlineKeyboardMarkup(inline_keyboard=[[btn(t("choose_tariff_btn", lang), "tariff")]])


def seats_text(agency: dict, count: int) -> str:
    limit = config.seat_limit(agency)
    return f"{count}/{limit}" if limit else f"{count}/∞"


def agency_line(a: dict, count: int) -> str:
    until = f"до {fmt_date(a['until'])}" if a.get("until") else "без срока"
    mark_ = "⛔" if agency_over(a) else "✅"
    extra = f" +{a['extra_seats']} мест" if a.get("extra_seats") else ""
    return (f"{mark_} 🏢 {a['name']} — №{a['id']} — {plan_name(a['plan'])}{extra}, "
            f"сотрудников {seats_text(a, count)}, {until}, код {a['code']}")


def contact_suffix() -> str:
    return f": {config.contact}" if config.contact else ""


def fmt_date(d: str) -> str:
    return date.fromisoformat(d[:10]).strftime("%d.%m.%Y")


def days_ago(d: str) -> str:
    n = (date.today() - date.fromisoformat(d[:10])).days
    if n <= 0:
        return "сегодня"
    if n == 1:
        return "вчера"
    return f"{n} дн. назад"


async def history_note(user: dict | None) -> str:
    """Был ли человек уже подключён раньше — чтобы админ видел повторные заявки на пробный."""
    if not user or user["id"] in config.admin_ids:
        return ""
    lines = []
    aid = user.get("agency_id") or user.get("last_agency_id")
    a = await db.get_agency(aid) if aid else None
    if a:
        left = "" if user.get("authorized") and user.get("agency_id") == a["id"] else ", потом отключён"
        if not a.get("until"):
            term = "доступ без срока"
        elif agency_over(a):
            term = f"последний день доступа {fmt_date(a['until'])} ({days_ago(a['until'])})"
        else:
            term = f"доступ действует до {fmt_date(a['until'])}"
        lines.append(f"⚠️ Уже был активирован ранее: агентство №{a['id']} «{a['name']}», "
                     f"{plan_name(a['plan'])}{left}, {term}.")
    elif aid:
        lines.append(f"⚠️ Уже был активирован ранее: агентство №{aid} (сейчас удалено).")
    elif user.get("trial_until"):
        lines.append(f"⚠️ Уже был активирован ранее, доступ был до {fmt_date(user['trial_until'])}.")
    if user.get("rejected_at"):
        lines.append(f"⚠️ Раньше заявку уже отклоняли: {fmt_date(user['rejected_at'])} "
                     f"({days_ago(user['rejected_at'])}).")
    return "\n".join(lines)


REPEAT_DAYS = 3  # короткий пробный для похожих на повторную заявку


def term_text(a: dict) -> str:
    if not a.get("until"):
        return "доступ без срока"
    if agency_over(a):
        return f"доступ закончился {fmt_date(a['until'])} ({days_ago(a['until'])})"
    return f"доступ до {fmt_date(a['until'])}"


async def similar_note(tg_user) -> str:
    """Ищем похожие агентства и людей по имени и @username в Telegram — новый id,
    но, скорее всего, то же агентство (например «RizoMulk 22» после «RizoMulk»)."""
    names = [tg_user.full_name] + ([tg_user.username] if getattr(tg_user, "username", None) else [])
    agencies = {a["id"]: a for a in await db.agencies()}
    hits: dict[int, str] = {}
    for a in agencies.values():
        if any(similar(n, a["name"]) for n in names):
            hits.setdefault(a["id"], "похожее название")
    lines = []
    for u in await db.all_users():
        if u["id"] == tg_user.id or u["id"] in config.admin_ids:
            continue
        if not (any(similar(n, u["name"], strict=True) for n in names)
                or any(similar(n, u.get("username"), strict=True) for n in names)
                or any(similar(n, u["name"]) for n in names[1:])):
            continue
        aid = u.get("agency_id") or u.get("last_agency_id")
        if aid in agencies:
            hits.setdefault(aid, f"похож на сотрудника {u['name']} (id {u['id']})")
        elif u.get("rejected_at"):
            lines.append(f"• {u['name']} (id {u['id']}) — заявку отклоняли {fmt_date(u['rejected_at'])}")
    for aid, why in list(hits.items())[:3]:
        a = agencies[aid]
        lines.insert(0, f"• №{a['id']} «{a['name']}», {plan_name(a['plan'])}, {term_text(a)} — {why}")
    return ("🔁 Похоже на повторную заявку:\n" + "\n".join(lines[:4])) if lines else ""


def who_text(tg_user) -> str:
    return tg_user.full_name + (f" (@{tg_user.username})" if getattr(tg_user, "username", None) else "")


# --- старт и доступ ---

@router.message(CommandStart())
async def start(msg: Message, state: FSMContext):
    await state.clear()
    if not await db.get_user(msg.from_user.id):
        await db.ensure_user(msg.from_user.id, msg.from_user.full_name)
        await db.log(msg.from_user.id, "start")
    if msg.from_user.username:
        await db.update_user(msg.from_user.id, username=msg.from_user.username)
    await msg.answer(t("choose_lang", "ru"), reply_markup=lang_kb())


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(cb: CallbackQuery, state: FSMContext):
    lang = cb.data.split(":")[1]
    await db.ensure_user(cb.from_user.id, cb.from_user.full_name)
    await db.update_user(cb.from_user.id, lang=lang)
    user = await db.get_user(cb.from_user.id)
    await cb.message.delete()
    if not user["authorized"]:
        if user.get("pending"):
            await cb.message.answer(t("trial_pending", lang))
            return
        if config.access_code:
            await state.set_state(S.code)
            await cb.message.answer(t("need_code", lang), reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[btn(t("choose_tariff_btn", lang), "tariff")]]))
            return
        await db.update_user(cb.from_user.id, authorized=1)
        user = await db.get_user(cb.from_user.id)
    elif trial_over(user):
        await cb.message.answer(t("pilot_over", lang), reply_markup=tariff_btn_kb(lang))
        await notify_over(cb.bot, cb.from_user, user)
        return
    await cb.message.answer(welcome_text(user), reply_markup=main_kb(user))
    await cb.message.answer(t("filters_title", lang), reply_markup=filters_kb(user))


@router.message(S.code)
async def check_code(msg: Message, state: FSMContext):
    user = await db.ensure_user(msg.from_user.id, msg.from_user.full_name)
    if user["authorized"]:  # уже подключён (например, оплатил тариф без кода)
        await state.clear()
        await msg.answer(welcome_text(user), reply_markup=main_kb(user))
        return
    text = (msg.text or "").strip()
    if text.startswith("/"):
        await msg.answer(t("code_first", user["lang"]))
        return
    lang = user["lang"]
    is_admin = msg.from_user.id in config.admin_ids
    if config.access_code and text.lower() == config.access_code.lower():
        if not is_admin and config.trial_approval:
            # Код с визитки: пробный период только после одобрения админом,
            # чтобы сотрудники одного агентства не брали пробные периоды по очереди
            await state.clear()
            await request_trial(msg.bot, msg.from_user)
            return
        # Новое агентство с пробным периодом, этот человек в нём первый
        until = None if is_admin else (date.today() + timedelta(days=config.trial_days)).isoformat()
        agency = None if is_admin else await db.create_agency(msg.from_user.full_name, until)
    else:
        agency = await db.agency_by_code(text)
        if not agency:
            await db.log(msg.from_user.id, "bad_code", text)
            await msg.answer(t("bad_code", lang))
            return
        limit = config.seat_limit(agency)
        if limit and len(await db.agency_members(agency["id"])) >= limit:
            await msg.answer(t("seats_full", lang).format(name=agency["name"], limit=limit, contact=contact_suffix()),
                             reply_markup=tariff_btn_kb(lang))
            from .scheduler import notify_admins
            await notify_admins(msg.bot, f"💺 {msg.from_user.full_name} (id {msg.from_user.id}) хочет в агентство "
                                         f"«{agency['name']}», но места кончились ({limit}).\n"
                                         f"Добавить место: /plan {agency['id']} {agency['plan'] or 'trial'} {(agency['extra_seats'] or 0) + 1}")
            return
    await state.clear()
    await db.update_user(msg.from_user.id, authorized=1, trial_warned=0, pending=0,
                         agency_id=agency["id"] if agency else None)
    if agency:
        await db.inherit_region(msg.from_user.id, agency["id"])
    user = await db.get_user(msg.from_user.id)
    if agency:
        await db.log(msg.from_user.id, "joined", f"«{agency['name']}» №{agency['id']}")
    if agency and agency["code"] == text:
        await msg.answer(t("joined", lang).format(name=agency["name"]))
    elif agency:
        await msg.answer(t("trial_started", lang).format(date=fmt_date(agency["until"])))
        await msg.answer(t("team_code", lang).format(code=agency["code"]))
    await msg.answer(welcome_text(user), reply_markup=main_kb(user))
    await msg.answer(t("filters_title", lang), reply_markup=filters_kb(user))


async def auto_trial_on() -> bool:
    """Одобрять ли пробный период новым людям без админа. Переключается командой /auto."""
    return await db.get_setting("auto_trial") != "0"


# Код, отправленный несколько раз подряд, не должен создать несколько агентств или заявок
_grant_lock = asyncio.Lock()
_request_lock = asyncio.Lock()


async def grant_trial(bot, user_id: int, days: int, kind: str) -> tuple[dict | None, bool]:
    """Даёт пробный период: агентство, код для коллег, меню. (None, False) — человек уже подключён.
    Второе значение — дошли ли до человека сообщения."""
    async with _grant_lock:
        user = await db.get_user(user_id)
        if not user or user["authorized"]:
            return None, False
        until = (date.today() + timedelta(days=days)).isoformat()
        agency = await db.create_agency(user["name"], until)
        await db.update_user(user_id, authorized=1, active=1, pending=0, trial_warned=0, agency_id=agency["id"])
    await db.log(user_id, kind, f"{days} дн., до {fmt_date(until)}, агентство №{agency['id']}")
    user, lang = await db.get_user(user_id), user["lang"]
    try:
        await bot.send_message(user_id, t("trial_started", lang).format(date=fmt_date(until)))
        await bot.send_message(user_id, t("team_code", lang).format(code=agency["code"]))
        await bot.send_message(user_id, welcome_text(user), reply_markup=main_kb(user))
        await bot.send_message(user_id, t("filters_title", lang), reply_markup=filters_kb(user))
    except Exception:
        return agency, False
    return agency, True


async def request_trial(bot, tg_user):
    async with _request_lock:
        await _request_trial(bot, tg_user)


async def _request_trial(bot, tg_user):
    """Введён код с визитки: нового человека подключаем сразу, о похожем на повторного спрашиваем админа."""
    user = await db.get_user(tg_user.id)
    if user["authorized"]:  # второй такой же код пришёл, пока обрабатывался первый
        await bot.send_message(tg_user.id, t("already_in", user["lang"]))
        return
    if getattr(tg_user, "username", None):
        await db.update_user(tg_user.id, username=tg_user.username)
    note = await history_note(user)
    sim = await similar_note(tg_user)
    auto = await auto_trial_on()
    limit_hit = auto and await db.count_events("trial_auto") >= config.trial_auto_max
    if auto and not note and not sim and not limit_hit:
        agency, delivered = await grant_trial(bot, tg_user.id, config.trial_days, "trial_auto")
        if not agency:
            return
        text = (f"🆕 Новый человек подключён автоматически: {who_text(tg_user)}, id {tg_user.id}.\n"
                f"Пробный период до {fmt_date(agency['until'])}, агентство №{agency['id']}. "
                "Раньше его не было, похожих агентств не нашёл.\n"
                + ("" if delivered else "⚠️ Не смог ему написать.\n")
                + f"\nНаписать: /msg {tg_user.id} текст\nИстория: /log_{tg_user.id}\n"
                "Одобрять самому: /auto")
        kb = InlineKeyboardMarkup(inline_keyboard=[[btn("⛔ Закрыть доступ", f"ap:stop:{agency['id']}")]])
        await tell_admins(bot, text, kb)
        return
    lang = user["lang"]
    await bot.send_message(tg_user.id, t("trial_pending", lang))
    if user.get("pending"):
        return  # заявка уже у админа, второй раз не шлём
    await db.update_user(tg_user.id, pending=1)
    await db.log(tg_user.id, "trial_request")
    await ask_approval(bot, tg_user, user, note, sim, limit_hit)


async def tell_admins(bot, text: str, kb=None):
    for admin_id in config.admin_ids:
        try:
            await bot.send_message(admin_id, text.strip(), reply_markup=kb)
        except Exception:
            pass


async def ask_approval(bot, tg_user, user: dict, note: str, sim: str, limit_hit: bool):
    text = f"🆕 Заявка на пробный период: {who_text(tg_user)}, id {tg_user.id}.\n"
    if limit_hit:
        text += (f"Сегодня уже {config.trial_auto_max} автоматических подключений, поэтому спрашиваю вас: "
                 "возможно, код разошёлся.\n")
    if note:
        aid = user.get("last_agency_id")
        text += (note + "\nОдобрение даст новый пробный период с нуля."
                 + (f" Вернуть в прежнее агентство: /move {tg_user.id} {aid}, продлить: /extend {aid} 14."
                    if aid and await db.get_agency(aid) else "") + "\n")
    if sim:
        text += sim + "\nЕсли это они же — дайте 3 дня или откажите. Добавить в их агентство: /move "
        text += f"{tg_user.id} №А.\n"
    if note or sim:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [btn(f"✅ {REPEAT_DAYS} дня", f"ap:ok:{tg_user.id}:{REPEAT_DAYS}"),
             btn(f"✅ {config.trial_days} дней", f"ap:ok:{tg_user.id}:{config.trial_days}")],
            [btn("❌ Отказать", f"ap:no:{tg_user.id}")]])
    else:
        kb = InlineKeyboardMarkup(inline_keyboard=[[btn("✅ Одобрить", f"ap:ok:{tg_user.id}"),
                                                    btn("❌ Отказать", f"ap:no:{tg_user.id}")]])
        text += ("Похожих агентств не нашёл. Если это сотрудник уже подключённого агентства, жмите «Отказать» "
                 f"или добавьте его туда: /move {tg_user.id} №А (№ в /users).")
    await tell_admins(bot, text, kb)


@router.callback_query(F.data.startswith("ap:"))
async def approval(cb: CallbackQuery):
    if cb.from_user.id not in config.admin_ids:
        await cb.answer()
        return
    parts = cb.data.split(":")
    action, uid = parts[1], parts[2]
    if action == "stop":  # под сообщением об автоматическом подключении, uid — № агентства
        a = await db.get_agency(int(uid))
        if not a:
            await cb.answer("Такого агентства уже нет", show_alert=True)
            return
        if a.get("plan"):
            await cb.answer("Агентство уже оплатило тариф. Закрыть всё равно: /stop " + uid, show_alert=True)
            return
        await close_agency(a)
        await cb.message.edit_text(f"{cb.message.text}\n\n⛔ Доступ закрыт. Вернуть: /extend {a['id']} 14")
        await cb.answer()
        return
    days = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else config.trial_days
    user = await db.get_user(int(uid))
    if not user or not user.get("pending"):
        await cb.answer("Заявка уже обработана", show_alert=True)
        await cb.message.edit_reply_markup(reply_markup=None)
        return
    lang = user["lang"]
    if action == "ok":
        agency, delivered = await grant_trial(cb.bot, user["id"], days, "trial_ok")
        if not agency:
            await cb.answer("Человек уже подключён", show_alert=True)
            return
        result = (f"✅ Одобрено на {days} дн.: {user['name']}, агентство №{agency['id']}, до {fmt_date(agency['until'])}.\n"
                  f"Изменить срок: /extend {agency['id']} ДНЕЙ, закрыть доступ сразу: /stop {agency['id']}")
        if not delivered:
            result += " Не смог ему написать."
    else:
        await db.update_user(user["id"], pending=0, rejected_at=date.today().isoformat())
        await db.log(user["id"], "trial_no")
        result = f"❌ Отказано: {user['name']}."
        try:
            await cb.bot.send_message(user["id"], t("trial_rejected", lang) + (f"\n{config.contact}" if config.contact else ""))
        except Exception:
            pass
    await cb.message.edit_text(cb.message.text + "\n\n" + result)
    await cb.answer()


async def notify_over(bot, tg_user, user: dict):
    """Человек с закончившимся доступом снова пользуется ботом — сообщаем админу раз в день."""
    today = date.today().isoformat()
    if user.get("over_notified") == today:
        return
    await db.update_user(user["id"], over_notified=today)
    note = await history_note(user)
    aid = user.get("agency_id")
    from .scheduler import notify_admins
    await notify_admins(bot, f"🔁 Снова пишет в бот после окончания доступа: {who_text(tg_user)}, id {user['id']}.\n"
                             f"{note}\n" + (f"Продлить: /extend {aid} 14 · " if aid else "")
                             + f"Написать: /msg {user['id']} текст")


async def pilot_over(msg: Message, user: dict):
    await msg.answer(t("pilot_over", user["lang"]), reply_markup=tariff_btn_kb(user["lang"]))
    await notify_over(msg.bot, msg.from_user, user)


async def authorized_user(msg: Message):
    user = await db.get_user(msg.from_user.id)
    if not user or not user["authorized"]:
        await msg.answer(t("choose_lang", "ru"), reply_markup=lang_kb())
        return None
    if trial_over(user):
        await pilot_over(msg, user)
        return None
    return user


# --- фильтры ---

@router.message(Command("filters"))
@router.message(F.text.in_(menu_texts("menu_filters")))
async def show_filters(msg: Message):
    if user := await authorized_user(msg):
        await msg.answer(t("filters_title", user["lang"]), reply_markup=filters_kb(user))


@router.callback_query(F.data.startswith("tg:"))
async def toggle(cb: CallbackQuery):
    _, field, value = cb.data.split(":")
    user = await db.get_user(cb.from_user.id)
    value = int(value) if field == "rooms" else value
    values = user["filters"][field]
    if (field == "districts" and value not in values and user_level(user) == "lite"
            and len(values) >= config.lite_max_districts):
        await cb.answer(t("lite_max", user["lang"]), show_alert=True)
        return
    values.remove(value) if value in values else values.append(value)
    await db.update_user(cb.from_user.id, filters=user["filters"])
    kb = districts_kb(user) if field == "districts" else filters_kb(user)
    await cb.message.edit_reply_markup(reply_markup=kb)
    await cb.answer()


# --- передать объект секретарю Дильнозе ---

@router.callback_query(F.data.startswith("dz:"))
async def to_dilnoza(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    lang = user["lang"] if user else "ru"
    if not user or not user["authorized"] or trial_over(user) or not config.can_dilnoza(cb.from_user.id):
        await cb.answer()
        return
    item = await db.get_listing(cb.data.split(":", 1)[1])
    if not item or not await push_listing(item, cb.from_user.full_name):
        await cb.answer(t("dz_fail", lang), show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("open", lang), url=item["url"]),
        btn(t("dz_done_btn", lang), "dz_done"),
    ]])
    try:
        await cb.message.edit_reply_markup(reply_markup=kb)
    except Exception:
        pass
    await cb.answer(t("dz_ok", lang))


@router.callback_query(F.data == "dz_done")
async def dilnoza_done(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    await cb.answer(t("dz_ok", user["lang"] if user else "ru"))


@router.callback_query(F.data == "districts")
async def open_districts(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    await cb.message.edit_reply_markup(reply_markup=districts_kb(user))
    await cb.answer()


@router.callback_query(F.data == "regions")
async def open_regions(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    await cb.message.edit_reply_markup(reply_markup=regions_kb(user))
    await cb.answer()


@router.callback_query(F.data.startswith("rg:"))
async def set_region(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    region, lang = cb.data.split(":", 1)[1], user["lang"]
    if region not in OFFERED or region == user_region(user["filters"]):
        await cb.message.edit_reply_markup(reply_markup=filters_kb(user))
        await cb.answer()
        return
    user["filters"].update(region=region, districts=[])  # районы прежнего места больше не подходят
    await db.update_user(cb.from_user.id, filters=user["filters"])
    await cb.message.edit_reply_markup(reply_markup=filters_kb(user))
    await cb.answer()
    if region == DEFAULT_REGION:
        await cb.message.answer(t("region_set_tashkent", lang))
    else:
        from .scheduler import region_waiting, region_wake
        region_waiting[cb.from_user.id] = region  # напишем ему, когда регион собран
        region_wake.set()  # не ждём следующей проверки, собираем новый регион сразу
        await cb.message.answer(t("region_set", lang).format(region=region_name(region, lang)))
    if not user["active"]:
        await cb.message.answer(t("region_paused", lang))


@router.callback_query(F.data == "city_ask")
async def ask_city(cb: CallbackQuery, state: FSMContext):
    """«➕ Попросить свой город»: человек пишет название, запрос уходит админу."""
    user = await db.get_user(cb.from_user.id)
    await state.set_state(S.city)
    await cb.message.answer(t("city_ask", user["lang"]))
    await cb.answer()


@router.message(S.city)
async def city_request(msg: Message, state: FSMContext):
    text = (msg.text or "").strip()
    if not text:
        return
    await state.clear()
    if text.startswith("/") or any(text in menu_texts(k) for k in T if k.startswith("menu_")):
        raise SkipHandler  # передумал и нажал меню: пусть сработает обычная кнопка
    user = await db.get_user(msg.from_user.id)
    text = text[:200]
    await db.log(user["id"], "city_request", text)
    await tell_admins(msg.bot, f"🗺 Просят добавить город: {text}\n{who_text(msg.from_user)}, id {user['id']}\n"
                               f"Ответить: /msg {user['id']} текст")
    await msg.answer(t("city_thanks", user["lang"]))


@router.callback_query(F.data == "filters")
async def back_to_filters(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    await cb.message.edit_reply_markup(reply_markup=filters_kb(user))
    await cb.answer()


@router.callback_query(F.data == "owner")
async def toggle_owner(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    user["filters"]["owner_only"] = not user["filters"]["owner_only"]
    await db.update_user(cb.from_user.id, filters=user["filters"])
    await cb.message.edit_reply_markup(reply_markup=filters_kb(user))
    await cb.answer()


# --- сообщение собственнику ---

@router.callback_query(F.data == "om_mode")
async def toggle_owner_msg(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    user["filters"]["owner_msg"] = next_mode(user["filters"].get("owner_msg", "pick"))
    await db.update_user(cb.from_user.id, filters=user["filters"])
    await cb.message.edit_reply_markup(reply_markup=filters_kb(user))
    await cb.answer(t("om_mode_info", user["lang"]), show_alert=True)


@router.callback_query(F.data == "dz_auto")
async def toggle_dz_auto(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    if not config.can_dilnoza(cb.from_user.id):
        await cb.answer()
        return
    user["filters"]["dz_auto"] = not user["filters"].get("dz_auto")
    await db.update_user(cb.from_user.id, filters=user["filters"])
    await cb.message.edit_reply_markup(reply_markup=filters_kb(user))
    await cb.answer()


@router.callback_query(F.data == "om_tpl")
async def ask_owner_tpl(cb: CallbackQuery, state: FSMContext):
    user = await db.get_user(cb.from_user.id)
    current = user["filters"].get("owner_tpl") or OWNER_DEFAULT[(user["lang"], "sale")].replace(
        "{такой}", "shunday kvartirani" if user["lang"] == "uz" else "такую квартиру")
    await state.set_state(S.tpl)
    await cb.message.answer(t("om_tpl_ask", user["lang"]).replace("{current}", escape(current)), parse_mode="HTML")
    await cb.answer()


@router.message(S.tpl)
async def set_owner_tpl(msg: Message, state: FSMContext):
    user = await db.get_user(msg.from_user.id)
    lang = user["lang"]
    text = (msg.text or "").strip()
    if not text:
        return
    if text.startswith("/") or any(text in menu_texts(k) for k in T if k.startswith("menu_")):
        await state.clear()  # нажали кнопку меню вместо текста: выходим без сохранения
        await msg.answer(t("filters_title", lang), reply_markup=filters_kb(user))
        return
    if text == "0":
        user["filters"]["owner_tpl"] = ""
        await msg.answer(t("om_tpl_reset", lang))
    elif len(text) > TPL_MAX:
        await msg.answer(t("om_tpl_long", lang).format(n=TPL_MAX))
        return
    else:
        user["filters"]["owner_tpl"] = text
        await msg.answer(t("saved", lang))
    await db.update_user(msg.from_user.id, filters=user["filters"])
    await state.clear()
    await msg.answer(t("filters_title", lang), reply_markup=filters_kb(user))


@router.callback_query(F.data.startswith("om:"))
async def owner_msg_btn(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    if not user or not user["authorized"] or trial_over(user):
        await cb.answer()
        return
    item = await db.get_listing(cb.data.split(":", 1)[1])
    if not item:
        await cb.answer(t("no_results", user["lang"]), show_alert=True)
        return
    await send_owner_text(cb.bot, user, item, reply_to=cb.message.message_id if cb.message else None)
    await cb.answer()


@router.callback_query(F.data.startswith("ome:"))
async def owner_msg_edit(cb: CallbackQuery, state: FSMContext):
    """«✏️ Изменить» под текстом собственнику: агент присылает исправленный текст, бот возвращает его готовым."""
    user = await db.get_user(cb.from_user.id)
    if not user or not user["authorized"] or trial_over(user):
        await cb.answer()
        return
    await state.set_state(S.om_edit)
    await state.update_data(om_listing=cb.data.split(":", 1)[1])
    await cb.message.answer(t("om_edit_ask", user["lang"]))
    await cb.answer()


@router.message(S.om_edit)
async def owner_msg_edited(msg: Message, state: FSMContext):
    user = await db.get_user(msg.from_user.id)
    lang = user["lang"]
    text = (msg.text or "").strip()
    if not text:
        return
    if text.startswith("/") or any(text in menu_texts(k) for k in T if k.startswith("menu_")):
        await state.clear()  # нажали кнопку меню: выходим, ничего не делаем
        return
    if len(text) > 3000:
        await msg.answer(t("om_tpl_long", lang).format(n=3000))
        return
    data = await state.get_data()
    await state.clear()
    item = await db.get_listing(data.get("om_listing", ""))
    kb = owner_kb(item, lang) if item else None
    await msg.answer(f"{t('om_edited', lang)}\n\n<code>{escape(text)}</code>\n\n{t('om_hint', lang)}",
                     parse_mode="HTML", reply_markup=kb)


@router.callback_query(F.data == "price")
async def ask_price(cb: CallbackQuery, state: FSMContext):
    user = await db.get_user(cb.from_user.id)
    await state.set_state(S.price)
    await cb.message.answer(t("price_ask", user["lang"]))
    await cb.answer()


@router.message(S.price)
async def set_price(msg: Message, state: FSMContext):
    user = await db.get_user(msg.from_user.id)
    text = (msg.text or "").replace(" ", "").replace("$", "")
    if text == "0":
        lo, hi = 0, 0
    elif m := re.fullmatch(r"(\d+)?[-–](\d+)?", text):
        lo, hi = int(m.group(1) or 0), int(m.group(2) or 0)
    else:
        await msg.answer(t("price_bad", user["lang"]))
        return
    user["filters"].update(price_min=lo, price_max=hi)
    await db.update_user(msg.from_user.id, filters=user["filters"])
    await state.clear()
    await msg.answer(t("saved", user["lang"]))
    await msg.answer(t("filters_title", user["lang"]), reply_markup=filters_kb(user))


@router.callback_query(F.data == "done")
async def filters_done(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.message.answer(t("saved", user["lang"]), reply_markup=main_kb(user))
    if user_level(user) == "lite" and not user["filters"]["districts"]:
        await cb.message.answer(t("lite_need_district", user["lang"]))
    await cb.answer()


# --- меню ---

@router.message(Command("menu"))
async def show_menu(msg: Message):
    """Заново показывает нижнее меню (на компьютере оно бывает скрыто)."""
    if user := await authorized_user(msg):
        await msg.answer(t("menu_shown", user["lang"]), reply_markup=main_kb(user))


@router.message(Command("latest"))
@router.message(F.text.in_(menu_texts("menu_latest")))
async def latest(msg: Message):
    user = await authorized_user(msg)
    if not user:
        return
    found = [i for i in await db.recent_listings(days=3, region=user_region(user["filters"])) if matches(i, user["filters"])][:5]
    if not found:
        await msg.answer(t("no_results", user["lang"]))
    for item in found:
        await send_listing(msg.bot, user, item)


@router.message(Command("export"))
@router.message(F.text.in_(menu_texts("menu_export")))
async def export(msg: Message):
    user = await authorized_user(msg)
    if not user:
        return
    items = [i for i in await db.recent_listings(days=7, region=user_region(user["filters"])) if matches(i, user["filters"])]
    if not items:
        await msg.answer(t("no_results", user["lang"]))
        return
    data = build_excel(items, user["lang"])
    await msg.answer_document(BufferedInputFile(data, filename=f"olx_{user_region(user['filters'])}.xlsx"),
                              caption=f"{t('export_caption', user['lang'])}: {len(items)}")


@router.message(Command("pause"))
@router.message(F.text.in_(menu_texts("menu_pause") | menu_texts("menu_resume")))
async def pause(msg: Message):
    user = await authorized_user(msg)
    if not user:
        return
    active = 0 if user["active"] else 1
    await db.update_user(msg.from_user.id, active=active)
    user["active"] = active
    await msg.answer(t("resumed" if active else "paused", user["lang"]), reply_markup=main_kb(user))


@router.message(Command("lang"))
@router.message(F.text.in_(menu_texts("menu_lang")))
async def change_lang(msg: Message):
    await msg.answer(t("choose_lang", "ru"), reply_markup=lang_kb())


@router.message(Command("team"))
@router.message(F.text.in_(menu_texts("menu_team")))
async def team(msg: Message):
    user = await authorized_user(msg)
    if not user:
        return
    lang, a = user["lang"], user["agency"]
    if not a:
        await msg.answer(t("no_team", lang))
        return
    members = await db.agency_members(a["id"])
    limit = config.seat_limit(a)
    until = t("until_date", lang).format(date=fmt_date(a["until"])) if a.get("until") else t("no_limit_date", lang)
    await msg.answer(t("team_info", lang).format(
        name=a["name"], plan=plan_name(a["plan"], lang),
        count=len(members), limit=limit or t("unlimited", lang), until=until, code=a["code"],
        members="\n".join(f"• {m['name']}" for m in members)), reply_markup=tariff_btn_kb(lang))


# --- админ: агентства, тарифы и продление ---

def admin(msg: Message) -> bool:
    return msg.from_user.id in config.admin_ids


@router.message(Command("stats"))
async def stats(msg: Message):
    if not admin(msg):
        return
    s = await db.stats()
    await msg.answer(f"Агентств: {s['agencies']}\nСотрудников: {s['users']}\n"
                     f"Объявлений собрано: {s['listings']}\nОтправлено: {s['sent']}")


@router.message(Command("users"))
async def users_list(msg: Message):
    if not admin(msg):
        return
    blocks = []
    for a in await db.agencies():
        members = await db.agency_members(a["id"])
        lines = [agency_line(a, len(members))]
        lines += [f"   • {m['name']} — id {m['id']}" for m in members]
        blocks.append("\n".join(lines))
    loose = [u for u in await db.authorized_users() if not u["agency_id"] and u["id"] not in config.admin_ids]
    if loose:
        blocks.append("Без агентства:\n" + "\n".join(f"   • {u['name']} — id {u['id']}" for u in loose))
    text = "\n\n".join(blocks) or "Агентств пока нет."
    text += ("\n\nКоманды: /extend №А 30 — продлить, /plan №А lite|standard|pro [доп.мест], "
             "/stop №А — закрыть доступ сразу, /move ID №А — перенести сотрудника, /rename №А Название, /remove ID — отключить, "
             "/newagency Название — новое агентство, /base — все люди и переписка, /commerce ID|№А — фильтр на коммерцию, /filter ID — фильтр сотрудника")
    for i in range(0, len(text), 4000):  # лимит длины сообщения Telegram
        await msg.answer(text[i:i + 4000])


async def find_agency(arg: str):
    """№ агентства, а если такого нет — Telegram id сотрудника (берём его агентство)."""
    if not arg.isdigit():
        return None
    if a := await db.get_agency(int(arg)):
        return a
    user = await db.get_user(int(arg))
    return user["agency"] if user else None


@router.message(Command("extend"))
async def extend(msg: Message):
    """/extend №А ДНЕЙ, /extend №А ГГГГ-ММ-ДД или /extend №А 0 (без срока)."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    usage = ("Как продлить: /extend №А ДНЕЙ (например /extend 3 30) или /extend 3 2026-12-31. "
             "/extend 3 0 — без срока. № агентства есть в /users (можно указать и id сотрудника).")
    if len(parts) != 3:
        await msg.answer(usage)
        return
    a = await find_agency(parts[1])
    if not a:
        await msg.answer("Нет такого агентства. Посмотрите № в /users.")
        return
    arg = parts[2]
    try:
        if arg == "0":
            until = None
        elif arg.isdigit():
            until = (date.today() + timedelta(days=int(arg))).isoformat()
        else:
            until = date.fromisoformat(arg).isoformat()
    except ValueError:
        await msg.answer(usage)
        return
    await db.update_agency(a["id"], until=until, warned=0)
    for m in await db.agency_members(a["id"]):
        await db.update_user(m["id"], active=1)
    await msg.answer(f"Готово: «{a['name']}» — " + (f"до {fmt_date(until)}" if until else "без срока") + ".")


async def close_agency(a: dict):
    # Последний день — вчера: проверка сроков сама сообщит сотрудникам и остановит рассылку
    await db.update_agency(a["id"], until=(date.today() - timedelta(days=1)).isoformat(), warned=1)
    for m in await db.agency_members(a["id"]):
        await db.log(m["id"], "stopped", f"агентство №{a['id']}")


@router.message(Command("stop"))
async def stop_access(msg: Message):
    """/stop №А — закрыть доступ агентству сегодня (например, повторный пробный)."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    a = await find_agency(parts[1]) if len(parts) == 2 else None
    if not a:
        await msg.answer("Как закрыть доступ: /stop №А (№ агентства или id сотрудника, есть в /users). "
                         "Вернуть доступ: /extend №А ДНЕЙ.")
        return
    await close_agency(a)
    await msg.answer(f"Готово: у «{a['name']}» (№{a['id']}) доступ закрыт. Сотрудникам бот сообщит "
                     f"в ближайшую проверку. Вернуть: /extend {a['id']} ДНЕЙ.")


async def trim_lite_districts(agency_id: int):
    """На Лайте у каждого сотрудника не больше LITE_MAX_DISTRICTS районов."""
    for m in await db.agency_members(agency_id):
        f = m["filters"]
        if len(f["districts"]) > config.lite_max_districts:
            f["districts"] = f["districts"][:config.lite_max_districts]
            await db.update_user(m["id"], filters=f)
        await db.update_user(m["id"], last_digest=None)


@router.message(Command("plan"))
async def set_plan(msg: Message):
    """/plan №А lite|standard|pro|trial [доп. мест] — тариф агентства без оплаты (срок не меняется)."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    usage = (f"Как сменить тариф: /plan №А lite, /plan №А standard или /plan №А pro (trial — пробный). "
             f"Доп. места: /plan №А lite 1 (Лайт = {config.lite_seats or '∞'} сотр. + 1). № есть в /users.")
    plan = {"light": "lite", "лайт": "lite", "стандарт": "standard"}.get(parts[2].lower(), parts[2].lower()) if len(parts) > 2 else ""
    if len(parts) not in (3, 4) or plan not in LEVELS + ("trial",) or (len(parts) == 4 and not parts[3].isdigit()):
        await msg.answer(usage)
        return
    a = await find_agency(parts[1])
    if not a:
        await msg.answer("Нет такого агентства. Посмотрите № в /users.")
        return
    extra = int(parts[3]) if len(parts) == 4 else 0
    await db.update_agency(a["id"], plan=None if plan == "trial" else plan, extra_seats=extra)
    if plan == "lite":
        await trim_lite_districts(a["id"])
    a = await db.get_agency(a["id"])
    count = len(await db.agency_members(a["id"]))
    note = ""
    if (limit := config.seat_limit(a)) and count > limit:
        note = f"\n⚠️ Сотрудников уже {count}, а мест {limit}. Новых бот не пустит, лишних отключите через /remove ID."
    await msg.answer(f"Готово: «{a['name']}» — {plan_name(a['plan'])}, сотрудников {seats_text(a, count)}.{note}")
    if a["plan"]:
        for m in await db.agency_members(a["id"]):
            lang = m["lang"]
            until = t("until_date", lang).format(date=fmt_date(a["until"])) if a.get("until") else t("no_limit_date", lang)
            seats = plan_seats(config.seat_limit(a) or 0, lang).lower()
            try:
                await msg.bot.send_message(m["id"], t("plan_changed", lang).format(
                    name=a["name"], plan=plan_name(a["plan"], lang), seats=seats, until=until))
            except Exception:
                pass


@router.message(Command("move"))
async def move(msg: Message):
    """/move ID №А — перенести сотрудника в агентство."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await msg.answer("Как перенести: /move ID_сотрудника №агентства (например /move 123456789 3). Всё есть в /users.")
        return
    user, a = await db.get_user(int(parts[1])), await db.get_agency(int(parts[2]))
    if not user or not a:
        await msg.answer("Не нашёл сотрудника или агентство. Посмотрите в /users.")
        return
    old = user["agency_id"]
    await db.update_user(user["id"], agency_id=a["id"], authorized=1, trial_warned=0, pending=0)
    await db.log(user["id"], "joined", f"перенесён вами в «{a['name']}» №{a['id']}")
    try:
        lang = user["lang"]
        await msg.bot.send_message(user["id"], t("joined", lang).format(name=a["name"]),
                                   reply_markup=main_kb(await db.get_user(user["id"])))
    except Exception:
        pass
    text = f"Готово: {user['name']} теперь в «{a['name']}»."
    if old and old != a["id"] and await db.delete_agency_if_empty(old):
        text += f" Пустое агентство №{old} удалено."
    count = len(await db.agency_members(a["id"]))
    if (limit := config.seat_limit(a)) and count > limit:
        text += f"\n⚠️ Сотрудников {count}, а по тарифу мест {limit}."
    await msg.answer(text)


@router.message(Command("rename"))
async def rename(msg: Message):
    if not admin(msg):
        return
    parts = (msg.text or "").split(maxsplit=2)
    if len(parts) != 3 or not parts[1].isdigit() or not (a := await db.get_agency(int(parts[1]))):
        await msg.answer("Как переименовать: /rename №А Название (например /rename 3 Baht Residence).")
        return
    await db.update_agency(a["id"], name=parts[2].strip())
    await msg.answer(f"Готово: агентство №{a['id']} теперь «{parts[2].strip()}».")


@router.message(Command("newagency"))
async def new_agency(msg: Message):
    if not admin(msg):
        return
    parts = (msg.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await msg.answer("Как создать: /newagency Название. Срок пробный, тариф потом через /plan и /extend.")
        return
    until = (date.today() + timedelta(days=config.trial_days)).isoformat()
    a = await db.create_agency(parts[1].strip(), until)
    await msg.answer(f"Создано агентство №{a['id']} «{a['name']}», до {fmt_date(until)}.\n"
                     f"Код для сотрудников: {a['code']}")


@router.message(Command("remove"))
async def remove(msg: Message):
    """/remove ID — отключить сотрудника (освобождает место)."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit() or not (user := await db.get_user(int(parts[1]))):
        await msg.answer("Как отключить: /remove ID_сотрудника. ID есть в /users.")
        return
    await db.update_user(user["id"], authorized=0, agency_id=None)
    await db.log(user["id"], "removed")
    await msg.answer(f"Готово: {user['name']} отключён, место освободилось.")


# --- тарифы и оплата переводом на карту ---

def tariff_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn(t("tariff_btn", lang).format(level=t(f"level_{lvl}", lang), amount=money(config.price(lvl))), f"pay:{lvl}")]
        for lvl in LEVELS
    ])


def tariff_text(user: dict) -> str:
    lang = user["lang"]
    current = ""
    a = user.get("agency")
    if a and a.get("until") and not agency_over(a):
        current = t("tariff_current", lang).format(level=plan_name(a.get("plan"), lang), date=fmt_date(a["until"]))
    return t("tariff_title", lang).format(
        days=config.paid_days, lite=money(config.price_lite), standard=money(config.price_standard),
        pro=money(config.price_pro), current=current,
        lite_seats=plan_seats(config.lite_seats, lang), standard_seats=plan_seats(config.standard_seats, lang),
        pro_seats=plan_seats(config.pro_seats, lang))


async def send_tariffs(message: Message, user_id: int, name: str):
    user = await db.ensure_user(user_id, name)
    await message.answer(tariff_text(user), parse_mode="HTML", reply_markup=tariff_kb(user["lang"]))


@router.message(Command("tariff"))
@router.message(F.text.in_(menu_texts("menu_tariff")))
async def show_tariff(msg: Message):
    await send_tariffs(msg, msg.from_user.id, msg.from_user.full_name)


@router.callback_query(F.data == "tariff")
async def tariff_cb(cb: CallbackQuery):
    await send_tariffs(cb.message, cb.from_user.id, cb.from_user.full_name)
    await cb.answer()


@router.callback_query(F.data.startswith("pay:"))
async def choose_tariff(cb: CallbackQuery):
    level = cb.data.split(":")[1]
    if level not in LEVELS:
        await cb.answer()
        return
    user = await db.ensure_user(cb.from_user.id, cb.from_user.full_name)
    lang = user["lang"]
    await db.update_user(cb.from_user.id, pending_level=level)
    owner = f"\n{config.pay_card_owner}" if config.pay_card_owner else ""
    text = t("pay_info", lang).format(level=t(f"level_{level}", lang), amount=money(config.price(level)),
                                      days=config.paid_days, card=config.pay_card, owner=owner)
    rows = [[btn(t("paid_btn", lang), f"paid:{level}")], [btn(t("other_tariff_btn", lang), "tariff")]]
    if config.click_url:
        rows.insert(0, [InlineKeyboardButton(text=t("click_btn", lang), url=config.click_url)])
        text += t("click_info", lang).format(amount=money(config.price(level)))
        if config.click_ussd:
            ussd = config.click_ussd.format(amount=config.price(level))
            text += t("click_ussd", lang).format(ussd=ussd)
    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    await cb.message.answer(text, parse_mode="HTML", reply_markup=kb)
    await cb.answer()


@router.callback_query(F.data.startswith("paid:"))
async def i_paid(cb: CallbackQuery):
    level = cb.data.split(":")[1]
    if level not in LEVELS:
        await cb.answer()
        return
    user = await db.ensure_user(cb.from_user.id, cb.from_user.full_name)
    await db.update_user(cb.from_user.id, pending_level=level)
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await cb.message.answer(t("pay_sent", user["lang"]))
    uname = f" (@{cb.from_user.username})" if cb.from_user.username else ""
    text = (f"💳 Оплата на проверку\n{user['name']}{uname}, id {user['id']}\n"
            f"Тариф: {t(f'level_{level}', 'ru')}, {money(config.price(level))} сум\n"
            + (f"Агентство: «{user['agency']['name']}» №{user['agency']['id']}, сейчас "
               f"{plan_name(user['agency']['plan'])}"
               + (f", до {fmt_date(user['agency']['until'])}" if user['agency'].get("until") else "")
               if user.get("agency") else "Агентства пока нет, после подтверждения создам новое")
            + (f"\n{note}" if not user.get("agency") and (note := await history_note(user)) else "")
            + "\n\nПроверьте поступление на карту и нажмите кнопку.")
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("✅ Подтвердить", f"payok:{user['id']}:{level}"),
                                                btn("❌ Отклонить", f"payno:{user['id']}:{level}")]])
    for admin_id in config.admin_ids:
        try:
            await cb.bot.send_message(admin_id, text, reply_markup=kb)
        except Exception:
            pass
    await cb.answer()


@router.callback_query(F.data.startswith("payok:") | F.data.startswith("payno:"))
async def admin_decision(cb: CallbackQuery):
    if cb.from_user.id not in config.admin_ids:
        await cb.answer()
        return
    action, uid, level = cb.data.split(":")
    user = await db.get_user(int(uid))
    if not user or level not in LEVELS:
        await cb.answer("Пользователь не найден", show_alert=True)
        return
    lang = user["lang"]
    username = None
    try:
        chat = await cb.bot.get_chat(user["id"])
        username = chat.username
    except Exception:
        pass
    if action == "payok":
        agency = user.get("agency")
        if not agency:  # оплатил без кода: заводим ему агентство
            agency = await db.create_agency(user["name"], None)
        until = new_until(agency)
        await db.update_agency(agency["id"], plan=level, until=until, warned=0)
        await db.update_user(user["id"], authorized=1, active=1, pending=0, trial_warned=0,
                             pending_level=None, agency_id=agency["id"])
        if level == "lite":
            await trim_lite_districts(agency["id"])
        else:
            for m in await db.agency_members(agency["id"]):
                await db.update_user(m["id"], last_digest=None)
        await db.log(user["id"], "paid", f"{t(f'level_{level}', 'ru')} до {fmt_date(until)}")
        user = await db.get_user(user["id"])
        text = t("pay_confirmed", lang).format(level=t(f"level_{level}", lang), date=fmt_date(until))
        if level == "lite":
            text += t("pay_confirmed_lite", lang)
        try:
            await cb.bot.send_message(user["id"], text, reply_markup=main_kb(user))
            if not agency.get("plan") and agency.get("code"):
                await cb.bot.send_message(user["id"], t("team_code", lang).format(code=user["agency"]["code"]))
        except Exception:
            pass
        # остальным сотрудникам — что тариф агентства сменился
        for m in await db.agency_members(agency["id"]):
            if m["id"] == user["id"]:
                continue
            ml = m["lang"]
            try:
                await cb.bot.send_message(m["id"], t("plan_changed", ml).format(
                    name=agency["name"], plan=t(f"level_{level}", ml),
                    seats=plan_seats(config.seat_limit(user["agency"]) or 0, ml).lower(),
                    until=t("until_date", ml).format(date=fmt_date(until))))
            except Exception:
                pass
        saved = await log_payment(user, level, "оплачен", until, username)
        result = f"✅ Подтверждено: «{user['agency']['name']}» — {t(f'level_{level}', 'ru')} до {fmt_date(until)}" + ("" if saved else " (в таблицу не записалось)")
    else:
        await db.update_user(user["id"], pending_level=None)
        try:
            await cb.bot.send_message(user["id"], t("pay_rejected", lang).format(contact=contact_suffix()))
        except Exception:
            pass
        await log_payment(user, level, "отклонён", None, username)
        result = "❌ Отклонено"
    try:
        await cb.message.edit_text(f"{cb.message.text}\n\n{result}", reply_markup=None)
    except Exception:
        pass
    await cb.answer(result[:200])


@router.message(Command("level"))
async def set_level(msg: Message):
    """/level ID lite|standard|pro — старая команда: меняет тариф агентства этого сотрудника."""
    if msg.from_user.id not in config.admin_ids:
        return
    parts = (msg.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in LEVELS:
        await msg.answer("Как сменить тариф: /plan №А lite|standard|pro. № агентства есть в /users.")
        return
    a = await find_agency(parts[1])
    if not a:
        await msg.answer("Нет такого агентства. Посмотрите № в /users.")
        return
    await db.update_agency(a["id"], plan=parts[2])
    if parts[2] == "lite":
        await trim_lite_districts(a["id"])
    await msg.answer(f"Готово: «{a['name']}» — {t(f'level_{parts[2]}', 'ru')}.")


COMMERCE_FILTERS = {"deal": [], "ptype": ["commercial"], "comm": list(COMM_KINDS), "rooms": [],
                    "districts": [], "price_min": 0, "price_max": 0, "owner_only": False}


def filters_summary(f: dict) -> str:
    lang = "ru"
    part = lambda key, vals: ", ".join(t(f"{key}_{v}", lang) for v in vals) or "любые"
    districts = ", ".join(district_name(d, lang) for d in f["districts"]) or "все"
    price = (f"{f['price_min'] or 0}–{f['price_max'] or '∞'} $" if f["price_min"] or f["price_max"] else "любая")
    return (f"регион: {region_name(user_region(f), lang)}; сделка: {part('deal', f['deal'])}; тип: {part('ptype', f['ptype'])}; "
            f"вид коммерции: {part('comm', f.get('comm', []))}; районы: {districts}; цена: {price}"
            + ("; только собственники" if f["owner_only"] else ""))


@router.message(Command("commerce"))
async def set_commerce(msg: Message):
    """/commerce ID|№А — настроить сотруднику (или всем в агентстве) фильтр на коммерцию:
    продажа и аренда, 1 этаж, отдельные здания, бизнес-центры, все районы."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await msg.answer("Как настроить фильтр на коммерцию: /commerce ID (Telegram id сотрудника) "
                         "или /commerce №А (всем сотрудникам агентства). Будут приходить продажа и аренда: "
                         "1 этаж, отдельные здания, бизнес-центры, все районы. Потом человек может "
                         "поменять это сам в «Фильтрах».")
        return
    arg = int(parts[1])
    user = await db.get_user(arg)
    members = [user] if user else []
    if not members and (a := await db.get_agency(arg)):
        members = await db.agency_members(a["id"])
    if not members:
        await msg.answer("Нет такого сотрудника или агентства. Посмотрите в /users.")
        return
    for m in members:
        await db.update_user(m["id"], filters={**m["filters"], **COMMERCE_FILTERS})
    names = ", ".join(f"{m['name']} (id {m['id']})" for m in members)
    await msg.answer(f"Готово: {names}.\nФильтр: {filters_summary({**members[0]['filters'], **COMMERCE_FILTERS})}")


@router.message(Command("filter"))
async def show_user_filter(msg: Message):
    """/filter ID — посмотреть фильтр сотрудника."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    user = await db.get_user(int(parts[1])) if len(parts) == 2 and parts[1].isdigit() else None
    if not user:
        await msg.answer("Как посмотреть фильтр сотрудника: /filter ID (id есть в /users).")
        return
    await msg.answer(f"{user['name']} (id {user['id']}): {filters_summary(user['filters'])}")


@router.message(Command("msg"))
async def send_to_user(msg: Message):
    """/msg ID текст — написать человеку от имени бота."""
    if not admin(msg):
        return
    parts = (msg.text or "").split(maxsplit=2)
    if len(parts) != 3 or not parts[1].isdigit():
        await msg.answer("Как написать человеку от имени бота: /msg ID текст "
                         "(например /msg 123456789 Здравствуйте!). ID есть в /users.")
        return
    try:
        await msg.bot.send_message(int(parts[1]), parts[2])
    except Exception as e:
        await db.log(int(parts[1]), "msg_fail", parts[2])
        await msg.answer(f"Не отправилось: {e}")
        return
    await db.log(int(parts[1]), "msg_out", parts[2])
    to = await db.get_user(int(parts[1]))
    await msg.answer(f"✅ Отправлено{': ' + to['name'] if to else ''}. Вся переписка: /log_{parts[1]}")


@router.message(F.text & ~F.text.startswith("/"))
async def forward_to_admins(msg: Message, state: FSMContext):
    """Обычный текст, который боту не команда, пересылаем админам, чтобы ответить через /msg."""
    if admin(msg):
        return
    user = await db.get_user(msg.from_user.id)
    # Код, присланный повторно, до выбора языка или после обновления бота, — это не сообщение админу
    text = msg.text.strip()
    if not user or not user["authorized"]:
        if (config.access_code and text.lower() == config.access_code.lower()) or await db.agency_by_code(text):
            await check_code(msg, state)
            return
    elif text.lower() == config.access_code.lower() or (user["agency"] and text == user["agency"]["code"]):
        if trial_over(user):
            await pilot_over(msg, user)
        else:
            await msg.answer(t("already_in", user["lang"]), reply_markup=main_kb(user))
        return
    await db.log(msg.from_user.id, "msg_in", msg.text)
    who = msg.from_user.full_name + (f" (@{msg.from_user.username})" if msg.from_user.username else "")
    if user and user.get("agency_id") and (a := await db.get_agency(user["agency_id"])):
        who += f", агентство «{a['name']}» №{a['id']}"
    note = await history_note(user) if user and (not user["authorized"] or trial_over(user)) else ""
    if user and user["authorized"] and trial_over(user):
        await db.update_user(user["id"], over_notified=date.today().isoformat())  # уже сообщаем здесь
    from .scheduler import notify_admins
    await notify_admins(msg.bot, f"💬 Сообщение боту от {who}, id {msg.from_user.id}:\n{msg.text}\n"
                                 + (f"{note}\n" if note else "") + "\n"
                                 f"Ответить: /msg {msg.from_user.id} текст")

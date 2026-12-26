"""Меню «📢 Автопостинг»: каналы агентства, подпись, новый объект → предпросмотр → публикация."""
import asyncio
import logging
from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .autopost import MAX_PHOTOS, check_channel, compose, get_hook, publish, write_post
from .db import db
from .handlers import admin, authorized_user, menu_texts, trial_over
from .filters import format_listing
from .i18n import T, district_name, t
from .places import CITIES
from .olx import fetch_offer

log = logging.getLogger(__name__)
router = Router()

# Черновики в памяти: фото из альбома приходят отдельными сообщениями почти одновременно,
# список в памяти не теряет их, в отличие от чтения и записи состояния FSM.
DRAFTS: dict[int, dict] = {}
ALL_MENU = set().union(*(menu_texts(k) for k in T if k.startswith("menu_")))


class AP(StatesGroup):
    channel = State()
    signature = State()
    collect = State()
    edit = State()


def btn(text, data):
    return InlineKeyboardButton(text=text, callback_data=data)


def owner_of(user: dict) -> int:
    return user["agency_id"] or -user["id"]


def signature_of(user: dict) -> str:
    if user.get("agency"):
        return user["agency"].get("signature") or ""
    return user.get("signature") or ""


async def cb_user(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    if not user or not user["authorized"] or trial_over(user):
        await cb.answer()
        return None
    return user


async def menu_view(user: dict) -> tuple[str, InlineKeyboardMarkup]:
    lang = user["lang"]
    chans = await db.channels(owner_of(user))
    names = ", ".join(c["title"] for c in chans) or t("ap_none", lang)
    text = t("ap_title", lang).format(channels=names, signature=signature_of(user) or t("ap_no_sig", lang))
    rows = [[btn(t("ap_new", lang), "ap:new")],
            [btn(t("ap_add_ch", lang), "ap:ch"), btn(t("ap_sig_btn", lang), "ap:sig")]]
    rows += [[btn(f"{t('ap_del_ch', lang)} «{c['title'][:25]}»", f"ap:del:{c['chat_id']}")] for c in chans]
    return text, InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(Command("post"))
@router.message(F.text.in_(menu_texts("menu_post")))
async def show_autopost(msg: Message, state: FSMContext):
    user = await authorized_user(msg)
    if not user:
        return
    await state.clear()
    text, kb = await menu_view(user)
    await msg.answer(text, reply_markup=kb)


# --- каналы ---

@router.callback_query(F.data == "ap:ch")
async def ask_channel(cb: CallbackQuery, state: FSMContext):
    if not (user := await cb_user(cb)):
        return
    await state.set_state(AP.channel)
    await cb.message.answer(t("ap_ch_ask", user["lang"]))
    await cb.answer()


@router.message(AP.channel, ~F.text.in_(ALL_MENU))
async def got_channel(msg: Message, state: FSMContext):
    user = await authorized_user(msg)
    if not user:
        return
    lang = user["lang"]
    origin_chat = getattr(msg.forward_origin, "chat", None) if msg.forward_origin else None
    text = (msg.text or "").strip()
    if origin_chat:
        target = origin_chat.id
    elif text.startswith("@") or "t.me/" in text:
        target = "@" + text.rstrip("/").split("/")[-1].lstrip("@")
    else:
        await msg.answer(t("ap_ch_not_found", lang))
        return
    res = await check_channel(msg.bot, target)
    if isinstance(res, str):
        await msg.answer(t(f"ap_ch_{res}", lang))
        return
    chat_id, title = res
    await db.add_channel(owner_of(user), chat_id, title)
    await state.clear()
    await msg.answer(t("ap_ch_ok", lang).format(title=title))
    user = await db.get_user(msg.from_user.id)
    view, kb = await menu_view(user)
    await msg.answer(view, reply_markup=kb)


@router.callback_query(F.data.startswith("ap:del:"))
async def del_channel(cb: CallbackQuery):
    if not (user := await cb_user(cb)):
        return
    await db.remove_channel(owner_of(user), int(cb.data.split(":")[2]))
    view, kb = await menu_view(user)
    try:
        await cb.message.edit_text(view, reply_markup=kb)
    except Exception:
        pass
    await cb.answer(t("ap_ch_removed", user["lang"]))


# --- подпись ---

@router.callback_query(F.data == "ap:sig")
async def ask_signature(cb: CallbackQuery, state: FSMContext):
    if not (user := await cb_user(cb)):
        return
    await state.set_state(AP.signature)
    await cb.message.answer(t("ap_sig_ask", user["lang"]))
    await cb.answer()


@router.message(AP.signature, F.text, ~F.text.in_(ALL_MENU), ~F.text.startswith("/"))
async def got_signature(msg: Message, state: FSMContext):
    user = await authorized_user(msg)
    if not user:
        return
    sig = "" if msg.text.strip() == "0" else msg.text.strip()[:300]
    if user.get("agency_id"):
        await db.update_agency(user["agency_id"], signature=sig)
    else:
        await db.update_user(user["id"], signature=sig)
    await state.clear()
    await msg.answer(t("saved", user["lang"]))
    user = await db.get_user(msg.from_user.id)
    view, kb = await menu_view(user)
    await msg.answer(view, reply_markup=kb)


# --- новый объект ---

def photo_ids(draft: dict) -> list[str]:
    return [fid for _, fid in draft["photos"]]


def collect_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[btn(t("ap_ready", lang), "ap:ready"), btn(t("ap_cancel", lang), "ap:cancel")]])


def preview_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn(t("ap_publish", lang), "ap:pub")],
        [btn(t("ap_edit", lang), "ap:edit"), btn(t("ap_cancel", lang), "ap:cancel")],
    ])


@router.callback_query(F.data == "ap:new")
async def new_object(cb: CallbackQuery, state: FSMContext):
    if not (user := await cb_user(cb)):
        return
    DRAFTS[user["id"]] = {"photos": [], "texts": [], "post": "", "acked": False}
    await state.set_state(AP.collect)
    await cb.message.answer(t("ap_collect", user["lang"]), reply_markup=collect_kb(user["lang"]))
    await cb.answer()


@router.message(AP.collect, ~F.text.in_(ALL_MENU), ~F.text.startswith("/"))
async def collect(msg: Message):
    user = await authorized_user(msg)
    if not user:
        return
    draft = DRAFTS.setdefault(user["id"], {"photos": [], "texts": [], "post": "", "acked": False})
    if msg.photo and len(draft["photos"]) < MAX_PHOTOS:
        draft["photos"].append((msg.message_id, msg.photo[-1].file_id))
        draft["photos"].sort()  # фото альбома обрабатываются вперемешку, возвращаем порядок отправки
    if text := (msg.text or msg.caption or "").strip():
        draft["texts"].append(text)
    if not draft["acked"]:  # отвечаем один раз, чтобы не засыпать сообщениями при альбоме
        draft["acked"] = True
        await msg.answer(t("ap_got", user["lang"]), reply_markup=collect_kb(user["lang"]))


async def show_preview(msg: Message, user: dict, draft: dict):
    lang = user["lang"]
    await publish(msg.bot, user["id"], photo_ids(draft), draft["post"])
    note = t("ap_preview", lang)
    if not await db.channels(owner_of(user)):
        note += "\n" + t("ap_no_channels", lang)
    await msg.answer(note, reply_markup=preview_kb(lang))


@router.callback_query(F.data == "ap:ready")
async def ready(cb: CallbackQuery, state: FSMContext):
    if not (user := await cb_user(cb)):
        return
    lang = user["lang"]
    draft = DRAFTS.get(user["id"])
    if not draft:
        await cb.answer(t("ap_expired", lang), show_alert=True)
        return
    notes = "\n".join(draft["texts"]).strip()
    if not notes:
        await cb.answer(t("ap_need_text", lang), show_alert=True)
        return
    await cb.answer()
    await state.set_state(None)
    wait = await cb.message.answer(t("ap_writing", lang))
    post = await write_post(notes)
    draft["post"] = compose(post, notes, signature_of(user))
    try:
        await wait.delete()
    except Exception:
        pass
    if not post:
        await cb.message.answer(t("ap_plain", lang))
        if await get_hook():
            log.warning("Автопостинг: пост без оформления для %s", user["id"])
    await show_preview(cb.message, user, draft)


@router.callback_query(F.data == "ap:cancel")
async def cancel(cb: CallbackQuery, state: FSMContext):
    DRAFTS.pop(cb.from_user.id, None)
    await state.clear()
    user = await db.get_user(cb.from_user.id)
    await cb.message.answer(t("ap_cancelled", user["lang"] if user else "ru"))
    await cb.answer()


@router.callback_query(F.data == "ap:edit")
async def edit(cb: CallbackQuery, state: FSMContext):
    if not (user := await cb_user(cb)):
        return
    draft = DRAFTS.get(user["id"])
    if not draft or not draft["post"]:
        await cb.answer(t("ap_expired", user["lang"]), show_alert=True)
        return
    await state.set_state(AP.edit)
    await cb.message.answer(f"<code>{escape(draft['post'])}</code>", parse_mode="HTML")
    await cb.message.answer(t("ap_edit_ask", user["lang"]))
    await cb.answer()


@router.message(AP.edit, F.text, ~F.text.in_(ALL_MENU), ~F.text.startswith("/"))
async def edited(msg: Message, state: FSMContext):
    user = await authorized_user(msg)
    if not user:
        return
    draft = DRAFTS.get(user["id"])
    await state.clear()
    if not draft:
        await msg.answer(t("ap_expired", user["lang"]))
        return
    draft["post"] = msg.text.strip()[:4096]
    await show_preview(msg, user, draft)


@router.callback_query(F.data == "ap:pub")
async def publish_cb(cb: CallbackQuery):
    if not (user := await cb_user(cb)):
        return
    lang = user["lang"]
    draft = DRAFTS.get(user["id"])
    if not draft or not draft["post"]:
        await cb.answer(t("ap_expired", lang), show_alert=True)
        return
    chans = await db.channels(owner_of(user))
    if not chans:
        await cb.answer(t("ap_no_channels", lang), show_alert=True)
        return
    await cb.answer()
    ok, bad = [], []
    for c in chans:
        try:
            await publish(cb.bot, c["chat_id"], photo_ids(draft), draft["post"])
            ok.append(c["title"])
        except Exception as e:
            log.warning("Автопостинг: не опубликовал в %s: %s", c["chat_id"], e)
            bad.append(c["title"])
        await asyncio.sleep(0.5)
    DRAFTS.pop(user["id"], None)
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    if ok:
        await cb.message.answer(t("ap_done", lang).format(ok=", ".join(ok)))
    if bad:
        await cb.message.answer(t("ap_failed", lang).format(bad=", ".join(bad)))


# --- объявление с OLX → пост в канал агентства ---

def listing_notes(item: dict, offer: dict | None) -> str:
    """Заметки для поста из найденного объявления: наши поля плюс описание и параметры с OLX."""
    lines = [item.get("title") or ""]
    lines.append(f"Сделка: {t('deal_' + item['deal'], 'ru')}, тип: {t('ptype_' + item['ptype'], 'ru')}")
    if item.get("district"):
        lines.append(f"{'Город' if item['district'] in CITIES else 'Район'}: {district_name(item['district'], 'ru')}")
    elif item.get("district_raw"):
        lines.append(f"Район: {item['district_raw']}")
    for key, label in (("rooms", "Комнат"), ("area", "Площадь, м²"), ("floor", "Этаж"), ("price_text", "Цена")):
        if item.get(key):
            lines.append(f"{label}: {item[key]:g}" if isinstance(item[key], float) else f"{label}: {item[key]}")
    if offer:
        lines += offer["params"]
        if offer["description"]:
            lines.append("Описание: " + offer["description"])
    return "\n".join(lines)


@router.callback_query(F.data.startswith("apo:"))
async def listing_to_channel(cb: CallbackQuery):
    """«📢 В мой канал» под объявлением: сначала спрашиваем, согласен ли хозяин."""
    if not (user := await cb_user(cb)):
        return
    lang, lid = user["lang"], cb.data.split(":", 1)[1]
    if not await db.channels(owner_of(user)):
        await cb.answer(t("ap_no_channels", lang), show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn(t("apo_yes", lang), f"apoy:{lid}"), btn(t("apo_no", lang), "apon")]])
    await cb.message.answer(t("apo_ask", lang), reply_markup=kb,
                            reply_to_message_id=cb.message.message_id, allow_sending_without_reply=True)
    await cb.answer()


@router.callback_query(F.data == "apon")
async def listing_no_consent(cb: CallbackQuery):
    user = await db.get_user(cb.from_user.id)
    lang = user["lang"] if user else "ru"
    try:
        await cb.message.edit_text(t("apo_no_text", lang))
    except Exception:
        pass
    await cb.answer()


@router.callback_query(F.data.startswith("apoy:"))
async def listing_consent(cb: CallbackQuery, state: FSMContext):
    if not (user := await cb_user(cb)):
        return
    lang = user["lang"]
    item = await db.get_listing(cb.data.split(":", 1)[1])
    if not item:
        await cb.answer(t("ap_expired", lang), show_alert=True)
        return
    await cb.answer()
    await state.clear()
    try:
        await cb.message.edit_text(t("ap_writing", lang))
    except Exception:
        pass
    offer = await fetch_offer(item["id"])
    notes = listing_notes(item, offer)
    post = await write_post(notes, from_olx=True)
    # Без оформления не выкладываем сырой текст собственника: там могут быть его слова и контакты
    fallback = format_listing(item, "ru").replace("<b>", "").replace("</b>", "")
    fallback = "\n".join(line for line in fallback.split("\n") if not line.startswith("👤") and not line.startswith("🏢 Посредник"))
    photos = (offer or {}).get("photos") or ([item["photo"]] if item.get("photo") else [])
    DRAFTS[user["id"]] = {"photos": list(enumerate(photos)), "texts": [notes], "acked": True,
                          "post": compose(post, fallback, signature_of(user))}
    try:
        await cb.message.delete()
    except Exception:
        pass
    if not post:
        await cb.message.answer(t("ap_plain", lang))
    await show_preview(cb.message, user, DRAFTS[user["id"]])


# --- админ: ссылка на сценарий Make ---

@router.message(Command("autopost_hook"))
async def set_hook(msg: Message):
    """/autopost_hook ССЫЛКА — вебхук сценария Make, который пишет посты через Claude. /autopost_hook 0 — убрать."""
    if not admin(msg):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not (parts[1] == "0" or parts[1].startswith("https://")):
        current = "задана" if await get_hook() else "не задана"
        await msg.answer(f"Ссылка сценария автопостинга {current}.\nЗадать: /autopost_hook https://hook.eu1.make.com/...\n"
                         "Убрать: /autopost_hook 0")
        return
    await db.set_setting("autopost_hook", "" if parts[1] == "0" else parts[1])
    try:
        await msg.delete()  # ссылку лучше не оставлять в переписке
    except Exception:
        pass
    await msg.answer("✅ Ссылка сценария автопостинга сохранена." if parts[1] != "0" else "Ссылка убрана.")

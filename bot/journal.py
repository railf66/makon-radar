"""База людей и журнал для админа: кто подключался, какой у него доступ, что ему писали и что писал он."""
import io
import re
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup, Message
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from .billing import TASHKENT
from .config import config
from .db import db
from .handlers import admin, agency_over, auto_trial_on, btn, fmt_date, plan_name

router = Router()

KINDS = {
    "start": "👋 Открыл бота",
    "bad_code": "❓ Ввёл неверный код",
    "trial_request": "⏳ Попросил пробный период",
    "trial_auto": "✅ Пробный дан автоматически",
    "trial_ok": "✅ Пробный одобрен вами",
    "trial_no": "❌ Вы отказали",
    "joined": "👥 Вошёл по коду агентства",
    "stopped": "⛔ Доступ закрыт вами",
    "removed": "🚫 Отключён вами",
    "paid": "💳 Оплата подтверждена",
    "msg_out": "📤 Вы написали",
    "msg_fail": "⚠️ Не дошло от вас",
    "msg_in": "📥 Написал вам",
    "city_request": "🗺 Попросил добавить город",
    "auto_out": "🤖 Бот написал",
}
MESSAGES = ("msg_out", "msg_fail", "msg_in")

ADMIN_COMMANDS = [
    ("base", "Все люди, доступ и переписка"),
    ("users", "Агентства, сроки и коды"),
    ("auto", "Автоматический пробный доступ"),
]

LAST_PEOPLE = 15
LAST_EVENTS = 30


def local(iso: str | None, fmt: str = "%d.%m.%Y %H:%M") -> str:
    return datetime.fromisoformat(iso).astimezone(TASHKENT).strftime(fmt) if iso else ""


def status(u: dict) -> str:
    a = u.get("agency")
    if u["authorized"]:
        if not a:
            return "🟢 доступ без агентства"
        if agency_over(a):
            return f"⛔ закончился {fmt_date(a['until'])}"
        until = f"до {fmt_date(a['until'])}" if a.get("until") else "без срока"
        return f"💳 {plan_name(a['plan'])} {until}" if a.get("plan") else f"🟢 пробный {until}"
    if u.get("pending"):
        return "⏳ ждёт вашего решения"
    if u.get("rejected_at"):
        return f"❌ отказано {fmt_date(u['rejected_at'])}"
    if u.get("last_agency_id"):
        return "🚫 отключён"
    return "👀 открыл бота, код не ввёл"


def name_of(u: dict) -> str:
    return (u.get("name") or "без имени") + (f" (@{u['username']})" if u.get("username") else "")


def short(s: str, n: int = 200) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n - 1] + "…"


async def people() -> list[dict]:
    return [u for u in await db.people() if u["id"] not in config.admin_ids]


async def send_long(msg: Message, blocks: list[str], sep: str = "\n\n", kb=None):
    """Длинный список по частям (лимит Telegram), не разрывая блоки. Кнопки под последней частью."""
    parts, cur = [], ""
    for b in blocks:
        if cur and len(cur) + len(sep) + len(b) > 3500:
            parts.append(cur)
            cur = ""
        cur += (sep if cur else "") + b
    parts.append(cur)
    for i, p in enumerate(parts):
        await msg.answer(p, reply_markup=kb if i == len(parts) - 1 else None)


@router.message(Command("base"), admin)
async def base(msg: Message):
    all_ = await people()
    last: dict[int, dict] = {}
    for e in await db.events(kinds=("msg_out",)):
        last.setdefault(e["user_id"], e)
    count = lambda mark: sum(status(u).startswith(mark) for u in all_)
    blocks = [f"👥 Всего людей: {len(all_)}\n🟢 пробный: {count('🟢')} · 💳 платят: {count('💳')} · "
              f"⛔ закончился: {count('⛔')}\n⏳ ждут: {count('⏳')} · ❌ отказано: {count('❌')} · "
              f"🚫 отключены: {count('🚫')} · 👀 без кода: {count('👀')}"]
    if len(all_) > LAST_PEOPLE:
        blocks[0] += f"\n\nНиже последние {LAST_PEOPLE}, все остальные в Excel."
    for u in all_[:LAST_PEOPLE]:
        e = last.get(u["id"])
        agency = f", №{u['agency']['id']} «{u['agency']['name']}»" if u.get("agency") else ""
        blocks.append(f"{name_of(u)}\n{status(u)}{agency}\nВ боте с {local(u['created_at'], '%d.%m.%Y')}\n"
                      + (f"📤 {local(e['at'], '%d.%m %H:%M')}: {short(e['text'], 80)}\n" if e else "")
                      + f"История: /log_{u['id']}")
    await send_long(msg, blocks, kb=InlineKeyboardMarkup(inline_keyboard=[
        [btn("📊 Скачать Excel", "jr:xlsx"), btn("✉️ Вся переписка", "jr:msgs")]]))


def event_line(e: dict, who: bool) -> str:
    head = f"{local(e['at'], '%d.%m %H:%M')} {KINDS.get(e['kind'], e['kind'])}"
    if who:
        head += f" · {name_of(e)} /log_{e['user_id']}"
    return head + (f"\n{short(e['text'], 500)}" if e["text"] else "")


async def send_events(msg: Message, title: str, events: list[dict], who: bool):
    if not events:
        await msg.answer(f"{title}\n\nЗаписей пока нет. Журнал ведётся с 24.12.2026, прежние сообщения бот не сохранял.")
        return
    await send_long(msg, [title] + [event_line(e, who) for e in reversed(events)])


@router.message(Command("log"), admin)
@router.message(F.text.regexp(r"^/log_\d+$"), admin)
async def log_cmd(msg: Message):
    """/log — последние события, /log ID или /log_ID — история одного человека."""
    m = re.search(r"\d+", msg.text)
    if not m:
        await send_events(msg, "📜 Последние события:", await db.events(limit=LAST_EVENTS), who=True)
        return
    uid = int(m.group())
    u = await db.get_user(uid)
    events = await db.events(uid, limit=LAST_EVENTS)
    if not u and not events:
        await msg.answer("Такого человека в базе нет. Список: /base")
        return
    title = (f"{name_of(u)}, id {uid}\n{status(u)}\nВ боте с {local(u['created_at'])}" if u else f"id {uid}")
    await send_events(msg, title + f"\nНаписать: /msg {uid} текст", events, who=False)


def build_base(users: list[dict], events: list[dict]) -> bytes:
    wb = Workbook()

    def sheet(ws, title, head, widths, rows):
        ws.title = title
        for r, row in enumerate([head] + rows, 1):
            for c, v in enumerate(row, 1):
                cell = ws.cell(r, c)
                if isinstance(v, str):
                    # Имена и тексты пишут посторонние: без служебных символов и не как формулы
                    cell.value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v)[:32000]
                    cell.data_type = "s"
                else:
                    cell.value = v
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                if r == 1:
                    cell.font = Font(bold=True)
        for c, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(c)].width = w
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    sent: dict[int, list] = {}
    got: dict[int, int] = {}
    for e in events:  # новые сверху
        if e["kind"] == "msg_out":
            sent.setdefault(e["user_id"], []).append(e)
        elif e["kind"] == "msg_in":
            got[e["user_id"]] = got.get(e["user_id"], 0) + 1
    rows = []
    for u in users:
        a, out = u.get("agency") or {}, sent.get(u["id"], [])
        rows.append([str(u["id"]), u.get("name") or "", f"@{u['username']}" if u.get("username") else "",
                     local(u["created_at"]), status(u), a.get("name") or "", a.get("id"),
                     fmt_date(a["until"]) if a.get("until") else "", u["lang"], len(out),
                     local(out[0]["at"]) if out else "", out[0]["text"] if out else "", got.get(u["id"], 0)])
    sheet(wb.active, "Люди",
          ["ID", "Имя", "Telegram", "Первый вход", "Доступ", "Агентство", "№", "Доступ до", "Язык",
           "Вы написали, раз", "Последнее ваше", "Текст последнего", "Написал вам, раз"],
          [14, 22, 18, 17, 28, 22, 6, 12, 7, 11, 17, 50, 11], rows)
    sheet(wb.create_sheet(), "Журнал", ["Дата", "ID", "Имя", "Telegram", "Событие", "Текст"],
          [17, 14, 22, 18, 30, 80],
          [[local(e["at"]), str(e["user_id"]), e.get("name") or "", f"@{e['username']}" if e.get("username") else "",
            KINDS.get(e["kind"], e["kind"]), e["text"] or ""] for e in events])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@router.callback_query(F.data.startswith("jr:"))
async def buttons(cb: CallbackQuery):
    if cb.from_user.id not in config.admin_ids:
        await cb.answer()
        return
    if cb.data == "jr:xlsx":
        users = await people()
        data = build_base(users, await db.events())
        today = (datetime.now(TASHKENT)).strftime("%d-%m-%Y")
        await cb.message.answer_document(BufferedInputFile(data, filename=f"makon_radar_{today}.xlsx"),
                                         caption=f"Людей: {len(users)}. Второй лист — журнал и вся переписка.")
    elif cb.data == "jr:msgs":
        await send_events(cb.message, f"✉️ Последняя переписка (до {LAST_EVENTS} сообщений):",
                          await db.events(kinds=MESSAGES, limit=LAST_EVENTS), who=True)
    elif cb.data in ("jr:auto1", "jr:auto0"):
        await db.set_setting("auto_trial", cb.data[-1])
        text, kb = await auto_view()
        try:
            await cb.message.edit_text(text, reply_markup=kb)
        except Exception:
            pass  # нажали дважды, текст тот же
    await cb.answer()


async def auto_view():
    if await auto_trial_on():
        return (f"✅ Автоматический пробный доступ включён.\n\nНовый человек вводит код и сразу получает "
                f"{config.trial_days} дней, вам приходит сообщение с кнопкой «Закрыть доступ». "
                "Если он уже был, похож на прежнее агентство или вы ему отказывали, бот спросит вас. "
                f"За сутки не больше {config.trial_auto_max} автоматических подключений.",
                InlineKeyboardMarkup(inline_keyboard=[[btn("Выключить, буду одобрять сам", "jr:auto0")]]))
    return ("⏸ Автоматический пробный доступ выключен. Каждую заявку одобряете вы.",
            InlineKeyboardMarkup(inline_keyboard=[[btn("Включить автоматический", "jr:auto1")]]))


@router.message(Command("auto"), admin)
async def auto_cmd(msg: Message):
    text, kb = await auto_view()
    await msg.answer(text, reply_markup=kb)

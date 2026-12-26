import json
import os
import random
from datetime import datetime, timedelta, timezone

import aiosqlite

from .config import config
from .places import DEFAULT_REGION, OFFERED, user_region

DEFAULT_FILTERS = {
    "deal": [],        # [] = любые; иначе ["sale", "rent"]
    "ptype": [],       # ["flat", "house", "commercial"]
    "rooms": [],       # [1, 2, 3, 4] (4 = 4 и больше)
    "price_min": 0,    # USD, 0 = без ограничения
    "price_max": 0,
    "region": DEFAULT_REGION,  # ключ из places.REGIONS: Ташкент или область
    "districts": [],   # Ташкент: ключи из i18n.DISTRICTS, другие регионы: города, places.CITIES
    "owner_only": False,
    "comm": [],        # виды коммерции: ["ground", "building", "bc"], [] = любые
    "owner_msg": "pick",  # сообщение собственнику: off | pick (по кнопке) | auto (сразу)
    "owner_tpl": "",      # своё сообщение собственнику, пусто = стандартное
    "dz_auto": False,     # объекты собственников сразу в каталог Дильнозы
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT,
    lang TEXT DEFAULT 'ru',
    authorized INTEGER DEFAULT 0,
    active INTEGER DEFAULT 1,
    filters TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS agencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    plan TEXT,                      -- lite | standard | pro, пусто = пробный период
    extra_seats INTEGER DEFAULT 0,  -- докупленные места сверх тарифа
    until TEXT,                     -- последний день доступа, NULL = без срока
    warned INTEGER DEFAULT 0,       -- 0 — нет, 1 — предупредили за день, 2 — срок вышел
    code TEXT UNIQUE,               -- код, по которому сотрудники входят в агентство
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS listings (
    id TEXT PRIMARY KEY,
    deal TEXT, ptype TEXT,
    title TEXT, url TEXT,
    price_usd REAL, price_text TEXT,
    rooms INTEGER, area REAL, floor TEXT,
    district TEXT, district_raw TEXT,
    is_owner INTEGER,
    photo TEXT,
    created_at TEXT,
    first_seen TEXT
);
CREATE INDEX IF NOT EXISTS idx_listings_seen ON listings(first_seen);
CREATE TABLE IF NOT EXISTS dilnoza (
    listing_id TEXT PRIMARY KEY,
    title TEXT, url TEXT,
    added_at TEXT,
    removed_at TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS channels (
    owner INTEGER,                  -- id агентства, а у человека без агентства минус его Telegram id
    chat_id INTEGER,
    title TEXT,
    added_at TEXT,
    PRIMARY KEY (owner, chat_id)
);
CREATE TABLE IF NOT EXISTS events (  -- журнал: кто подключался, что ему писали и что писал он
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT,
    user_id INTEGER,
    kind TEXT,                      -- см. journal.KINDS
    text TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_user ON events(user_id);
CREATE TABLE IF NOT EXISTS sent (
    user_id INTEGER, listing_id TEXT,
    PRIMARY KEY (user_id, listing_id)
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DB:
    def __init__(self, path: str = config.db_path):
        self.path = path
        self.conn: aiosqlite.Connection | None = None

    async def connect(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.executescript(SCHEMA)
        await self._migrate()
        await self.conn.commit()

    async def _migrate(self):
        cols = {r[1] for r in await (await self.conn.execute("PRAGMA table_info(users)")).fetchall()}
        if "trial_until" not in cols:
            await self.conn.execute("ALTER TABLE users ADD COLUMN trial_until TEXT")
            # Кто подключился до личных сроков, получает общий срок пилота (PILOT_UNTIL)
            if config.pilot_until:
                await self.conn.execute("UPDATE users SET trial_until=? WHERE authorized=1",
                                        (config.pilot_until.isoformat(),))
        if "trial_warned" not in cols:
            # 0 — не предупреждали, 1 — предупредили за день, 2 — сообщили, что срок вышел
            await self.conn.execute("ALTER TABLE users ADD COLUMN trial_warned INTEGER DEFAULT 0")
        # Тарифы: level — lite | standard | pro (пусто = пробный период, работает как Стандарт)
        for col in ("level", "pending_level", "last_digest"):
            if col not in cols:
                await self.conn.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")
        if "pending" not in cols:
            # 1 — ввёл код с визитки и ждёт одобрения пробного периода админом
            await self.conn.execute("ALTER TABLE users ADD COLUMN pending INTEGER DEFAULT 0")
        if "agency_id" not in cols:
            await self.conn.execute("ALTER TABLE users ADD COLUMN agency_id INTEGER")
        # История: последнее агентство (не стирается при /remove), когда отказали в пробном,
        # когда последний раз сообщали админу, что человек с истёкшим доступом снова пишет
        if "last_agency_id" not in cols:
            await self.conn.execute("ALTER TABLE users ADD COLUMN last_agency_id INTEGER")
        for col in ("rejected_at", "over_notified", "username"):
            if col not in cols:
                await self.conn.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")
        # Агенты, подключившиеся до агентств: каждый получает своё агентство с прежним сроком,
        # потом админ объединяет сотрудников командой /move
        cur = await self.conn.execute(
            "SELECT * FROM users WHERE authorized=1 AND agency_id IS NULL ORDER BY created_at")
        for u in await cur.fetchall():
            if u["id"] in config.admin_ids:
                continue
            agency_id = await self._insert_agency(u["name"], u["trial_until"], u["trial_warned"] or 0,
                                                  plan=u["level"])
            await self.conn.execute("UPDATE users SET agency_id=? WHERE id=?", (agency_id, u["id"]))
        await self.conn.execute(
            "UPDATE users SET last_agency_id=agency_id WHERE last_agency_id IS NULL AND agency_id IS NOT NULL")

        acols = {r[1] for r in await (await self.conn.execute("PRAGMA table_info(agencies)")).fetchall()}
        if "signature" not in acols:
            # Подпись к постам автопостинга: телефон, канал, название агентства
            await self.conn.execute("ALTER TABLE agencies ADD COLUMN signature TEXT")
        if "signature" not in cols:
            await self.conn.execute("ALTER TABLE users ADD COLUMN signature TEXT")

        # Регион, который больше не предлагаем: возвращаем человека на Ташкент вместе с районами
        for u in await (await self.conn.execute("SELECT id, filters FROM users")).fetchall():
            f = json.loads(u["filters"] or "{}")
            if f.get("region", DEFAULT_REGION) not in OFFERED:
                f.update(region=DEFAULT_REGION, districts=[])
                await self.conn.execute("UPDATE users SET filters=? WHERE id=?", (json.dumps(f), u["id"]))

        lcols = {r[1] for r in await (await self.conn.execute("PRAGMA table_info(listings)")).fetchall()}
        if "comm" not in lcols:
            # Виды коммерции через запятую: ground (1 этаж), building (здание), bc (бизнес-центр)
            await self.conn.execute("ALTER TABLE listings ADD COLUMN comm TEXT")
        if "seller_id" not in lcols:
            # id продавца на OLX: у кого много объявлений, тот скорее посредник
            await self.conn.execute("ALTER TABLE listings ADD COLUMN seller_id TEXT")
        if "region" not in lcols:
            # До появления регионов собирали только Ташкент
            await self.conn.execute(f"ALTER TABLE listings ADD COLUMN region TEXT DEFAULT '{DEFAULT_REGION}'")
        await self.conn.execute("CREATE INDEX IF NOT EXISTS idx_listings_seller ON listings(seller_id)")

    async def close(self):
        if self.conn:
            await self.conn.close()

    # --- пользователи ---
    async def get_user(self, user_id: int):
        cur = await self.conn.execute("SELECT * FROM users WHERE id=?", (user_id,))
        row = await cur.fetchone()
        if not row:
            return None
        user = dict(row)
        user["filters"] = {**DEFAULT_FILTERS, **json.loads(user["filters"] or "{}")}
        user["agency"] = await self.get_agency(user["agency_id"]) if user.get("agency_id") else None
        return user

    async def ensure_user(self, user_id: int, name: str):
        await self.conn.execute(
            "INSERT OR IGNORE INTO users (id, name, filters, created_at) VALUES (?,?,?,?)",
            (user_id, name, json.dumps(DEFAULT_FILTERS), now()),
        )
        await self.conn.commit()
        return await self.get_user(user_id)

    async def update_user(self, user_id: int, **fields):
        if "filters" in fields:
            fields["filters"] = json.dumps(fields["filters"])
        if fields.get("agency_id"):
            fields["last_agency_id"] = fields["agency_id"]
        sets = ", ".join(f"{k}=?" for k in fields)
        await self.conn.execute(f"UPDATE users SET {sets} WHERE id=?", (*fields.values(), user_id))
        await self.conn.commit()

    async def authorized_users(self):
        cur = await self.conn.execute("SELECT id FROM users WHERE authorized=1 ORDER BY created_at")
        return [await self.get_user(r["id"]) for r in await cur.fetchall()]

    async def all_users(self):
        """Все, кто когда-либо писал боту (для поиска похожих заявок)."""
        cur = await self.conn.execute("SELECT id, name, username, agency_id, last_agency_id, authorized, rejected_at FROM users")
        return [dict(r) for r in await cur.fetchall()]

    async def people(self):
        """Все, кто хоть раз открывал бота, новые сверху (с агентством, как в get_user)."""
        cur = await self.conn.execute("SELECT id FROM users ORDER BY created_at DESC")
        return [await self.get_user(r["id"]) for r in await cur.fetchall()]

    # --- журнал ---
    async def log(self, user_id: int, kind: str, text: str = ""):
        await self.conn.execute("INSERT INTO events (at, user_id, kind, text) VALUES (?,?,?,?)",
                                (now(), user_id, kind, text or ""))
        await self.conn.commit()

    async def events(self, user_id: int | None = None, kinds: tuple = (), limit: int = 0):
        """Записи журнала, новые сверху."""
        where, args = [], []
        if user_id is not None:
            where.append("e.user_id=?")
            args.append(user_id)
        if kinds:
            where.append(f"e.kind IN ({','.join('?' * len(kinds))})")
            args += kinds
        sql = ("SELECT e.*, u.name, u.username FROM events e LEFT JOIN users u ON u.id=e.user_id"
               + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY e.id DESC"
               + (f" LIMIT {int(limit)}" if limit else ""))
        cur = await self.conn.execute(sql, args)
        return [dict(r) for r in await cur.fetchall()]

    async def count_events(self, kind: str, hours: int = 24) -> int:
        since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        cur = await self.conn.execute("SELECT COUNT(*) FROM events WHERE kind=? AND at>=?", (kind, since))
        return (await cur.fetchone())[0]

    async def active_users(self):
        cur = await self.conn.execute("SELECT id FROM users WHERE authorized=1 AND active=1")
        return [await self.get_user(r["id"]) for r in await cur.fetchall()]

    # --- агентства ---
    async def _new_code(self) -> str:
        """Короткий код из цифр, его удобно набрать на телефоне."""
        while True:
            code = str(random.randint(100000, 999999))
            cur = await self.conn.execute("SELECT 1 FROM agencies WHERE code=?", (code,))
            if not await cur.fetchone():
                return code

    async def _insert_agency(self, name: str, until: str | None, warned: int = 0, plan: str | None = None) -> int:
        cur = await self.conn.execute(
            "INSERT INTO agencies (name, plan, until, warned, code, created_at) VALUES (?,?,?,?,?,?)",
            (name, plan, until, warned, await self._new_code(), now()),
        )
        return cur.lastrowid

    async def create_agency(self, name: str, until: str | None) -> dict:
        agency_id = await self._insert_agency(name, until)
        await self.conn.commit()
        return await self.get_agency(agency_id)

    async def get_agency(self, agency_id: int):
        cur = await self.conn.execute("SELECT * FROM agencies WHERE id=?", (agency_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def agency_by_code(self, code: str):
        cur = await self.conn.execute("SELECT * FROM agencies WHERE code=?", (code.strip(),))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def update_agency(self, agency_id: int, **fields):
        sets = ", ".join(f"{k}=?" for k in fields)
        await self.conn.execute(f"UPDATE agencies SET {sets} WHERE id=?", (*fields.values(), agency_id))
        await self.conn.commit()

    async def agencies(self):
        cur = await self.conn.execute("SELECT * FROM agencies ORDER BY id")
        return [dict(r) for r in await cur.fetchall()]

    async def agency_members(self, agency_id: int):
        cur = await self.conn.execute(
            "SELECT id FROM users WHERE agency_id=? AND authorized=1 ORDER BY created_at", (agency_id,))
        return [await self.get_user(r["id"]) for r in await cur.fetchall()]

    async def inherit_region(self, user_id: int, agency_id: int):
        """Новый сотрудник получает регион своего агентства (как у первого коллеги)."""
        user = await self.get_user(user_id)
        for m in await self.agency_members(agency_id):
            if m["id"] != user_id:
                region = user_region(m["filters"])
                if region != user_region(user["filters"]):
                    await self.update_user(user_id, filters={**user["filters"], "region": region, "districts": []})
                return

    async def delete_agency_if_empty(self, agency_id: int) -> bool:
        if await self.agency_members(agency_id):
            return False
        await self.conn.execute("DELETE FROM agencies WHERE id=?", (agency_id,))
        await self.conn.commit()
        return True

    # --- настройки и каналы автопостинга ---
    async def get_setting(self, key: str) -> str:
        cur = await self.conn.execute("SELECT value FROM settings WHERE key=?", (key,))
        row = await cur.fetchone()
        return row[0] if row else ""

    async def set_setting(self, key: str, value: str):
        await self.conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?,?)", (key, value))
        await self.conn.commit()

    async def channels(self, owner: int):
        cur = await self.conn.execute("SELECT * FROM channels WHERE owner=? ORDER BY added_at", (owner,))
        return [dict(r) for r in await cur.fetchall()]

    async def add_channel(self, owner: int, chat_id: int, title: str):
        await self.conn.execute("INSERT OR REPLACE INTO channels (owner, chat_id, title, added_at) VALUES (?,?,?,?)",
                                (owner, chat_id, title, now()))
        await self.conn.commit()

    async def remove_channel(self, owner: int, chat_id: int):
        await self.conn.execute("DELETE FROM channels WHERE owner=? AND chat_id=?", (owner, chat_id))
        await self.conn.commit()

    # --- объявления ---
    async def add_listing(self, item: dict) -> bool:
        """Сохраняет объявление. True, если оно новое."""
        cur = await self.conn.execute(
            """INSERT OR IGNORE INTO listings
            (id, deal, ptype, title, url, price_usd, price_text, rooms, area, floor,
             district, district_raw, is_owner, photo, created_at, first_seen, comm, seller_id, region)
            VALUES (:id,:deal,:ptype,:title,:url,:price_usd,:price_text,:rooms,:area,:floor,
                    :district,:district_raw,:is_owner,:photo,:created_at,:first_seen,:comm,:seller_id,:region)""",
            {"comm": "", "seller_id": None, "region": DEFAULT_REGION, **item, "first_seen": now()},
        )
        await self.conn.commit()
        return cur.rowcount > 0

    async def get_listing(self, listing_id: str):
        cur = await self.conn.execute("SELECT * FROM listings WHERE id=?", (listing_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def seller_count(self, seller_id: str, days: int = 30) -> int:
        """Сколько разных объявлений этого продавца мы видели за последние дни.
        Одно и то же объявление, выложенное заново, считаем один раз (по заголовку)."""
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        cur = await self.conn.execute(
            "SELECT COUNT(DISTINCT LOWER(TRIM(title))) FROM listings WHERE seller_id=? AND first_seen>=?",
            (seller_id, since))
        return (await cur.fetchone())[0]

    async def mark_agent(self, seller_id: str):
        """Все объявления этого продавца помечаем как посреднические."""
        await self.conn.execute("UPDATE listings SET is_owner=0 WHERE seller_id=?", (seller_id,))
        await self.conn.commit()

    # --- объекты у Дильнозы ---
    async def in_dilnoza(self, listing_id: str) -> bool:
        cur = await self.conn.execute(
            "SELECT 1 FROM dilnoza WHERE listing_id=? AND removed_at IS NULL", (listing_id,))
        return await cur.fetchone() is not None

    async def add_dilnoza(self, item: dict):
        await self.conn.execute(
            "INSERT OR REPLACE INTO dilnoza (listing_id, title, url, added_at, removed_at) VALUES (?,?,?,?,NULL)",
            (item["id"], item["title"], item["url"], now()),
        )
        await self.conn.commit()

    async def dilnoza_active(self):
        cur = await self.conn.execute("SELECT * FROM dilnoza WHERE removed_at IS NULL ORDER BY added_at")
        return [dict(r) for r in await cur.fetchall()]

    async def dilnoza_removed(self, listing_id: str):
        await self.conn.execute("UPDATE dilnoza SET removed_at=? WHERE listing_id=?", (now(), listing_id))
        await self.conn.commit()

    async def recent_listings(self, days: int = 7, limit: int = 2000, region: str = DEFAULT_REGION):
        """Лимит считаем внутри региона, чтобы области не вытесняли объявления Ташкента."""
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        cur = await self.conn.execute(
            "SELECT * FROM listings WHERE first_seen>=? AND region=? ORDER BY first_seen DESC LIMIT ?",
            (since, region, limit),
        )
        return [dict(r) for r in await cur.fetchall()]

    async def listings_since(self, since: str, limit: int = 500, region: str = DEFAULT_REGION):
        cur = await self.conn.execute(
            "SELECT * FROM listings WHERE first_seen>? AND region=? ORDER BY first_seen LIMIT ?", (since, region, limit)
        )
        return [dict(r) for r in await cur.fetchall()]

    async def median_ppm(self, item: dict, days: int = 30) -> tuple[float | None, int]:
        """Медианная цена за м² для такой же сделки, типа и района за последние дни."""
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        cur = await self.conn.execute(
            """SELECT price_usd / area FROM listings
            WHERE deal=? AND ptype=? AND district=? AND id<>? AND first_seen>=?
              AND price_usd > 0 AND area > 0 LIMIT 1000""",
            (item["deal"], item["ptype"], item["district"], item["id"], since),
        )
        values = sorted(r[0] for r in await cur.fetchall())
        if not values:
            return None, 0
        mid = len(values) // 2
        median = values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2
        return median, len(values)

    async def is_duplicate(self, item: dict, days: int = 14) -> bool:
        """Тот же объект, выложенный заново: совпадают сделка, тип, район, комнаты, площадь и цена."""
        if not (item.get("area") and item.get("price_usd") and item.get("district")):
            return False
        now_ = datetime.now(timezone.utc)
        since = (now_ - timedelta(days=days)).isoformat()
        # Сравниваем только с объявлениями из прошлых проверок, а не с соседями по текущей
        before = (now_ - timedelta(minutes=5)).isoformat()
        cur = await self.conn.execute(
            """SELECT 1 FROM listings WHERE id<>? AND deal=? AND ptype=? AND district=?
              AND IFNULL(rooms, 0)=IFNULL(?, 0) AND ABS(area-?)<0.6 AND ABS(price_usd-?)<1
              AND first_seen>=? AND first_seen<? LIMIT 1""",
            (item["id"], item["deal"], item["ptype"], item["district"], item.get("rooms"),
             item["area"], item["price_usd"], since, before),
        )
        return await cur.fetchone() is not None

    async def mark_sent(self, user_id: int, listing_id: str) -> bool:
        cur = await self.conn.execute(
            "INSERT OR IGNORE INTO sent (user_id, listing_id) VALUES (?,?)", (user_id, listing_id)
        )
        await self.conn.commit()
        return cur.rowcount > 0

    async def stats(self):
        q = lambda sql: self.conn.execute(sql)
        users = await (await q("SELECT COUNT(*) FROM users WHERE authorized=1")).fetchone()
        listings = await (await q("SELECT COUNT(*) FROM listings")).fetchone()
        sent = await (await q("SELECT COUNT(*) FROM sent")).fetchone()
        agencies = await (await q("SELECT COUNT(*) FROM agencies")).fetchone()
        return {"users": users[0], "listings": listings[0], "sent": sent[0], "agencies": agencies[0]}


db = DB()

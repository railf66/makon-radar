# Тексты бота на русском и узбекском (латиница).
from .places import CITIES

# Районы Ташкента: ключ -> (ru, uz, варианты написания для поиска в объявлении)
DISTRICTS = {
    "almazar": ("Алмазарский", "Olmazor", ["алмазар", "olmazor", "almazar"]),
    "bektemir": ("Бектемирский", "Bektemir", ["бектемир", "bektemir"]),
    "mirabad": ("Мирабадский", "Mirobod", ["мирабад", "mirobod", "mirabad"]),
    "mirzo": ("Мирзо-Улугбекский", "Mirzo Ulug'bek", ["улугбек", "ulug'bek", "ulugbek", "ulug‘bek"]),
    "sergeli": ("Сергелийский", "Sergeli", ["сергели", "sergeli"]),
    "uchtepa": ("Учтепинский", "Uchtepa", ["учтеп", "uchtepa"]),
    "chilanzar": ("Чиланзарский", "Chilonzor", ["чиланзар", "chilonzor", "chilanzar"]),
    "shaykhantahur": ("Шайхантахурский", "Shayxontohur", ["шайхантах", "shayxontohur", "shaykhantakhur"]),
    "yunusabad": ("Юнусабадский", "Yunusobod", ["юнусабад", "yunusobod", "yunusabad"]),
    "yakkasaray": ("Яккасарайский", "Yakkasaroy", ["яккасар", "yakkasaroy", "yakkasaray"]),
    "yashnabad": ("Яшнабадский", "Yashnobod", ["яшнабад", "yashnobod", "yashnabad"]),
    "yangihayot": ("Янгихаётский", "Yangihayot", ["янгихаёт", "янгихает", "yangihayot"]),
}

T = {
    "choose_lang": {"ru": "Выберите язык / Tilni tanlang", "uz": "Tilni tanlang / Выберите язык"},
    "need_code": {
        "ru": "Введите код доступа с визитки или код вашего агентства (его даёт коллега). Нет кода? Выберите тариф кнопкой ниже.",
        "uz": "Vizitkadagi kirish kodini yoki agentligingiz kodini kiriting (uni hamkasbingiz beradi). Kod yo‘qmi? Quyidagi tugma orqali tarifni tanlang.",
    },
    "bad_code": {"ru": "Неверный код. Попробуйте ещё раз.", "uz": "Kod noto‘g‘ri. Qayta urinib ko‘ring."},
    "code_first": {
        "ru": "Сначала введите код доступа с визитки (обычным сообщением, без /).",
        "uz": "Avval vizitkadagi kirish kodini kiriting (oddiy xabar bilan, / belgisisiz).",
    },
    "trial_started": {
        "ru": "Код принят! Бесплатный пробный период до {date} включительно.",
        "uz": "Kod qabul qilindi! Bepul sinov muddati {date} gacha (shu kun ham kiradi).",
    },
    "team_code": {
        "ru": "Чтобы подключить коллег из вашего агентства, дайте им код {code}. Его вводят вместо кода с визитки.",
        "uz": "Agentligingizdagi hamkasblarni ulash uchun ularga {code} kodini bering. Uni vizitkadagi kod o‘rniga kiritishadi.",
    },
    "trial_pending": {
        "ru": "Код принят! Заявка на пробный период отправлена, мы подтвердим её в ближайшее время и бот сам вам напишет. Повторно отправлять код не нужно.",
        "uz": "Kod qabul qilindi! Sinov muddatiga ariza yuborildi, tez orada tasdiqlaymiz va bot sizga o‘zi yozadi. Kodni qayta yuborish shart emas.",
    },
    "already_in": {
        "ru": "Вы уже подключены, код больше вводить не нужно. Новые объявления бот присылает сам по вашим фильтрам.",
        "uz": "Siz allaqachon ulangansiz, kodni qayta kiritish shart emas. Bot yangi e’lonlarni filtrlaringiz bo‘yicha o‘zi yuboradi.",
    },
    "trial_rejected": {
        "ru": "Пробный период не подтверждён. Если вы из уже подключённого агентства, попросите у коллег код агентства.",
        "uz": "Sinov muddati tasdiqlanmadi. Agar agentligingiz allaqachon ulangan bo‘lsa, hamkasblardan agentlik kodini so‘rang.",
    },
    "joined": {
        "ru": "Вы подключены к агентству «{name}».",
        "uz": "Siz «{name}» agentligiga ulandingiz.",
    },
    "seats_full": {
        "ru": "В агентстве «{name}» заняты все места по тарифу ({limit}). Чтобы добавить сотрудника, свяжитесь с нами{contact}.",
        "uz": "«{name}» agentligida tarif bo‘yicha barcha o‘rinlar band ({limit}). Xodim qo‘shish uchun biz bilan bog‘laning{contact}.",
    },
    "team_info": {
        "ru": "🏢 {name}\nТариф: {plan}\nСотрудников: {count} из {limit}\nДоступ: {until}\nКод для коллег: {code}\n\n{members}",
        "uz": "🏢 {name}\nTarif: {plan}\nXodimlar: {count} / {limit}\nKirish: {until}\nHamkasblar uchun kod: {code}\n\n{members}",
    },
    "no_team": {"ru": "Вы не состоите в агентстве.", "uz": "Siz agentlikka a’zo emassiz."},
    "unlimited": {"ru": "без ограничения", "uz": "cheklanmagan"},
    "until_date": {"ru": "до {date} включительно", "uz": "{date} gacha"},
    "no_limit_date": {"ru": "без срока", "uz": "muddatsiz"},
    "plan_seats": {"ru": "До {n} сотрудников", "uz": "{n} tagacha xodim"},
    "plan_unlimited": {"ru": "Сотрудников без ограничения", "uz": "Xodimlar soni cheklanmagan"},
    "plan_extra": {"ru": "Дополнительный сотрудник сверх тарифа", "uz": "Tarifdan tashqari qo‘shimcha xodim"},
    "plan_changed": {
        "ru": "Ваше агентство «{name}» переведено на тариф {plan}: {seats}. Доступ {until}.",
        "uz": "«{name}» agentligingiz {plan} tarifiga o‘tkazildi: {seats}. Kirish {until}.",
    },
    "menu_team": {"ru": "👥 Моя команда", "uz": "👥 Jamoam"},
    "trial_tomorrow": {
        "ru": "Завтра, {date}, заканчивается доступ вашего агентства к Makon Radar. Чтобы продолжить получать объявления, свяжитесь с нами{contact}.",
        "uz": "Ertaga, {date}, agentligingizning Makon Radar’dan foydalanish muddati tugaydi. E’lonlarni olishni davom ettirish uchun biz bilan bog‘laning{contact}.",
    },
    "pilot_over": {
        "ru": "Срок доступа вашего агентства к Makon Radar закончился. Чтобы объявления снова приходили, выберите тариф 👇",
        "uz": "Agentligingizning Makon Radar’dan foydalanish muddati tugadi. E’lonlar yana kelishi uchun tarifni tanlang 👇",
    },
    "welcome": {
        "ru": "Здравствуйте! Я присылаю новые объявления о недвижимости с OLX.uz сразу после публикации. Работаю в Ташкенте и ещё в 7 областях.\n\nСейчас выбрано: {region}. Другой город или область выберите в фильтрах кнопкой «🇺🇿 Узбекистан». Потом настройте остальное, и я начну присылать подходящие варианты.",
        "uz": "Assalomu alaykum! Men OLX.uz dagi ko‘chmas mulk e’lonlarini joylangan zahoti yuboraman. Toshkent va yana 7 ta viloyatda ishlayman.\n\nHozir tanlangan hudud: {region}. Boshqa shahar yoki viloyatni filtrlardagi «🇺🇿 O‘zbekiston» tugmasi orqali tanlang. Keyin qolganini sozlang va men mos variantlarni yubora boshlayman.",
    },
    "menu_filters": {"ru": "⚙️ Фильтры", "uz": "⚙️ Filtrlar"},
    "menu_latest": {"ru": "🆕 Последние объявления", "uz": "🆕 So‘nggi e’lonlar"},
    "menu_export": {"ru": "📊 Выгрузка в Excel", "uz": "📊 Excelga yuklash"},
    "menu_pause": {"ru": "⏸ Пауза", "uz": "⏸ To‘xtatish"},
    "menu_resume": {"ru": "▶️ Включить рассылку", "uz": "▶️ Yuborishni yoqish"},
    "menu_lang": {"ru": "🌐 Язык", "uz": "🌐 Til"},
    "menu_post": {"ru": "📢 Автопостинг", "uz": "📢 Avtopost"},
    "menu_tariff": {"ru": "💳 Тариф", "uz": "💳 Tarif"},
    "menu_shown": {"ru": "Меню внизу экрана 👇", "uz": "Menyu ekranning pastida 👇"},
    "paused": {"ru": "Рассылка на паузе.", "uz": "Yuborish to‘xtatildi."},
    "resumed": {"ru": "Рассылка включена.", "uz": "Yuborish yoqildi."},
    "filters_title": {"ru": "Ваши фильтры. Нажмите, чтобы изменить:", "uz": "Filtrlaringiz. O‘zgartirish uchun bosing:"},
    "f_deal": {"ru": "Сделка", "uz": "Bitim"},
    "f_ptype": {"ru": "Тип", "uz": "Turi"},
    "f_rooms": {"ru": "Комнаты", "uz": "Xonalar"},
    "f_price": {"ru": "Цена, $", "uz": "Narx, $"},
    "f_districts": {"ru": "Районы", "uz": "Tumanlar"},
    "f_uzbekistan": {"ru": "🇺🇿 Узбекистан", "uz": "🇺🇿 O‘zbekiston"},
    "city_ask_btn": {"ru": "➕ Попросить свой город", "uz": "➕ Shahrimni qo‘shishni so‘rash"},
    "city_ask": {
        "ru": "Напишите название города или посёлка, которого нет в списке. Мы проверим, есть ли там объявления на OLX, и ответим вам.",
        "uz": "Ro‘yxatda yo‘q shahar yoki qishloq nomini yozing. U yerda OLX e’lonlari bor-yo‘qligini tekshirib, sizga javob beramiz.",
    },
    "city_thanks": {"ru": "Спасибо! Передал ваш запрос.", "uz": "Rahmat! So‘rovingizni yetkazdim."},
    "f_cities": {"ru": "Города", "uz": "Shaharlar"},
    "region_set": {
        "ru": "Выбрано: {region}. Собираю объявления, обычно это 1–3 минуты. Напишу вам, когда будет готово. Конкретные города можно выбрать в «📍 Города», без выбора приходит весь регион.",
        "uz": "Tanlandi: {region}. E’lonlarni yig‘yapman, odatda bu 1–3 daqiqa oladi. Tayyor bo‘lganda sizga yozaman. Aniq shaharlarni «📍 Shaharlar»da tanlash mumkin, tanlanmasa butun hudud keladi.",
    },
    "region_ready": {
        "ru": "✅ Готово: {region}. Под ваши фильтры подходит объявлений: {n}. Нажмите «🆕 Последние объявления».",
        "uz": "✅ Tayyor: {region}. Filtrlaringizga mos e’lonlar: {n}. «🆕 So‘nggi e’lonlar» tugmasini bosing.",
    },
    "region_ready_none": {
        "ru": "✅ Готово: {region}. Под ваши фильтры пока ничего не подходит. Попробуйте убрать часть условий в «⚙️ Фильтры».",
        "uz": "✅ Tayyor: {region}. Filtrlaringizga hozircha mos e’lon yo‘q. «⚙️ Filtrlar»da ba’zi shartlarni olib tashlab ko‘ring.",
    },
    "region_paused": {
        "ru": "⏸ Рассылка у вас на паузе. Чтобы новые объявления приходили сами, нажмите «▶️ Включить рассылку».",
        "uz": "⏸ Yuborish to‘xtatilgan. Yangi e’lonlar o‘zi kelishi uchun «▶️ Yuborishni yoqish» tugmasini bosing.",
    },
    "region_set_tashkent": {"ru": "Выбран Ташкент.", "uz": "Toshkent tanlandi."},
    "f_owner": {"ru": "Только собственники", "uz": "Faqat egasidan"},
    "done": {"ru": "✅ Готово", "uz": "✅ Tayyor"},
    "back": {"ru": "⬅️ Назад", "uz": "⬅️ Orqaga"},
    "any": {"ru": "любые", "uz": "har qanday"},
    "yes": {"ru": "да", "uz": "ha"},
    "no": {"ru": "нет", "uz": "yo‘q"},
    "deal_sale": {"ru": "Продажа", "uz": "Sotuv"},
    "deal_rent": {"ru": "Аренда", "uz": "Ijara"},
    "ptype_flat": {"ru": "Квартира", "uz": "Kvartira"},
    "ptype_house": {"ru": "Дом", "uz": "Hovli/uy"},
    "ptype_commercial": {"ru": "Коммерция", "uz": "Tijorat"},
    "comm_ground": {"ru": "1 этаж", "uz": "1-qavat"},
    "comm_building": {"ru": "Отдельное здание", "uz": "Alohida bino"},
    "comm_bc": {"ru": "Бизнес-центр", "uz": "Biznes markaz"},
    "price_ask": {
        "ru": "Отправьте диапазон цены в долларах, например: 30000-60000\nДля аренды в месяц: 300-600\nОтправьте 0, чтобы убрать ограничение.",
        "uz": "Narx oralig‘ini dollarda yuboring, masalan: 30000-60000\nIjara uchun oyiga: 300-600\nCheklovni olib tashlash uchun 0 yuboring.",
    },
    "price_bad": {"ru": "Не понял. Пример: 30000-60000", "uz": "Tushunmadim. Misol: 30000-60000"},
    "saved": {"ru": "Сохранено.", "uz": "Saqlandi."},
    "no_results": {"ru": "Пока нет подходящих объявлений.", "uz": "Hozircha mos e’lonlar yo‘q."},
    "owner": {"ru": "👤 Собственник", "uz": "👤 Egasidan"},
    "agent": {"ru": "🏢 Посредник/агентство", "uz": "🏢 Vositachi/agentlik"},
    "rooms_word": {"ru": "комн.", "uz": "xona"},
    "area_word": {"ru": "м²", "uz": "m²"},
    "floor_word": {"ru": "этаж", "uz": "qavat"},
    "open": {"ru": "Открыть на OLX", "uz": "OLX da ochish"},
    "dz_btn": {"ru": "⭐ Дильнозе", "uz": "⭐ Dilnozaga"},
    "dz_done_btn": {"ru": "✅ У Дильнозы", "uz": "✅ Dilnozada"},
    "dz_ok": {"ru": "Передано Дильнозе, теперь она знает этот объект",
              "uz": "Dilnozaga yuborildi, endi u bu obyektni biladi"},
    "dz_fail": {"ru": "Не получилось передать, попробуйте позже",
                "uz": "Yuborib bo‘lmadi, keyinroq urinib ko‘ring"},
    "f_dz_auto": {"ru": "⭐ Объекты собственников сразу Дильнозе", "uz": "⭐ Egasidan obyektlar darhol Dilnozaga"},
    # --- сообщение собственнику ---
    "f_om": {"ru": "✉️ Собственнику", "uz": "✉️ Egasiga xabar"},
    "om_off": {"ru": "выкл", "uz": "o‘chiq"},
    "om_pick": {"ru": "выборочно", "uz": "tanlab"},
    "om_auto": {"ru": "авто", "uz": "avto"},
    "om_mode_info": {
        "ru": "Сообщение собственнику: выкл → выборочно (кнопка «✉️ Собственнику» под объявлением) → авто (текст приходит сразу после каждого объявления собственника).",
        "uz": "Egasiga xabar: o‘chiq → tanlab (e’lon ostida «✉️ Egasiga» tugmasi) → avto (har bir egasidan e’londan keyin matn darhol keladi).",
    },
    "om_btn": {"ru": "✉️ Собственнику", "uz": "✉️ Egasiga"},
    "f_om_tpl": {"ru": "✏️ Мой текст собственнику", "uz": "✏️ Egasiga mening matnim"},
    "om_head": {"ru": "✉️ Текст собственнику:", "uz": "✉️ Egasiga matn:"},
    "om_hint": {
        "ru": "Нажмите на текст, он скопируется. Затем «Открыть на OLX» → «Написать» и вставьте.",
        "uz": "Matnni bosing, u nusxalanadi. Keyin «OLX da ochish» → «Yozish» va joylashtiring.",
    },
    "om_tpl_ask": {
        "ru": "Сейчас собственнику уходит такой текст:\n\n<code>{current}</code>\n\n"
              "Отправьте свой текст одним сообщением. Можно вставить {детали} (комнаты, район, площадь, этаж и цена одной фразой) "
              "или по отдельности {комнаты}, {район}, {площадь}, {этаж}, {цена}, {объект} (заголовок): бот подставит данные объявления. Добавьте своё имя и название агентства.\nОтправьте 0, чтобы вернуть стандартный текст.",
        "uz": "Hozir egasiga shunday matn ketadi:\n\n<code>{current}</code>\n\n"
              "O‘z matningizni bitta xabar bilan yuboring. {детали} (xonalar, tuman, maydon, qavat va narx bitta iborada) "
              "yoki alohida {комнаты}, {район}, {площадь}, {этаж}, {цена}, {объект} (sarlavha) qo‘yish mumkin: bot e’lon ma’lumotlarini qo‘yadi. Ismingiz va agentlik nomini qo‘shing.\nStandart matnga qaytish uchun 0 yuboring.",
    },
    "om_edit_btn": {"ru": "✏️ Изменить", "uz": "✏️ O‘zgartirish"},
    "om_edit_ask": {
        "ru": "Нажмите на текст выше, он скопируется. Вставьте его в поле ввода, исправьте как вам нужно "
              "(добавьте или уберите что-то) и отправьте мне. Я верну готовый текст с кнопкой OLX.\n"
              "Чтобы менять текст для всех объявлений сразу, есть «✏️ Мой текст собственнику» в «Фильтрах».",
        "uz": "Yuqoridagi matnni bosing, u nusxalanadi. Uni yozish maydoniga qo‘ying, kerakli joyini tuzating "
              "(nimanidir qo‘shing yoki olib tashlang) va menga yuboring. Men OLX tugmasi bilan tayyor matnni qaytaraman.\n"
              "Barcha e’lonlar uchun matnni bir yo‘la o‘zgartirish uchun «Filtrlar»da «✏️ Egasiga mening matnim» bor.",
    },
    "om_edited": {"ru": "✉️ Ваш текст собственнику:", "uz": "✉️ Egasiga sizning matningiz:"},
    "om_tpl_long": {"ru": "Слишком длинно, до {n} символов.", "uz": "Juda uzun, {n} belgigacha."},
    "om_tpl_reset": {"ru": "Вернул стандартный текст.", "uz": "Standart matn qaytarildi."},
    "export_caption": {
        "ru": "Объявления за 7 дней по вашим фильтрам",
        "uz": "Filtrlaringiz bo‘yicha 7 kunlik e’lonlar",
    },
    # --- автопостинг ---
    "ap_title": {
        "ru": "📢 Автопостинг\nПришлите фото и описание объекта, и бот сделает пост на узбекском и русском и опубликует "
              "его в ваших каналах.\n\nКаналы: {channels}\nПодпись: {signature}",
        "uz": "📢 Avtopost\nObyekt rasmlari va tavsifini yuboring, bot o‘zbek va rus tilida post tayyorlab, kanallaringizga "
              "joylaydi.\n\nKanallar: {channels}\nImzo: {signature}",
    },
    "ap_none": {"ru": "не подключены", "uz": "ulanmagan"},
    "ap_no_sig": {"ru": "нет", "uz": "yo‘q"},
    "ap_new": {"ru": "➕ Новый объект", "uz": "➕ Yangi obyekt"},
    "ap_add_ch": {"ru": "🔗 Подключить канал", "uz": "🔗 Kanal ulash"},
    "ap_sig_btn": {"ru": "✍️ Подпись к постам", "uz": "✍️ Post imzosi"},
    "ap_del_ch": {"ru": "🗑 Отключить", "uz": "🗑 O‘chirish"},
    "ap_ch_ask": {
        "ru": "Как подключить канал или группу:\n1. Добавьте этого бота в канал администратором с правом «Публикация сообщений».\n"
              "2. Перешлите сюда любой пост из канала или пришлите его адрес, например @my_channel.",
        "uz": "Kanal yoki guruhni ulash:\n1. Ushbu botni kanalga «Xabarlarni joylash» huquqi bilan administrator qilib qo‘shing.\n"
              "2. Kanaldan istalgan postni shu yerga uzating yoki manzilini yuboring, masalan @my_channel.",
    },
    "ap_ch_ok": {"ru": "✅ Канал «{title}» подключён.", "uz": "✅ «{title}» kanali ulandi."},
    "ap_ch_not_found": {
        "ru": "Не нашёл канал. Перешлите пост именно из канала или пришлите адрес вида @my_channel.",
        "uz": "Kanal topilmadi. Postni aynan kanaldan uzating yoki @my_channel ko‘rinishidagi manzilni yuboring.",
    },
    "ap_ch_no_rights": {
        "ru": "Бот не может публиковать в этом канале. Сделайте его администратором с правом «Публикация сообщений» и попробуйте ещё раз.",
        "uz": "Bot bu kanalga joylay olmaydi. Uni «Xabarlarni joylash» huquqi bilan administrator qiling va qayta urinib ko‘ring.",
    },
    "ap_ch_removed": {"ru": "Канал отключён.", "uz": "Kanal o‘chirildi."},
    "ap_sig_ask": {
        "ru": "Пришлите подпись, которая будет внизу каждого поста. Например:\n📞 +998 90 123 45 67\n✈️ @agency_manager\n"
              "Отправьте 0, чтобы убрать подпись.",
        "uz": "Har bir post oxirida turadigan imzoni yuboring. Masalan:\n📞 +998 90 123 45 67\n✈️ @agency_manager\n"
              "Imzoni olib tashlash uchun 0 yuboring.",
    },
    "ap_collect": {
        "ru": "Пришлите фото объекта (до 10) и описание: район, ориентир, комнаты, площадь, этаж, ремонт, цена. "
              "Можно несколькими сообщениями и на любом языке. Когда всё отправите, нажмите «Готово».",
        "uz": "Obyekt rasmlarini (10 tagacha) va tavsifini yuboring: tuman, mo‘ljal, xonalar, maydon, qavat, ta’mir, narx. "
              "Bir nechta xabar bilan va istalgan tilda yozish mumkin. Hammasini yuborgach, «Tayyor» tugmasini bosing.",
    },
    "ap_got": {"ru": "Принял. Пришлите ещё или нажмите «Готово».", "uz": "Qabul qildim. Yana yuboring yoki «Tayyor»ni bosing."},
    "ap_ready": {"ru": "✅ Готово", "uz": "✅ Tayyor"},
    "ap_cancel": {"ru": "❌ Отмена", "uz": "❌ Bekor qilish"},
    "ap_cancelled": {"ru": "Отменено.", "uz": "Bekor qilindi."},
    "ap_need_text": {
        "ru": "Нужно описание объекта: район, комнаты, площадь, цена. Пришлите его текстом.",
        "uz": "Obyekt tavsifi kerak: tuman, xonalar, maydon, narx. Uni matn bilan yuboring.",
    },
    "ap_writing": {"ru": "✍️ Пишу пост, это займёт до минуты…", "uz": "✍️ Post yozyapman, bir daqiqagacha vaqt oladi…"},
    "ap_plain": {
        "ru": "Не получилось оформить пост автоматически, поэтому в посте ваш текст как есть. Его можно изменить.",
        "uz": "Postni avtomatik tayyorlab bo‘lmadi, shuning uchun postda matningiz o‘zgarishsiz. Uni o‘zgartirish mumkin.",
    },
    "ap_preview": {"ru": "👆 Так будет выглядеть пост.", "uz": "👆 Post shunday ko‘rinadi."},
    "ap_publish": {"ru": "📢 Опубликовать", "uz": "📢 Joylash"},
    "ap_edit": {"ru": "✏️ Изменить текст", "uz": "✏️ Matnni o‘zgartirish"},
    "ap_edit_ask": {
        "ru": "Нажмите на текст поста выше, чтобы скопировать, исправьте и пришлите мне целиком.",
        "uz": "Nusxalash uchun yuqoridagi post matnini bosing, tuzating va menga to‘liq yuboring.",
    },
    "ap_no_channels": {
        "ru": "Каналы ещё не подключены. Подключите канал, и пост можно будет опубликовать.",
        "uz": "Kanallar hali ulanmagan. Kanalni ulang, shunda postni joylash mumkin bo‘ladi.",
    },
    "ap_done": {"ru": "✅ Опубликовано: {ok}", "uz": "✅ Joylandi: {ok}"},
    "ap_failed": {"ru": "❌ Не получилось: {bad}. Проверьте, что бот всё ещё администратор.",
                  "uz": "❌ Bo‘lmadi: {bad}. Bot hali ham administrator ekanini tekshiring."},
    "apo_btn": {"ru": "📢 В мой канал", "uz": "📢 Kanalimga"},
    "apo_ask": {
        "ru": "Хозяин согласен, чтобы вы выложили его объект в своём канале? Публикуйте только с его согласия.",
        "uz": "Uy egasi obyektini kanalingizga joylashingizga rozimi? Faqat uning roziligi bilan joylang.",
    },
    "apo_yes": {"ru": "✅ Да, согласен", "uz": "✅ Ha, rozi"},
    "apo_no": {"ru": "❌ Пока нет", "uz": "❌ Hozircha yo‘q"},
    "apo_no_text": {
        "ru": "Хорошо. Сначала договоритесь с хозяином (кнопка «✉️ Собственнику» даст готовый текст), потом нажмите «📢 В мой канал» ещё раз.",
        "uz": "Yaxshi. Avval uy egasi bilan kelishing («✉️ Egasiga» tugmasi tayyor matn beradi), keyin «📢 Kanalimga»ni yana bosing.",
    },
    "ap_expired": {"ru": "Черновик не найден, начните заново: «➕ Новый объект».",
                   "uz": "Qoralama topilmadi, qaytadan boshlang: «➕ Yangi obyekt»."},
    # --- тарифы и оплата ---
    "level_lite": {"ru": "Лайт", "uz": "Layt"},
    "level_standard": {"ru": "Стандарт", "uz": "Standart"},
    "level_pro": {"ru": "Pro", "uz": "Pro"},
    "level_trial": {"ru": "пробный период", "uz": "sinov muddati"},
    "tariff_title": {
        "ru": "<b>Тарифы Makon Radar</b>, оплата за {days} дней:\n\n"
              "🔹 <b>Лайт — {lite} сум</b>\n{lite_seats}. До 3 районов, подборка новых объявлений раз в час.\n\n"
              "🔸 <b>Стандарт — {standard} сум</b>\n{standard_seats}. Все районы, новые объявления сразу, проверка каждые 10 минут.\n\n"
              "⭐ <b>Pro — {pro} сум</b>\n{pro_seats}. Всё из Стандарта, плюс пометка «ниже рынка» и без повторных объявлений одного объекта.\n\n"
              "Цена за всё агентство. Дополнительный сотрудник сверх тарифа — по договорённости.\n\n"
              "{current}Выберите тариф:",
        "uz": "<b>Makon Radar tariflari</b>, {days} kunlik to‘lov:\n\n"
              "🔹 <b>Layt — {lite} so‘m</b>\n{lite_seats}. 3 tagacha tuman, yangi e’lonlar to‘plami soatiga bir marta.\n\n"
              "🔸 <b>Standart — {standard} so‘m</b>\n{standard_seats}. Barcha tumanlar, yangi e’lonlar darhol, har 10 daqiqada tekshiruv.\n\n"
              "⭐ <b>Pro — {pro} so‘m</b>\n{pro_seats}. Standartdagi hammasi, bundan tashqari «bozordan arzon» belgisi va bitta obyektning takroriy e’lonlarisiz.\n\n"
              "Narx butun agentlik uchun. Tarifdan tashqari qo‘shimcha xodim — kelishuv asosida.\n\n"
              "{current}Tarifni tanlang:",
    },
    "tariff_current": {"ru": "Сейчас у вас: {level}, до {date}.\n\n", "uz": "Hozir sizda: {level}, {date} gacha.\n\n"},
    "tariff_btn": {"ru": "{level} — {amount} сум", "uz": "{level} — {amount} so‘m"},
    "choose_tariff_btn": {"ru": "💳 Выбрать тариф", "uz": "💳 Tarifni tanlash"},
    "extend_btn": {"ru": "💳 Продлить", "uz": "💳 Uzaytirish"},
    "pay_info": {
        "ru": "Тариф <b>{level}</b>: {amount} сум за {days} дней.\n\n"
              "Переведите <b>{amount} сум</b> на карту HUMO:\n<code>{card}</code>{owner}\n\n"
              "После перевода нажмите «Я оплатил». Мы проверим поступление и включим тариф, обычно в течение часа.",
        "uz": "<b>{level}</b> tarifi: {days} kun uchun {amount} so‘m.\n\n"
              "<b>{amount} so‘m</b>ni HUMO kartasiga o‘tkazing:\n<code>{card}</code>{owner}\n\n"
              "O‘tkazgandan so‘ng «To‘ladim» tugmasini bosing. Tushumni tekshirib, tarifni yoqamiz, odatda bir soat ichida.",
    },
    "paid_btn": {"ru": "✅ Я оплатил", "uz": "✅ To‘ladim"},
    "click_btn": {"ru": "💙 Оплатить через Click", "uz": "💙 Click orqali to‘lash"},
    "click_info": {
        "ru": "\n\nИли через Click: нажмите кнопку «Оплатить через Click» и введите сумму <b>{amount} сум</b>, потом тоже нажмите «Я оплатил».",
        "uz": "\n\nYoki Click orqali: «Click orqali to‘lash» tugmasini bosing va <b>{amount} so‘m</b> summasini kiriting, so‘ng «To‘ladim» tugmasini bosing.",
    },
    "click_ussd": {
        "ru": "\nБез интернета: наберите <code>{ussd}</code>",
        "uz": "\nInternetsiz: <code>{ussd}</code> ni tering",
    },
    "other_tariff_btn": {"ru": "⬅️ Другой тариф", "uz": "⬅️ Boshqa tarif"},
    "pay_sent": {
        "ru": "Спасибо! Проверяем оплату. Как только подтвердим, я напишу и включу тариф.",
        "uz": "Rahmat! To‘lovni tekshiryapmiz. Tasdiqlashimiz bilan yozaman va tarifni yoqaman.",
    },
    "pay_confirmed": {
        "ru": "Оплата подтверждена ✅ Тариф {level} включён до {date} включительно.",
        "uz": "To‘lov tasdiqlandi ✅ {level} tarifi {date} gacha (shu kun ham kiradi) yoqildi.",
    },
    "pay_confirmed_lite": {
        "ru": "\n\nНа тарифе Лайт выберите от 1 до 3 районов: «⚙️ Фильтры» → «Районы». Подборка будет приходить раз в час.",
        "uz": "\n\nLayt tarifida 1 tadan 3 tagacha tuman tanlang: «⚙️ Filtrlar» → «Tumanlar». To‘plam soatiga bir marta keladi.",
    },
    "pay_rejected": {
        "ru": "Мы не нашли ваш перевод. Если вы уже оплатили, напишите нам{contact}.",
        "uz": "O‘tkazmangizni topmadik. Agar to‘lagan bo‘lsangiz, bizga yozing{contact}.",
    },
    "lite_max": {
        "ru": "На тарифе Лайт можно выбрать до 3 районов. Больше районов — на тарифе Стандарт («💳 Тариф»).",
        "uz": "Layt tarifida 3 tagacha tuman tanlash mumkin. Ko‘proq tuman — Standart tarifida («💳 Tarif»).",
    },
    "lite_need_district": {
        "ru": "На тарифе Лайт выберите от 1 до 3 районов или городов, иначе подборка не придёт.",
        "uz": "Layt tarifida 1 tadan 3 tagacha tuman yoki shahar tanlang, aks holda to‘plam kelmaydi.",
    },
    "digest_head": {"ru": "🕐 Новые объявления за час: {n}", "uz": "🕐 So‘nggi bir soatdagi yangi e’lonlar: {n}"},
    "digest_more": {
        "ru": "…и ещё {n}. Все объявления есть в «📊 Выгрузка в Excel».",
        "uz": "…yana {n} ta. Barcha e’lonlar «📊 Excelga yuklash» bo‘limida.",
    },
    "below_market": {
        "ru": "🔥 Ниже рынка на {pct}% (по цене за м² в этом районе)",
        "uz": "🔥 Bozordan {pct}% arzon (shu tumandagi 1 m² narxi bo‘yicha)",
    },
    "access_soon": {
        "ru": "{date} заканчивается ваш доступ к Makon Radar. Чтобы объявления приходили без перерыва, продлите тариф 👇",
        "uz": "{date} kuni Makon Radar’dan foydalanish muddati tugaydi. E’lonlar uzilishsiz kelishi uchun tarifni uzaytiring 👇",
    },
}


def t(key: str, lang: str) -> str:
    return T[key].get(lang) or T[key]["ru"]


def district_name(key: str, lang: str) -> str:
    ru, uz = CITIES[key] if key in CITIES else DISTRICTS[key][:2]
    return uz if lang == "uz" else ru


# Команды для кнопки «Меню» слева от поля ввода
COMMANDS = {
    "ru": [("menu", "Показать меню"), ("filters", "Фильтры"), ("latest", "Последние объявления"),
           ("export", "Выгрузка в Excel"), ("pause", "Пауза / включить рассылку"), ("team", "Моя команда"),
           ("lang", "Язык"), ("tariff", "Тариф и оплата"), ("post", "Автопостинг в канал"),
           ("start", "Начать заново")],
    "uz": [("menu", "Menyuni ko‘rsatish"), ("filters", "Filtrlar"), ("latest", "So‘nggi e’lonlar"),
           ("export", "Excelga yuklash"), ("pause", "To‘xtatish / yoqish"), ("team", "Jamoam"), ("lang", "Til"),
           ("tariff", "Tarif va to‘lov"), ("post", "Kanalga avtopost"),
           ("start", "Qaytadan boshlash")],
}

"""Регионы и города OLX.uz (сверено с olx.uz 2026-12-26, api/v1/geo-encoder/regions).

Ташкент — отдельное место с районами (i18n.DISTRICTS). В остальных регионах вместо районов города:
в filters["districts"] и listings.district они хранятся ключом "c<id города на OLX>".
"""

DEFAULT_REGION = "tashkent"

# ключ -> (region_id на OLX, название ru, название uz, [(id города, ru, uz)]), центр первым
REGIONS = {
    "tashkent": (5, "Ташкент", "Toshkent", []),
    "tashobl": (5, "Ташкентская область", "Toshkent viloyati", [
        (90, "Чирчик", "Chirchiq"),
        (73, "Аккурган", "Oqqo‘rg‘on"),
        (74, "Алмалык", "Olmaliq"),
        (75, "Ангрен", "Angren"),
        (76, "Ахангаран", "Ohangaron"),
        (77, "Бекабад", "Bekobod"),
        (316, "Большой Чимган", "Katta Chimyon"),
        (78, "Бука", "Bo‘ka"),
        (79, "Газалкент", "G‘azalkent"),
        (80, "Гульбахор", "Gulbahor"),
        (324, "Дурмень", "Do‘rmon"),
        (81, "Дустабад", "Do‘stobod"),
        (326, "Зангиата", "Zangiota"),
        (82, "Зафар", "Zafar"),
        (318, "Искандар", "Iskandar"),
        (83, "Келес", "Keles"),
        (84, "Кибрай", "Qibray"),
        (328, "Коксарай", "Ko‘ksaroy"),
        (85, "Красногорск", "Krasnogorsk"),
        (330, "Назарбек", "Nazarbek"),
        (88, "Нурафшан (Тойтепа)", "Nurafshon (To‘ytepa)"),
        (86, "Паркент", "Parkent"),
        (87, "Пскент", "Piskent"),
        (320, "Ходжикент", "Xo‘jakent"),
        (322, "Чарвак", "Chorvoq"),
        (89, "Чиназ", "Chinoz"),
        (91, "Эшангузар", "Eshonguzar"),
        (92, "Янгибазар", "Yangibozor"),
        (93, "Янгиюль", "Yangiyo‘l"),
    ]),
    "samarkand": (33, "Самарканд и область", "Samarqand viloyati", [
        (161, "Самарканд", "Samarqand"),
        (162, "Акташ", "Oqtosh"),
        (163, "Булунгур", "Bulung‘ur"),
        (278, "Гузалкент", "Go‘zalkent"),
        (280, "Гюлабад", "Gulobod"),
        (274, "Дарбанд", "Darband"),
        (164, "Джамбай", "Jomboy"),
        (165, "Джума", "Juma"),
        (166, "Зиадин", "Ziyodin"),
        (167, "Иштыхан", "Ishtixon"),
        (168, "Каттакурган", "Kattaqo‘rg‘on"),
        (272, "Кушрабад", "Qo‘shrabot"),
        (268, "Лаиш", "Loyish"),
        (169, "Нурабад", "Nurobod"),
        (276, "Пайарык", "Payariq"),
        (270, "Пайшанба", "Payshanba"),
        (282, "Тайлак", "Tayloq"),
        (170, "Ургут", "Urgut"),
        (171, "Чилек", "Chelak"),
    ]),
    "bukhara": (27, "Бухара и область", "Buxoro viloyati", [
        (104, "Бухара", "Buxoro"),
        (105, "Алат", "Olot"),
        (106, "Вабкент", "Vobkent"),
        (107, "Газли", "Gazli"),
        (108, "Галаасия", "Galaosiyo"),
        (109, "Гиждуван", "G‘ijduvon"),
        (218, "Жондор", "Jondor"),
        (110, "Каган", "Kogon"),
        (111, "Каракуль", "Qorako‘l"),
        (220, "Караулбазар", "Qorovulbozor"),
        (112, "Ромитан", "Romitan"),
        (113, "Шафиркан", "Shofirkon"),
    ]),
    "navoi": (30, "Навои и область", "Navoiy viloyati", [
        (147, "Навои", "Navoiy"),
        (258, "Бешрабат", "Beshrabot"),
        (148, "Зарафшан", "Zarafshon"),
        (256, "Канимех", "Konimex"),
        (254, "Кармана", "Karmana"),
        (149, "Кызылтепа", "Qiziltepa"),
        (150, "Нурата", "Nurota"),
        (260, "Тамдыбулак", "Tomdibuloq"),
        (151, "Учкудук", "Uchquduq"),
        (152, "Янгирабат", "Yangirabot"),
    ]),
    "andijan": (6, "Андижан и область", "Andijon viloyati", [
        (94, "Андижан", "Andijon"),
        (216, "Акалтын", "Oqoltin"),
        (204, "Алтынкуль", "Oltinko‘l"),
        (95, "Асака", "Asaka"),
        (96, "Ахунбабаев", "Oxunboboyev"),
        (206, "Балыкчи", "Baliqchi"),
        (210, "Боз", "Bo‘z"),
        (208, "Булакбаши", "Buloqboshi"),
        (212, "Карасу", "Qorasuv"),
        (202, "Куйганъяр", "Kuyganyor"),
        (98, "Кургантепа", "Qo‘rg‘ontepa"),
        (214, "Мархамат", "Marhamat"),
        (100, "Пайтуг", "Poytug‘"),
        (99, "Пахтаабад", "Paxtaobod"),
        (101, "Ханабад", "Xonobod"),
        (102, "Ходжаабад", "Xo‘jaobod"),
        (103, "Шахрихан", "Shahrixon"),
    ]),
    "fergana": (36, "Фергана и область", "Farg‘ona viloyati", [
        (187, "Фергана", "Farg‘ona"),
        (348, "Алтыарык", "Oltiariq"),
        (350, "Багдад", "Bag‘dod"),
        (188, "Бешарык", "Beshariq"),
        (366, "Вуадиль", "Vodil"),
        (354, "Дангара", "Dang‘ara"),
        (189, "Коканд", "Qo‘qon"),
        (190, "Кува", "Quva"),
        (191, "Кувасай", "Quvasoy"),
        (356, "Лангар", "Langar"),
        (192, "Маргилан", "Marg‘ilon"),
        (368, "Навбахор", "Navbahor"),
        (358, "Раван", "Ravon"),
        (193, "Риштан", "Rishton"),
        (360, "Ташлак", "Toshloq"),
        (362, "Учкуприк", "Uchko‘prik"),
        (194, "Хамза", "Hamza"),
        (370, "Шахимардан", "Shohimardon"),
        (372, "Язъяван", "Yozyovon"),
        (364, "Яйпан", "Yaypan"),
        (374, "Янги Маргилан", "Yangi Marg‘ilon"),
        (352, "Янгикурган", "Yangiqo‘rg‘on"),
    ]),
    "namangan": (31, "Наманган и область", "Namangan viloyati", [
        (153, "Наманган", "Namangan"),
        (262, "Джумашуй", "Jomasho‘y"),
        (154, "Касансай", "Kosonsoy"),
        (155, "Пап", "Pop"),
        (264, "Ташбулак", "Toshbuloq"),
        (156, "Туракурган", "To‘raqo‘rg‘on"),
        (157, "Учкурган", "Uchqo‘rg‘on"),
        (160, "Хаккулабад", "Haqqulobod"),
        (158, "Чартак", "Chortoq"),
        (266, "Челак", "Chelak"),
        (159, "Чуст", "Chust"),
    ]),
    "jizzakh": (28, "Джизак и область", "Jizzax viloyati", [
        (114, "Джизак", "Jizzax"),
        (224, "Айдаркуль", "Aydarko‘l"),
        (238, "Баландчакир", "Balandchaqir"),
        (115, "Гагарин", "Gagarin"),
        (116, "Галлаарал", "G‘allaorol"),
        (222, "Голиблар", "G‘oliblar"),
        (117, "Даштобод", "Dashtobod"),
        (118, "Дустлик", "Do‘stlik"),
        (230, "Заамин", "Zomin"),
        (232, "Зарбдар", "Zarbdor"),
        (234, "Зафарабад", "Zafarobod"),
        (119, "Марджанбулак", "Marjonbuloq"),
        (120, "Пахтакор", "Paxtakor"),
        (226, "Усмат", "O‘smat"),
        (228, "Учтепа", "Uchtepa"),
        (236, "Янгикишлак", "Yangiqishloq"),
    ]),
    "syrdarya": (35, "Гулистан, Сырдарья", "Guliston, Sirdaryo", [
        (182, "Гулистан", "Guliston"),
        (183, "Бахт", "Baxt"),
        (302, "Баяут", "Boyovut"),
        (304, "Навруз", "Navro‘z"),
        (308, "Сайхун", "Sayxun"),
        (300, "Сардоба", "Sardoba"),
        (184, "Сырдарья", "Sirdaryo"),
        (306, "Теренозек", "Terenozak"),
        (312, "Хаваст", "Xovos"),
        (185, "Ширин", "Shirin"),
        (186, "Янгиер", "Yangiyer"),
    ]),
    "kashkadarya": (29, "Карши, Кашкадарья", "Qarshi, Qashqadaryo", [
        (132, "Карши", "Qarshi"),
        (133, "Бешкент", "Beshkent"),
        (134, "Гузар", "G‘uzor"),
        (135, "Дехканабад", "Dehqonobod"),
        (136, "Камаши", "Qamashi"),
        (240, "Карашина", "Qorashina"),
        (137, "Касан", "Koson"),
        (138, "Касби", "Kasbi"),
        (139, "Китаб", "Kitob"),
        (141, "Мубарек", "Muborak"),
        (242, "Муглан", "Mug‘lon"),
        (143, "Талимарджан", "Talimarjon"),
        (144, "Чиракчи", "Chiroqchi"),
        (145, "Шахрисабз", "Shahrisabz"),
        (146, "Яккабаг", "Yakkabog‘"),
        (140, "Янги Миришкор", "Yangi Mirishkor"),
        (142, "Янги-Нишан", "Yangi Nishon"),
    ]),
    "surkhandarya": (34, "Термез, Сурхандарья", "Termiz, Surxondaryo", [
        (172, "Термез", "Termiz"),
        (284, "Ангор", "Angor"),
        (173, "Байсун", "Boysun"),
        (288, "Бандихон", "Bandixon"),
        (174, "Денау", "Denov"),
        (175, "Джаркурган", "Jarqo‘rg‘on"),
        (286, "Карлук", "Qarluq"),
        (176, "Кизирик", "Qiziriq"),
        (177, "Кумкурган", "Qumqo‘rg‘on"),
        (178, "Музрабад", "Muzrabot"),
        (294, "Сариасия", "Sariosiyo"),
        (290, "Сарык", "Sariq"),
        (298, "Узун", "Uzun"),
        (296, "Учкызыл", "Uchqizil"),
        (292, "Халкабад", "Xalqobod"),
        (179, "Шаргунь", "Sharg‘un"),
        (180, "Шерабад", "Sherobod"),
        (181, "Шурчи", "Sho‘rchi"),
    ]),
    "khorezm": (37, "Ургенч, Хорезм", "Urganch, Xorazm", [
        (195, "Ургенч", "Urganch"),
        (196, "Багат", "Bog‘ot"),
        (197, "Гурлен", "Gurlan"),
        (378, "Караул", "Qorovul"),
        (376, "Кошкупыр", "Qo‘shko‘pir"),
        (198, "Питнак", "Pitnak"),
        (382, "Хазарасп", "Hazorasp"),
        (199, "Ханка", "Xonqa"),
        (200, "Хива", "Xiva"),
        (380, "Чалыш", "Cholish"),
        (384, "Шават", "Shovot"),
        (386, "Янгиарык", "Yangiariq"),
    ]),
    "karakalpakstan": (32, "Нукус, Каракалпакстан", "Nukus, Qoraqalpog‘iston", [
        (121, "Нукус", "Nukus"),
        (250, "Акмангит", "Oqmang‘it"),
        (122, "Беруни", "Beruniy"),
        (123, "Бустан", "Bo‘ston"),
        (248, "Канлыкуль", "Qanliko‘l"),
        (244, "Караузяк", "Qorao‘zak"),
        (246, "Кегейли", "Kegeyli"),
        (124, "Кунград", "Qo‘ng‘irot"),
        (125, "Мангит", "Mang‘it"),
        (126, "Муйнак", "Mo‘ynoq"),
        (127, "Тахиаташ", "Taxiatosh"),
        (252, "Тахтакупыр", "Taxtako‘pir"),
        (128, "Турткуль", "To‘rtko‘l"),
        (129, "Ходжейли", "Xo‘jayli"),
        (130, "Чимбай", "Chimboy"),
        (131, "Шуманай", "Shumanay"),
    ]),
}

# Один и тот же город заведён на OLX дважды: лишний id -> основной
CITY_ALIASES = {310: 184, 314: 186}

TASHKENT_CITY_ID = 4

# Что агент может выбрать: места, где OLX живой (замер 26.12.2026: от 1000 объявлений о недвижимости
# и от 400 квартир на регион). Не предлагаем и не собираем Андижан, Наманган, Джизак, Сырдарью,
# Сурхандарью и Каракалпакстан: объявлений там мало. Чтобы включить регион, добавьте его ключ сюда.
OFFERED = ("tashkent", "tashobl", "samarkand", "bukhara", "navoi", "fergana", "kashkadarya", "khorezm")

CITIES = {f"c{cid}": (ru, uz) for _, _, _, cities in REGIONS.values() for cid, ru, uz in cities}


def region_name(key: str, lang: str) -> str:
    _, ru, uz, _ = REGIONS.get(key) or REGIONS[DEFAULT_REGION]
    return uz if lang == "uz" else ru


def city_keys(region: str) -> list[str]:
    return [f"c{cid}" for cid, _, _ in REGIONS[region][3]]


def city_key(city_id) -> str | None:
    """Ключ города по id из объявления. None — города нет в списке (OLX добавил новый)."""
    key = f"c{CITY_ALIASES.get(city_id, city_id)}"
    return key if key in CITIES else None


def user_region(filters: dict) -> str:
    """Регион агента. У тех, кто подключился до появления регионов, это Ташкент."""
    region = filters.get("region")
    return region if region in OFFERED else DEFAULT_REGION

#!/usr/bin/env python3
"""Генератор статических страниц Novo Tours (только стандартная библиотека).

Запуск из корня репозитория:  python3 tools/build.py
Читает  data/countries/*.json, data/blog/*.json, data/tours.json, data/new-year.json, data/reviews.json (необязательно)
Пишет   index.html, hot-tours.html, new-year.html, countries/, blog/, favorites/, 404.html, sitemap.xml, robots.txt, static/data/index.json
Результат коммитится в репозиторий, поэтому GitHub Pages работает без сборки.
Новая страна = новый JSON-файл в data/countries/ (схема: data/README.md). Код менять не нужно.
"""
import json, glob, os, html, datetime, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
import hashlib


def _asset_version():
    h = hashlib.sha1()
    for f in ("static/css/nova.css", "static/js/nova.js"):
        h.update(open(f, "rb").read())
    return h.hexdigest()[:8]


ASSET_V = _asset_version()
FAV_V = hashlib.sha1(b"".join(open(f, "rb").read() for f in ("favicon.ico", "static/img/favicon-32.png", "static/img/favicon-192.png", "static/img/apple-touch-icon.png"))).hexdigest()[:8]
HERO_PRELOAD = ('<link rel="preload" as="image" href="/static/img/hero-wide.webp" type="image/webp" media="(min-width:701px)" fetchpriority="high">'
                '<link rel="preload" as="image" href="/static/img/hero-wide-m.webp" type="image/webp" media="(max-width:700px)" fetchpriority="high">')

import legal_texts

LEGAL = json.load(open("data/legal.json", encoding="utf-8"))
BASE = "https://novotours.ru"
TODAY = datetime.date(2026, 11, 25).isoformat()
SITE = "Novo Tours"

CONTS = ["Азия", "Европа", "Африка", "Ближний Восток", "Северная Америка", "Южная Америка", "Океания"]
TYPES = {"beach": "Пляжный отдых", "culture": "Культура и история", "city": "Города", "nature": "Природа и активный отдых",
         "family": "Семейный отдых", "gastro": "Гастрономия", "romantic": "Романтика"}
BUD = {1: "Бюджетно", 2: "Средний бюджет", 3: "Выше среднего", 4: "Премиум"}
SEASONS = [("Зима", [12, 1, 2]), ("Весна", [3, 4, 5]), ("Лето", [6, 7, 8]), ("Осень", [9, 10, 11])]

e = lambda s: html.escape(str(s), quote=True)


def load(pattern):
    out = []
    for f in sorted(glob.glob(pattern)):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        d["_file"] = f
        out.append(d)
    return out


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def img_tag(name, alt, cls="", lazy=True, w=None, h=None):
    """<picture> с WebP, если рядом лежит .webp."""
    base = os.path.splitext(name)[0]
    size = f' width="{w}" height="{h}"' if w and h else ""
    ld = ' loading="lazy" decoding="async"' if lazy else ""
    c = f' class="{cls}"' if cls else ""
    tag = f'<img src="/static/img/{name}" alt="{e(alt)}"{c}{ld}{size}>'
    if os.path.exists(f"static/img/{base}.webp"):
        return f'<picture><source type="image/webp" srcset="/static/img/{base}.webp">{tag}</picture>'
    return tag


ICONS = {
    "heart": '<svg viewBox="0 0 24 24"><path d="M12 21s-8-5.2-8-11a4.5 4.5 0 018-2.8A4.5 4.5 0 0120 10c0 5.8-8 11-8 11z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    "tg": '<svg viewBox="0 0 24 24"><path d="M21 4L3 11l6 2 2 6 3-4 5 4z"/></svg>',
    "phone": '<svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-2 1a11 11 0 005 5l1-2 5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z"/></svg>',
    "mail": '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg>',
    "chat": '<svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg>',
    "check": '<svg viewBox="0 0 24 24"><path d="M5 13l4 4L19 7"/></svg>',
    "card": '<svg viewBox="0 0 24 24"><rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10h18"/></svg>',
    "user": '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 15-5 16 0"/></svg>',
    "map": '<svg viewBox="0 0 24 24"><path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/></svg>',
    "clock": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "plane": '<svg viewBox="0 0 24 24"><path d="M2 14l20-8-8 16-2-7z"/></svg>',
}
ic = lambda n, c="nv-ico": ICONS[n].replace("<svg ", f'<svg class="{c}" aria-hidden="true" ', 1)

NAV = [("/countries/", "Страны"), ("/hot-tours.html", "Горящие туры"), ("/russia/", "Экскурсии"), ("/blog/", "Журнал"), ("/new-year.html", "Новый год"),
       ("/favorites/", "Избранное"), ("/about/", "О нас"), ("/#contacts", "Контакты")]


def header(active=""):
    links = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{t}</a>' for h, t in NAV)
    return (f'<a class="nv-skip" href="#main">К содержанию</a><header class="nv-header"><div class="nv-wrap">'
            f'<a class="nv-brand" href="/" aria-label="Novo Tours — главная"><picture><source type="image/webp" srcset="/static/img/logo-icon.webp"><img src="/static/img/logo-icon.png" alt="" width="62" height="42"></picture><b>Novo<i>Tours</i></b></a>'
            f'<button class="nv-burger" aria-label="Меню" aria-expanded="false">{ic("menu", "")}</button>'
            f'<nav class="nv-nav" aria-label="Основная навигация">{links}<a class="nv-cta" href="#" data-nv-book="Подбор тура">Подобрать тур</a></nav></div></header>')


def footer(countries):
    cl = "".join(f'<li><a href="/countries/{c["slug"]}/">{e(c["name"])}</a></li>' for c in countries[:8])
    cl2 = "".join(f'<li><a href="/countries/{c["slug"]}/">{e(c["name"])}</a></li>' for c in countries[8:])
    return f'''<footer class="nv-footer" id="contacts"><div class="nv-wrap">
<div class="nv-fcols"><div><a class="nv-brand" href="/" aria-label="Novo Tours — главная"><picture><source type="image/webp" srcset="/static/img/logo-icon.webp"><img src="/static/img/logo-icon.png" alt="" width="62" height="42" loading="lazy"></picture><b>Novo<i>Tours</i></b></a>
<p>Туры из Санкт-Петербурга, экскурсии по России и индивидуальные маршруты. Discover the World.</p>
<p>г. Новоселье, ул. Невская, 15к1<br>Ежедневно 9:00–21:00 · <a href="https://yandex.ru/maps/?text=%D0%9D%D0%BE%D0%B2%D0%BE%D1%81%D0%B5%D0%BB%D1%8C%D0%B5%2C%20%D0%9D%D0%B5%D0%B2%D1%81%D0%BA%D0%B0%D1%8F%2015%D0%BA1" target="_blank" rel="noopener">на карте</a></p></div>
<div><details class="nv-fcountries"><summary>Страны</summary><ul>{cl}{cl2}<li><a href="/countries/"><b>Все страны →</b></a></li></ul></details></div>
<div><h4>Разделы</h4><ul><li><a href="/blog/">Novo Travel Journal</a></li><li><a href="/#tours">Горящие туры</a></li><li><a href="/hot-tours.html">Подборка горящих</a></li><li><a href="/new-year.html">Новый год</a></li><li><a href="/favorites/">Избранное</a></li><li><a href="/excursions/">Экскурсии с гидом</a></li><li><a href="/russia/">Экскурсии по СПб и области</a></li><li><a href="/about/">О нас</a></li><li><a href="/privacy/">Политика обработки ПДн</a></li><li><a href="/consent/">Согласие на обработку ПДн</a></li><li><a href="#" data-ck-open>Настройки cookie</a></li></ul></div></div>
<div class="nv-ct"><a href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">{ic("chat", "")}ИИ-менеджер</a><a href="https://max.ru/u/f9LHodD0cOJ_UcgmDh1PoygO82yH6kYgnsktMBOxpq2aJs4omzDmRsvX6pQ" target="_blank" rel="noopener" data-g="max">{ic("chat", "")}Max</a><a href="mailto:Nowotours@gmail.com" data-g="mail">{ic("mail", "")}Nowotours@gmail.com</a></div>
<p class="nv-src nv-req" style="color:#8fb3bb">{legal_texts.requisites_html(LEGAL)}</p>
<p class="nv-src" style="color:#8fb3bb">© 2026 Novo Tours. Цены и условия туров указаны ориентировочно и подтверждаются менеджером перед оплатой.</p></div></footer>
<div class="nv-mb"><button data-nv-book="Подбор тура">Подобрать тур</button><a href="https://t.me/Novotoursaibot" target="_blank" rel="noopener">ИИ-менеджер</a></div>'''


def dialogs():
    opts = "".join(f"<option>{o}</option>" for o in ["Не важно", "3–5 ночей", "6–8 ночей", "9–11 ночей", "12–14 ночей", "15+ ночей"])
    return f'''<dialog id="nvbk"><button class="x" onclick="nvbk.close()" aria-label="Закрыть">×</button>
<form autocomplete="on"><h3>Заявка на подбор тура</h3>
<div><label for="nb-t">Страна или тур</label><input class="ym-disable-keys" id="nb-t" name="tour" placeholder="Например, Турция"></div>
<div class="g2"><div><label for="nb-f">Город вылета</label><input class="ym-disable-keys" id="nb-f" name="from" value="Санкт-Петербург"></div><div><label for="nb-p">Туристов</label><input class="ym-disable-keys" id="nb-p" name="pax" value="2"></div></div>
<div class="g2"><div><label for="nb-d">Желаемые даты</label><input class="ym-disable-keys" id="nb-d" name="dates" placeholder="8–15 марта"></div><div><label for="nb-u">Продолжительность</label><select id="nb-u" name="dur">{opts}</select></div></div>
<div><label for="nb-b">Бюджет, ₽</label><input class="ym-disable-keys" id="nb-b" name="budget" placeholder="например, до 150 000"></div>
<div><label for="nb-n">Ваше имя *</label><input class="ym-disable-keys" id="nb-n" name="name" required autocomplete="name"></div>
<div><label for="nb-ph">Телефон *</label><input class="ym-disable-keys" id="nb-ph" name="phone" type="tel" required autocomplete="tel" inputmode="tel" placeholder="+7"></div>
<div><label for="nb-c">Комментарий</label><textarea class="ym-disable-keys" id="nb-c" name="comment" rows="2"></textarea></div>
<input class="hp" name="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label class="ck"><input type="checkbox" name="agree" required><span>Даю <a href="/consent/" target="_blank" rel="noopener">согласие на обработку персональных данных</a></span></label>
<p class="nv-src" style="margin:0 0 10px">Ознакомлен(а) с <a href="/privacy/" target="_blank" rel="noopener">Политикой обработки персональных данных</a>.</p>
<button class="btn" type="submit">Отправить заявку</button></form>
<div class="ok"><h3>Спасибо!</h3><p class="okt">Заявка принята. Мы свяжемся с вами с 9:00 до 21:00.</p><button class="btn s" onclick="nvbk.close()">Закрыть</button></div></dialog>'''



METRIKA = open("templates/_metrika.html", encoding="utf-8").read().replace("__NEEDS_CONSENT__", "true" if LEGAL.get("metrika_needs_consent", True) else "false")


def page(title, desc, path, body, countries, *, og="/static/img/og-banner.jpg", jsonld=None, active="", head="", extra_dialogs=True, noindex=False, og_type="website"):
    url = BASE + path
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False, separators=(",", ":"))}</script>' for j in (jsonld or []))
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    canonical = "" if noindex else f'<link rel="canonical" href="{url}">'  # у noindex-страниц (404, избранное) canonical не нужен
    return f'''<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">{robots}
{canonical}
<meta property="og:site_name" content="{SITE}"><meta property="og:type" content="{og_type}"><meta property="og:locale" content="ru_RU">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}{og}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#00293b"><link rel="icon" href="/favicon.ico?v={FAV_V}" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="/static/img/favicon-32.png?v={FAV_V}"><link rel="icon" type="image/png" sizes="192x192" href="/static/img/favicon-192.png?v={FAV_V}"><link rel="apple-touch-icon" href="/static/img/apple-touch-icon.png?v={FAV_V}"><script>document.documentElement.className+=" js"</script>
<link rel="stylesheet" href="/static/css/nova.css?v={ASSET_V}">{head}{ld}{METRIKA}</head>
<body>{header(active)}<main id="main">{body}</main>{footer(countries)}{dialogs() if extra_dialogs else ""}{cookie_banner()}
<script src="/static/js/nova.js?v={ASSET_V}" defer></script></body></html>'''


def fav_btn(key):
    return f'<button class="nv-fav" data-fav="{e(key)}" aria-pressed="false" aria-label="В избранное">{ICONS["heart"]}</button>'


def country_card(c):
    cover = c.get("img")
    ph = (img_tag(cover, f'{c["name"]} — {c["tagline"]}', w=640, h=480) if cover else "")
    noimg = "" if cover else " noimg"
    types = ",".join(c["types"])
    text = " ".join([c["name"], c["tagline"], " ".join(TYPES[t] for t in c["types"]), c.get("search", "")]).lower()
    return f'''<article class="nv-card nv-reveal" data-slug="{c["slug"]}" data-cont="{e(c["continent"])}" data-types="{types}" data-bud="{c["budget"]}" data-name="{e(c["name"])}" data-text="{e(text)}">
{fav_btn("c:" + c["slug"])}<a href="/countries/{c["slug"]}/" style="text-decoration:none;color:inherit;display:flex;flex-direction:column;flex:1">
<div class="nv-ph{noimg}" style="--c1:{c.get("c1", "#0e9aa7")};--c2:{c.get("c2", "#f28c28")}">{ph}<span class="ttl">{e(c["name"])}</span></div>
<div class="nv-cb"><p>{e(c["tagline"])}</p><div class="nv-meta"><span>{e(c["best"])}</span>{"".join(f"<span>{TYPES[t]}</span>" for t in c["types"][:2])}<span>{BUD[c["budget"]]}</span></div></div></a></article>'''


def slug_sight(i):
    return f"s-{i + 1}"


def build_country(c, countries, posts):
    nm, sl = c["name"], c["slug"]
    p = c["practical"]
    # похожие
    rel = sorted([x for x in countries if x["slug"] != sl], key=lambda x: -(len(set(x["types"]) & set(c["types"])) * 2 + (x["continent"] == c["continent"])))[:3]
    idx = [x["slug"] for x in countries].index(sl)
    prev_c, next_c = countries[idx - 1], countries[(idx + 1) % len(countries)]
    rposts = [pp for pp in posts if sl in pp.get("countries", [])][:3]

    sights = ""
    for i, s in enumerate(c["sights"]):
        rows = "".join(f"<dt>{k}</dt><dd>{e(s[v])}</dd>" for k, v in
                       [("Где", "where"), ("Как добраться", "how"), ("Стоимость", "cost"), ("Когда лучше", "when")] if s.get(v))
        sights += (f'<article class="nv-sight nv-reveal" id="{slug_sight(i)}">{fav_btn(f"s:{sl}:{s["n"]}")}<span class="nv-pill" style="align-self:flex-start">{e(s["type"])}</span>'
                   f'<h3>{e(s["n"])}</h3><p>{e(s["d"])}</p><dl>{rows}</dl>'
                   f'<a href="{e(s["map"])}" target="_blank" rel="noopener" class="nv-src"><b>Показать на карте →</b></a></article>')

    tour_link = f'<a class="nv-btn ghost" href="/tours/{sl}/">Горящие туры из СПб</a>' if sl in TOUR_PAGES else ""
    names = [s["n"] for s in c["sights"]]
    colmap = [("top", "Топ мест", None), ("free", "Бесплатно", "free"), ("unusual", "Необычные места", "unusual"), ("photo", "Для фото", "photo"),
              ("family", "С детьми", "family"), ("romantic", "Романтика", "romantic"), ("fun", "Развлечения", "fun")]
    tabs, panels, first = "", "", True
    for key, label, ck in colmap:
        lst = [(n, "") for n in names[:10]] if key == "top" else [(x, "") if isinstance(x, str) else (x[0], x[1]) for x in c["collections"].get(ck, [])]
        if not lst:
            continue
        li = ""
        for n, note in lst:
            i = names.index(n) if n in names else None
            lab = f'<a href="#{slug_sight(i)}"><b>{e(n)}</b></a>' if i is not None else f"<b>{e(n)}</b>"
            li += f"<li>{lab}{(' — ' + e(note)) if note else ''}</li>"
        tabs += f'<button role="tab" class="{"on" if first else ""}" aria-selected="{str(first).lower()}">{label}</button>'
        panels += f'<div class="nv-panel{" on" if first else ""}"><ol class="nv-list">{li}</ol></div>' if key == "top" else f'<div class="nv-panel"><ul class="nv-list">{li}</ul></div>'
        first = False

    f = c["food"]
    dishes = "".join(f"<li><b>{e(a)}</b> — {e(b)}</li>" for a, b in f["dishes"])
    markets = "".join(f"<li><b>{e(a)}</b> — {e(b)}</li>" for a, b in f["markets"])
    places = ""
    if f.get("places"):
        places = "<h3 style='margin-top:14px'>Проверенные заведения</h3><ul class='nv-list'>" + "".join(
            f'<li><b>{e(x["n"])}</b>, {e(x["addr"])} — <a href="{e(x["map"])}" target="_blank" rel="noopener">карта</a></li>' for x in f["places"]) + "</ul>"
    else:
        places = ""  # блок скрыт, пока нет проверенных заведений (раньше показывалась служебная заметка)

    t = c["transport"]
    tr = "".join(f"<li><b>{lab}:</b> {e(t[k])}</li>" for lab, k in
                 [("Из аэропорта", "airport"), ("Общественный транспорт", "public"), ("Такси", "taxi"), ("Аренда авто", "car"), ("Поезда", "trains"), ("Автобусы", "buses")] if t.get(k))
    apps = "".join(f"<span class='nv-pill'>{e(a)}</span> " for a in t.get("apps", []))

    hacks = "".join(f"<li>{e(h)}</li>" for h in c["hacks"])

    vis_ok = p.get("visa_checked")
    vis_note = (f'<p class="nv-src">Проверено: {e(vis_ok)}.</p>' if vis_ok else
                '<div class="nv-warn">Правила въезда для граждан России меняются. Эти сведения общего характера и <b>не проверялись на дату публикации</b> — перед покупкой тура уточните условия на официальных сайтах или у менеджера.</div>')
    prow = [("Виза для граждан России", p["visa"]), ("Правила въезда и документы", p["entry"]), ("Валюта", p["currency"]), ("Язык", p["language"]),
            ("Часовой пояс", p["tz"]), ("Розетки", p["plugs"]), ("Связь и интернет", p["sim"]), ("Законы", p["laws"]), ("Традиции", p["traditions"]), ("Безопасность", p["safety"])]
    ptab = "".join(f"<tr><th scope='row' style='width:34%'>{a}</th><td>{e(b)}</td></tr>" for a, b in prow)
    srcs = " · ".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(tt)}</a>' for tt, u in p["sources"])

    w = c["weather"]
    wtab = "".join(f"<tr><td><b>{e(r[0])}</b></td><td>{e(r[1])}</td><td>{e(r[2])}</td><td>{e(r[3])}</td></tr>" for r in w["rows"])

    rt = ""
    rtabs = ""
    for j, d in enumerate(["3", "5", "7", "10", "14"]):
        r = c["routes"][d]
        steps = "".join(f"<li>{e(x)}</li>" for x in r["steps"])
        rtabs += f'<button role="tab" class="{"on" if j == 0 else ""}" aria-selected="{str(j == 0).lower()}">{d} дней</button>'
        rt += f'<div class="nv-panel nv-route{" on" if j == 0 else ""}"><ol>{steps}</ol><p class="nv-src"><b>Транспорт:</b> {e(r["transport"])}<br><b>Бюджет:</b> {e(r["budget"])}</p></div>'

    relcards = "".join(f'<a class="nv-tile" href="/countries/{x["slug"]}/" style="text-decoration:none"><h3>{e(x["name"])}</h3><p>{e(x["tagline"])}</p></a>' for x in rel)
    relposts = ""
    if rposts:
        relposts = (f'<section class="nv-sec"><div class="nv-wrap"><h2 class="nv-h2">Статьи по теме</h2><div class="nv-tiles">' +
                    "".join(f'<a class="nv-tile" href="/blog/{pp["slug"]}/" style="text-decoration:none"><h3>{e(pp["title"])}</h3><p>{e(pp["desc"])}</p></a>' for pp in rposts) + '</div></div></section>')
    jump = "".join(f'<option value="{x["slug"]}"{" selected" if x["slug"] == sl else ""}>{e(x["name"])}</option>' for x in countries)
    _hs = os.path.splitext(c["img"])[0] if c.get("img") else ""
    hero_pre = (f'<link rel="preload" as="image" href="/static/img/{_hs}.webp" type="image/webp" fetchpriority="high">'
                if _hs and os.path.exists(f"static/img/{_hs}.webp") else "")
    hero_bg = f"--hero:url(/static/img/{os.path.splitext(c['img'])[0]}.webp);" if c.get("img") and os.path.exists(f"static/img/{os.path.splitext(c['img'])[0]}.webp") else f"--hero:linear-gradient(135deg,{c.get('c1', '#0e9aa7')},{c.get('c2', '#f28c28')});"
    toc = "".join(f'<a href="#{i}">{l}</a>' for i, l in [("sights", "Что посмотреть"), ("where", "Куда сходить"), ("food", "Еда"), ("transport", "Транспорт"), ("hacks", "Лайфхаки"),
                                                       ("practical", "Практика"), ("weather", "Погода"), ("routes", "Маршруты"), ("tours", "Тур")])
    body = f'''<section class="nv-hero" style="{hero_bg}"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / <a href="/countries/">Страны</a> / {e(nm)}</div>
<h1>{e(nm)}</h1><p class="sub">{e(c["intro"])}</p>
<div class="facts"><span>Лучший сезон: {e(c["best"])}</span><span>{e(c["continent"])}</span><span>{BUD[c["budget"]]}</span></div>
<div class="acts"><button class="nv-btn" data-nv-book="{e(nm)}">Подобрать тур</button>{tour_link}<button class="nv-btn ghost" data-share="{e(nm)} — путеводитель Novo Tours">Поделиться</button></div></div></section>
<nav class="nv-toc" aria-label="Разделы страницы"><div class="nv-wrap">{toc}</div></nav>

<section class="nv-sec" id="sights"><div class="nv-wrap"><div class="nv-eyebrow">Что посмотреть</div><h2 class="nv-h2">{e(nm)}: главные места</h2><p class="nv-lead">{e(c["sights_lead"])}</p><div class="nv-grid" style="grid-template-columns:repeat(auto-fill,minmax(310px,1fr))">{sights}</div>
<p class="nv-src" style="margin-top:14px">Стоимость входа и часы работы меняются — проверяйте на официальных сайтах объектов.</p></div></section>

<section class="nv-sec alt" id="where"><div class="nv-wrap"><div class="nv-eyebrow">Куда сходить</div><h2 class="nv-h2">Подборки по настроению</h2><div class="nv-tabs" role="tablist" data-tabs="wp">{tabs}</div><div id="wp">{panels}</div></div></section>

<section class="nv-sec" id="food"><div class="nv-wrap"><div class="nv-eyebrow">Где вкусно поесть</div><h2 class="nv-h2">Гастрономический путеводитель</h2><p class="nv-lead">{e(f["cuisine"])}</p>
<div class="nv-cols"><div class="nv-box"><h3>Что попробовать</h3><ul class="nv-list">{dishes}</ul></div><div class="nv-box"><h3>Рынки и фуд-споты</h3><ul class="nv-list">{markets}</ul></div>
<div class="nv-box"><h3>Уличная еда и бюджет</h3><p>{e(f["street"])}</p><p><b>Районы:</b> {e(f["areas"])}</p><p><b>Средний чек:</b> {e(f["avg"])}</p></div></div>{places}</div></section>

<section class="nv-sec alt" id="transport"><div class="nv-wrap"><div class="nv-eyebrow">Как добраться и передвигаться</div><h2 class="nv-h2">Транспорт</h2>
<div class="nv-box"><ul class="nv-list">{tr}</ul><p><b>Полезные приложения:</b> {apps}</p><p class="nv-src">{e(t["cost"])}</p></div></div></section>

<section class="nv-sec" id="hacks"><div class="nv-wrap"><div class="nv-eyebrow">Лайфхаки</div><h2 class="nv-h2">Советы путешественнику</h2><div class="nv-box"><ul class="nv-list">{hacks}</ul></div></div></section>

<section class="nv-sec alt" id="practical"><div class="nv-wrap"><div class="nv-eyebrow">Практическая информация</div><h2 class="nv-h2">Перед поездкой</h2>{vis_note}
<div class="nv-scroll"><table class="nv-table"><tbody>{ptab}</tbody></table></div><p class="nv-src" style="margin-top:10px"><b>Официальные источники:</b> {srcs}. Дата редакции раздела: {TODAY}.</p></div></section>

<section class="nv-sec" id="weather"><div class="nv-wrap"><div class="nv-eyebrow">Погода и сезоны</div><h2 class="nv-h2">Когда ехать в {e(c.get("name_in", nm))}</h2><p class="nv-lead">{e(w["summary"])}</p>
<div class="nv-scroll"><table class="nv-table"><thead><tr><th>Период</th><th>Воздух, °C</th><th>Вода, °C</th><th>Что ожидать</th></tr></thead><tbody>{wtab}</tbody></table></div>
<p class="nv-src" style="margin-top:10px">Значения ориентировочные (климатические нормы), реальная погода может отличаться. <b>Когда выгоднее:</b> {e(w["cheap"])}</p></div></section>

<section class="nv-sec alt" id="routes"><div class="nv-wrap"><div class="nv-eyebrow">Готовые маршруты</div><h2 class="nv-h2">Маршруты на 3–14 дней</h2><div class="nv-tabs" role="tablist" data-tabs="rp">{rtabs}</div><div id="rp">{rt}</div></div></section>

<section class="nv-sec" id="tours"><div class="nv-wrap"><div class="nv-band"><h2>Готовы открыть эту страну?</h2><p>Расскажем про актуальные туры и реальные цены — без выдуманных предложений. Страна подставится в заявку автоматически.</p>
<button class="nv-btn" data-nv-book="{e(nm)}">Подобрать тур</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener">Спросить ИИ-менеджера</a></div></div></section>

<section class="nv-sec alt"><div class="nv-wrap"><h2 class="nv-h2">Похожие направления</h2><div class="nv-tiles">{relcards}</div>
<div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:24px"><a class="nv-btn line" href="/countries/{prev_c["slug"]}/">← {e(prev_c["name"])}</a><a class="nv-btn line" href="/countries/{next_c["slug"]}/">{e(next_c["name"])} →</a>
<label style="margin:0;flex:1;min-width:200px">Быстрый переход<select onchange="location.href='/countries/'+this.value+'/'">{jump}</select></label></div></div></section>{relposts}'''
    ld = [{"@context": "https://schema.org", "@type": "TouristDestination", "name": nm, "description": c["meta"], "url": f"{BASE}/countries/{sl}/",
           "touristType": [TYPES[x] for x in c["types"]], "image": f"{BASE}/static/img/{c['img']}" if c.get("img") else f"{BASE}/static/img/og-banner.jpg"},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Главная", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Страны", "item": BASE + "/countries/"},
              {"@type": "ListItem", "position": 3, "name": nm, "item": f"{BASE}/countries/{sl}/"}]}]
    og = f"/static/img/{c['img']}" if c.get("img") else "/static/img/og-banner.jpg"
    return page(c["title"], c["meta"], f"/countries/{sl}/", body, countries, og=og, jsonld=ld, active="/countries/", head=hero_pre)


def build_catalog(countries):
    cards = "".join(country_card(c) for c in countries)
    conts = "".join(f'<option value="{e(x)}">{x}</option>' for x in CONTS)
    types = "".join(f'<option value="{k}">{v}</option>' for k, v in TYPES.items())
    body = f'''<section class="nv-hero fx wide"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / Страны</div><h1>Каталог стран</h1>
<p class="sub">Путеводители по направлениям: что посмотреть, где поесть, как добраться и когда ехать. Выберите страну — и подберём тур из Санкт-Петербурга.</p></div></section>
<section class="nv-sec"><div class="nv-wrap">
<div class="nv-filters"><div><label for="catQ">Поиск по названию</label><input id="catQ" type="search" placeholder="Например, Таиланд" autocomplete="off"></div>
<div><label for="catCont">Регион</label><select id="catCont"><option value="">Все регионы</option>{conts}</select></div>
<div><label for="catType">Тип отдыха</label><select id="catType"><option value="">Любой</option>{types}</select></div>
<div><label for="catSort">Сортировка</label><select id="catSort"><option value="name">По алфавиту</option><option value="budget">Сначала бюджетнее</option><option value="budget-desc">Сначала дороже</option></select></div></div>
<div class="nv-chips"><button id="catFav" aria-label="Показать избранные страны">♥ Только избранное</button><span class="nv-src" style="align-self:center">Найдено стран: <b id="catCount">{len(countries)}</b></span></div>
<div class="nv-grid" id="catGrid">{cards}</div>
<div class="nv-empty" id="catEmpty"><p><b>По вашим условиям стран пока нет.</b></p><p>Каталог растёт — а пока подберём поездку индивидуально.</p><button class="nv-btn" data-nv-book="Подбор тура">Оставить заявку</button></div>
<p class="nv-src" style="margin-top:18px">Уровень бюджета — сравнительная оценка направления, а не цена тура. Актуальную стоимость рассчитает менеджер под ваши даты.</p></div></section>'''
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Каталог стран — Novo Tours", "url": BASE + "/countries/"},
          {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}/countries/{c['slug']}/", "name": c["name"]} for i, c in enumerate(countries)]}]
    return page("Каталог стран — путеводители и туры из Санкт-Петербурга | Novo Tours", "Каталог стран Novo Tours: Турция, Египет, Таиланд, ОАЭ, Вьетнам и другие. Что посмотреть, где поесть, когда ехать, как добраться.", "/countries/", body, countries, jsonld=ld, active="/countries/")


def fmt_date(s):
    y, m, d = map(int, s.split("-"))
    return f"{d} {['', 'января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'][m]} {y}"


BLOG_CATS = ["Советы путешественникам", "Необычные места", "Гастрономические путешествия", "Маршруты", "Бюджетные путешествия", "Пляжный отдых", "Самостоятельные путешествия", "Путешествия с детьми"]


BLOGJS = '''<script>(function(){var b=document.getElementById("blogCats"),g=[].slice.call(document.querySelectorAll("#blogGrid .nv-card"));b.addEventListener("click",function(ev){var t=ev.target.closest("button");if(!t)return;
[].forEach.call(b.children,function(x){x.classList.toggle("on",x===t)});var n=0;g.forEach(function(c){var ok=!t.dataset.cat||c.dataset.cat===t.dataset.cat;c.hidden=!ok;if(ok)n++});document.getElementById("blogEmpty").style.display=n?"none":"block"})})();</script>'''


def build_blog(posts, countries):
    cname = {c["slug"]: c["name"] for c in countries}
    cats = "".join(f'<button data-cat="{e(x)}">{x}</button>' for x in BLOG_CATS)
    cards = ""
    for p in posts:
        ph = (img_tag(p["cover"], p["title"], w=600, h=400) if p.get("cover")
              else f'<span class="ttl" style="font-size:22px">{e(p["category"])}</span>')  # у карточек с обложкой категория не нужна: заголовок уже на картинке
        cards += (f'<a class="nv-card nv-reveal" href="/blog/{p["slug"]}/" data-cat="{e(p["category"])}"><div class="nv-ph" style="--c1:{p.get("c1", "#0e9aa7")};--c2:{p.get("c2", "#f28c28")};aspect-ratio:3/2">'
                  f'{ph}</div>'
                  f'<div class="nv-cb"><h3>{e(p["title"])}</h3><p>{e(p["desc"])}</p><div class="nv-meta"><span>{fmt_date(p["published"])}</span></div></div></a>')
    body = f'''<section class="nv-hero fx wide"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / Журнал</div><h1>Novo Travel Journal</h1><p class="sub">Советы, маршруты и идеи для путешествий — без воды и выдуманных цен.</p></div></section>
<section class="nv-sec"><div class="nv-wrap"><div class="nv-chips" id="blogCats"><button class="on" data-cat="">Все</button>{cats}</div>
<div class="nv-grid" id="blogGrid">{cards}</div><div class="nv-empty" id="blogEmpty">В этой рубрике пока нет статей — скоро появятся.</div></div></section>
{BLOGJS}'''
    ld = [{"@context": "https://schema.org", "@type": "Blog", "name": "Novo Travel Journal", "url": BASE + "/blog/"}]
    return page("Novo Travel Journal — журнал путешествий | Novo Tours", "Журнал Novo Tours: советы путешественникам, маршруты, бюджетные и самостоятельные поездки, путешествия с детьми.", "/blog/", body, countries, jsonld=ld, active="/blog/")


def build_post(p, posts, countries):
    cname = {c["slug"]: c["name"] for c in countries}
    body_html = "".join(f"<h2>{e(s['h'])}</h2>" + "".join(f"<p>{e(x)}</p>" for x in s["p"]) for s in p["sections"])
    links = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a></li>' for t, u in p.get("links", []))
    rc = "".join(f'<a class="nv-pill" href="/countries/{s}/" style="text-decoration:none">{e(cname[s])}</a> ' for s in p.get("countries", []) if s in cname)
    first = (p.get("countries") or [""])[0]
    cta_name = cname.get(first, "Подбор тура")
    others = [x for x in posts if x["slug"] != p["slug"]][:3]
    more = "".join(f'<a class="nv-tile" href="/blog/{x["slug"]}/" style="text-decoration:none"><h3>{e(x["title"])}</h3><p>{e(x["desc"])}</p></a>' for x in others)
    cover = p.get("cover")
    cover_html = f'<figure class="nv-cover">{img_tag(cover, p["title"], lazy=False, w=1200, h=800)}</figure>' if cover else ""
    body = f'''<section class="nv-hero fx wide"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / <a href="/blog/">Журнал</a></div><div class="nv-eyebrow" style="color:#ffb454">{e(p["category"])}</div><h1 style="font-size:clamp(30px,5vw,52px)">{e(p["title"])}</h1>
<p class="sub">{e(p["desc"])}</p><div class="facts"><span>Опубликовано: {fmt_date(p["published"])}</span><span>Обновлено: {fmt_date(p["updated"])}</span></div></div></section>
<section class="nv-sec"><div class="nv-wrap"><article class="nv-post">{cover_html}{body_html}
{('<h2>Полезные ссылки</h2><ul class="nv-list">' + links + '</ul>') if links else ''}
{('<h2>Связанные страны</h2><p>' + rc + '</p>') if rc else ''}
<div class="nv-band" style="margin-top:32px"><h2>Хотите так же?</h2><p>Подберём тур под ваши даты и бюджет.</p><button class="nv-btn" data-nv-book="{e(cta_name)}">Подобрать тур</button></div>
<div class="nv-share" style="margin-top:18px"><button class="nv-btn line" data-share="{e(p["title"])}">Поделиться статьёй</button></div></article></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><h2 class="nv-h2">Читайте также</h2><div class="nv-tiles">{more}</div></div></section>'''
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["desc"], "datePublished": p["published"], "dateModified": p["updated"],
           "author": {"@type": "Organization", "name": SITE}, "publisher": {"@type": "Organization", "name": SITE, "logo": {"@type": "ImageObject", "url": BASE + "/static/img/logo-icon.png"}},
           "mainEntityOfPage": f"{BASE}/blog/{p['slug']}/", "image": BASE + (f"/static/img/{cover}" if cover else "/static/img/og-banner.jpg")}]
    return page(p["title"] + " | Novo Tours", p["desc"], f"/blog/{p['slug']}/", body, countries, jsonld=ld, active="/blog/", og_type="article", noindex=p.get("noindex", False), og=(f"/static/img/{cover}" if cover else "/static/img/og-banner.jpg"),
                head=f'<meta property="article:published_time" content="{e(p["published"])}"><meta property="article:modified_time" content="{e(p["updated"])}"><meta property="article:section" content="{e(p["category"])}">')


MONTHS_RU = {1: "Январь", 2: "Февраль", 3: "Март", 4: "Апрель", 5: "Май", 6: "Июнь", 7: "Июль", 8: "Август", 9: "Сентябрь", 10: "Октябрь", 11: "Ноябрь", 12: "Декабрь"}


def load_tours():
    """data/tours.json — единственный источник горящих туров (главная и /hot-tours.html). Улетевшие отбрасываются при сборке,
    а в браузере дополнительно скрываются скриптом по дате вылета (data-k)."""
    d = json.load(open("data/tours.json", encoding="utf-8"))
    today = datetime.date.today().isoformat()
    d["tours"] = sorted((t for t in d["tours"] if t["k"] > today), key=lambda t: t["k"])
    return d


def tour_card(t):
    cls = {"banner": "tour-banner", "country": "country-photo"}.get(t.get("imgMode"), "tour-photo" if t.get("src") else "")
    ph = "ph ph-country" if t.get("imgMode") == "country" else "ph"
    tag = f'<span class="tag">{e(t["b"])}</span>' if t.get("b") else ""
    if t["p"]:
        price = f'<small>{e(t["u"])}</small><b>от {t["p"]:,} ₽</b>'.replace(",", "\u00a0")
    else:
        price = "<b>по запросу</b>"
    if t.get("page"):
        src = f'<a class="source-link" href="{e(t["page"])}">Подробнее об экскурсиях →</a>'
    else:
        src = (f'<a class="source-link" href="{e(t["src"])}" target="_blank" rel="noopener">Сверить цену на Sletat.ru</a>' if t.get("src") else "")
    months = ",".join(str(m) for m in t.get("m", []))
    return (f'<article class="card" id="tour-{t["id"]}" data-k="{t["k"]}" data-c="{e(t["c"])}" data-t="{t["t"]}" data-m="{months}" data-p="{t["p"]}">'
            f'<div class="{ph}">{img_tag(t["img"], t["n"], cls)}{tag}</div><div class="cb"><h3>{e(t["n"])}</h3>'
            f'<div class="meta">{e(t["dt"])} · из Санкт-Петербурга</div><div class="d">{e(t["d"])}</div><div class="pr">{price}</div>'
            f'<div class="row"><button class="btn" data-nv-book="{e(t["n"])}" data-dates="{e(t["dt"])}">Забронировать</button></div>{src}</div></article>')


def tours_section(d, heading="Горящие предложения из Санкт-Петербурга", simple=False, book="Подбор тура"):
    ts = d["tours"]
    note = (f'Предложения {e(d["source_label"])} проверены {e(d["checked"])} года. Туры с прошедшей датой вылета скрываются автоматически. Цены указаны {e(d["pax_note"])} и могут измениться; '
            f'перед бронированием уточните актуальную стоимость и наличие мест. <a href="{e(d["source_url"])}" target="_blank" rel="noopener">Все горячие туры из Санкт-Петербурга на {e(d["source_label"])}</a>.')
    countries = []
    for t in ts:
        if t["c"] not in countries:
            countries.append(t["c"])
    copts = "".join(f'<option value="{e(c)}">{e(c)}</option>' for c in countries)
    mopts = "".join(f'<option value="{m}">{MONTHS_RU[m]}</option>' for m in sorted({m for t in ts for m in t.get("m", [])}))
    filters = f'''<form class="nv-filters" id="sf" onsubmit="return false" style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">
<div><label for="fc">Куда</label><select id="fc"><option value="">Любое направление</option>{copts}</select></div>
<div><label for="ft">Тип</label><select id="ft"><option value="">Любой</option><option value="abroad">Зарубежные туры</option><option value="custom">Индивидуальные</option></select></div>
<div><label for="fm">Когда</label><select id="fm"><option value="">Любой месяц</option>{mopts}</select></div>
<div><label for="fb">Бюджет до, ₽</label><input id="fb" type="number" min="0" step="1000" inputmode="numeric" placeholder="любой"></div>
<div><label for="fp">Туристов</label><select id="fp"><option>1</option><option selected>2</option><option>3</option><option>4</option><option>5+</option></select></div>
<div style="align-self:end"><button class="btn" style="width:100%" id="go" type="button">Найти туры</button></div></form>'''
    cards = "".join(tour_card(t) for t in ts)
    if simple:
        empty_style = "" if ts else ' style="display:block"'
        return f'''<section id="tours"><h2 class="nv-h2">{e(heading)}</h2><div class="grid" id="grid" style="margin-top:14px">{cards}</div>
<div class="empty" id="empty"{empty_style}><p><b>Свежих предложений с ближайшими вылетами сейчас нет.</b></p><p>Подберём вариант под ваши даты — оставьте заявку.</p><button class="btn" data-nv-book="{e(book)}">Подобрать тур</button></div>
<p class="d">{note}</p></section>'''
    return f'''<section id="tours">
<div class="bar"><h2 class="nv-h2">{e(heading)}</h2>
<div><label for="fs">Сортировка</label><select id="fs"><option value="date">По дате вылета</option><option value="price">Сначала дешевле</option></select></div></div>
{filters}<div class="chips" id="chips"></div><br>
<div class="grid" id="grid">{cards}</div>
<div class="empty" id="empty"><p><b>По вашим условиям туров пока нет.</b></p><p>Подберём вариант индивидуально — оставьте заявку.</p><button class="btn" data-nv-book="Подбор тура">Подобрать тур</button></div>
<p class="d">Предложения {e(d["source_label"])} проверены {e(d["checked"])} года. Туры с прошедшей датой вылета скрываются автоматически. Цены указаны {e(d["pax_note"])} и могут измениться; перед бронированием уточните актуальную стоимость и наличие мест. <a href="{e(d["source_url"])}" target="_blank" rel="noopener">Все горячие туры из Санкт-Петербурга на {e(d["source_label"])}</a>.</p>
<p class="d"><a href="/russia/"><b>Экскурсии по Санкт-Петербургу и Ленинградской области с гидом →</b></a></p>
</section>'''


TOUR_PAGES = set()  # slug стран, для которых есть страница «Туры в … из Санкт-Петербурга»


def tour_landing_countries(countries):
    raw = json.load(open("data/tours.json", encoding="utf-8"))["tours"]
    names = {t["c"] for t in raw if t["t"] == "abroad"}
    return [c for c in countries if c["name"] in names]


def build_tour_page(c, countries, posts):
    nm, to, sl = c["name"], c["name_in"], c["slug"]
    pr, wt = c["practical"], c["weather"]
    d = load_tours()
    d["tours"] = [t for t in d["tours"] if t["c"] == nm]
    stem = os.path.splitext(c["img"])[0] if c.get("img") else ""
    hero_bg = (f"--hero:url(/static/img/{stem}.webp);" if stem and os.path.exists(f"static/img/{stem}.webp")
               else f"--hero:linear-gradient(135deg,{c.get('c1', '#0e9aa7')},{c.get('c2', '#f28c28')});")
    hero_pre = (f'<link rel="preload" as="image" href="/static/img/{stem}.webp" type="image/webp" fetchpriority="high">'
                if stem and os.path.exists(f"static/img/{stem}.webp") else "")
    faq_items = [
        (f"Нужна ли виза в {to}?", f'{pr["visa"]} Данные проверены {pr["visa_checked"]}; перед вылетом правила стоит перепроверить.'),
        (f"Когда лучше ехать в {to}?", f'Лучший сезон: {c["best"]}. {wt["summary"]}'),
        ("Как заказать тур?", "Оставьте заявку на сайте или напишите ИИ-менеджеру в Telegram: менеджер уточнит даты, состав и бюджет, подберёт варианты и перед бронированием сверит актуальную стоимость и наличие мест."),
    ]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq_items)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq_items]}
    rposts = [pp for pp in posts if sl in pp.get("countries", [])][:2]
    doc = next((pp for pp in posts if pp["slug"] == "kak-sobrat-dokumenty-v-poezdku"), None)
    more = [f'<a href="/countries/{sl}/">Путеводитель: {e(nm)}</a>']
    more += [f'<a href="/blog/{pp["slug"]}/">{e(pp["title"])}</a>' for pp in rposts]
    if doc and doc not in rposts:
        more.append(f'<a href="/blog/{doc["slug"]}/">{e(doc["title"])}</a>')
    other = [x for x in tour_landing_countries(countries) if x["slug"] != sl]
    more += [f'<a href="/tours/{x["slug"]}/">Туры в {e(x["name_in"])} из СПб</a>' for x in other]
    more_html = "".join(f"<li>{m}</li>" for m in more)
    body = f'''<section class="nv-hero fx" style="{hero_bg}"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / <a href="/hot-tours.html">Горящие туры</a> / {e(nm)}</div>
<h1>Туры в {e(to)} из Санкт-Петербурга</h1><p class="sub">{e(c["tagline"])}. Актуальные предложения с вылетом из СПб: даты, питание и цена за двоих.</p>
<div class="facts"><span>Лучший сезон: {e(c["best"])}</span><span>{BUD[c["budget"]]}</span></div>
<div class="acts"><button class="nv-btn" data-nv-book="{e(nm)}">Подобрать тур</button><a class="nv-btn ghost" href="/countries/{sl}/">Путеводитель по стране</a></div></div></section>
<section class="nv-sec alt"><div class="nv-wrap">{tours_section(d, f"Предложения в {to}", simple=True, book=nm)}</div></section>
<section class="nv-sec"><div class="nv-wrap"><div class="nv-post"><h2 class="nv-h2">Когда лучше ехать в {e(to)}</h2>
<p>{e(wt["summary"])}</p><p>Когда дешевле: {e(wt["cheap"])}</p>
<h2 class="nv-h2">Документы и въезд</h2><p>{e(pr["visa"])} Данные проверены {e(pr["visa_checked"])}.</p><p>{e(pr["entry"])}</p>
<p>Правила могут меняться, поэтому перед вылетом их стоит перепроверить: подробнее в статье «Документы в поездку».</p>
<h2 class="nv-h2">Как заказать тур</h2>
<p>1. Оставьте заявку или напишите ИИ-менеджеру: укажите даты, число туристов и бюджет.</p>
<p>2. Менеджер подберёт варианты и сверит актуальную стоимость и наличие мест.</p>
<p>3. Вы выбираете тур, а менеджер подсказывает, какие документы нужны для поездки.</p>
<h2 class="nv-h2">Что уточнить перед покупкой</h2>
<p>Что входит в цену (питание, трансфер, страховка, багаж), кто туроператор, какие условия изменения и отмены, а также итоговую стоимость для всех туристов — с детьми и без.</p></div></div></section>
<section class="nv-sec alt" id="faq"><div class="nv-wrap"><h2 class="nv-h2">Вопросы и ответы</h2><div style="margin-top:14px">{faq_html}</div>
<h2 class="nv-h2" style="margin-top:28px">Читайте также</h2><ul class="nv-post" style="padding-left:20px">{more_html}</ul></div></section>'''
    return page(f"Туры в {to} из Санкт-Петербурга — горящие предложения | Novo Tours",
                f"Туры в {to} из Санкт-Петербурга: актуальные предложения с датами вылета и ценами за двоих. Лучший сезон: {c['best']}. Проверим наличие мест и стоимость перед бронированием.",
                f"/tours/{sl}/", body, countries, jsonld=[faq_ld], active="/hot-tours.html", head=hero_pre)


def build_about(countries):
    a = json.load(open("data/about.json", encoding="utf-8"))
    blocks = "".join(
        f'''<article class="nv-sight"><h3>{e(b["h"])}</h3><p>{e(b["d"])}</p><a href="{e(b["href"])}" class="nv-src"><b>{e(b["link"])} →</b></a></article>'''
        for b in a["blocks"])
    work = "".join(f"<p>{e(x)}</p>" for x in a["work"])
    body = f'''<section class="nv-hero fx wide"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / О нас</div>
<h1>{e(a["h1"])}</h1><p class="sub">{e(a["lead"])}</p>
<div class="facts"><span>Больше 60 стран</span><span>{len(countries)} путеводителей по странам</span><span>Горящие туры из Санкт-Петербурга</span></div>
<div class="acts"><button class="nv-btn" data-nv-book="Подбор тура">Подобрать тур</button><a class="nv-btn ghost" href="/countries/">Путеводители</a></div></div></section>
<section class="nv-sec"><div class="nv-wrap"><h2 class="nv-h2">Чем мы делимся</h2><div class="nv-grid" style="margin-top:14px">{blocks}</div></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-post"><h2 class="nv-h2">{e(a["work_h"])}</h2>{work}</div></div></section>
<section class="nv-sec"><div class="nv-wrap"><div class="nv-band"><h2>Познакомимся?</h2><p>Расскажите, куда хотите поехать, — подберём вариант. Офис в Новоселье работает ежедневно с 9:00 до 21:00: {e(LEGAL["address"])}.</p>
<button class="nv-btn" data-nv-book="Подбор тура">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Написать ИИ-менеджеру</a></div></div></section>'''
    ld = [{"@context": "https://schema.org", "@type": "AboutPage", "name": "О Novo Tours", "url": BASE + "/about/"}]
    return page(a["title"], a["meta"], "/about/", body, countries, jsonld=ld, active="/about/",
                head=HERO_PRELOAD)


def _hero_style(item):
    stem = os.path.splitext(item["img"])[0] if item.get("img") else ""
    if stem and os.path.exists(f"static/img/{stem}.webp"):
        return f"--hero:url(/static/img/{stem}.webp);", f'<link rel="preload" as="image" href="/static/img/{stem}.webp" type="image/webp" fetchpriority="high">'
    return f"--hero:linear-gradient(135deg,{item.get('c1', '#00293b')},{item.get('c2', '#0e9aa7')});", ""


def _faq_block(items):
    html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items)
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}
    return html, ld


def build_excursions_hub(countries):
    d = json.load(open("data/excursions.json", encoding="utf-8"))
    h, items = d["hub"], d["items"]
    cards = "".join(
        f'''<article class="nv-sight"><h3>{e(i["name"])}</h3><p>{e(i["short"])}</p><a href="/excursions/{i["slug"]}/" class="nv-src"><b>Подробнее об экскурсии →</b></a></article>'''
        for i in items)
    how = "".join(f"<p>{e(x)}</p>" for x in h["how"])
    faq_html, faq_ld = _faq_block(h["faq"])
    body = f'''<section class="nv-hero fx" style="--hero:linear-gradient(135deg,#00293b,#0e9aa7)"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / Экскурсии с гидом</div>
<h1>{e(h["h1"])}</h1><p class="sub">{e(h["lead"])}</p>
<div class="facts"><span>{len(items)} направлений</span><span>Санкт-Петербург и Ленинградская область</span><span>Гид только для вашей компании</span></div>
<div class="acts"><button class="nv-btn" data-nv-book="Экскурсия с гидом">Заказать экскурсию</button><a class="nv-btn ghost" href="#list">Выбрать направление</a></div></div></section>
<section class="nv-sec" id="list"><div class="nv-wrap"><h2 class="nv-h2">{e(h["intro_h"])}</h2><p class="nv-lead">{e(h["intro"])}</p><div class="nv-grid" style="margin-top:14px">{cards}</div></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-post"><h2 class="nv-h2">{e(h["how_h"])}</h2>{how}</div></div></section>
<section class="nv-sec" id="faq"><div class="nv-wrap"><h2 class="nv-h2">Вопросы и ответы</h2><div style="margin-top:14px">{faq_html}</div></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-band"><h2>Составим маршрут под вас</h2><p>Расскажите, что хотите увидеть и когда поедете, — предложим программу и назовём стоимость.</p>
<button class="nv-btn" data-nv-book="Экскурсия с гидом">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Написать ИИ-менеджеру</a></div></div></section>'''
    return page(h["title"], h["meta"], "/excursions/", body, countries, jsonld=[faq_ld], active="")


def build_excursion(it, d, countries):
    items = d["items"]
    by = {i["slug"]: i for i in items}
    hero_bg, hero_pre = _hero_style(it)
    see = "".join(f"<li>{e(x)}</li>" for x in it["see"])
    about = "".join(f"<p>{e(x)}</p>" for x in it["about"])
    rel = [by[r] for r in it.get("related", []) if r in by]
    rel_names = " и ".join(r["name"] for r in rel)
    faq_items = [
        (f"Сколько стоит экскурсия: {it['name']}?", "Стоимость рассчитывается индивидуально и зависит от маршрута, числа участников, транспорта и входных билетов. Оставьте заявку, и менеджер назовёт цену под ваш маршрут."),
        (f"Можно ли объединить поездку с другими местами?", f"Часто да. Например, {it['name']} можно сочетать с направлениями: {rel_names}. Реальный план составим с учётом времени работы объектов и ваших пожеланий."),
    ]
    faq_html, faq_ld = _faq_block(faq_items)
    links = "".join(f'<li><a href="/excursions/{r["slug"]}/">{e(r["name"])}</a></li>' for r in rel)
    links += '<li><a href="/excursions/">Все экскурсии с гидом</a></li>'
    body = f'''<section class="nv-hero fx" style="{hero_bg}"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / <a href="/excursions/">Экскурсии с гидом</a> / {e(it["name"])}</div>
<h1>{e(it["name"])}: индивидуальная экскурсия с гидом</h1><p class="sub">{e(it["lead"])}</p>
<div class="acts"><button class="nv-btn" data-nv-book="Экскурсия: {e(it["name"])}">Заказать экскурсию</button><a class="nv-btn ghost" href="/excursions/">Другие направления</a></div></div></section>
<section class="nv-sec"><div class="nv-wrap"><div class="nv-post"><h2 class="nv-h2">Что увидим</h2><ul style="padding-left:22px">{see}</ul>
<h2 class="nv-h2">Как проходит экскурсия</h2>{about}<p><b>Кому подойдёт.</b> {e(it["good"])}</p></div></div></section>
<section class="nv-sec alt" id="faq"><div class="nv-wrap"><h2 class="nv-h2">Вопросы и ответы</h2><div style="margin-top:14px">{faq_html}</div>
<h2 class="nv-h2" style="margin-top:28px">Читайте также</h2><ul class="nv-post" style="padding-left:22px">{links}</ul></div></section>
<section class="nv-sec"><div class="nv-wrap"><div class="nv-band"><h2>Хотите поехать?</h2><p>Укажите дату и число участников — подберём программу и назовём стоимость.</p>
<button class="nv-btn" data-nv-book="Экскурсия: {e(it["name"])}">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Написать ИИ-менеджеру</a></div></div></section>'''
    return page(it["title"], it["meta"], f"/excursions/{it['slug']}/", body, countries, jsonld=[faq_ld], active="", head=hero_pre)


def build_russia(countries):
    r = json.load(open("data/russia.json", encoding="utf-8"))
    places = "".join(
        f'''<article class="nv-sight"><div class="nv-eyebrow" style="color:var(--td)">{e(x["tag"])}</div><h3>{e(x["n"])}</h3><p>{e(x["d"])}</p><p class="nv-src"><b>Что увидим:</b> {e(x["see"])}</p>
<div style="margin-top:12px"><button class="btn" data-nv-book="{e("Экскурсия: " + x["n"])}">Заказать экскурсию</button></div></article>'''
        for x in r["places"])
    how = "".join(f"<p>{i}. {e(t)}</p>" for i, t in enumerate(r["how"], 1))
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in r["faq"])
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in r["faq"]]}
    body = f'''<section class="nv-hero fx" style="--hero:linear-gradient(135deg,#00293b,#0e9aa7)"><div class="nv-wrap"><div class="nv-bc"><a href="/">Главная</a> / Экскурсии</div>
<h1 style="font-size:clamp(30px,5vw,52px)">{e(r["h1"])}</h1><p class="sub">{e(r["lead"])}</p>
<div class="facts"><span>Индивидуальные туры</span><span>С гидом</span><span>Стоимость — индивидуально</span></div>
<div class="acts"><button class="nv-btn" data-nv-book="Экскурсия">Заказать экскурсию</button><a class="nv-btn ghost" href="#places">Выбрать направление</a></div></div></section>
<section class="nv-sec" id="places"><div class="nv-wrap"><h2 class="nv-h2">{e(r["places_h"])}</h2><div class="nv-grid" style="margin-top:14px">{places}</div></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-post"><h2 class="nv-h2">{e(r["how_h"])}</h2>{how}</div></div></section>
<section class="nv-sec"><div class="nv-wrap"><h2 class="nv-h2">Вопросы и ответы</h2><div style="margin-top:14px">{faq_html}</div></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-band"><h2>Расскажите, что хотите увидеть</h2><p>Подберём маршрут и гида под ваши даты, интересы и состав группы.</p>
<button class="nv-btn" data-nv-book="Экскурсия">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Написать ИИ-менеджеру</a></div></div></section>'''
    return page(r["title"], r["meta"], "/russia/", body, countries, jsonld=[faq_ld], active="/russia/")


def build_hot(countries):
    d = load_tours()
    body = f'''<section class="nv-hero fx" style="--hero:linear-gradient(135deg,#0e9aa7,#00293b)"><div class="nv-wrap"><h1>Горящие туры из Санкт-Петербурга</h1>
<p class="sub">Предложения с ближайшими вылетами: даты, питание и цена за двоих. Выберите тур — менеджер проверит наличие мест и итоговую стоимость.</p></div></section>
<section class="nv-sec alt"><div class="nv-wrap">{tours_section(d, "Подборка на сегодня")}</div></section>
<section class="nv-sec"><div class="nv-wrap"><h2 class="nv-h2">Туры по направлениям</h2><div class="acts" style="margin-top:14px">{"".join(f'<a class="nv-btn" href="/tours/{x["slug"]}/">Туры в {e(x["name_in"])}</a>' for x in tour_landing_countries(countries))}</div></div></section>
<section class="nv-sec"><div class="nv-wrap"><div class="nv-band"><h2>Не нашли подходящий тур?</h2><p>Расскажите, куда хотите, — подберём вариант.</p><button class="nv-btn" data-nv-book="Подбор тура">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Спросить ИИ-менеджера</a></div></div></section>'''
    return page("Горящие туры из Санкт-Петербурга — Novo Tours", "Горящие туры из Санкт-Петербурга: Стамбул, ОАЭ, Египет. Ближайшие вылеты, цены за двоих, питание. Проверка наличия и бронирование у менеджера.",
                "/hot-tours.html", body, countries, active="/hot-tours.html")


def build_ny(countries):
    d = json.load(open("data/new-year.json", encoding="utf-8"))
    cards = "".join(
        f'''<article class="card"><div class="ph">{img_tag(x["img"], x["n"], "tour-photo")}</div><div class="cb"><h3>{e(x["n"])}</h3><div class="d">{e(x["d"])}</div><div class="row"><button class="btn" data-nv-book="{e("Новый год: " + x["n"])}" data-dates="{e(d["dates"])}">Подобрать тур</button></div></div></article>'''
        for x in d["destinations"])
    body = f'''<section class="nv-hero fx" style="--hero:linear-gradient(135deg,#00293b,#0e9aa7)"><div class="nv-wrap"><h1>{e(d["h1"])}</h1><p class="sub">{e(d["lead"])}</p>
<div class="acts"><button class="nv-btn" data-nv-book="Новый год" data-dates="{e(d["dates"])}">Подобрать поездку</button><a class="nv-btn ghost" href="/hot-tours.html">Горящие туры</a></div></div></section>
<section class="nv-sec"><div class="nv-wrap"><p class="nv-lead">{e(d["intro"])}</p><h2 class="nv-h2">Направления для новогоднего подбора</h2><div class="grid" style="margin-top:14px">{cards}</div>
<p class="nv-src" style="margin-top:16px">Пример праздничного периода: {e(d["dates"])}; подберём и другие даты. {e(d["notice"])}</p></div></section>
<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-band"><h2>Проверим праздничные даты</h2><p>Менеджер уточнит вылеты, отели и итоговую стоимость перед бронированием.</p><button class="nv-btn" data-nv-book="Новый год" data-dates="{e(d["dates"])}">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Написать ИИ-менеджеру</a></div></div></section>'''
    return page(d["title"], d["meta"], "/new-year.html", body, countries, active="/new-year.html")



FAQ = [
    ("Как оплатить тур?", "Банковской картой. Порядок оплаты менеджер объяснит при оформлении."),
    ("Можно ли отменить поездку?", "Условия отмены зависят от конкретного тура. Уточните их у менеджера до оплаты."),
    ("Можно ли тур не из Санкт-Петербурга?", "Все туры на сайте — из Санкт-Петербурга. Если нужен другой город вылета, напишите в заявке."),
    ("Вы собираете индивидуальные туры?", "Да: подберём маршрут под даты, бюджет и состав группы — от выходных в области до дальних стран."),
    ("Как быстро с вами свяжутся?", "Офис работает ежедневно с 9:00 до 21:00. Быстрее всего ответим в Telegram или Max."),
]


def faq_jsonld():
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


def build_home(countries, posts, reviews):
    pop = [c for c in countries if c.get("popular")][:6]
    rest = [c for c in countries if c not in pop]
    pcards = "".join(country_card(c) for c in pop)
    more = "".join(f'<a class="nv-tile" href="/countries/{c["slug"]}/" style="text-decoration:none"><h3>{e(c["name"])}</h3><p>{e(c["tagline"])}</p></a>' for c in rest)
    seas = ""
    for name, months in SEASONS:
        pick = [c for c in countries if any(m in c["months"] for m in months)]
        pick.sort(key=lambda c: -len(set(months) & set(c["months"])))
        seas += (f'<div class="nv-tile"><h3>{name}</h3><p>' + ", ".join(f'<a href="/countries/{c["slug"]}/" style="color:var(--td);font-weight:700;text-decoration:none">{e(c["name"])}</a>' for c in pick[:4]) + '</p></div>')
    exp = "".join(f'<div class="nv-tile"><h3>{e(c["sights"][0]["n"])}</h3><p>{e(c["name"])} · {e(c["sights"][0]["d"])}</p><a href="/countries/{c["slug"]}/#sights">Подробнее →</a></div>' for c in rest[:6])
    unu = ""
    for c in countries:
        u = c["collections"].get("unusual", [])
        if u and len(unu.split("nv-tile")) <= 6:
            n = u[0] if isinstance(u[0], str) else u[0][0]
            unu += f'<div class="nv-tile"><h3>{e(n)}</h3><p>{e(c["name"])}</p><a href="/countries/{c["slug"]}/#where">Все необычные места →</a></div>'
    tips = "".join(f'<a class="nv-tile" href="/blog/{p["slug"]}/" style="text-decoration:none"><h3>{e(p["title"])}</h3><p>{e(p["desc"])}</p></a>' for p in posts[:3])
    pick_opts = "".join(f'<option value="{e(c["name"])}" data-slug="{c["slug"]}">{e(c["name"])}</option>' for c in countries)
    dur = "".join(f"<option>{o}</option>" for o in ["Не важно", "3–5 ночей", "6–8 ночей", "9–11 ночей", "12–14 ночей", "15+ ночей"])
    if reviews:
        rv = "".join(f'<figure class="nv-tile" style="margin:0"><blockquote style="margin:0 0 10px">{e(r["text"])}</blockquote><figcaption class="nv-src"><b>{e(r["name"])}</b>{(" · " + e(r["trip"])) if r.get("trip") else ""}</figcaption></figure>' for r in reviews)
        reviews_html = f'<section class="nv-sec alt"><div class="nv-wrap"><h2 class="nv-h2">Отзывы клиентов</h2><div class="nv-tiles">{rv}</div></div></section>'
    else:
        reviews_html = ""
    ben = [("check", "Условия отмены", "Для ряда туров есть бесплатная отмена. Условия зависят от тура — расскажем до оплаты."), ("card", "Оплата картой", "Оплатите тур банковской картой."),
           ("user", "Помощь менеджера", "Подберём тур, ответим на вопросы и поможем с бронированием."), ("map", "Свой маршрут", "Соберём индивидуальный тур под ваши даты и бюджет."),
           ("clock", "Каждый день 9–21", "Офис в Новоселье работает ежедневно; быстрее всего отвечаем в Telegram и Max."), ("plane", "Вылет из Санкт-Петербурга", "Все туры на сайте — из Санкт-Петербурга; другой город укажите в заявке.")]
    bt = "".join(f'<div class="nv-tile nv-reveal">{ic(i)}<h3>{t}</h3><p>{d}</p></div>' for i, t, d in ben)
    tours = tours_section(load_tours())
    faq = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in FAQ)
    body = f'''<section class="nv-hero fx wide"><div class="nv-wrap">
<div class="nv-eyebrow" style="color:#ffb454">Novo Tours · Discover the World</div><h1>Мир ближе, чем кажется</h1>
<p class="sub">Путешествия и открытия: путеводители по странам, горящие туры из Санкт-Петербурга и маршруты, собранные под вас.</p>
<div class="acts"><a class="nv-btn" href="#tours">Найти путешествие</a><a class="nv-btn ghost" href="/countries/">Исследовать страны</a></div>
<form class="nv-pick" id="pick" autocomplete="off"><div><label for="pk-c">Страна</label><select id="pk-c" name="country"><option value="">Любая</option>{pick_opts}</select></div>
<div><label for="pk-f">Город вылета</label><input id="pk-f" name="from" value="Санкт-Петербург"></div><div><label for="pk-d">Дата</label><input id="pk-d" name="date" placeholder="например, март"></div>
<div><label for="pk-p">Туристов</label><select id="pk-p" name="pax"><option>1</option><option selected>2</option><option>3</option><option>4</option><option>5+</option></select></div>
<div><label for="pk-u">Продолжительность</label><select id="pk-u" name="dur">{dur}</select></div><div><label for="pk-b">Бюджет, ₽</label><input id="pk-b" name="budget" placeholder="до 150 000"></div>
<button class="nv-btn go" type="submit">Подобрать тур</button></form></div></section>

<section class="nv-sec"><div class="nv-wrap"><div class="nv-eyebrow">Популярные направления</div><h2 class="nv-h2">Куда летят чаще всего</h2><p class="nv-lead">Путеводители с маршрутами, сезонами и практической информацией.</p><div class="nv-grid">{pcards}</div></div></section>

<section class="nv-sec alt"><div class="nv-wrap">{tours}</div></section>

<section class="nv-sec"><div class="nv-wrap"><div class="nv-eyebrow">Страны, которые стоит посетить</div><h2 class="nv-h2">Ещё идеи</h2><div class="nv-tiles">{more}</div><p style="margin-top:20px"><a class="nv-btn line" href="/countries/">Весь каталог стран</a></p></div></section>

<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-eyebrow">По сезонам</div><h2 class="nv-h2">Идеи для путешествий по сезонам</h2><p class="nv-lead">Страны сгруппированы по лучшим месяцам для поездки.</p><div class="nv-tiles">{seas}</div></div></section>

<section class="nv-sec"><div class="nv-wrap nv-split"><div><div class="nv-eyebrow">Экскурсии и впечатления</div><h2 class="nv-h2">Что увидеть своими глазами</h2><p class="nv-lead">Главные места направлений — с описанием, дорогой и лучшим временем визита.</p></div><div class="nv-tiles" style="grid-template-columns:1fr 1fr">{exp}</div></div></section>

<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-eyebrow">Необычные места мира</div><h2 class="nv-h2">Там, где нет толп</h2><div class="nv-tiles">{unu}</div></div></section>

<section class="nv-sec"><div class="nv-wrap"><div class="nv-eyebrow">Полезные советы</div><h2 class="nv-h2">Novo Travel Journal</h2><div class="nv-tiles">{tips}</div><p style="margin-top:20px"><a class="nv-btn line" href="/blog/">Все статьи</a></p></div></section>

<section class="nv-sec alt"><div class="nv-wrap"><div class="nv-eyebrow">Преимущества</div><h2 class="nv-h2">Почему Novo Tours</h2><div class="nv-tiles">{bt}</div></div></section>
{reviews_html}
<section class="nv-sec" id="faq"><div class="nv-wrap"><h2 class="nv-h2">Вопросы и ответы</h2><div style="margin-top:14px">{faq}</div></div></section>

<section class="nv-sec"><div class="nv-wrap"><div class="nv-band"><h2>Не нашли подходящий тур?</h2><p>Расскажите, куда хотите, — подберём вариант.</p><button class="nv-btn" data-book="Подбор тура">Оставить заявку</button> <a class="nv-btn ghost" href="https://t.me/Novotoursaibot" target="_blank" rel="noopener" data-g="ai">Спросить ИИ-менеджера</a></div></div></section>'''
    ld = [{"@context": "https://schema.org", "@type": "TravelAgency", "name": "Novo Tours", "url": BASE + "/", "email": "Nowotours@gmail.com",
           "address": {"@type": "PostalAddress", "addressLocality": "Новоселье", "streetAddress": "ул. Невская, 15к1", "addressCountry": "RU"}, "openingHours": "Mo-Su 09:00-21:00", "image": BASE + "/static/img/og-banner.jpg"},
          {"@context": "https://schema.org", "@type": "WebSite", "name": "Novo Tours", "url": BASE + "/"}]
    html_out = page("Novo Tours — туры из Санкт-Петербурга, путеводители по странам", "Мир ближе, чем кажется: путеводители по странам, горящие туры из Санкт-Петербурга, экскурсии и индивидуальные маршруты. Новоселье, ул. Невская, 15к1. Ежедневно 9:00–21:00.",
                    "/", body, countries, jsonld=ld + [faq_jsonld()], active="/", 
                    head=HERO_PRELOAD)
    return html_out


def cookie_banner():
    need = LEGAL.get("metrika_needs_consent", True)
    txt = ("Мы используем cookie и «Яндекс Метрику» (в том числе «Вебвизор»), чтобы улучшать сайт. "
           + ("Без вашего согласия аналитика не запускается. " if need else "")
           + 'Подробности — в <a href="/privacy/#cookies">Политике</a>.')
    return (f'<div class="nv-ck" id="nvck" role="dialog" aria-label="Cookie" hidden><p>{txt}</p>'
            '<div class="acts"><button type="button" class="nv-btn" data-ck="yes">Принять</button>'
            '<button type="button" class="nv-btn ghost" data-ck="no">Отклонить</button></div></div>')


def build_legal(countries):
    write("privacy/index.html", page("Политика обработки персональных данных — Novo Tours",
          "Как Novo Tours обрабатывает персональные данные: какие данные, зачем, кому передаются и как отозвать согласие.", "/privacy/",
          f'''<section class="nv-hero fx" style="--hero:linear-gradient(135deg,#00293b,#0e9aa7)"><div class="nv-wrap"><h1 style="font-size:clamp(28px,4.5vw,46px)">Политика обработки персональных данных</h1></div></section>
<section class="nv-sec"><div class="nv-wrap">{legal_texts.privacy_html(LEGAL)}</div></section>''', countries))
    write("consent/index.html", page("Согласие на обработку персональных данных — Novo Tours",
          "Текст согласия на обработку персональных данных, которое даётся при отправке заявки на сайте Novo Tours.", "/consent/",
          f'''<section class="nv-hero fx" style="--hero:linear-gradient(135deg,#00293b,#0e9aa7)"><div class="nv-wrap"><h1 style="font-size:clamp(28px,4.5vw,46px)">Согласие на обработку персональных данных</h1></div></section>
<section class="nv-sec"><div class="nv-wrap">{legal_texts.consent_html(LEGAL)}</div></section>''', countries))


def build_misc(countries, posts):
    # избранное
    body = '''<section class="nv-hero fx wide"><div class="nv-wrap"><h1>Избранное</h1><p class="sub">Страны и места, которые вы сохранили. Хранятся только в вашем браузере — регистрация не нужна.</p></div></section>
<section class="nv-sec"><div class="nv-wrap"><div id="favList"><noscript>Для избранного нужен JavaScript.</noscript></div></div></section>'''
    write("favorites/index.html", page("Избранное — Novo Tours", "Ваши сохранённые страны и места.", "/favorites/", body, countries, active="/favorites/", noindex=True))
    nf = '''<section class="nv-hero fx wide"><div class="nv-wrap"><h1>Страница не найдена</h1><p class="sub">Возможно, ссылка устарела. Загляните в каталог стран или оставьте заявку — подберём поездку.</p>
<div class="acts"><a class="nv-btn" href="/countries/">Каталог стран</a><a class="nv-btn ghost" href="/">На главную</a></div></div></section>'''
    write("404.html", page("Страница не найдена — Novo Tours", "Страница не найдена.", "/404.html", nf, countries, noindex=True))
    urls = [("/", "1.0"), ("/countries/", "0.9"), ("/blog/", "0.7"), ("/hot-tours.html", "0.6"), ("/new-year.html", "0.6")]
    urls += [("/privacy/", "0.3"), ("/consent/", "0.3")]
    urls += [("/about/", "0.5")]
    urls += [("/russia/", "0.7")]
    urls += [("/excursions/", "0.7")] + [(f"/excursions/{i['slug']}/", "0.6") for i in json.load(open("data/excursions.json", encoding="utf-8"))["items"]]
    urls += [(f"/tours/{x['slug']}/", "0.7") for x in tour_landing_countries(countries)]
    urls += [(f"/countries/{c['slug']}/", "0.8") for c in countries] + [(f"/blog/{p['slug']}/", "0.6") for p in posts if not p.get("noindex")]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{BASE}{u}</loc><lastmod>{TODAY}</lastmod><priority>{p}</priority></url>\n" for u, p in urls) + "</urlset>\n"
    write("sitemap.xml", sm)
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /favorites/\n\n# Яндекс: не считать страницы с метками и служебными параметрами разными\nClean-param: utm_source&utm_medium&utm_campaign&utm_content&utm_term&yclid&ysclid&gclid&fbclid&openstat&country /\n\nSitemap: {BASE}/sitemap.xml\n")
    write("static/data/index.json", json.dumps({"countries": [{"slug": c["slug"], "name": c["name"], "tagline": c["tagline"], "sights": [s["n"] for s in c["sights"]]} for c in countries]}, ensure_ascii=False))


def main():
    countries = load("data/countries/*.json")
    order = ["turkey", "egypt", "thailand", "uae", "vietnam", "china", "japan", "indonesia", "sri-lanka", "maldives", "india", "italy", "france", "spain", "georgia"]
    countries.sort(key=lambda c: order.index(c["slug"]) if c["slug"] in order else 99)
    posts = load("data/blog/*.json")
    posts.sort(key=lambda p: p["published"], reverse=True)
    reviews = json.load(open("data/reviews.json", encoding="utf-8")) if os.path.exists("data/reviews.json") else []
    errs = []
    for c in countries:
        for k in ("slug", "name", "continent", "types", "budget", "best", "months", "tagline", "intro", "title", "meta", "sights", "collections", "food", "transport", "hacks", "practical", "weather", "routes"):
            if k not in c:
                errs.append(f'{c["_file"]}: нет поля {k}')
        if c.get("continent") not in CONTS:
            errs.append(f'{c["slug"]}: континент {c.get("continent")}')
        for t in c.get("types", []):
            if t not in TYPES:
                errs.append(f'{c["slug"]}: тип {t}')
    if errs:
        print("\n".join(errs)); sys.exit(1)
    TOUR_PAGES.update(c["slug"] for c in tour_landing_countries(countries))
    for c in countries:
        write(f"countries/{c['slug']}/index.html", build_country(c, countries, posts))
    for c in tour_landing_countries(countries):
        write(f"tours/{c['slug']}/index.html", build_tour_page(c, countries, posts))
    write("countries/index.html", build_catalog(countries))
    write("blog/index.html", build_blog(posts, countries))
    for p in posts:
        write(f"blog/{p['slug']}/index.html", build_post(p, posts, countries))
    write("index.html", build_home(countries, posts, reviews))
    write("hot-tours.html", build_hot(countries))
    write("new-year.html", build_ny(countries))
    build_legal(countries)
    write("about/index.html", build_about(countries))
    write("russia/index.html", build_russia(countries))
    exc = json.load(open("data/excursions.json", encoding="utf-8"))
    write("excursions/index.html", build_excursions_hub(countries))
    for it in exc["items"]:
        write(f"excursions/{it['slug']}/index.html", build_excursion(it, exc, countries))
    build_misc(countries, posts)
    for k, why in (("inn", "ИНН (нужен в подвале и документах)"), ("tour_operator_registry_number", "реестровый номер туроператора (если вы выступаете туроператором)")):
        if not LEGAL.get(k):
            print(f"ВНИМАНИЕ: в data/legal.json не заполнено: {why}")
    print(f"OK: стран {len(countries)}, статей {len(posts)}")


if __name__ == "__main__":
    main()

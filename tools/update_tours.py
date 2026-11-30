#!/usr/bin/env python3
"""Автообновление горящих туров из публичных страниц sletat.ru -> data/tours.json.

Запуск:  python3 tools/update_tours.py            (обновить)
         python3 tools/update_tours.py --selftest (проверить разбор на примере)
Источники — data/tour_sources.json. Один запрос на страницу, с указанием контакта в User-Agent.

ЗАЩИТА: если страница устарела (дата «цены актуальны на …» старше 2 дней), туры не найдены или цены выглядят странно,
tours.json по этому источнику НЕ меняется, а в лог печатается блок DIAGNOSTIC для доработки разбора.
Туры, добавленные вручную (src не из tour_sources.json), не трогаются.
"""
import datetime, json, re, sys, urllib.request
from html.parser import HTMLParser

UA = "NovoToursBot/1.0 (+https://novotours.ru; Nowotours@gmail.com)"
MONTHS = {"янв": 1, "фев": 2, "мар": 3, "апр": 4, "мая": 5, "июн": 6, "июл": 7, "авг": 8, "сен": 9, "окт": 10, "ноя": 11, "дек": 12}
MONTHS_GEN = ["", "января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
DATE_RE = re.compile(r"^(\d{1,2})\s+(янв|фев|мар|апр|мая|июн|июл|авг|сен|окт|ноя|дек)", re.I)
NIGHTS_RE = re.compile(r"^(\d{1,2})\s*ноч", re.I)
PRICE_RE = re.compile(r"от\s*([\d \u00a0\u202f]{4,10})\s*(?:₽|руб)?", re.I)
FRESH_RE = re.compile(r"актуальн\w*\s+на\s+(\d{2})\.(\d{2})\.(\d{4})", re.I)
NOISE = re.compile(r"(^от\s*\d|^(только завтрак|без питания|завтрак|завтрак и ужин|полупансион|всё включено|все включено|ультра[\w ]*)$|отзыв|линия|песок|галька|кешбэк|обновлен|собственный пляж|история цены|скидк|^\W*$|^[\d.,]+$|^-?\d+\s*%|₽|км$|^\d+\s*м$|туроператор|подробнее|выбрать|забронировать)", re.I)
MEALS = [("завтрак и ужин", "завтрак и ужин"), ("полупансион", "полупансион"), ("полный пансион", "полный пансион"),
         ("ультра", "всё включено"), ("всё включено", "всё включено"), ("все включено", "всё включено"),
         ("только завтрак", "только завтрак"), ("завтрак", "только завтрак"), ("без питания", "без питания")]
ROOM_RE = re.compile(r"(room|standard|deluxe|suite|double|twin|studio|номер)", re.I)


class _Text(HTMLParser):
    BLOCK = {"p", "div", "li", "tr", "br", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "ul", "ol", "table", "header", "footer", "a", "button"}

    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"): self.skip += 1
        if tag in self.BLOCK: self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg"): self.skip = max(0, self.skip - 1)
        if tag in self.BLOCK: self.out.append("\n")

    def handle_data(self, data):
        if not self.skip: self.out.append(data)


def html_to_lines(html):
    p = _Text(); p.feed(html)
    text = "".join(p.out).replace("\xa0", " ")
    return [re.sub(r"\s+", " ", l).strip() for l in text.split("\n") if l.strip()]


def parse_date(line, today):
    m = DATE_RE.match(line)
    if not m: return None
    day, mon = int(m.group(1)), MONTHS[m.group(2).lower()]
    year = today.year + (1 if mon < today.month - 1 else 0)
    try: return datetime.date(year, mon, day)
    except ValueError: return None


def parse_lines(lines, country, today):
    """Возвращает список туров (dict) из строк текста страницы.
    Якорь карточки — строка «N ночей» рядом со строкой даты вылета; название и город ищем выше даты,
    цену, питание и номер — ниже, до начала следующей карточки."""
    anchors = [i for i, l in enumerate(lines) if NIGHTS_RE.match(l) and any(parse_date(lines[j], today) for j in range(max(0, i - 3), i + 1))]
    dis = [next(j for j in range(i, max(-1, i - 4), -1) if parse_date(lines[j], today)) for i in anchors]
    tours, prev_end = [], -1
    for n, i in enumerate(anchors):
        di = dis[n]
        hi = dis[n + 1] - 2 if n + 1 < len(anchors) else min(len(lines), di + 25)
        dep, nights = parse_date(lines[di], today), int(NIGHTS_RE.match(lines[i]).group(1))
        price_idx = []
        for j in range(di, hi):
            m = PRICE_RE.search(lines[j])
            if m and 10000 <= int(re.sub(r"\D", "", m.group(1)) or 0) <= 1500000: price_idx.append(j)
        prices = [int(re.sub(r"\D", "", PRICE_RE.search(lines[j]).group(1))) for j in price_idx]
        lo = max(prev_end + 1, di - 8)
        cands = [l for l in reversed(lines[lo:di]) if not NOISE.search(l) and not DATE_RE.match(l) and len(l) >= 3]
        if price_idx: prev_end = price_idx[-1]
        if not prices or not cands: continue
        loc = next((c for c in cands[:3] if "," in c or c.lower() == country.lower()), "")
        name = next((c for c in cands[:3] if c != loc), cands[0])
        stars = ""
        ms = re.match(r"^([1-5])(?=\D)", name)
        if ms: stars, name = ms.group(1), name[1:].strip()
        own = lines[di:hi]
        low = " ".join(own).lower()
        meal = next((label for key, label in MEALS if key in low), "")
        room = next((l for l in own if ROOM_RE.search(l) and len(l) < 70 and not NOISE.search(l)), "")
        tours.append(dict(name=name, stars=stars, loc=loc.split(",")[0].strip() if loc else "", dep=dep, nights=nights, meal=meal, room=room, price=min(prices)))
    return tours


def translit(s):
    t = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "ch", "ш": "sh", "щ": "sch", "ы": "y", "э": "e", "ю": "yu", "я": "ya"}
    return re.sub(r"[^a-z0-9]+", "-", "".join(t.get(c, c) for c in s.lower())).strip("-")


def to_entry(t, src):
    dep = t["dep"]; ret = dep + datetime.timedelta(days=t["nights"])
    if dep.month == ret.month: span = f"{dep.day}–{ret.day} {MONTHS_GEN[ret.month]} {ret.year}"
    else: span = f"{dep.day} {MONTHS_GEN[dep.month]} – {ret.day} {MONTHS_GEN[ret.month]} {ret.year}"
    n = t["nights"]; word = "ночь" if n % 10 == 1 and n != 11 else ("ночи" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else "ночей")
    badge = " · ".join(x for x in ((f"{t['stars']}★" if t["stars"] else ""), t["meal"]) if x)
    place = t["loc"] or src["country"]
    d = f"{place} · номер {t['room']}." if t["room"] else f"{place}."
    return {"id": f"{translit(t['name'])}-{dep.strftime('%m%d')}", "n": t["name"], "t": "abroad", "c": src["country"], "dt": f"{span} · {n} {word}",
            "k": dep.isoformat(), "m": sorted({dep.month, ret.month}), "img": src["img"], **({"imgMode": src["mode"]} if src.get("mode") else {}),
            "b": badge, "p": t["price"], "u": "за 2 взрослых", "d": d, "src": src["url"], "auto": True}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ru"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def diagnostic(url, lines, why):
    print(f"\n===== DIAGNOSTIC {url}: {why} =====")
    print("Первые 70 строк текста страницы:")
    for l in lines[:70]: print("  |", l[:140])
    idx = next((i for i, l in enumerate(lines) if NIGHTS_RE.match(l)), None)
    if idx is not None:
        print(f"Строки вокруг первого «ночей» (№{idx}):")
        for l in lines[max(0, idx - 15): idx + 15]: print("  >", l[:140])
    print("===== END DIAGNOSTIC =====\n")


def update(selftest_html=None):
    today = datetime.date.today()
    cfg = json.load(open("data/tour_sources.json", encoding="utf-8"))
    data = json.load(open("data/tours.json", encoding="utf-8"))
    ok_any, failed = False, []
    for src in cfg["sources"]:
        try:
            lines = html_to_lines(selftest_html if selftest_html is not None else fetch(src["url"]))
        except Exception as e:
            failed.append(src["url"]); print(f"ОШИБКА загрузки {src['url']}: {e}"); continue
        text = " ".join(lines)
        fm = FRESH_RE.search(text)
        if fm:
            page_date = datetime.date(int(fm.group(3)), int(fm.group(2)), int(fm.group(1)))
            if (today - page_date).days > 2:
                failed.append(src["url"]); diagnostic(src["url"], lines, f"страница устарела (цены на {page_date})"); continue
        else:
            print(f"Внимание: на {src['url']} не найдена дата актуальности цен")
        found = [t for t in parse_lines(lines, src["country"], today) if t["dep"] > today]
        seen, picked = set(), []
        for t in found:
            if t["name"] not in seen: seen.add(t["name"]); picked.append(t)
        picked = picked[:cfg.get("per_source", 3)]
        if len(picked) < 2:
            failed.append(src["url"]); diagnostic(src["url"], lines, f"разобрано туров: {len(picked)}"); continue
        data["tours"] = [x for x in data["tours"] if x.get("src") != src["url"]] + [to_entry(t, src) for t in picked]
        ok_any = True
        print(f"{src['country']}: обновлено {len(picked)} тур(ов):", "; ".join(f"{t['name']} {t['price']}" for t in picked))
    if ok_any:
        data["checked"] = f"{today.day} {MONTHS_GEN[today.month]} {today.year}"
        json.dump(data, open("data/tours.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if failed: print("Не обновлены:", ", ".join(failed))
    return 0 if not failed else (2 if ok_any else 1)


SELFTEST_HTML = """<html><body><p>Цены актуальны на {d}</p>
<div class="card"><h3>3Cnr Inci Hotel</h3><div>Стамбул, Турция</div><div>3 дек Четверг</div><div>5 ночей</div><div>8 дек Вторник</div><div>Только завтрак</div><div>Standard Room</div><div>История цены</div><div>от 139 760 ₽</div><div>-43%</div><div>от79 742</div></div>
<div class="card"><h3>The Lola Hotel</h3><div>Стамбул, Турция</div><div>5 дек Суббота</div><div>3 ночи</div><div>8 дек Вторник</div><div>Без питания</div><div>Economy Double</div><div>от 90 000 ₽</div><div>от 55 501</div></div>
<div class="card"><h3>Ada Antik Otel</h3><div>Стамбул, Турция</div><div>7 дек Понедельник</div><div>3 ночи</div><div>10 дек Четверг</div><div>Без питания</div><div>Economy Double Room</div><div>от 60 000 ₽</div><div>от 54 211</div></div>
</body></html>"""

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        today = datetime.date.today()
        html = SELFTEST_HTML.replace("{d}", today.strftime("%d.%m.%Y"))
        import copy, os, tempfile
        cwd = os.getcwd(); tmp = tempfile.mkdtemp(); os.makedirs(tmp + "/data")
        for f in ("data/tours.json", "data/tour_sources.json"): open(f"{tmp}/{f}", "w", encoding="utf-8").write(open(f, encoding="utf-8").read())
        os.chdir(tmp); cfg = json.load(open("data/tour_sources.json", encoding="utf-8")); cfg["sources"] = cfg["sources"][:1]
        json.dump(cfg, open("data/tour_sources.json", "w", encoding="utf-8"), ensure_ascii=False)
        rc = update(html); res = [t for t in json.load(open("data/tours.json", encoding="utf-8"))["tours"] if t.get("auto")]
        os.chdir(cwd)
        for t in res: print(" ", t["n"], t["p"], t["dt"], t["b"], "|", t["d"])
        assert rc == 0 and len(res) == 3 and sorted(t["p"] for t in res) == [54211, 55501, 79742], "selftest failed"
        print("selftest OK")
    else:
        sys.exit(update())

"""Checks news.json and averages.json, and lists what still needs doing. Exit code 1 means: do not publish."""
import datetime as dt, json, re, sys
from zoneinfo import ZoneInfo

LIMIT, LOOK_BACK = 20, 10
bad = []
try:
    news, log = json.load(open("news.json", encoding="utf-8")), json.load(open("averages.json", encoding="utf-8"))
except ValueError as e:
    sys.exit(f"BAD JSON: {e}")
cats = {c["id"] for c in news["categories"]}
if len(cats) < 10: bad.append("categories are missing")
if news.get("version") != 1: bad.append("version must stay 1")
dt.datetime.fromisoformat(news["updated"].replace("Z", "+00:00"))
seen = set()
for d in news["days"]:
    dt.date.fromisoformat(d["date"])
    if d["date"] in seen: bad.append(f"{d['date']} appears twice")
    seen.add(d["date"])
    if not 1 <= len(d["items"]) <= 4: bad.append(f"{d['date']}: 1 to 4 stories, not {len(d['items'])}")
    if len({i.get("url") for i in d["items"]}) < len(d["items"]): bad.append(f"{d['date']}: the same link twice")
    rank = [("Confirmed", "Likely", "Possible").index(i["confidence"]) for i in d["items"] if i.get("confidence") in ("Confirmed", "Likely", "Possible")]
    if rank != sorted(rank): bad.append(f"{d['date']}: wrong order, put Confirmed first, then Likely, then Possible")
    for i in d["items"]:
        for k in ("title", "url", "source", "published", "lang", "category", "confidence", "summary", "why"):
            if not isinstance(i.get(k), str) or not i[k].strip(): bad.append(f"{d['date']}: '{k}' is missing")
        if not re.match(r"https?://[^\s/]+\.[^\s/]+/", i.get("url", "")): bad.append(f"{d['date']}: bad link {i.get('url')}")
        if i.get("lang") not in ("ro", "en"): bad.append(f"{d['date']}: the text must be Romanian or English, not {i.get('lang')}")
        if re.search(r"[\u0370-\u052F\u0150\u0151\u0170\u0171]", " ".join(str(i.get(k)) for k in ("title", "source", "summary", "why"))): bad.append(f"{d['date']}: not translated: {i.get('title')}")
        if not re.fullmatch(r"20\d\d-\d\d-\d\d", str(i.get("added"))) or i["added"] > str(dt.datetime.now(ZoneInfo("Europe/Bucharest")).date()): bad.append(f"{d['date']}: 'added' must be the Romanian date the story was added, like 2027-01-01")
        if i.get("category") not in cats: bad.append(f"{d['date']}: unknown category {i.get('category')}")
        if i.get("confidence") not in ("Confirmed", "Likely", "Possible"): bad.append(f"{d['date']}: unknown confidence {i.get('confidence')}")
        if len(i.get("summary", "")) > 320 or len(i.get("why", "")) > 320: bad.append(f"{d['date']}: text over 320 characters")
avg = {dt.date.fromisoformat(k): float(v) for k, v in log["averages"].items()}
today = dt.datetime.now(ZoneInfo("Europe/Bucharest")).date()
day = today - dt.timedelta(LOOK_BACK)
while day <= today + dt.timedelta(1):
    week = [avg.get(day - dt.timedelta(k)) for k in range(1, 8)]
    if day not in avg: print(f"PRICE MISSING {day}  https://www.opcom.ro/rapoarte-pzu-raportPIP-export-csv/{day:%d/%m/%Y}/ro")
    elif None not in week:
        base = sum(week) / 7
        move = (avg[day] - base) / abs(base) * 100 if abs(base) > 1 else 0
        todo = abs(move) >= LIMIT and str(day) not in log["searched"]
        print(f"{day} {avg[day]:8.2f} lei/MWh {move:+5.0f}% vs the week before{'   SEARCH NEWS' if todo else ''}")
    day += dt.timedelta(1)
for b in bad: print("BAD", b)
print("NOT OK" if bad else "OK")
sys.exit(1 if bad else 0)

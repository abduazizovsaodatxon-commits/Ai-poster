"""Kunlik texnologiya yangiliklari Telegram boti.
Har kuni 20 ta yangilik: IT/AI, Cyber Security, Linux, Dasturlash (har biri 4 ta, jami 20).
Muhit o'zgaruvchilari: BOT_TOKEN, CHAT_ID, AGNES_API_URL, AGNES_API_KEY (oxirgi ikkitasi ixtiyoriy)
"""
import os, time, html, re
import feedparser
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
THREAD_ID = os.getenv("THREAD_ID", "").strip()  # guruhdagi "News" bo'limi (topic) ID si
AGNES_API_URL = os.getenv("AGNES_API_URL", "")
AGNES_API_KEY = os.getenv("AGNES_API_KEY", "")
PER_CATEGORY = 5  # 4 kategoriya x 5 = 20

FEEDS = {
    "IT va AI": [
        "https://techcrunch.com/feed/",
        "https://www.artificialintelligence-news.com/feed/",
        "https://venturebeat.com/category/ai/feed/",
        "https://hnrss.org/frontpage",
    ],
    "Cyber Security": [
        "https://feeds.feedburner.com/TheHackersNews",
        "https://www.bleepingcomputer.com/feed/",
    ],
    "Linux": [
        "https://9to5linux.com/feed",
        "https://www.phoronix.com/rss.php",
        "https://lwn.net/headlines/rss",
    ],
    "Dasturlash": [
        "https://dev.to/feed",
        "https://github.blog/feed/",
        "https://hnrss.org/newest?q=python+OR+rust+OR+golang+OR+javascript",
    ],
}


def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(text).strip()


def entry_image(e):
    for key in ("media_content", "media_thumbnail"):
        if e.get(key):
            return e[key][0].get("url")
    for l in e.get("links", []):
        if l.get("type", "").startswith("image"):
            return l.get("href")
    m = re.search(r'<img[^>]+src="([^"]+)"', e.get("summary", ""))
    return m.group(1) if m else None


def agnes_image(prompt):
    """Agnes API orqali rasm. Endpoint formati sizning Agnes hujjatingizga qarab o'zgartiriladi."""
    if not (AGNES_API_URL and AGNES_API_KEY):
        return None
    try:
        r = requests.post(
            AGNES_API_URL,
            headers={"Authorization": f"Bearer {AGNES_API_KEY}"},
            json={"prompt": prompt},
            timeout=60,
        )
        r.raise_for_status()
        d = r.json()
        return d.get("url") or (d.get("data") or [{}])[0].get("url")
    except Exception as ex:
        print("Agnes xato:", ex)
        return None


def collect(category, urls):
    items, seen = [], set()
    for u in urls:
        try:
            for e in feedparser.parse(u).entries:
                t = clean(e.get("title"))
                if t and t.lower() not in seen:
                    seen.add(t.lower())
                    items.append((e.get("published_parsed") or e.get("updated_parsed") or time.gmtime(0), e, t))
        except Exception as ex:
            print("Feed xato:", u, ex)
    items.sort(key=lambda x: x[0], reverse=True)
    return items[:PER_CATEGORY]


def send(category, e, title):
    summary = clean(e.get("summary"))[:350]
    text = f"<b>[{category}]</b>\n<b>{html.escape(title)}</b>\n\n{html.escape(summary)}\n\n{e.get('link', '')}"
    img = agnes_image(f"Illustration for tech news: {title}") or entry_image(e)
    api = f"https://api.telegram.org/bot{BOT_TOKEN}"
    extra = {"message_thread_id": THREAD_ID} if THREAD_ID else {}
    if img:
        r = requests.post(f"{api}/sendPhoto", data={"chat_id": CHAT_ID, "photo": img, "caption": text[:1024], "parse_mode": "HTML", **extra})
        if r.ok:
            return
    r = requests.post(f"{api}/sendMessage", data={"chat_id": CHAT_ID, "text": text[:4096], "parse_mode": "HTML", **extra})
    if not r.ok:
        print("Telegram xato:", r.status_code, r.text)


def main():
    for cat, urls in FEEDS.items():
        for _, e, t in collect(cat, urls):
            send(cat, e, t)
            time.sleep(1.5)  # Telegram limitiga tushmaslik uchun


if __name__ == "__main__":
    main()

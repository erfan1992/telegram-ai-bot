import feedparser
from app.services import ask_ai

FEEDS = [
    ("Google News فارسی", "https://news.google.com/rss/search?q=اقتصاد+بازار+ارز&hl=fa&gl=IR&ceid=IR:fa"),
    ("Google News اقتصاد جهان", "https://news.google.com/rss/search?q=global+economy+markets&hl=en-US&gl=US&ceid=US:en"),
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/")
]

def collect_news(limit=10):
    items = []
    for source, url in FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries[:limit]:
            items.append({
                "source": source,
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "published": entry.get("published", "زمان نامشخص"),
                "summary": entry.get("summary", "")
            })
    # Deduplicate by title
    seen, unique = set(), []
    for item in items:
        key = item["title"].strip().lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique[:limit]

def make_news_report():
    items = collect_news()
    if not items:
        return "در حال حاضر خبر معتبری از خوراک‌های خبری دریافت نشد."
    source_text = "\n\n".join(
        f"منبع: {x['source']}\nعنوان: {x['title']}\nتاریخ: {x['published']}\nلینک: {x['link']}\nخلاصه منبع: {x['summary'][:500]}"
        for x in items
    )
    prompt = (
        "خبرهای زیر را به فارسی گزارش کن. ابتدا خبرهای تأییدشده را با منبع، تاریخ و لینک فهرست کن. "
        "سپس تحلیل کن چه اثری ممکن است بر بیت‌کوین، آلت‌کوین‌ها، دلار، طلا و بازارهای جهانی داشته باشند و چرا. "
        "واقعیت را از برداشت تحلیلی جدا کن و عدم قطعیت را روشن بگو. فقط بر اساس داده‌های زیر بنویس:\n\n"
        + source_text
    )
    return ask_ai(prompt)

"""Headlines from Google News RSS, which gathers many Indian and world news outlets.

A feed needs no browser, no AI key and no CSS selectors.
"""
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import requests

BASE = "https://news.google.com/rss"
LOCALE = "hl=en-IN&gl=IN&ceid=IN:en"
SECTIONS = {
    "sports": "SPORTS", "sport": "SPORTS",
    "international": "WORLD", "world": "WORLD",
    "national": "NATION", "india": "NATION",
    "business": "BUSINESS", "technology": "TECHNOLOGY", "tech": "TECHNOLOGY",
    "entertainment": "ENTERTAINMENT", "health": "HEALTH", "science": "SCIENCE",
}
FILLER = {"news", "latest", "today", "todays", "all", "channel", "channels", "headlines", "and", "of", "the"}


def is_news(query: str) -> bool:
    return re.search(r"\bnews\b", query.lower()) is not None


def feed_url(query: str) -> str:
    """'news' gives top stories, 'sports news' a section, 'cricket news' a search."""
    words = [w for w in re.findall(r"\w+", query.lower()) if w not in FILLER]
    if not words:
        return f"{BASE}?{LOCALE}"
    if len(words) == 1 and words[0] in SECTIONS:
        return f"{BASE}/headlines/section/topic/{SECTIONS[words[0]]}?{LOCALE}"
    return f"{BASE}/search?q={quote_plus(' '.join(words))}&{LOCALE}"


def parse_feed(xml: bytes) -> list[dict]:
    seen, items = set(), []
    for item in ET.fromstring(xml).iter("item"):
        source = (item.findtext("source") or "Unknown").strip()
        title = (item.findtext("title") or "").strip().removesuffix(f" - {source}")
        link = (item.findtext("link") or "").strip()
        if not title or title.lower() in seen or not link.startswith("https://"):
            continue
        seen.add(title.lower())
        try:
            when = f"{parsedate_to_datetime(item.findtext('pubDate')).astimezone():%d %b %Y, %H:%M}"
        except (TypeError, ValueError):
            when = ""
        items.append({"site": source, "name": title, "price_text": when, "price_inr": "", "link": link})
    return items


def fetch_news(query: str) -> list[dict]:
    resp = requests.get(feed_url(query), timeout=30, headers={"User-Agent": "TeaScraper/1.0"})
    resp.raise_for_status()
    return parse_feed(resp.content)

"""Fifth agent: when the shops have nothing, find the product's own website.

The AI's web search only suggests links. Each page is then opened, and the name
and price are read from the page's own product data, never from the AI.
"""
import ipaddress
import json
import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from ai import llm
from ai.skills import load_skill
from core.config import CURRENCY_TO_INR, SITES_CONFIG

logger = logging.getLogger(__name__)

MAX_PAGES = 6
SKIP = ("google.", "youtube.", "facebook.", "instagram.", "reddit.", "twitter.", "wikipedia.", "x.com")
SIGNS = {"INR": "₹", "USD": "$"}

PROMPT = """Search the web for where to buy: "{query}" (the buyer is in India).
Reply with up to {count} full https links, one per line, and nothing else."""


def safe_link(url: str) -> bool:
    """Public https pages only: never this computer or the home network."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or "." not in host or host.endswith((".local", ".localhost", ".internal")):
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        return True


def pick_links(text: str) -> list[str]:
    """Links worth opening: not search engines, social sites or shops already tried."""
    done = [urlparse(s["url"]).netloc.removeprefix("www.") for s in SITES_CONFIG.values()]
    picked, hosts = [], []
    for url in re.findall(r"https://[^\s\"'<>\\\]\[()【】]+", text):
        url = url.rstrip(".,;:*`")
        host = (urlparse(url).hostname or "").removeprefix("www.")
        if (not safe_link(url) or url in picked or hosts.count(host) >= 2
                or any(s in f"{host}." for s in SKIP) or any(host.endswith(d) for d in done)):
            continue
        picked.append(url)
        hosts.append(host)
    return picked[:MAX_PAGES]


def _walk(data):
    if isinstance(data, list):
        for item in data:
            yield from _walk(item)
    elif isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _walk(value)


def _first(value):
    return value[0] if isinstance(value, list) and value else value


def read_product(html: str, url: str) -> dict | None:
    """The one product a page describes about itself (schema.org or og: tags)."""
    soup = BeautifulSoup(html, "html.parser")
    name = price = currency = image = brand = None
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        for node in _walk(data):
            kinds = node.get("@type")
            if not {"Product", "ProductGroup"} & set(kinds if isinstance(kinds, list) else [kinds]):
                continue
            for offer in _walk([node.get("offers"), node.get("hasVariant")]):
                value = offer.get("price") or offer.get("lowPrice")
                if value and offer.get("priceCurrency"):
                    name, price, currency = node.get("name"), value, offer["priceCurrency"]
                    image, brand = _first(node.get("image")), _first(node.get("brand"))
                    break
            if price:
                break
        if price:
            break

    def meta(*keys):
        for key in keys:
            tag = soup.find("meta", attrs={"property": key})
            if tag and tag.get("content"):
                return tag["content"]
        return None

    if not price:
        name = meta("og:title")
        price = meta("product:price:amount", "og:price:amount")
        currency = meta("product:price:currency", "og:price:currency")
    number = re.sub(r"[^\d.]", "", str(price or ""))
    currency = str(currency or "").upper()
    if not isinstance(name, str) or currency not in CURRENCY_TO_INR:
        return None
    try:
        amount = float(number)
    except ValueError:
        return None
    if amount <= 0:
        return None
    brand = brand.get("name") if isinstance(brand, dict) else brand
    name = " ".join(BeautifulSoup(name, "html.parser").get_text().split())
    if isinstance(brand, str) and brand.lower() not in name.lower():
        name = f"{brand.strip()} {name}"
    image = image.get("url") if isinstance(image, dict) else image
    image = urljoin(url, image or meta("og:image") or "")
    return {
        "name": name[:200],
        "price": number,
        "price_float": amount,
        "price_text": f"{SIGNS[currency]}{number}",
        "price_inr": round(amount * CURRENCY_TO_INR[currency], 2),
        "currency": currency,
        "link": url,
        "image_url": image if image.startswith("https://") and image != url else "N/A",
        "site": (urlparse(url).hostname or "").removeprefix("www."),
    }


class FinderAgent:
    def __init__(self, api_key: str, reviewer, search=None):
        self.reviewer = reviewer
        self.search = search or (lambda prompt: llm.web_search(prompt, api_key))

    def links(self, query: str) -> list[str]:
        prompt = load_skill("finder") + "\n\n" + PROMPT.format(query=query, count=MAX_PAGES)
        return pick_links(self.search(prompt))

    async def find(self, query: str, fetch) -> tuple[list[dict], str]:
        try:
            links = self.links(query)
        except Exception as e:  # no web search on this key or plan
            logger.warning(f"Web search failed: {e}")
            return [], f"web search failed ({type(e).__name__})"
        products = []
        for url in links:
            try:
                html = await fetch(url, "web")
                product = read_product(html, url) if html else None
            except Exception as e:
                logger.warning(f"Could not read {urlparse(url).netloc}: {type(e).__name__}")
                continue
            if product:
                products.append(product)
        if not products:
            return [], f"opened {len(links)} web pages, none showed a readable price"
        unique, note = self.reviewer.review(products, query)
        if not unique:
            return [], f"found {len(products)} web pages, but none matched your search"
        return sorted(unique, key=lambda p: p["price_inr"]), f"read from {len(links)} web pages; {note}"
